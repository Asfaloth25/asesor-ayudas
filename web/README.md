# Web (W7): landing + demo en Streamlit

Una sola página siguiendo la [maqueta](../docs/mockup/project/Main.dc.html): cabecera, problema,
«Pruébalo» (perfiles comunes · chat · «Lo que has contado»), «Tu resultado», cómo funciona,
resultados y pie.

## Arrancar

```bash
uv sync --group web

# Sin DGX: backend de maqueta (eventos con guion fijo) + web
uv run uvicorn web.mock_backend:app --port 8001
ASESOR_WEB_EXTRA_BACKEND=http://localhost:8001 uv run --group web streamlit run web/app.py

# Contra el backend real en local (esqueleto o agente con modelo)
uv run uvicorn asesor.api.app:app --port 8000
ASESOR_WEB_EXTRA_BACKEND=http://localhost:8000 uv run --group web streamlit run web/app.py
```

Sin `ASESOR_WEB_EXTRA_BACKEND` la web solo usa los cuatro backends fijos de
[`backends.json`](backends.json) (`main`, `dev/escobar`, `dev/javi`, `dev/marcos`). Consulta `/health` de
cada uno (caché de 30 s) y ofrece en el desplegable solo los vivos, con `main` por defecto. Si no
hay ninguno, muestra «En mantenimiento» y desactiva el chat. Las URL que contienen `PENDIENTE` no se
consultan: cada uno pone ahí su dominio fijo de ngrok.

## Cómo está hecha

| Fichero | Qué hace |
|---|---|
| `app.py` | La página. Los streams se consumen al final de cada ejecución del script, actualizando el chat en vivo; luego la página se vuelve a ejecutar para mostrar los widgets. Cualquier clic durante un stream lo corta: así funciona «Tomar el control». |
| `client.py` | Cliente HTTP de la interfaz 6: SSE → eventos de `asesor.contracts`. Los fallos de red llegan como `ErrorEvent` en castellano, nunca como excepción. Envía siempre `ngrok-skip-browser-warning`. |
| `backends.py` | Registro de backends (interfaz 7) y consulta de `/health` en paralelo. |
| `state.py` | Estado de la conversación a partir de los eventos, y edición de hechos. Código puro. |
| `render.py` | HTML y CSS de la maqueta. Todo texto que viene del backend se escapa, y los enlaces solo pueden ser `http(s)`. |
| `mock_backend.py` | Backend falso con la interfaz 6 completa: entrevista automática, preguntas con opciones, las tres secciones, un plazo cerrado y la reevaluación al editar hechos. |
| `resultados.md` | (opcional, W9) si existe, se muestra en la sección «Resultados». |

Tests: `tests/web/` (cliente contra la API real y la maqueta, estado, HTML y la página entera con
`streamlit.testing.v1.AppTest`).

## Qué cambia respecto al diseño (página estática)

El diseño (§4b) preveía una web estática en la que el navegador llama directamente a ngrok. Con
Streamlit, **quien llama al backend es el servidor de Streamlit**, no el navegador. Consecuencias:

- **Alojamiento:** necesita un proceso Python (raspi, o Streamlit Community Cloud gratis), no un
  hosting estático. Sigue fuera de la DGX.
- **CORS** deja de importar para la web (lo sigue configurando la API).
- **Cifrado extremo a extremo (W10):** el servidor de Streamlit ve el texto en claro. Para cifrar de
  verdad, el cifrado tendría que hacerse en el navegador con un componente propio. Hasta entonces la
  página no muestra el aviso de cifrado de la maqueta.
- **Límite por visitante (W6):** el backend ve todas las peticiones desde la IP del servidor de
  Streamlit; el límite tendría que ir por sesión o en la propia web.

## Pendiente

- `/simulate` en la API real todavía es un stub (solo envía la narrativa): al pulsar un perfil se ve
  el primer mensaje y la primera pregunta, y la persona sigue a mano. La maqueta ya hace la
  entrevista entera; el ciudadano simulado de `eval/citizen.py` (rama de Marcos) es la pieza que falta
  en W5/W6.
- «Resultados»: se rellena con `web/resultados.md` cuando W8 tenga números.
- Trato: la interfaz habla de **tú**, como los prompts de los agentes (decisión de equipo pendiente).
