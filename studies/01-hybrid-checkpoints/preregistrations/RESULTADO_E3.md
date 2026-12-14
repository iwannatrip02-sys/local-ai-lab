# F1 · E3 — Confirmación en banco real (14-dic-2026, 16:40-17:51)

Prerregistro: `PRERREGISTRO_E3.md` (16:43). Banco: `banco_e3\banco_e3.ps1` (BB, 3 tareas × 2). Crudos: `noche_propia\f1e3_1_B`, `f1e3_2_B` y `e3_resultado.json`.
El registro del servidor muestra `--checkpoint-min-step 4096` en el hijo: comprobado antes de interpretar.

## Resultado [MED]
| | A · 1.024 (14 bancos históricos, E1) | B · 4.096 (este banco) |
|---|---|---|
| Conversaciones nuevas que empiezan en el prompt del sistema | 15 de 40 (38 %) | **6 de 6 (100 %)**, todas en s = 4.012 |
| Segundos por conversación nueva | mediana 34 | **7-11** |
| Parte del motor por petición con historial editado | mediana 516 tokens | **mediana 386** (6 peticiones) |
| Puntos de control antiguos borrados (`erasing old context checkpoint`) | 6-8 por banco | **0** |
| Control positivo del analizador | 696/696 | 97/97 |
| Tareas resueltas | — | 6/6 (no es la variable; ver límites) |

## Frente al prerregistro
1. ≥ 90 % de las conversaciones nuevas empiezan en el prompt del sistema: **se cumple**, 6 de 6.
2. Mediana de la parte del motor en historiales editados ≤ 1.500 tokens: **se cumple**, 386.
3. Control positivo ≥ 99 %: **se cumple**, 97/97.

**Decisión según el prerregistro:** se le propone al autor cambiar `checkpoint-min-step = 1024` por 4096 en `[*]` de `llama-cpp-b11435\presets.ini`, con respaldo y solo con su sí.

## Límites
- Solo 6 conversaciones nuevas y 6 ediciones en B, contra una línea base histórica y no simultánea. La métrica es mecánica: depende de dónde quedan los puntos de control, no del azar de la velocidad. E2 ya lo mostró de forma determinista.
- Las 6/6 tareas resueltas no se atribuyen al cambio: los puntos de control no deberían cambiar lo que responde el modelo. Una sola muestra no lo separa del azar.
- En el uso real del autor la ganancia depende de cuántas veces se compacta o se empieza una conversación, y de cuánto edita `enmascarar` el historial. `agente.ps1` ya guarda el registro de cada arranque, así que la próxima sesión real lo medirá.
- La sesión del 30 % del 13-dic sigue sin explicación comprobada; su registro se perdió.
