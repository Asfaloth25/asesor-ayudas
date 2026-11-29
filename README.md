# Asesor de ayudas

Proyecto final de Modelos Generativos Profundos (MIA). Es un sistema multiagente que orienta sobre ayudas públicas en Madrid (estatales y de la Comunidad; el diseño contempla también las del Ayuntamiento, que aún no tienen fichas). Es un asesor, no concede ayudas.

Modelo: Qwen3.8-27B-FP8 (`qwen3.8-27b-fp8`), sin re-entrenar, a través del servicio central de inferencia de la DGX.

**Entregables:** landing en https://asesor-ayudas.streamlit.app · informe técnico en
[report/informe.pdf](report/informe.pdf) · diapositivas en [slides/presentacion.pdf](slides/presentacion.pdf).

> **¿Coges el proyecto ahora? Empieza por [docs/ESTADO.md](docs/ESTADO.md)**: qué está hecho,
> qué falta para la entrega y la presentación, y cómo repetir la evaluación en la DGX.

## Puesta en marcha

Desde WSL/Linux, con [uv](https://docs.astral.sh/uv/):

```bash
uv sync --all-groups                             # instala dependencias (incluida la web) en .venv
uv run pytest                                    # 131 tests: contratos, agentes, API, web, fichas, cifras
uv run uvicorn asesor.api.app:app --port 8000    # backend local (stubs)
uv run python -m eval.run_eval --run smoke       # evaluación de prueba -> results/smoke.jsonl
```

Web (Streamlit) contra un backend de maqueta, sin DGX (más en [web/README.md](web/README.md)):

```bash
uv run uvicorn web.mock_backend:app --port 8061
ASESOR_WEB_EXTRA_BACKEND=http://localhost:8061 uv run --group web streamlit run web/app.py
```

En la DGX (acceso por el portal Open OnDemand, sin SSH; clonad el repo en `~/clusters/dgx`, la única carpeta que persiste):

```bash
cp .env.example .env              # rellenar URL del endpoint, NGROK_AUTHTOKEN y NGROK_ARGS
source deploy/dgx_env.sh          # al principio de cada sesión: cachés y uv en la carpeta persistente
bash deploy/serve_ngrok.sh        # backend + túnel ngrok en tu dominio fijo
```

Ambos scripts están adaptados del proyecto anterior del equipo (ARCA).

## Evaluación desatendida en la DGX

```bash
cp .env.example .env        # y rellena ASESOR_LLM_BASE_URL con la URL del documento guía de la GPU
bash deploy/run_eval_noche.sh   # comprueba el modelo, hace un humo y lanza todo con nohup
tail -f runs/noche-*.log
```

Ejecuta B (multi) y A (single) con presupuesto 0/5/10 sobre las 30 personas, escribe
`results/<run>.jsonl` y al final `results/<run>.md` con la tabla de métricas. Si se corta,
`RUN=<mismo nombre> bash deploy/run_eval_noche.sh` reanuda lo que falte. Muere si termina la
sesión de la DGX, así que conviene pedir una sesión larga.

## Estado

Implementado: contratos, carga de fichas, clasificador y plazos, informe, filtro por
jurisdicción, oráculo, API, **evaluador LLM** (W3), **entrevista multiagente y agente único**
(W4), **personas sintéticas y ciudadano simulado** (W5), **`run_eval` paralelo y reanudable
y `eval/analyze.py`** (W8). Sin LLM configurado todo funciona en modo stub, y así corren los tests.

Fichas (W1): 15 con el texto legal literal: 11 estatales (BOE, `scripts/fetch_boe.py`) y 4 de la
Comunidad de Madrid (RMI desde el BOE; becas de comedor y de Infantil 0-3 y ayuda a la natalidad
desde el BOCM; las dos becas con convocatoria y plazo cerrado). Todas están revisadas contra la ley
(`reviewed: true`, 28/11/2026; ver `docs/revision_ia.yaml` y `docs/revision_humana.yaml`). Faltan las
del Ayuntamiento (madrid.es bloquea las descargas automáticas). Los umbrales son los de 2026 (PNC,
IMV, SMI; IPREM prorrogado) y las cifras las compara código (`asesor/checks.py`; ver
`data/personas/README.md`).

Evaluación (W8): el oro respeta lo que la persona no sabe (puede ser «podrías»); el evaluador no
puede marcar ✓/✗ sin citar un hecho; `eval/analyze.py` da acierto, macro-F1, precisión y recall de
«puedes», falsos «puedes», recall de «casi», coste y la línea base «siempre no_aplica»;
`eval/failures.py` saca los 5 fallos. Bucle del orquestador desactivable con `ASESOR_RECHECK=0`.

API (W6) y web (W7): `asesor/api/app.py` con `/simulate` (entrevista entera con el ciudadano
simulado) y límites por sesión; `web/` en Streamlit con demo sin modelo (`web/README.md`).
Informe (W9): `report/informe.tex` (`tectonic -X compile report/informe.tex`).

RAG (W2): `uv run python -m asesor.rag.corpus` descarga del BOE las normas completas
(`data/corpus/corpus.yaml`), las trocea por apartados (671 fragmentos) y calcula los
embeddings con un MiniLM multilingüe preentrenado (fastembed, en CPU; se descarga una vez a
`data/corpus/models/`). La recuperación es híbrida, BM25 más embeddings fusionados con RRF, y
solo busca en los documentos de cada ayuda. `ASESOR_RAG_MODE=hybrid|bm25|off`.
Evidencia del evaluador, para el experimento: `--evidence cards|rag|both` (o `EVIDENCE=` en
`deploy/run_eval_noche.sh`). El agente único (A) usa siempre las fichas.

Resultados de la evaluación en `results/` (resumen en `web/resultados.md`) y en el informe.
Diapositivas en LaTeX: `slides/presentacion.pdf` (con notas del orador en
`slides/presentacion-notas.pdf`; ver `slides/README.md`).

Web: https://asesor-ayudas.streamlit.app. Pendiente (detalle en [docs/ESTADO.md](docs/ESTADO.md)):
fichas del Ayuntamiento.

## Documentación

- [docs/ESTADO.md](docs/ESTADO.md): **estado actual y relevo** (empezar aquí).
- [docs/BITACORA.md](docs/BITACORA.md): **todo lo hecho del 27 al 29/11**: cronología, decisiones, resultados v1 y v2, incidencias y lo que queda.
- [report/informe.tex](report/informe.tex): informe técnico, 3 páginas ([cómo compilarlo](report/README.md)).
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
