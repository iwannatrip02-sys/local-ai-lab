# F1 · E1 — ¿De quién es la culpa de las relecturas: del arnés o del motor? (prerregistro, 14-dic-2026)

## Pregunta
El 13-dic, el 30,1 % del reloj de una sesión real se fue en releer contexto ya leído (`mejor_agente\lectura_escritura_13dic\RESULTADO.md`).
En un modelo híbrido (Qwen4: 30 capas con estado recurrente + 10 de atención), una relectura tiene dos partes:
- **Parte del arnés:** el prompt nuevo difiere del anterior a partir de la posición L (pi edita el historial: enmascarar en lote, compactar, editar contexto). Desde L hay que releer sí o sí, también en un modelo de atención pura.
- **Parte del motor:** el estado recurrente no se puede rebobinar hasta L. El servidor vuelve al último punto de control s ≤ L y relee L − s tokens de más.

## Instrumento (sin tarjeta)
`analizar_relecturas.py` lee los registros del servidor (`router_*.log.out`, nivel 3). Para cada petición toma:
- C, los tokens en caché (línea `stop processing: n_tokens` anterior);
- `f_keep`, de modo que L = f_keep × C;
- P, los tokens leídos (`prompt eval time`);
- s, la posición desde la que se releyó: se deduce de la primera línea de progreso, (s + n) / T = progreso, con T = s + P.

Tolerancia: el progreso viene con 2 decimales, así que s tiene un error de ±0,5 % de T. Sin dos puntos de progreso (P < 2.048) no se deduce s y la petición se cuenta aparte.
**Control positivo antes de usarlo:** en las peticiones con f_keep = 1,000, s debe coincidir con C (±1 % de T). Si no se cumple, el instrumento no sirve.

## Datos
- Bancos del 11 al 14-dic en `Projects\pi-lab\eval\noche_propia\`: `libre11_*`, `turbo11`, `r512_*`, `quasar*`, con el motor b12973; turbo11 con hibrido1.
- La sesión real `turbo` del 13-dic: `llama-cpp-b11435\router.out.log`.
- El registro de la sesión `libre` del 13-dic a las 12:16 (la del 30 %) se sobrescribió. Solo quedan sus 32 peticiones en `medicion_13dic.json`, con la posición reutilizada, sin `f_keep`.

## Lo que ya vi antes de escribir esto (exploratorio, no cuenta como prueba)
Tres relecturas grandes de la sesión turbo del 13-dic (f_keep 0,41, 0,63 y 0,49).
- Por mi cuenta a mano, la parte del motor fue del 7-19 % de lo releído.
- El historial cambió en las posiciones ~5.100, ~9.200 y ~10.100.
- En la sesión libre de las 12:16 hubo 13 peticiones que solo reutilizaron el prefijo base (4.374 o 4.904 tokens) con conversaciones de 11.000 a 24.000 tokens. Ese patrón apunta al motor, pero sin `f_keep` no se puede separar.

## Predicciones (antes de correr el analizador sobre los bancos)
1. **Control positivo:** pasa en ≥ 95 % de las peticiones con f_keep = 1.
2. En los bancos, las peticiones con f_keep < 1 se llevan **≥ 30 %** de los segundos de lectura.
3. **Reparto en esas peticiones:** la parte del motor (L − s) es **≤ 30 %** de lo releído; la del arnés (T − L) es ≥ 70 %.
4. **Retrocesos al prefijo base** (s < 5.000 con L − s > 2.000) en los bancos: **≤ 10 %** de las peticiones con f_keep < 1. Si salen muchos más, la hipótesis «la culpa es del motor» gana peso y el PR #25592 pasa al frente.

## Refutación
- Si la parte del motor es mayor del 50 %, gana la hipótesis del motor: el arreglo va en el servidor (puntos de control, PR #25592 o #34101).
- Si la parte del arnés es mayor del 70 %, el arreglo va en pi: no editar el historial, o hacerlo solo justo después de un punto de control.
- Entre medio, hacen falta las dos cosas.
