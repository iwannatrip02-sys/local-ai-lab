# synthetic_checkpoint_test.py: exact script used for test E2 (comments in Spanish); only the paths at the top were replaced.
# -*- coding: utf-8 -*-
"""e2_puntos_control.py [--configs A,B,C,A2] [--seco]
F1 · E2 (14-dic-2026). Prueba determinista de la politica de puntos de control del motor b12973 en :8092 (copia; nunca el agente vivo).
Lanzar SIEMPRE con Start-Process (no como orden de fondo de Claude Code). Escribe ESTADO_E2.txt (linea final FIN_E2) y e2_<config>.jsonl.
--seco: construye las peticiones y los .ini y comprueba todo sin arrancar el servidor."""
import glob, io, json, os, subprocess, sys, time, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
MOTOR = r"llama-server.exe"  # EDIT: path to llama-server (we used build b12973, Vulkan)
PRESETS = os.path.join(AQUI, "presets_example.ini")  # EDIT: model path inside
SECCION = "qwen4-35b-2b-64k"
CUERPO = os.path.join(AQUI, "system_and_tools.json")  # EDIT: {"cuerpo": {"messages": [{"role": "system", ...}], "tools": [...]}} (ours: agent harness prompt, ~4.9K tokens with 13 tools; not published)
TEXTOS = sorted(glob.glob(os.path.join(os.environ.get("LLAMA_SRC", "llama.cpp"), "docs", "*.md")))  # public llama.cpp docs used as filler text
TURNOS = r""  # our local hardware-turn scheduler; empty = skipped
PUERTO = 8092
ESTADO = os.path.join(AQUI, "ESTADO_E2.txt")
CONFIGS = {"A": 1024, "B": 4096, "C": 8192, "A2": 1024}
N_TURNOS = 22
CARS = 3500
FIJA = "Entendido."


def log(t):
    linea = time.strftime("%H:%M:%S") + " " + t
    print(linea, flush=True)
    with io.open(ESTADO, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def leer_preset():
    """Devuelve (lineas de [*], lineas de la seccion) del presets.ini vivo, sin comentarios."""
    secs, actual = {}, None
    for linea in io.open(PRESETS, encoding="utf-8-sig"):
        l = linea.strip()
        if l.startswith("[") and l.endswith("]"):
            actual = l[1:-1]; secs[actual] = []; continue
        if actual and l and not l.startswith(";") and "=" in l:
            secs[actual].append(l)
    return secs["*"], secs[SECCION]


def escribir_ini(nombre, min_step):
    comun, sec = leer_preset()
    slots = os.path.join(AQUI, "slots")
    os.makedirs(slots, exist_ok=True)  # regla 28: el servidor no arranca si la carpeta de slots no existe
    fuera = ("checkpoint-min-step", "slot-save-path")
    sec = [l for l in sec if l.split("=")[0].strip() not in fuera]
    texto = "[*]\n" + "\n".join(l for l in comun if l.split("=")[0].strip() not in fuera) + "\n"
    texto += "slot-save-path = " + slots.replace("\\", "/") + "/\n\n"
    texto += "[f1-%s]\n" % nombre + "\n".join(sec) + "\ncheckpoint-min-step = %d\n" % min_step
    ruta = os.path.join(AQUI, "presets_e2_%s.ini" % nombre)
    io.open(ruta, "w", encoding="utf-8").write(texto)
    return ruta


def trozos():
    t = "".join(io.open(f, encoding="utf-8", errors="replace").read() for f in TEXTOS)
    return [t[i:i + CARS] for i in range(0, len(t), CARS)]


def base():
    c = json.load(io.open(CUERPO, encoding="utf-8"))["cuerpo"]
    if isinstance(c, str):
        c = json.loads(c)
    assert c["messages"][0]["role"] == "system"
    return c["messages"][0], c.get("tools", [])


def conversacion(sistema, usuarios):
    m = [sistema]
    for i, u in enumerate(usuarios):
        m.append({"role": "user", "content": u})
        if i < len(usuarios) - 1:
            m.append({"role": "assistant", "content": FIJA})
    return m


def pedir(alias, mensajes, tools):
    cuerpo = {"model": alias, "messages": mensajes, "tools": tools, "max_tokens": 1, "temperature": 0, "stream": False,
              "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions" % PUERTO, data=json.dumps(cuerpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=1800) as r:
        d = json.loads(r.read().decode("utf-8"))
    tm = d.get("timings") or {}
    return {"T": (d.get("usage") or {}).get("prompt_tokens"), "cache_n": tm.get("cache_n"), "prompt_n": tm.get("prompt_n"),
            "prompt_ms": tm.get("prompt_ms"), "reloj_s": round(time.time() - t0, 1)}


def plan(t):
    """Lista de (fase, usuarios) en orden. t = trozos de texto."""
    u = [t[i] for i in range(N_TURNOS)]
    pasos = [("F1-%02d" % (k + 1), u[:k + 1]) for k in range(N_TURNOS)]
    u2 = list(u); u2[3] = "[resultado antiguo omitido para ahorrar memoria]"
    u2 = u2 + [t[N_TURNOS]]
    pasos.append(("F2-edita-turno-4", u2))
    u3 = list(u2); u3[-3] = "[resultado antiguo omitido para ahorrar memoria]"
    u3 = u3 + [t[N_TURNOS + 1]]
    pasos.append(("F3-edita-antepenultimo", u3))
    pasos.append(("F4-conversacion-nueva", [t[N_TURNOS + 2]]))
    return pasos


def esperar_listo(alias, proc, tope=600):
    t0 = time.time()
    while time.time() - t0 < tope:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/v1/models" % PUERTO, timeout=5) as r:
                if alias in r.read().decode("utf-8"):
                    return True
        except Exception:
            pass
        time.sleep(3)
    return False


def turnos(*args):
    if not TURNOS or not os.path.exists(TURNOS):
        return True
    r = subprocess.run([PY, "-I", TURNOS] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    log("  [turnos %s] %s" % (args[0], (r.stdout + r.stderr).strip()[:200]))
    return r.returncode == 0 and r.stdout.strip().startswith("OK")


def matar_arbol(pid):
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)


def main():
    args = sys.argv[1:]
    seco = "--seco" in args
    nombres = ["A", "B", "C", "A2"]
    if "--configs" in args:
        nombres = args[args.index("--configs") + 1].split(",")
    sistema, tools = base()
    t = trozos()
    assert len(t) >= N_TURNOS + 3, len(t)
    pasos = plan(t)
    log("==== E2 %s | configs %s | %d pasos por config | sistema %d car., %d herramientas | seco=%s" % (time.strftime("%Y-%m-%d"), ",".join(nombres), len(pasos), len(sistema["content"]) if isinstance(sistema["content"], str) else -1, len(tools), seco))
    for n in nombres:
        ini = escribir_ini(n, CONFIGS[n])
        log("  ini %s: %s (checkpoint-min-step = %d)" % (n, os.path.basename(ini), CONFIGS[n]))
    if seco:
        log("SECO: ok; fases " + ", ".join(p[0] for p in pasos[-4:]))
        log("FIN_E2")
        return
    if not turnos("pedir", "--quien", "agente-local-claude", "--para", "F1 E2 puntos de control (prueba sintetica, :8092)", "--ram", "8", "--gpu", "--min", "60"):  # 14-dic: sin --pids propio (con el PID de este guion vivo, `soltar` se negaba)
        log("paro: no hay turno"); log("FIN_E2"); return
    try:
        for n in nombres:
            ini = os.path.join(AQUI, "presets_e2_%s.ini" % n)
            alias = "f1-%s" % n
            salida = os.path.join(AQUI, "router_e2_%s.log.out" % n)
            with io.open(salida, "w", encoding="utf-8") as fo:
                proc = subprocess.Popen([MOTOR, "--models-preset", ini, "--models-max", "1", "--host", "127.0.0.1", "--port", str(PUERTO)],
                                        stdout=fo, stderr=subprocess.STDOUT, creationflags=0x08000000)
            log("==== config %s (min-step %d): router PID %d, registro %s" % (n, CONFIGS[n], proc.pid, os.path.basename(salida)))
            try:
                if not esperar_listo(alias, proc):
                    log("  ERROR: el router no quedo listo"); continue
                res = os.path.join(AQUI, "e2_%s.jsonl" % n)
                with io.open(res, "w", encoding="utf-8") as fr:
                    for fase, usuarios in pasos:
                        r = pedir(alias, conversacion(sistema, usuarios), tools)
                        r.update({"config": n, "min_step": CONFIGS[n], "fase": fase})
                        fr.write(json.dumps(r, ensure_ascii=False) + "\n"); fr.flush()
                        if fase.startswith("F1-") and fase not in ("F1-01", "F1-%02d" % N_TURNOS):
                            continue
                        log("  %s %-24s T=%s cache_n=%s leidos=%s (%.1f s)" % (n, fase, r["T"], r["cache_n"], r["prompt_n"], (r["prompt_ms"] or 0) / 1000))
                log("  config %s TERMINADA" % n)
            except Exception as e:
                log("  ERROR en config %s: %r" % (n, e))
            finally:
                matar_arbol(proc.pid)
                time.sleep(5)
    finally:
        turnos("soltar", "--quien", "agente-local-claude")
        log("FIN_E2")


if __name__ == "__main__":
    main()
