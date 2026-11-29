**Versión medida:** evaluación v2 del 28/11/2026 (umbrales de 2026, cifras comparadas por código). Los arreglos del 29/11 tras la revisión externa (ningún ✓ de ingresos sin una cifra, sesión perdida, la entrevista no se cierra sin preguntar) están desplegados pero aún no medidos. 30 personas sintéticas de Madrid, 15 ayudas cada una. **B** = multi-agente (un evaluador por ayuda); **A** = un solo agente.

| Configuración | Acierto de sección | macro-F1 | Precisión de «Puedes» | Recall de «Puedes» | «Puedes» falsos | Preguntas | Llamadas al LLM | Tokens | Segundos |
|---|---|---|---|---|---|---|---|---|---|
| B, hasta 10 preguntas | 72 % | 0,49 | 50 % | 22 % | 9 | 9,8 | 39,7 | 98.359 | 608 |
| B, hasta 5 preguntas | 63 % | 0,36 | 60 % | 8 % | 2 | 5,0 | 22,9 | 53.993 | 360 |
| B, hasta 0 preguntas | 29 % | 0,15 | — | 0 % | 0 | 0,0 | 13,5 | 29.532 | 251 |
| A, hasta 10 preguntas | 71 % | 0,52 | 67 % | 25 % | 5 | 9,2 | 11,2 | 72.797 | 265 |
| A, hasta 5 preguntas | 62 % | 0,32 | 67 % | 10 % | 2 | 4,8 | 6,8 | 41.241 | 203 |
| A, hasta 0 preguntas | 28 % | 0,15 | — | 0 % | 0 | 0,0 | 2,0 | 8.463 | 114 |
| Respuesta fija «nada aplica» | 77 % | 0,22 | — | 0 % | 0 | 0 | 0 | 0 | 0 |

**Cómo leer el acierto.** Unos 3 de cada 4 pares persona–ayuda son «no aplica», así que contestar siempre eso acierta el 77 % de las secciones sin hacer nada, más que cualquier configuración del sistema. Por eso comparamos con el **macro-F1**, que pesa igual las cuatro secciones: A con 10 preguntas llega a 0,52 frente al 0,22 de la respuesta fija. Y miramos aparte los «Puedes» falsos, el error más caro, junto con su precisión y su recall: una precisión alta con recall bajo solo dice que el sistema casi nunca contesta «Puedes».

**B frente a A.** Con 10 preguntas, el agente único iguala al multi-agente (71 % frente a 72 % de acierto; F1 0,52 frente a 0,49) con 3,5 veces menos llamadas; con 30 personas la diferencia no se distingue del ruido. El multi-agente se justifica por escalar a muchas más ayudas sin meterlas todas en un mismo contexto, no por acertar más con 15.

**Recall bajo** (22 %–25 % de «Puedes»): de cada cuatro casos con derecho, el sistema solo da uno por seguro. Los demás no los descarta: casi todos quedan en «Podrías tener derecho», con el dato que falta para decidir.

### ¿Quién compara las cifras con el límite?

Mismas fichas y personas, 10 preguntas; solo cambia quién compara ingresos, ahorros o alquiler con el límite de la ley. «Reales»: los «Puedes» falsos que siguen mal con el perfil completo (los demás salen de que la evaluación oculta datos que la persona sí da).

| Configuración | Acierto de sección | macro-F1 | «Puedes» falsos (reales) | Acierto por requisito |
|---|---|---|---|---|
| B, compara el código | 72 % | 0,49 | 9 (2) | 51 % |
| B, compara el modelo | 68 % | 0,47 | 4 (1) | 41 % |
| A, compara el código | 71 % | 0,52 | 5 (0) | 46 % |
| A, compara el modelo | 69 % | 0,48 | 6 (1) | 46 % |

### Recuperación con reescritura de consultas

Artículo correcto entre los 3 primeros (hit@3) y MRR@5, 16 consultas coloquiales. «Solo manual» es una reescritura hecha a mano: el techo, no algo que haga el sistema; «qwen» es la reescritura que hace el sistema.

| consulta | bm25 hit@3 | dense hit@3 | hybrid hit@3 | bm25 MRR | dense MRR | hybrid MRR |
|---|---|---|---|---|---|---|
| original | 25 % | 31 % | 31 % | 0,20 | 0,38 | 0,31 |
| solo manual | 100 % | 81 % | 81 % | 0,90 | 0,57 | 0,77 |
| original + manual | 81 % | 75 % | 81 % | 0,78 | 0,53 | 0,63 |
| solo qwen | 56 % | 62 % | 62 % | 0,44 | 0,36 | 0,44 |
| original + qwen | 44 % | 69 % | 50 % | 0,31 | 0,52 | 0,42 |
