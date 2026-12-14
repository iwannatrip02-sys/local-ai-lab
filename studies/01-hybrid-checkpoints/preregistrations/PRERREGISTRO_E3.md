# F1 · E3 — Confirmación en banco real de `checkpoint-min-step = 4096` (prerregistro, 14-dic-2026, 16:43)

## Diseño
- `banco_e3\banco_e3.ps1`: copia del banco QUASAR con un solo brazo **B** (preset vivo `qwen4-35b-2b-64k` + `checkpoint-min-step = 4096`; los mismos 8 puntos de control y el motor b12973), dos pasadas (BB) de las 3 tareas.
- Se compara con la línea base histórica de **A** (1024): los 14 registros de bancos del 11 al 14-dic analizados en E1.
- Métrica mecánica, que no depende del ruido de velocidad: `analizar_relecturas.py` sobre los registros nuevos.
- Antes de interpretar, el registro del hijo debe mostrar `--checkpoint-min-step 4096`. Si no, se aborta.

## Línea base A [MED, E1]
- 40 conversaciones nuevas: 25 empiezan en 0 y 15 en el prompt del sistema. Mediana: 34 s releídos.
- 22 peticiones con historial editado: parte del motor por petición con mediana de 516 tokens (media 665).

## Predicciones
1. Conversaciones nuevas en B: **≥ 90 % empiezan en el prompt del sistema** (s ≥ 4.000). En A, el 38 %.
2. Historial editado en B: mediana de la parte del motor **≤ 1.500 tokens** por petición. Puede subir algo respecto a A (516); si pasa de 1.500, el arreglo cuesta en las ediciones.
3. El control positivo del analizador da ≥ 99 %.

## Decisión
- Si se cumplen 1 y 2, se le propone al autor cambiar en el preset vivo `checkpoint-min-step = 1024` por 4096: una línea de `[*]` en `llama-cpp-b11435\presets.ini`, con respaldo, y solo con su sí.
- Si no se cumple la 1, el arreglo de E2 no se traslada al agente y se mira por qué.
