# F1 · E2b — Puntos de control en b13269, que ya incluye el PR #34101 (14-dic-2026, 23:08-23:43)

Misma prueba determinista que E2. Crudos: `e2b_<config>.jsonl` y `router_e2b_<config>.log.out` [MED].

| Configuración | Editar el turno 4 | Editar cerca del final | Conversación nueva | Borrados |
|---|---|---|---|---|
| 8 puntos / 4.096 | desde 0, 218 s | 3.069 tokens, 30 s | desde 4.905, 8 s | 58 |
| 8 / 1.024 | desde 4.905, 188 s | 3.069, 29 s | **desde 0, 43 s** | 7 |
| **16 / 4.096** | desde 4.905, **176 s** | 3.069, 29 s | desde 4.905, **7,5 s** | **0** |
| 12 / 2.048 | desde 4.905, 188 s | 3.764, 34 s | desde 4.905, 7,5 s | 0 |

**Lectura:**
- Con #34101 y pocos puntos, ninguna separación salva el prompt del sistema en todos los casos: con 8 puntos, o se pierde al editar (4.096) o en la conversación nueva (1.024).
- Con 16 puntos y separación 4.096 todo sale bien y no se borra ninguno. Cuesta hasta +0,5 GB de RAM: 8 puntos más de 63 MiB, solo si se llegan a crear.
- En b12973, 8/4.096 ya bastaba (E2).

**Uso:** si algún día el agente pasa a b13269 (hoy no: E6), la configuración es 16/4.096.
Para llama.cpp #34490: otro dato a favor del parche de ilukinov, porque con el código actual hace falta duplicar los puntos para salvar el primero. Publicado como comentario de seguimiento en #34490 el 15-dic-2026.
