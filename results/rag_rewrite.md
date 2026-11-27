# Reescritura de consultas para el RAG (16 consultas coloquiales)

hit@3 = el artículo correcto sale entre los 3 primeros; MRR@5 = media de 1/posición (0 si no sale en 5).

| consulta | bm25 hit@3 | dense hit@3 | hybrid hit@3 | bm25 MRR | dense MRR | hybrid MRR |
|---|---|---|---|---|---|---|
| original | 25 % | 31 % | 31 % | 0.20 | 0.38 | 0.31 |
| solo manual | 100 % | 81 % | 81 % | 0.90 | 0.57 | 0.77 |
| original + manual | 81 % | 75 % | 81 % | 0.78 | 0.53 | 0.66 |

## Posición del primer acierto por consulta (híbrido)

| consulta | artículo | original | solo manual | original + manual |
|---|---|---|---|---|
| me echaron del curro | 267 | 4 | 2 | 2 |
| me fui yo de la empresa, ¿me toca el paro? | 267 | — | 1 | 1 |
| he currado como dos años | 266, 269 | — | 2 | 4 |
| se me acabó el paro y tengo dos críos | 274, 275 | — | 1 | 1 |
| saco unos 500 pavos haciendo chapuzas | 275 | — | 1 | 1 |
| nunca he trabajado fuera de casa y ya soy mayor | 369 | — | 1 | 5 |
| tengo una minusvalía del 70 por ciento | 363 | 2 | 1 | 2 |
| a mi niño le han dado la discapacidad | 351, 352 | 1 | 1 | 1 |
| sigo viviendo en casa de mis padres | 10 | 1 | 1 | 1 |
| acabo de llegar a España | 10 | 4 | 1 | 2 |
| tengo una sl pero no factura nada | 11 | — | — | 3 |
| vivo con mi novia y su hijo | 6 | 4 | 1 | 1 |
| somos muchos hermanos en casa | 3, 9 | 1 | 1 | 1 |
| la luz está a nombre de mi casero | 3 | — | — | — |
| cuánto dinero me dan al mes | 11 | 2 | 4 | 3 |
| alquilo solo una habitación | 6, 8 | 4 | 1 | 1 |
