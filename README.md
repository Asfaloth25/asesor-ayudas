# Asesor de ayudas

Proyecto final de Modelos Generativos Profundos (MIA). Es un sistema multiagente que orienta sobre ayudas públicas en Madrid (estatales, de la Comunidad y del Ayuntamiento). Es un asesor, no concede ayudas.

Modelo: Qwen3.8-27B-FP8, sin re-entrenar, a través del servicio central de inferencia de la DGX.

## Puesta en marcha

Desde WSL/Linux, con [uv](https://docs.astral.sh/uv/):

```bash
uv sync                                          # instala dependencias en .venv
uv run pytest                                    # tests de contratos y del clasificador
uv run uvicorn asesor.api.app:app --port 8000    # backend local (stubs)
uv run python -m eval.run_eval --run smoke       # evaluación de prueba -> results/smoke.jsonl
```

Web (Streamlit) contra un backend de maqueta, sin DGX (más en [web/README.md](web/README.md)):

```bash
uv run uvicorn web.mock_backend:app --port 8001
ASESOR_WEB_EXTRA_BACKEND=http://localhost:8001 uv run --group web streamlit run web/app.py
```

En la DGX (acceso por el portal Open OnDemand, sin SSH; clonad el repo en `~/clusters/dgx`, la única carpeta que persiste):

```bash
cp .env.example .env              # rellenar URL del endpoint, NGROK_AUTHTOKEN y NGROK_ARGS
source deploy/dgx_env.sh          # al principio de cada sesión: cachés y uv en la carpeta persistente
bash deploy/serve_ngrok.sh        # backend + túnel ngrok en tu dominio fijo
```

Ambos scripts están adaptados del proyecto anterior del equipo (ARCA).

## Estado del esqueleto

Implementado de verdad: tipos de los contratos (`asesor/contracts.py`), carga de fichas (`asesor/grants.py`), clasificador y plazos (`asesor/report/sections.py`), informe (`asesor/report/payload.py`), filtro por jurisdicción, oráculo (`eval/oracle.py`) y API.

Stubs a sustituir por cada workstream: `asesor/rag/retrieve.py` (W2), `asesor/agents/evaluator.py` (W3), `asesor/agents/session.py` (W4), ciudadano simulado (W5), `eval/run_eval.py` (W8). Las fichas de `data/grants/` y la persona `data/personas/p000.json` son ejemplos no revisados.

## Documentación

- [docs/enunciado.md](docs/enunciado.md): enunciado del proyecto en texto ([PDF original](docs/enunciado.pdf)).
- [docs/propuesta.md](docs/propuesta.md): propuesta aprobada por el equipo docente.
- [docs/superpowers/specs/2026-11-24-grant-assessor-design.md](docs/superpowers/specs/2026-11-24-grant-assessor-design.md): documento de diseño.
- [docs/plan.md](docs/plan.md): plan del equipo y workstreams W1–W10 ([tablero](docs/dashboard.html)).
- [docs/interfaces.md](docs/interfaces.md): contratos entre workstreams.
- [docs/mockup/](docs/mockup/project/Main.dc.html): maqueta de la web.

## Estructura

| Carpeta | Equipo | Contenido |
|---|---|---|
| `data/`, `asesor/rag/`, `eval/personas/` | Datos | Fichas YAML de ayudas, recuperación (RAG), perfiles sintéticos |
| `asesor/agents/`, `asesor/report/` | Agente | Entrevistador, evaluadores, orquestador, informe |
| `asesor/api/`, `web/`, `deploy/` | Plataforma | FastAPI + SSE, web, despliegue en DGX con ngrok |
| `eval/`, `report/`, `slides/` | Resultados | Evaluación, informe y diapositivas |

## Reglas

- `main` siempre funciona: rama, PR y merge solo con los tests en verde.
- Cada línea de trabajo es dueña de su carpeta.
- Código en inglés; lo que lee una persona (web, informe, diapositivas), en castellano.
- Nada de secretos, corpus en bruto, índices ni modelos en git: los regeneran los scripts.
- En desarrollo nunca se envían datos personales reales al modelo, solo perfiles sintéticos.
