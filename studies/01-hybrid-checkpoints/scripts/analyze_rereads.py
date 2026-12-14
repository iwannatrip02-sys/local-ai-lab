# analyze_rereads.py: exact script used in this study (comments in Spanish).
# Usage: python analyze_rereads.py <llama-server log at verbosity 3 | folder with router_*.log.out> [...] [--json out.json]
# For each request it splits re-read tokens into ENGINE part (L - s: recurrent state rolled back to checkpoint s < L)
# and HARNESS part (prompt changed from position L). Positive control: with f_keep = 1, s must equal C - 1.
# -*- coding: utf-8 -*-
"""analizar_relecturas.py <router_*.log.out | carpeta> [...] [--json salida.json]
F1 · E1 (14-dic-2026). Solo lectura. Para cada peticion del registro del servidor (nivel 3) separa lo que se relee por culpa del
ARNES (el prompt cambia desde la posicion L) de lo que se relee por culpa del MOTOR (el estado recurrente no se rebobina hasta L:
se vuelve al punto de control s <= L).
  C = n_tokens en cache (linea `stop processing` anterior) · L = f_keep x C · P = tokens leidos (`prompt eval time`)
  T = N - G (N = n_tokens al liberar, G = generados) y s = T - P: exacto. (La version con la linea de progreso fallo el control positivo: 21/104.)
Control positivo: con f_keep = 1,000 debe salir s = C (+-2 tokens)."""
import glob, io, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
R_REL = re.compile(r"stop processing: n_tokens = (\d+)")
R_SEL = re.compile(r"f_sim_best = ([\d.]+).*f_keep = ([\d.]+)")
R_PRO = re.compile(r"prompt processing, n_tokens =\s+(\d+), progress = ([\d.]+)")
R_EVA = re.compile(r"prompt eval time =\s+([\d.]+) ms /\s+(\d+) tokens")
R_GEN = re.compile(r"\|\s+eval time =\s+([\d.]+) ms /\s+(\d+) tokens")
R_RES = re.compile(r"restored (\d+) context checkpoint")


def peticiones(ruta):
    """Secuencia por tarea: select (f_keep; C = n_tokens de la liberacion anterior) -> prompt eval (P) -> eval (G generados) -> stop processing (N).
    Total del prompt T = N - G (exacto, sin redondeos); posicion de reanudacion s = T - P."""
    C = None; actual = None; salida = []
    for linea in io.open(ruta, encoding="utf-8", errors="replace"):
        if R_RES.search(linea):
            C = None; continue
        m = R_SEL.search(linea)
        if m:
            actual = {"C": C, "f_keep": float(m.group(2)), "prog": []}; continue
        if actual is not None:
            m = R_EVA.search(linea)
            if m and "prompt eval time" in linea:
                actual["ms"] = float(m.group(1)); actual["P"] = int(m.group(2)); continue
            m = R_GEN.search(linea)
            if m and "prompt eval time" not in linea:
                actual["G"] = int(m.group(2)); continue
        m = R_REL.search(linea)
        if m:
            N = int(m.group(1))
            if actual is not None and "P" in actual:
                actual["N"] = N; salida.append(actual)
            actual = None; C = N
    return salida


def analizar(p):
    P = p["P"]; C = p["C"]; fk = p["f_keep"]
    T = p["N"] - p["G"] if "G" in p else None
    p["T"] = T
    p["s"] = (T - P) if T is not None else None
    p["L"] = fk * C if C is not None else None
    return p


NUEVA = 5200  # L por debajo de esto = solo el prompt del sistema en comun: es una conversacion nueva, no un historial editado


def resumen(nombre, ps):
    r = {"registro": nombre, "peticiones": len(ps), "seg_lectura": sum(p["ms"] for p in ps) / 1000}
    uno = [p for p in ps if p["f_keep"] >= 0.9995 and p["C"] is not None and p["s"] is not None]
    ok = [p for p in uno if abs(p["s"] - p["C"]) <= 2]
    r["control_positivo"] = (len(ok), len(uno))
    rotas = [p for p in ps if p["f_keep"] < 0.9995 and p["C"] is not None and p["s"] is not None]
    edit = [p for p in rotas if p["L"] >= NUEVA]
    nuev = [p for p in rotas if p["L"] < NUEVA]
    ms_tok = lambda p: p["ms"] / max(p["P"], 1)
    r["editadas"] = len(edit); r["nuevas"] = len(nuev)
    r["seg_editadas"] = sum(p["ms"] for p in edit) / 1000
    r["seg_nuevas"] = sum(p["ms"] for p in nuev) / 1000
    r["tok_motor_edit"] = round(sum(max(0.0, p["L"] - max(p["s"], 0)) for p in edit))
    r["tok_arnes_edit"] = round(sum(max(0.0, p["T"] - max(p["L"], p["s"])) for p in edit))
    r["seg_motor_edit"] = sum(max(0.0, p["L"] - max(p["s"], 0)) * ms_tok(p) for p in edit) / 1000
    r["seg_arnes_edit"] = sum(max(0.0, p["T"] - max(p["L"], p["s"])) * ms_tok(p) for p in edit) / 1000
    r["tok_motor_nuevas"] = round(sum(max(0.0, p["L"] - max(p["s"], 0)) for p in nuev))
    r["seg_motor_nuevas"] = sum(max(0.0, p["L"] - max(p["s"], 0)) * ms_tok(p) for p in nuev) / 1000
    r["base"] = sum(1 for p in edit if p["s"] < 5000 and p["L"] - p["s"] > 2000)
    r["casos"] = [{"C": p["C"], "f_keep": p["f_keep"], "L": round(p["L"]), "s": p["s"], "T": p["T"], "P": p["P"], "seg": round(p["ms"] / 1000, 1), "tipo": "editada" if p["L"] >= NUEVA else "nueva"} for p in rotas]
    return r


def main(args):
    salida_json = None
    if "--json" in args:
        i = args.index("--json"); salida_json = args[i + 1]; args = args[:i] + args[i + 2:]
    rutas = []
    for a in args:
        rutas += sorted(glob.glob(os.path.join(a, "router_*.log.out"))) if os.path.isdir(a) else [a]
    todos = []
    claves = ["seg_lectura", "seg_editadas", "seg_nuevas", "tok_motor_edit", "tok_arnes_edit", "seg_motor_edit", "seg_arnes_edit", "tok_motor_nuevas", "seg_motor_nuevas", "editadas", "nuevas", "base"]
    tot = {k: 0 for k in claves}; tot["cp_ok"] = 0; tot["cp_n"] = 0
    for ruta in rutas:
        ps = [analizar(p) for p in peticiones(ruta)]
        if not ps:
            continue
        r = resumen(ruta, ps); todos.append(r)
        for k in claves: tot[k] += r[k]
        tot["cp_ok"] += r["control_positivo"][0]; tot["cp_n"] += r["control_positivo"][1]
        print("%-44s pet %3d | leer %4.0f s | editadas %d: motor %3.0f s + arnes %3.0f s | nuevas %d: motor %3.0f s | base %d | control %d/%d" % (
            os.path.relpath(ruta)[-44:], r["peticiones"], r["seg_lectura"], r["editadas"], r["seg_motor_edit"], r["seg_arnes_edit"], r["nuevas"], r["seg_motor_nuevas"], r["base"], *r["control_positivo"]))
    te = tot["seg_motor_edit"] + tot["seg_arnes_edit"]
    print("TOTAL: control positivo %d/%d | lectura %.0f s" % (tot["cp_ok"], tot["cp_n"], tot["seg_lectura"]))
    print("  historial editado: %d peticiones, %.0f s (%.1f %% de la lectura); de lo releido: motor %.0f s (%.1f %%), arnes %.0f s (%.1f %%); retrocesos al prefijo base %d" % (
        tot["editadas"], tot["seg_editadas"], 100 * tot["seg_editadas"] / max(tot["seg_lectura"], 1e-9), tot["seg_motor_edit"], 100 * tot["seg_motor_edit"] / max(te, 1e-9), tot["seg_arnes_edit"], 100 * tot["seg_arnes_edit"] / max(te, 1e-9), tot["base"]))
    print("  conversacion nueva: %d peticiones, %.0f s; el prompt del sistema releido por falta de punto de control: %.0f s (%d tok)" % (tot["nuevas"], tot["seg_nuevas"], tot["seg_motor_nuevas"], tot["tok_motor_nuevas"]))
    if salida_json:
        io.open(salida_json, "w", encoding="utf-8").write(json.dumps({"total": tot, "registros": todos}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
