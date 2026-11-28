# Diapositivas

Presentación oral de unos 20 minutos (1 y 2 de diciembre), en LaTeX (Beamer, tema metropolis, 16:9).

| Fichero | Qué es |
|---|---|
| `presentacion.pdf` | Las 18 diapositivas, para proyectar. |
| `presentacion-notas.pdf` | Las mismas, con una página de notas del orador detrás de cada una. |
| `presentacion.tex` | Fuente. Cada diapositiva lleva su nota en `\note{...}`. |
| `img/demo_*.png` | Capturas de la web con la demo de respuestas simuladas (perfil «Madre sola con 2 hijos»). |
| `borrador/` | Borrador antiguo (presentación de Claude, HTML). Ya no se usa: todo su contenido está en `presentacion.tex`. |

## Compilar

```bash
cd slides
tectonic presentacion.tex          # -> presentacion.pdf
tectonic presentacion-notas.tex    # -> presentacion-notas.pdf (mismo fuente, con notas)
```

## Orden

portada · problema · tarea · secciones · arquitectura · «el modelo propone, el código verifica» ·
fichas · RAG · E3 (reescritura) · alternativas · evaluación · métricas · E1/E2 (tabla y curva de
preguntas) · E4 y ablación · los 5 falsos «Puedes» · demo · escalabilidad · conclusiones.

Los números son los de `results/` (los mismos que `report/tabla_*.tex`). Si se repite la
evaluación, hay que copiarlos a mano en las diapositivas 9, 13, 14, 15 y 18.

## Lo que falta (en rojo en el PDF)

Al principio de `presentacion.tex`:

- `\apellidoMarcos`: el apellido de Marcos.
- `\urlLanding`: la URL de la landing, cuando esté publicada en Streamlit Community Cloud.

## Capturas de la demo

Se sacan con la demo de respuestas simuladas y Chromium sin ventana (Playwright):

```bash
uv run uvicorn web.mock_backend:app --port 8061 &
ASESOR_WEB_EXTRA_BACKEND=http://localhost:8061 uv run --group web streamlit run web/app.py --server.port 8561 --server.headless true &
# pulsar «Madre sola con 2 hijos», esperar al informe y capturar la fila del chat y «Tu resultado»
```
