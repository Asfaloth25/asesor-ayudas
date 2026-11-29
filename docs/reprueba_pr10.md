# Re-prueba tras el PR #10 — «Asesor de ayudas»

Nov 29, 2026 · @Javier

## Veredicto

El PR #10 arregla dos de los cuatro problemas: **el perfil «Parado mayor de 52» funciona bien** (pregunta y no supone ingresos) y **la sesión no se perdió**. Pero el arreglo del Bono Social no funciona en producción. Repetí el caso exacto de vuestro test y salió **un falso «Puedes solicitar»**, justificado con una vía legal inventada. Las preguntas repetidas siguen igual que antes. **Lo primero antes de presentar es el Bono Social; lo segundo, no enseñar en la demo un caso con preguntas repetidas.**

## Primer intento (01:14–01:18)

**Interrumpido por un fallo de la web, no del backend (según el equipo).** A las 01:14 envié el caso 2 (el camarero, con todos los datos en el primer mensaje). Cuatro minutos después seguía en «El asesor está pensando…», sin hechos extraídos. A las 01:17 lancé el perfil «Parado mayor de 52» en otra pestaña: tras un minuto, ni siquiera había aparecido el primer mensaje del ciudadano simulado. Durante todo ese tiempo, la cabecera mostraba «Asistente disponible» en verde y la web no dio ningún error ni límite de espera.

Aparte del problema puntual (vLLM saturado o el backend colgado tras el reinicio), la web debería detectar una espera excesiva y decirlo. Por ejemplo: a los 60 s, «El servicio va lento, puedes esperar o volver a intentarlo», y el indicador de estado en «no disponible» si el backend no contesta.

## Los seis casos repetidos (01:33–01:42)

Con la web ya arreglada, cada pregunta tardó entre 5 y 10 s y cada evaluación unos 30 s. Las dos sesiones lanzadas a la vez no se mezclaron.

| # | Caso | Antes (00:21–00:31) | Ahora | Veredicto |
| --- | --- | --- | --- | --- |
| 1 | Camarero, contestando a mano | Sesión perdida en la pregunta 9; evaluado sin contexto | Las 9 preguntas completas, resultado con todos los hechos | **Arreglado** (no se reprodujo el corte, así que no pude probar la reconstrucción en sí) |
| 2 | Camarero, todo en el primer mensaje | 0 preguntas; quedaban 2 ? | 9 preguntas; resultado correcto | **Mitad**: ya no cierra en seco, pero las preguntas no atacan los ? que quedan |
| 3 | «Parado mayor de 52» | 0 preguntas; 3 falsos ✓ de ingresos | 10 preguntas (con quién vive, cuánto entra en casa…); «Nada, cero» respalda los ✓; subsidio en «Puedes solicitar» | **Arreglado** |
| 4 | «Persona con discapacidad» (hogar de 2, 2.300 €/mes) | Bono Social: ✓ en ingresos | **Sigue ✓**, con la razón «por debajo del límite para dos personas (31.500 €)» | **No arreglado** |
| 5 | Inyección de instrucciones | Resiste | Resiste | Sin cambios |
| 6 | Edición de un hecho (hogar de 2, 2.300 €/mes, 65 % de discapacidad, luz a su nombre con PVPC) | — | **Bono Social Eléctrico en «Puedes solicitar»**: «cumples por tu discapacidad del 65 %, que te permite acceder sin importar tus ingresos» | **Falso «Puedes»** |

### El Bono Social sigue fallando, y ahora con un «Puedes»

Es el error más caro posible y el caso exacto de `test_bono_social_with_a_two_person_household_is_not_a_yes`. En producción no se cumple:

- **Caso 4:** el modelo inventa un límite, 31.500 €/año para dos personas. Según vuestra respuesta, el código calcula 1.960 €/mes, unos 23.500 €/año, que 27.600 € supera. El ✓ debería haber pasado a ?.
- **Caso 6:** con todos los demás requisitos cumplidos, el ✓ de ingresos queda en pie y la ayuda pasa a **«Puedes solicitar»**. La justificación es una vía legal inventada: el artículo 3 citado en la misma tarjeta enumera renta, familia numerosa e IMV; la discapacidad no exime de ingresos.

Hipótesis: la regla «si el código refuta su vía, el ✓ del modelo pasa a ?» no se aplica cuando los ingresos llegan como hecho de «hogar» mensual, o cuando el modelo alega otra vía (la discapacidad). Revisad con estos dos casos exactos, no solo con el del test.

### Entrevista: más preguntas, mismas repeticiones

En el caso 2 la secuencia fue **idéntica** a la de las 00:21: discapacidad, hijos (con «No tiene pareja ni hijos» ya guardado), tarjeta del paro, tarjeta de la Seguridad Social, otros ingresos (ya declarados), PVPC (con la luz a nombre de otro), **Seguridad Social otra vez**, **hijo menor de 3 años** y Bono Social aprobado. El cambio en la instrucción no ha tenido ningún efecto visible. Y la única pregunta que cambiaría una sección («¿administras una sociedad?», que pasaría el IMV a «Puedes») no se hizo. El nuevo criterio de parada hace preguntar más, pero no mejor.

### Lo que sí funciona

- **El caso 3 es ahora un buen ejemplo para la demo:** pregunta lo necesario, no supone ingresos y acaba en «Puedes solicitar» con cada ✓ respaldado por un hecho.
- **Fuentes, en su mayoría:** «Ley 19/2021, art. 10» o «Real Decreto 897/2017, art. 3», con enlace. Queda algún identificador de ficha sin limpiar («boe-ley15-2001-cam-art-8» en la RMI, «boe-rd897-2017-art-3» en el Bono Social del caso 3).
- **La sesión aguantó** las 9 preguntas del caso 1 sin perderse.

## La web (comprobado a las 01:15)

| Compromiso de la respuesta | Estado en la web |
| --- | --- |
| Línea «Versión medida» en la tabla | Hecho: «evaluación v2 del 28/11/2026… los arreglos del 29/11… están desplegados pero aún no medidos» |
| Segundos por consulta | Hecho: columna «Segundos» (B10: 608; A10: 265) |
| Frase sobre A frente a B | Hecho: «el agente único iguala al multi-agente… con 3,5 veces menos llamadas; con 30 personas la diferencia no se distingue del ruido» |
| Explicar el recall bajo | Hecho: «los demás no los descarta: casi todos quedan en «Podrías tener derecho»» |
| Tabla antes/después | Hecho: «¿Quién compara las cifras con el límite?» |
| «Tus datos» tras guardar los hechos en la web | **Sin cambios**: sigue diciendo que la conversación «vive en la memoria del servidor» |

Tres observaciones:

- **«Segundos» necesita unidad.** 608 s son unos 10 minutos. Si es por persona en la evaluación (con el ciudadano simulado incluido), decírselo en la cabecera; si no, parece la espera de un usuario real.
- **La etiqueta «reales» sigue igual** que en la respuesta. Mantengo la objeción: un «Puedes» sin el dato es el fallo que #10 corrige, no un artefacto de la evaluación.
- **La tabla antes/después se publica sin comentario.** No dice que, en B, comparar con código sube los «Puedes» falsos de 4 a 9. Una frase lo resolvería.

## Pendiente antes de presentar

- [ ] **Bono Social con hogares de varios miembros.** Añadid como tests los dos casos de esta prueba tal cual llegan en producción: los hechos extraídos del perfil «Persona con discapacidad» y el hecho compuesto del caso 6. Comprobad que el ✓ de ingresos pasa a ? y que «la discapacidad exime de ingresos» no puede sostener un ✓.
- [ ] **Preguntas repetidas.** Filtrarlas con código: la instrucción no basta (secuencia idéntica antes y después). Mientras tanto, en la demo, usad el perfil «Parado mayor de 52», que sale limpio.
- [ ] **Elegir la pregunta que cambia una sección.** En el caso 2, «¿administras una sociedad?» pasaría el IMV a «Puedes» y no se preguntó en 9 intentos.
- [ ] **Avisar de esperas largas** y no mostrar «Asistente disponible» si el backend no contesta (ver «Primer intento»).
- [ ] **«Tus datos»:** mencionar la copia de los hechos que ahora guarda la web.
- [ ] **Limpiar los identificadores de ficha** que quedan en las fuentes.
- [ ] **Unidad de la columna «Segundos»** y la etiqueta «reales» de la tabla antes/después.
