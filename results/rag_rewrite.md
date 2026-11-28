# Reescritura de consultas para el RAG (16 consultas coloquiales)

hit@3 = el artículo correcto sale entre los 3 primeros; MRR@5 = media de 1/posición (0 si no sale en 5).

| consulta | bm25 hit@3 | dense hit@3 | hybrid hit@3 | bm25 MRR | dense MRR | hybrid MRR |
|---|---|---|---|---|---|---|
| original | 25 % | 31 % | 31 % | 0.20 | 0.38 | 0.31 |
| solo manual | 100 % | 81 % | 81 % | 0.90 | 0.57 | 0.77 |
| original + manual | 81 % | 75 % | 81 % | 0.78 | 0.53 | 0.63 |
| solo qwen | 56 % | 62 % | 62 % | 0.44 | 0.36 | 0.44 |
| original + qwen | 44 % | 69 % | 50 % | 0.31 | 0.52 | 0.42 |

## Posición del primer acierto por consulta (híbrido)

| consulta | artículo | original | solo manual | original + manual | solo qwen | original + qwen |
|---|---|---|---|---|---|---|
| me echaron del curro | 267 | 4 | 2 | 2 | 1 | 1 |
| me fui yo de la empresa, ¿me toca el paro? | 267 | — | 1 | 1 | 2 | 1 |
| he currado como dos años | 266, 269 | — | 2 | 5 | 4 | — |
| se me acabó el paro y tengo dos críos | 274, 275 | — | 1 | 1 | 2 | 5 |
| saco unos 500 pavos haciendo chapuzas | 275 | — | 1 | 1 | — | — |
| nunca he trabajado fuera de casa y ya soy mayor | 369 | — | 1 | 5 | 1 | 4 |
| tengo una minusvalía del 70 por ciento | 363 | 2 | 1 | 2 | 2 | 2 |
| a mi niño le han dado la discapacidad | 351, 352 | 1 | 1 | 1 | 2 | 2 |
| sigo viviendo en casa de mis padres | 10 | 1 | 1 | 1 | — | — |
| acabo de llegar a España | 10 | 4 | 1 | 2 | 1 | 2 |
| tengo una sl pero no factura nada | 11 | — | — | 3 | 3 | 1 |
| vivo con mi novia y su hijo | 6 | 4 | 1 | 2 | 2 | 1 |
| somos muchos hermanos en casa | 3, 9 | 1 | 1 | 1 | 1 | 3 |
| la luz está a nombre de mi casero | 3 | — | — | — | — | — |
| cuánto dinero me dan al mes | 11 | 2 | 4 | 3 | — | 4 |
| alquilo solo una habitación | 6, 8 | 4 | 1 | 1 | — | 4 |

## Reescrituras de Qwen

| consulta | reescritura |
|---|---|
| me echaron del curro | situación legal de desempleo, extinción del contrato de trabajo |
| me fui yo de la empresa, ¿me toca el paro? | extinción del contrato de trabajo por dimisión voluntaria, derecho a la prestación contributiva por desempleo |
| he currado como dos años | período de cotización a la Seguridad Social, requisitos de acceso a la prestación contributiva por desempleo |
| se me acabó el paro y tengo dos críos | requisitos de agotamiento de la prestación por desempleo y cargas familiares para el subsidio por desempleo |
| saco unos 500 pavos haciendo chapuzas | ingresos por cuenta propia, actividad no asalariada, compatibilidad con subsidio por desempleo |
| nunca he trabajado fuera de casa y ya soy mayor | requisitos de edad y carencia de ingresos para la pensión no contributiva de jubilación |
| tengo una minusvalía del 70 por ciento | grado de discapacidad, porcentaje de minusvalía, requisitos de la pensión no contributiva de incapacidad |
| a mi niño le han dado la discapacidad | reconocimiento de grado de discapacidad, asignación por hijo o menor a cargo con discapacidad |
| sigo viviendo en casa de mis padres | convivencia con ascendientes, unidad de convivencia, Ingreso Mínimo Vital |
| acabo de llegar a España | requisitos de residencia legal y efectiva en territorio español para el Ingreso Mínimo Vital |
| tengo una sl pero no factura nada | compatibilidad Ingreso Mínimo Vital con titularidad de sociedad limitada sin actividad económica ni ingresos |
| vivo con mi novia y su hijo | unidad de convivencia, composición del hogar, Ingreso Mínimo Vital |
| somos muchos hermanos en casa | número de miembros de la unidad de convivencia, composición del hogar |
| la luz está a nombre de mi casero | titularidad del contrato de suministro de energía eléctrica, requisito de titularidad del bono social eléctrico |
| cuánto dinero me dan al mes | cuantía mensual del Bono Alquiler Joven |
| alquilo solo una habitación | alquiler de habitación individual, requisito de vivienda habitual, Bono Alquiler Joven |

Coste de reescribir: 16 llamadas, 3394 tokens, 5 s.
