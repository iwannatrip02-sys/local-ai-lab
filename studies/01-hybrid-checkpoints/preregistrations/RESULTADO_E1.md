# F1 · E1 — Resultado (14-dic-2026, 15:55)

Prerregistro: `PRERREGISTRO_E1.md`. Instrumento: `analizar_relecturas.py`. Crudos: `e1_resultado.json`.
Datos: 15 registros del servidor de bancos del 11 al 14-dic (motor b12973; turbo11 con hibrido1) más la sesión real turbo del 13-dic. En total 696 peticiones con caché completa y 67 con caché rota.

## Instrumento
- **Primera versión: falló su control positivo** (21/104). Deducía la posición de reanudación de la línea de progreso, que trae 2 decimales; con un progreso cercano a 1 el error llega a cientos de tokens.
- **Segunda versión, exacta.** El total del prompt sale de T = N − G (tokens al liberar menos generados) y la posición de reanudación de s = T − P. **Control positivo: 696/696.** Con f_keep = 1, s = C − 1 en todas las peticiones; ese desfase de 1 es constante.

## Resultado [MED]
| | Peticiones | Segundos de lectura | Qué se relee y por qué |
|---|---|---|---|
| Todas | 763 | 4.883 | — |
| **Conversación nueva** (solo el prompt del sistema en común, L mediana 4.460) | 41 | 1.141 | **962 s (19,7 % de toda la lectura) releyendo el prompt del sistema desde 0**: el punto de control que lo guardaba ya se había borrado |
| Historial editado (L ≥ 5.200) | 26 | 412 | De lo releído: motor 151 s (36,5 %), arnés 262 s (63,5 %) |

**Por qué se borra.** Nuestros presets usan `ctx-checkpoints = 8` y `checkpoint-min-step = 1024`. Upstream hoy usa 32 y 8.192 [PRIM: `common/common.h` de master, 14-dic]. Con 8 puntos tan juntos, la lista se llena en pocos turnos. Al llenarse, el motor borra el más antiguo (`erasing old context checkpoint (pos_min = 4012 … 4356)`), que es el del prompt del sistema.

**El PR #34101** (fusionado el 8-dic, posterior a nuestra b12973) dice conservar «el más antiguo para el prompt de sistema compartido». Pero su bucle de tope sigue borrando el primero cuando se llega a `n_ctx_checkpoints` (comprobado en el código de master del 14-dic). Con un tope bajo, como el que usa quien anda justo de RAM, la intención del PR no se cumple.

## Frente al prerregistro
1. Control positivo ≥ 95 %: la versión 1 falló (21/104) y se sustituyó antes de interpretar nada; la versión 2 da 696/696.
2. Peticiones con caché rota ≥ 30 % de los segundos de lectura: **se cumple**, 31,8 %. Pero la mayoría son conversaciones nuevas, no historiales editados.
3. Parte del motor ≤ 30 % en historiales editados: **falla**, 36,5 %. Queda «entre medio»: hacen falta arreglos en los dos lados.
4. Retrocesos al prefijo base ≤ 10 %: **se cumple**, 0 en los bancos.
5. **No previsto:** el costo mayor del motor es releer el prompt del sistema en cada conversación nueva: 962 s, mediana 34 s por conversación.

## Hipótesis nueva para la sesión del 30 % (13-dic, modo libre; su registro se perdió)
Con 8 puntos separados 1.024, solo sobreviven los de la cola de la conversación (los últimos ~8.000 tokens) más el del prefijo base restaurado.
`enmascarar.ts` edita resultados VIEJOS, cerca del principio. Ahí no queda ningún punto de control, así que el motor retrocede hasta el prefijo base y relee 7.000-20.000 tokens. Eso encaja con las 13 peticiones que solo reutilizaron 4.374 o 4.904 tokens. Sin el registro, no se puede comprobar [NE].

## Siguiente: E2 (sin compilar ni descargar)
Probar `checkpoint-min-step` 1024 → 4096 manteniendo 8 puntos de control, con la misma RAM.
Prueba sintética y determinista en una copia del servidor en :8092:
1. Una conversación de ~20K tokens.
2. Una edición en medio, que simula un lote de `enmascarar`.
3. Una edición al final.
4. Una conversación nueva con el mismo prompt del sistema.
