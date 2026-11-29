# Bitácora del cierre del proyecto (27–29/11/2026)

Qué se hizo desde el relevo del 27/11 hasta la entrega, en qué orden y por qué. El estado vivo
(cómo usar, qué falta) está en [ESTADO.md](ESTADO.md); el detalle técnico, en el
[informe](../report/informe.tex). Aquí queda el historial: decisiones, resultados, incidencias
y lo que no se hizo.

## Dónde está cada entregable

| Entregable | Dónde | Estado |
|---|---|---|
| Repositorio | https://github.com/Asfaloth25/asesor-ayudas (público) | `main`; PR #1, #2 y #4–#8 mezclados (#3, cerrado) |
| Landing | https://asesor-ayudas.streamlit.app (Streamlit Community Cloud, rama `main`, `web/app.py`) | publicada |
| Backend | https://emoticon-camping-bunkbed.ngrok-free.dev → DGX, tmux `api`, puerto 8080 | encendido mientras dure la sesión de la DGX |
| Informe | [`report/informe.pdf`](../report/informe.pdf) (3 páginas, `tectonic report/informe.tex`) | con resultados v2 |
| Diapositivas | [`slides/presentacion.pdf`](../slides/presentacion.pdf) y [`presentacion-notas.pdf`](../slides/presentacion-notas.pdf) (18, Beamer) | con resultados v2 |
| Resultados | [`results/`](../results) (v2) y [`results/v1/`](../results/v1) (v1) | completos salvo E4 y «sin repregunta» en v2 |

Entrega por Moodle: 29/11/2026 (repositorio, landing e informe). Presentación: 1 o 2/12.

## Cronología

| Cuándo | Qué | Dónde |
|---|---|---|
| 27/11 noche | Relevo: sistema completo, 103 tests, 15 fichas sin revisar, sin resultados (el modelo del curso no respondía desde nuestra sesión de la DGX). | `docs/ESTADO.md` |
| 28/11 | Marcos: revisión de las 15 fichas contra la ley (8 correcciones, 3 dudas, validadas por una persona), evaluación v1 completa en la DGX (E1–E4, ablación, *thinking*), análisis en el informe. | commits `e8a7537`–`bbf65a4` |
| 28/11 tarde | Diapositivas pasadas de la presentación de Claude (HTML) a **LaTeX/Beamer**, con todos los números de la v1, notas del orador y capturas reales de la demo. Causas de los 5 fallos en `results/fallos.md`. URL del repositorio en el informe. | PR #1 |
| 28/11 tarde | El profesor mueve el modelo del curso a `0.0.0.0:8001` (reservado) y luego exige **clave API**. Puertos propios fuera del 8000/8001 (API 8080, vLLM propio 8011, demo simulada 8061). La clave, solo en el `.env` de la DGX. | PR #2 |
| 28/11 tarde | Backend real en la DGX detrás de ngrok (`demo: false`, 15 fichas revisadas), `web/backends.json` apuntando a él; web publicada en Streamlit Community Cloud. Marcos: apellido (Garrido) y URL de la landing en informe y diapositivas; repositorio público. | PR #2, commits `56c52e9`, `44008de` |
| 28/11 tarde | **Revisión externa** de la web con un caso propio (camarero, 700 €/mes, habitación de alquiler). Feedback a la revisión, comentado en su documento: 2 errores de hecho (el pie sí es de MGP; el macro-F1 trivial es 0,22) y 5 matices; confirmados el falso ✓ del IMV, el tema oscuro y textos desactualizados; y un fallo nuestro que no vio: el oráculo del Bono Alquiler Joven ignoraba el límite de 300 € para habitaciones. | documento de la revisión |
| 28/11 tarde | **Arreglos rápidos de la web**: tema claro fijo (`.streamlit/config.toml` + CSS), pie con Garrido, «15 fichas revisadas», el paso 3 explica el RAG, «Cómo lo medimos» siempre visible, resultados en formato español con recall de «Puedes» y la fila de la respuesta fija. | PR #4 |
| 28/11 tarde | **v2**: cifras comparadas por código (`asesor/checks.py`, `asesor/agents/extractor.py`), umbrales de 2026 (PNC 8.803,20 €, SMI 1.221 €), oráculo de habitaciones, intervalos bootstrap (`eval/ci.py`), resultados v1 a `results/v1/`, cola nueva. | PR #5 |
| 28/11 20:11 | Primera cola v2: el humo mostró casi todo en «?» (el extractor no ponía `minors` para «vive sola con sus dos hijos»). Cola parada. | — |
| 28/11 20:20 | Arreglo: si falta una cifra vale la marca del modelo; hogar desconocido → se prueba el más pequeño (solo puede dar ✓); el extractor acepta cifras aproximadas. Humo bueno (7–9 requisitos decididos por código por ejecución, cálculos comprobados a mano). | PR #6 |
| 28/11 20:28–22:33 | Cola v2 en la DGX: humo, E1+E2 (180), fallos, «sin cifras en código» (60), intervalos. Parada al empezar E4 para cerrar. | rama `resultados-v2` |
| 28/11 noche | Concordancia en plural de las explicaciones («Los ingresos … están»). | PR #7 |
| 29/11 | Informe y diapositivas con los resultados v2; tabla E5; error real del extractor corregido en su instrucción. | PR #8 |
| 29/11 | Esta bitácora. | PR #9 |
| 29/11 | **Segunda revisión externa** del backend nuevo (6 casos, 00:21–00:31): confirma que el código arregla habitaciones, RMI e ingresos anuales y que la inyección de instrucciones no tiene efecto. Arreglados sus fallos de prioridad 1 (ver «Segunda revisión»). | PR #10 |

## Decisiones y por qué

- **Diapositivas en LaTeX** y no presentación de Claude: un PDF que cualquiera del equipo
  compila (`tectonic`), versionado con el resto, con notas del orador en un segundo PDF.
- **Landing en Streamlit Cloud y backend en la DGX**: el ngrok gratuito tiene un solo dominio fijo
  (lo usa el backend) y la web en la DGX moriría con la sesión; en Cloud la URL entregada sigue
  viva y, sin backend, dice «En mantenimiento».
- **La clave del modelo nunca en el repositorio**: solo en el `.env` de la DGX (en `.gitignore`),
  escrita con `read -rsp` para que no quede en el historial de la shell. Comprobado que no está en
  ninguna rama ni en el historial antes de hacer público el repositorio.
- **Cifras en código** (la revisión lo pedía y es la misma regla del proyecto, «el modelo propone,
  el código verifica»): una llamada por ronda extrae las cifras con su hecho; el código compara con
  el campo `check` de 14 requisitos y escribe la explicación con los números. Expresiones de las
  fichas con lista blanca de nodos AST.
- **Preferir ✓/✗ a «?»** (decisión del equipo tras el humo): sin cifras, vale la marca del modelo.
  `can_reject: false` donde la ficha simplifica la norma (PNC, natalidad, comedor, bono eléctrico):
  el código puede confirmar un ✓, no imponer un ✗.
- **Una sola evaluación v2, de noche**, con la ablación «sin cifras en código» dentro: mismas fichas
  y personas, para separar el efecto del cambio de los de umbrales y oráculo.
- **Antes/después honesto**: la v1 se conserva en `results/v1/`; E4 y «sin repregunta» no se
  repitieron y se citan como v1.

## Resultados

### v1 (umbrales de 2025, 27–28/11)

B10 74 % de acierto, F1 0,53, 5 falsos «Puedes»; A10 68 %, 0,48, 8. B − A: +6 puntos [1, 12],
pero F1 y falsos «Puedes» dentro del ruido (`results/v1/ci*.md`). Solo fichas ≈ fichas + RAG;
quitar la repregunta cuesta 5 puntos. Los 5 falsos «Puedes» eran de la evaluación.

### v2 (umbrales de 2026, cifras en código, 28/11 noche)

| Configuración (10 preguntas) | Acierto sección | macro-F1 | Falsos «Puedes» (reales) | Acierto por requisito | Llamadas |
|---|---|---|---|---|---|
| B, cifras en código | 72 % | 0,49 | 9 (2) | 51 % | 39,7 |
| B, cifras del modelo | 68 % | 0,47 | 4 (1) | 41 % | 34,7 |
| A, cifras en código | 71 % | 0,52 | 5 (0) | 46 % | 11,2 |
| A, cifras del modelo | 69 % | 0,48 | 6 (1) | 46 % | 10,2 |
| Respuesta fija «nada aplica» | 77 % | 0,22 | 0 | — | 0 |

- **B y A empatan**: B − A = +2 puntos [−3, 6], F1 −0,02 [−0,11, 0,07]; A hace 3,5 veces menos
  llamadas. El multi-agente se defiende por escalar a más ayudas, no por acertar más con 15.
- **Cifras en código**: +10 puntos de acierto por requisito en B y +5 en sección [0, 10]. Sin el
  código reaparece el error que lo motivó (habitación de 550 € aceptada; el límite es 300 €).
- **Falsos «Puedes»**: 7 de los 9 de B son de la evaluación: la persona da sus ingresos, el código
  deduce los del hogar y el oro los oculta porque el perfil dice que «no lo sabe» (máscara por
  campo, no por hecho). Reales: 2 (el extractor dio 0 € a quien «no trabaja»; un evaluador
  confundió años en España con años en la Comunidad).
- Ningún resultado supera el 77 % de la respuesta fija en acierto; el F1 la dobla. El informe y
  las diapositivas lo dicen así.

Tablas: `results/noche.md`, `results/sin-cifras.md`, `results/ci*.md`, `report/tabla_*.tex`.

## Incidencias y lecciones

- **El modelo del curso cambió dos veces de dirección** (de `localhost:8000` a `0.0.0.0:8001`) y
  pasó a pedir clave. Lo resuelve el `.env`; los avisos del profesor están en `ESTADO.md`.
- **El humo salva noches**: la primera cola v2 habría medido un extractor roto; se vio en 5 minutos
  con un recuento de explicaciones con cifras.
- **La cola es reanudable**: salta las personas hechas. Antes de relanzar con código nuevo hay que
  apartar (no borrar) los `.jsonl` hechos con el código anterior.
- **Commits desde la DGX**: hay que `source deploy/dgx_env.sh` antes (identidad de git y
  credenciales en la carpeta persistente). Un `git commit` fallido seguido de `git push` sube la
  rama vacía; comprobar el commit antes del push.
- **«TERMINADO» no es «sin errores»**: comprobar el número de filas de cada `.jsonl` (180 en E1+E2).
- **Rendimiento**: el vLLM es compartido; con la cola en marcha la web va lenta. De noche, ~21 s
  por ejecución con 4 hilos.
- **Conflictos de PR**: dos personas hicieron el mismo cambio (URL de la landing) por caminos
  distintos; se resolvió quedándose con la versión de `main` y cerrando el PR redundante (#3).

## Segunda revisión (29/11, backend nuevo)

Nota orientativa de la revisión: notable alto. Lo que confirmó que funciona: habitación de 450 €
fuera del Bono Alquiler Joven, RMI y Bono Social decididos con cifras, inyección de instrucciones
sin efecto (los evaluadores solo ven hechos, nunca el texto del usuario), edición de hechos y dos
usuarios a la vez sin mezclar sesiones. Lo que se arregló (PR #10), con su test:

| Fallo de la revisión | Causa | Arreglo |
|---|---|---|
| Perfil «Parado mayor de 52»: 0 preguntas y 3 falsos ✓ de ingresos (IMV, CAPI, subsidio) | El entrevistador podía cerrar con `done=true` en el primer mensaje y la repregunta solo se hacía una vez; sin cifras valía el ✓ del modelo, que suponía ingresos 0 | Hasta 3 repreguntas (`ASESOR_RECHECKS`) con la instrucción de preguntar mientras quede un ? capaz de cambiar una sección; **sin cifra no vale un ✓ del modelo** (sí un ✗); el extractor no pone 0 € a quien «no tiene trabajo» |
| Bono Social: ✓ con 2.300 €/mes para dos adultos | `can_reject: false` dejaba en pie el ✓ del modelo aunque el código calculaba ✗ (límite 1.960 €) | Si el código refuta la vía que comprueba, el ✓ del modelo pasa a «?» («podrías cumplirlo por otra vía») |
| Sesión perdida evaluada como nueva con la última respuesta | El servidor perdió la sesión y la respuesta llegó a una sesión vacía | La web guarda los hechos y, si la sesión se pierde, la reconstruye con ellos y las preguntas hechas (`POST /session` con `facts`) |
| Línea «Fuente» con ids del recuperador | Los fragmentos del RAG se pintaban tal cual | «Ley 19/2021, art. 10» con enlace al BOE, uno por artículo |
| La tabla de la landing no dice qué versión mide | — | Línea «Versión medida», tabla E5 (código frente a modelo), segundos por consulta, una frase sobre B frente a A y otra sobre el recall |

Estos arreglos cambian el sistema después de la evaluación v2: la landing y esta bitácora lo dicen.
Quedan de la revisión, sin hacer: filtrar con código las preguntas ya resueltas o imposibles
(PVPC con la luz a nombre de otro), ordenar el resultado por relevancia, ocultar el resultado
anterior al cambiar de perfil, retirar la pregunta pendiente al «Volver a evaluar» y mostrar el
progreso durante las esperas.

## Re-prueba tras el PR #10 (29/11, 01:14–01:42)

Texto completo en [reprueba_pr10.md](reprueba_pr10.md). Arreglado según la re-prueba: el perfil
«Parado mayor de 52» (pregunta 10 veces, no supone ingresos, y es **el caso para la demo**); la
sesión aguanta 9 preguntas; las fuentes se leen casi siempre; la landing muestra la versión, los
segundos, A frente a B, el recall y la tabla E5.

**Pendiente, en orden** (sin tocar todavía):

1. **Bono Social Eléctrico: falso «Puedes».** Caso 4 («Persona con discapacidad», hogar de 2,
   2.300 €/mes): ✓ en ingresos con un límite inventado por el modelo, «31.500 €». Caso 6 (hecho
   editado: hogar de 2, 2.300 €/mes, 65 % de discapacidad, luz a su nombre con PVPC): «Puedes
   solicitar» con «la discapacidad te permite acceder sin importar tus ingresos», que es falso: el
   art. 3 del RD 897/2017 da como vías la renta, la familia numerosa y el IMV.
   `test_bono_social_with_a_two_person_household_is_not_a_yes` pasa, así que en producción algo es
   distinto. Primero, comprobar si el backend ya llevaba el #10: a las 01:21, `/health` daba
   `2d8c6cf`, de antes del #10. Si lo llevaba, reproducir los dos casos con los hechos que salen
   del extractor (adultos, menores, `special_situation`, ingresos del hogar), ver en qué requisito
   cae el ✓ del modelo y convertir los dos casos en tests.
2. **Preguntas repetidas o inútiles.** La secuencia del caso 2 es idéntica antes y después del #10:
   hijos ya negados, la tarjeta de la Seguridad Social dos veces, otros ingresos ya dichos, PVPC con
   la luz a nombre de otro. La instrucción no basta: hay que filtrarlas con código.
3. **Preguntar lo que cambia una sección.** En el caso 2, «¿administras una sociedad?» pasaría el
   IMV a «Puedes» y no se preguntó en 9 intentos.
4. **Esperas largas.** La web mostró «Asistente disponible» con 4 minutos de espera; la causa fue
   que Streamlit mantuvo el `web/client.py` antiguo tras mezclar el #10, y se arregló con *Reboot
   app*. Falta un aviso a los ~60 s («el servicio va lento») y marcar el backend como no
   disponible si no contesta.
5. **«Tus datos»**: decir que la web guarda ahora una copia de los hechos, para reconstruir la sesión.
6. **Identificadores de ficha** sin limpiar en las fuentes (`boe-ley15-2001-cam-art-8`,
   `boe-rd897-2017-art-3`).
7. **Tabla de la landing**: unidad de «Segundos» (por persona en la evaluación, con el ciudadano
   simulado incluido; no es la espera de un usuario), revisar la etiqueta «reales» (la revisión
   sostiene que un «Puedes» sin la cifra es el fallo que corrige el #10, no un artefacto) y una
   frase que diga que, en B, comparar con código sube los «Puedes» falsos de 4 a 9.

## Lo que queda

- [ ] **Entregar por Moodle** (29/11): repositorio, landing e `report/informe.pdf`.
- [ ] Comprobar en una ventana privada que la landing es pública (Streamlit → Settings → Sharing).
- [ ] **Reiniciar el backend con el `main` final** (sirve `2d8c6cf`, sin los arreglos de #7, #8 ni
      #10): `cd ~/asesor-main && git pull`, en el tmux `api` Ctrl+C y `bash deploy/serve_ngrok.sh`.
      Comprobar en `/health` que el `commit` es el nuevo y que `"demo"` es `false`.
- [ ] **Después de mezclar cambios en `web/*.py`, reiniciar la app en Streamlit Cloud** (⋮ → Manage
      app → *Reboot app*). La actualización en caliente mezcló módulos viejos y nuevos dos veces y dejó
      la web sin responder.
- [ ] Los 7 puntos de la re-prueba de arriba, empezando por el Bono Social.

Fuera de alcance (anotado como limitación en el informe):

- Fichas del Ayuntamiento (madrid.es bloquea las descargas automáticas).
- Si la Comunidad de Madrid sube los límites del Bono Alquiler Joven a 900/450 € (lo permite el
  art. 8 del RD 42/2022; no comprobado).
- Máscara de «no sabe» por hecho y no por campo en el oro.
- El arreglo del extractor («no trabajar no es no tener ingresos») es posterior a la evaluación v2.
- E4 y «sin repregunta» con la v2; intervalos con más de 30 personas.

## Reproducir

```bash
uv sync --all-groups && uv run pytest -q          # 130 tests
# En la DGX, con ASESOR_LLM_BASE_URL y ASESOR_LLM_API_KEY en .env:
source deploy/dgx_env.sh && bash deploy/run_todo.sh
uv run python -m eval.ci results/noche.jsonl --pair multi:10 single:10
uv run python -m eval.to_report                   # tablas del informe y de la landing
tectonic report/informe.tex && (cd slides && tectonic presentacion.tex && tectonic presentacion-notas.tex)
```
