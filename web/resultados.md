30 personas sintéticas de Madrid, 15 ayudas cada una. **B** = multi-agente (un evaluador por ayuda); **A** = un solo agente.

| Configuración | Acierto de sección | macro-F1 | Precisión de «Puedes» | Recall de «Puedes» | «Puedes» falsos | Preguntas | Llamadas al LLM | Tokens |
|---|---|---|---|---|---|---|---|---|
| B, hasta 10 preguntas | 72 % | 0,49 | 50 % | 22 % | 9 | 9,8 | 39,7 | 98.359 |
| B, hasta 5 preguntas | 63 % | 0,36 | 60 % | 8 % | 2 | 5,0 | 22,9 | 53.993 |
| B, hasta 0 preguntas | 29 % | 0,15 | — | 0 % | 0 | 0,0 | 13,5 | 29.532 |
| A, hasta 10 preguntas | 71 % | 0,52 | 67 % | 25 % | 5 | 9,2 | 11,2 | 72.797 |
| A, hasta 5 preguntas | 62 % | 0,32 | 67 % | 10 % | 2 | 4,8 | 6,8 | 41.241 |
| A, hasta 0 preguntas | 28 % | 0,15 | — | 0 % | 0 | 0,0 | 2,0 | 8.463 |
| Respuesta fija «nada aplica» | 77 % | 0,22 | — | 0 % | 0 | 0 | 0 | 0 |

**Cómo leer el acierto.** Unos 3 de cada 4 pares persona–ayuda son «no aplica», así que contestar siempre eso acierta el 77 % de las secciones sin hacer nada, más que cualquier configuración del sistema. Por eso comparamos con el **macro-F1**, que pesa igual las cuatro secciones: A con 10 preguntas llega a 0,52 frente al 0,22 de la respuesta fija. Y miramos aparte los «Puedes» falsos, el error más caro, junto con su precisión y su recall: una precisión alta con recall bajo solo dice que el sistema casi nunca contesta «Puedes».

### Recuperación con reescritura de consultas

Artículo correcto entre los 3 primeros (hit@3) y MRR@5, 16 consultas coloquiales. «Solo manual» es una reescritura hecha a mano: el techo, no algo que haga el sistema; «qwen» es la reescritura que hace el sistema.

| consulta | bm25 hit@3 | dense hit@3 | hybrid hit@3 | bm25 MRR | dense MRR | hybrid MRR |
|---|---|---|---|---|---|---|
| original | 25 % | 31 % | 31 % | 0,20 | 0,38 | 0,31 |
| solo manual | 100 % | 81 % | 81 % | 0,90 | 0,57 | 0,77 |
| original + manual | 81 % | 75 % | 81 % | 0,78 | 0,53 | 0,63 |
| solo qwen | 56 % | 62 % | 62 % | 0,44 | 0,36 | 0,44 |
| original + qwen | 44 % | 69 % | 50 % | 0,31 | 0,52 | 0,42 |
