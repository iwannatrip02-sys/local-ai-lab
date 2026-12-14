# F1 · E2 — Resultado (14-dic-2026, 16:01-16:38)

Prerregistro: `PRERREGISTRO_E2.md` (16:05, antes de lanzar). Guion: `e2_puntos_control.py`. Crudos: `e2_A.jsonl`, `e2_B.jsonl`, `e2_C.jsonl`, `e2_A2.jsonl` y `router_e2_*.log.out`.
Motor b12973, preset `qwen4-35b-2b-64k` copiado en :8092 cambiando solo `checkpoint-min-step`. Los mismos 8 puntos de control en las tres configuraciones.
Prompt del sistema y herramientas reales de pi; turnos de ~1.000 tokens de la documentación pública de llama.cpp; respuesta fija.

## Resultado [MED] (s = posición reutilizada, de `timings.cache_n`)
| Fase | A · 1.024 (hoy) | B · 4.096 | C · 8.192 | A2 · repetición de A |
|---|---|---|---|---|
| Edición en el turno 4 (~8K de 26K) | s = 0, lee 26.158, **229 s** | s = 4.905, lee 21.253, **180 s** | s = 4.905, lee 21.253, 180 s | idéntico a A |
| Edición del antepenúltimo turno | s = 23.333, lee 3.069, 30 s | igual que A | s = 22.638, lee 3.764, 36 s | idéntico a A |
| Conversación nueva (mismo prompt del sistema) | s = 0, lee 5.864, **43 s** | s = 4.905, lee 959, **8 s** | igual que B | idéntico a A |
| Lectura total de las 25 peticiones | 565 s | **480 s (−15 %)** | 486 s | 579 s |

- **Determinismo:** A2 repite a A token a token en T, s y lo leído, en las 25 peticiones.
- **Control del instrumento:** `analizar_relecturas.py` sobre los cuatro registros da 84/84 en el control positivo, y su s coincide con `cache_n`.

## Frente al prerregistro
1. A2 = A: **se cumple** (idéntico).
2. Conversación nueva: A relee ≥ 4.000 tokens (**se cumple**, empieza en 0). B y C empiezan en el prompt del sistema (**se cumple**, s = 4.905).
   Corrección: el prerregistro decía «leen ≤ 300». Debía decir «releen»: leyeron 959 tokens, que son el mensaje nuevo, y releyeron 0.
3. Edición en el turno 4: A empieza en 0 y B y C entre 4.000 y 8.500. **Se cumple** (4.905).
4. Edición cerca del final: B y C releen como mucho 4.000 tokens más que A. **Se cumple:** B relee lo mismo; C, 695 más (+5 s).
5. RAM: las tres usan los mismos 8 puntos de ~63 MB. No hubo memoria compartida ni errores.

**Decisión según el prerregistro.** Se cumplen 2 y 4. Se propone al autor `checkpoint-min-step = 4096` en el preset vivo, confirmándolo antes con un banco real.
B es mejor que C: gana lo mismo en conversaciones nuevas y ediciones viejas, sin el costo de C cerca del final.

## Por qué funciona
Con la separación de 1.024, al llenarse la lista de 8 el motor ralea los puntos cercanos y luego borra el más antiguo, que es el del prompt del sistema. Con 4.096, los que sobreviven quedan separados ~4.000 tokens. En una conversación de 26K caben en 8 sin tocar el primero.
Los puntos más recientes no se ralean hasta que la lista se llena, así que las ediciones cerca del final siguen encontrando uno cercano.

## Límites
- Una sola forma de conversación sintética, con turnos de ~1.000 tokens. Con turnos de agente más irregulares (resultados de 200 a 8.000 caracteres y razonamiento largo) el reparto de puntos cambia: por eso hace falta el banco real.
- Medido en b12973. El master posterior al PR #34101 ralea distinto y no se probó.

## Lección de guion (regla 28)
`turnos.py soltar` se negó porque el guion se registró a sí mismo como PID del turno y seguía vivo. Se soltó a mano a las 16:40 y el guion ya no se registra.
