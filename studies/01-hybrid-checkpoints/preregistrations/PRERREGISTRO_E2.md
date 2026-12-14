# F1 · E2 — ¿Separar más los puntos de control salva el prompt del sistema sin gastar RAM? (prerregistro, 14-dic-2026, 16:05)

## Pregunta
E1: con `ctx-checkpoints = 8` y `checkpoint-min-step = 1024`, el motor borra el punto de control del prompt del sistema en cuanto la conversación crece. Cada conversación nueva relee ~4.400 tokens, 962 s en los bancos.
¿Subir `checkpoint-min-step` (4096 u 8192, el valor por defecto de upstream) con los mismos 8 puntos lo evita? ¿Qué cuesta en las ediciones cerca del final?

## Diseño: determinista y sintético, sin el agente
- **Motor:** el mismo binario b12973, en modo enrutador y en el puerto 8092. Es una copia del preset `qwen4-35b-2b-64k` cambiando solo `checkpoint-min-step`.
- **Prompt:** el sistema y las herramientas reales de pi (de un cuerpo guardado en `desbocado\`). Turnos de usuario de ~3.500 caracteres de la documentación pública de llama.cpp.
- **Respuestas fijas:** max_tokens = 1 y la respuesta del asistente es un texto fijo («Entendido.»).
- **Fases por configuración:**
  - F1: la conversación crece 22 turnos, hasta ~25K tokens.
  - F2: se edita el turno 4 (como un lote de `enmascarar`) y se añade un turno.
  - F3: se edita el antepenúltimo turno y se añade otro.
  - F4: conversación nueva con el mismo prompt del sistema.
- **Configuraciones:** A = 1024 (hoy), B = 4096, C = 8192, A2 = repetición de A (control de determinismo).
- **Medida:** `timings.cache_n` de la respuesta, que es la posición reutilizada. Contraste con `analizar_relecturas.py` sobre el registro: el control positivo debe dar s = cache_n.
- **No mide velocidad:** son tokens releídos, así que el ruido de la máquina no importa.

## Predicciones
1. **A2 = A** en todas las fases (±2 tokens). Si no, el método no es determinista y no se interpreta nada.
2. **F4, conversación nueva:** A relee ≥ 4.000 tokens (empieza en 0); B y C releen ≤ 300 (empiezan en el prompt del sistema).
3. **F2, edición en el turno 4 (~8K):** A empieza en 0; B y C empiezan entre 4.000 y 8.500.
4. **F3, edición cerca del final:** B y C releen como mucho 4.000 tokens más que A.
5. **RAM:** las tres usan los mismos 8 puntos de ~63 MB; no cambia.

## Decisión
- Si se cumplen 2 y 4, se propone al autor `checkpoint-min-step = 4096` en el preset vivo, confirmándolo antes con un banco real.
- Si B empeora F3 en más de 4.000 tokens, se busca el punto intermedio (2048).
