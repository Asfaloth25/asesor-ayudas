30 personas sintéticas de Madrid, 15 ayudas cada una. **B** = multi-agente (un evaluador por ayuda); **A** = un solo agente.

| Configuración | Acierto de sección | macro-F1 | Precisión de «Puedes» | Recall de «Puedes» | «Puedes» falsos | Preguntas | Llamadas al LLM | Tokens |
|---|---|---|---|---|---|---|---|---|
| B, hasta 10 preguntas | 74 % | 0,53 | 64 % | 22 % | 5 | 9,7 | 34,2 | 86.355 |
| B, hasta 5 preguntas | 62 % | 0,38 | 57 % | 10 % | 3 | 5,0 | 25,0 | 59.956 |
| B, hasta 0 preguntas | 27 % | 0,14 | — | 0 % | 0 | 0,0 | 13,4 | 29.754 |
| A, hasta 10 preguntas | 68 % | 0,48 | 56 % | 25 % | 8 | 9,3 | 10,3 | 70.625 |
| A, hasta 5 preguntas | 61 % | 0,34 | 80 % | 10 % | 1 | 4,7 | 5,8 | 39.378 |
| A, hasta 0 preguntas | 26 % | 0,14 | — | 0 % | 0 | 0,0 | 1,0 | 7.132 |
| Respuesta fija «nada aplica» | 77 % | 0,22 | — | 0 % | 0 | 0 | 0 | 0 |

**Cómo leer el acierto.** Unos 3 de cada 4 pares persona–ayuda son «no aplica», así que contestar siempre eso acierta el 77 % de las secciones sin hacer nada, más que cualquier configuración del sistema. Por eso comparamos con el **macro-F1**, que pesa igual las cuatro secciones: B con 10 preguntas llega a 0,53 frente al 0,22 de la respuesta fija. Y miramos aparte los «Puedes» falsos, el error más caro, junto con su precisión y su recall: una precisión alta con recall bajo solo dice que el sistema casi nunca contesta «Puedes».

### Recuperación con reescritura de consultas

Artículo correcto entre los 3 primeros (hit@3) y MRR@5, 16 consultas coloquiales. «Solo manual» es una reescritura hecha a mano: el techo, no algo que haga el sistema; «qwen» es la reescritura que hace el sistema.

| consulta | bm25 hit@3 | dense hit@3 | hybrid hit@3 | bm25 MRR | dense MRR | hybrid MRR |
|---|---|---|---|---|---|---|
| original | 25 % | 31 % | 31 % | 0,20 | 0,38 | 0,31 |
| solo manual | 100 % | 81 % | 81 % | 0,90 | 0,57 | 0,77 |
| original + manual | 81 % | 75 % | 81 % | 0,78 | 0,53 | 0,63 |
| solo qwen | 56 % | 62 % | 62 % | 0,44 | 0,36 | 0,44 |
| original + qwen | 44 % | 69 % | 50 % | 0,31 | 0,52 | 0,42 |
