# Estado del proyecto y relevo (27/11/2026, noche)

Para quien coja el proyecto mañana (Marcos). Qué hay hecho, dónde está, cómo se usa y qué falta
para entregar el **domingo 29**. Todo está en `main`; las demás ramas son históricas.

## Resumen en cinco líneas

1. El sistema funciona de punta a punta: entrevista, evaluadores por ayuda, clasificador,
   informe, API, web y evaluación. 103 tests en verde (`uv run pytest -q`).
2. **15 fichas** (11 estatales, 4 de la Comunidad de Madrid), revisadas contra la ley el 28/11 (`reviewed: true`; ver `docs/revision_ia.yaml` y `docs/revision_humana.yaml`).
   **0 del Ayuntamiento**: madrid.es bloquea las descargas automáticas (ver «Qué falta»).
3. **No hay resultados todavía.** La evaluación necesita el modelo del curso, y desde nuestra
   sesión de la DGX no responde (detalles en «La DGX»). Todo está preparado para lanzarla en
   cuanto haya endpoint.
4. El informe (`report/informe.tex`, 2 de 3 páginas) y las diapositivas están escritos; faltan los
   números, marcados en rojo como `[PENDIENTE]`.
5. La web (Streamlit) funciona con una demo sin modelo; falta publicarla y apuntarla al backend.

## Qué hay en el repo

| Carpeta | Qué es | Quién lo tocó |
|---|---|---|
| `asesor/agents/` | Entrevista (multi y agente único), evaluador por ayuda, sesión | Marcos; Javier: regla de hecho citado y bucle del orquestador |
| `asesor/rag/` | RAG híbrido BM25 + MiniLM con RRF y reescritura de consultas | Marcos |
| `asesor/report/` | Clasificador (código) e informe | esqueleto |
| `asesor/api/app.py` | API FastAPI + SSE: `/session`, `/message`, `/simulate`, `/facts`, `/health` | Javier |
| `data/grants/` | Fichas YAML (texto legal literal del BOE/BOCM) | Marcos (estatales), Javier (CAM + deducción) |
| `data/personas/` | 30 personas sintéticas con etiquetas del oráculo | Marcos; Javier: campos nuevos y oro con «podrías» |
| `eval/` | `run_eval`, `analyze`, `failures`, `oracle`, `citizen`, `gen_personas`, `rag_rewrite_eval` | Marcos; Javier: métricas, fallos |
| `web/` | Landing + demo en Streamlit, y `mock_backend.py` (demo con respuestas simuladas) | Javier |
| `deploy/` | DGX: `dgx_env.sh`, `serve_ngrok.sh`, `check_llm.py`, `run_eval_noche.sh`, `dgx_runner.sh`, `job_lib.sh` | Marcos y Javier |
| `report/` | Informe técnico en LaTeX | Javier |
| `docs/` | Enunciado, propuesta, diseño, plan, interfaces, este documento | todos |

## Cambios de esta noche que conviene conocer

- **El evaluador ya no puede marcar ✓/✗ sin citar un hecho que exista**: si lo hace, el código lo
  convierte en `?` (`asesor/agents/evaluator.py`, `to_assessment`).
- **Oro con «podrías»**: el oráculo evalúa sin los campos que la persona no sabe (`knows: false`),
  así que si un dato decisivo es desconocido el oro es `podrias`, no un acierto imposible
  (`eval/oracle.py`; `full_information=True` da el oro antiguo). Personas regeneradas.
- **Bucle del orquestador** (diseño §7): si la entrevista acaba con preguntas de sobra, se evalúa
  una vez y, si quedan `?` que pueden cambiar una sección, se pregunta por ellos.
  `ASESOR_RECHECK=0` lo desactiva (ablación).
- **Filas de resultados más ricas**: `ResultRow` guarda transcripción, hechos y explicaciones;
  `eval/failures.py` saca los 5 fallos para el análisis.
- **`analyze` nuevo**: macro-F1, recall de «casi», falsos «puedes» y la línea base
  «siempre no_aplica» (77 % de acierto sin hacer nada: hay que batirla).
- **API endurecida** (revisión de seguridad): tope de 20 turnos, tamaño de historial, límite de
  sesiones sin echar a nadie que esté hablando, una respuesta a la vez por sesión.
- **Modelo por defecto `qwen3.8-27b-fp8`** (en minúsculas, como lo sirve el curso). El endpoint
  sale de `ASESOR_LLM_BASE_URL` o, si no, de `VLLM_BASE_URL`.

## Fichas (15)

| Ámbito | Ficha | Fuente | Plazo |
|---|---|---|---|
| Estatal | IMV, CAPI, paro, subsidio, PNC incapacidad y jubilación, hijo con discapacidad, bono social eléctrico y térmico, Bono Alquiler Joven | BOE (Marcos) | permanentes |
| Estatal | Deducción por maternidad (IRPF art. 81) | BOE | permanente |
| Comunidad | Renta Mínima de Inserción (Ley 15/2001) | BOE (consolidada) | permanente |
| Comunidad | Becas de comedor escolar 2026-27 | BOCM 25/04/2024 y 28/04/2026 | cerrado (29/04–27/05/2026) |
| Comunidad | Becas de Educación Infantil 0-3 2026-27 | BOCM 18/05/2026 | cerrado (19/05–08/06/2026) |
| Comunidad | 500 €/mes por gestación, nacimiento o adopción (≤30 años) | BOCM 27/12/2021 y 23/02/2022 | permanente |

Cada ficha anota en un comentario lo que el oráculo simplifica. La ayuda a la natalidad tiene una
modificación de 21/12/2022 que no pudimos leer (anotado en la ficha). Si se cambia o añade una
ficha: `uv run python -m eval.gen_personas --n 30 --seed 7` (los perfiles no cambian, solo el oro)
y `uv run pytest -q` (hay tests de que cada cita tiene su fuente y cada oráculo se evalúa).

## Cómo se usa en local (sin DGX)

```bash
uv sync --all-groups
uv run pytest -q                                   # 103 tests
uv run uvicorn asesor.api.app:app --port 8000      # API sin modelo (demo)
uv run python -m eval.run_eval --run humo --limit 2 --arch multi,single --budget 0,10 --include-unreviewed
uv run python -m eval.analyze results/humo.jsonl

# Web con la demo de respuestas simuladas
uv run uvicorn web.mock_backend:app --port 8001
ASESOR_WEB_EXTRA_BACKEND=http://localhost:8001 uv run --group web streamlit run web/app.py
```

## La DGX: qué pasó y cómo lanzar la evaluación

**El problema.** El cuaderno de clase `agent_guardrails` dice que en la DGX el modelo
`qwen3.8-27b-fp8` está en `http://localhost:8000/v1`. Desde nuestra sesión (usuario 202200872,
terminal de Open OnDemand) ese puerto **rechaza la conexión** (`curl` → `000`). La sesión trae
una variable `base_url=http://10.245.0.12:30865`, pero responde 401 a todo y no hay clave: no es
el modelo. La guía del HPC está tras el login de la universidad y no la pudimos leer.
**Lo primero mañana:** averiguar cómo se llega al modelo (guía del HPC, la app de OnDemand que se
usó en clase, o preguntar al profesor). Prueba rápida en la DGX:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -m 10 <URL>/models     # 200 = vale
```

**El runner.** No hay SSH, así que la DGX trabaja por git: `deploy/dgx_runner.sh` (copiado de
ARCA) corre en un tmux, cada 2 min hace pull de la rama **`dgx`**, ejecuta cada `jobs/NNN_*.sh`
que no tenga log y sube el log y los resultados a `jobs/done/`. Un job con log no se repite: para
reintentar, número nuevo. Ya está clonado y corriendo en la DGX de Javier (`~/asesor-runner`).
Para arrancarlo de cero:

```bash
cd ~ && git clone -b dgx https://github.com/Asfaloth25/asesor-ayudas.git asesor-runner && cd asesor-runner
echo 'ASESOR_LLM_BASE_URL=<URL que responda 200>' >> .env      # y ASESOR_LLM_API_KEY si hace falta
tmux new -s runner 'bash deploy/dgx_runner.sh dgx'
```

**Los jobs** (en la rama `dgx`; los 000-015 fallaron por falta de endpoint, ver sus logs).
Para lanzar la evaluación, crear en `dgx` archivos nuevos con estos cuerpos y hacer push:

```bash
# jobs/030_eval_completa.sh — E1 + E2: multi frente a único, 0/5/10 preguntas, 30 personas
source deploy/job_lib.sh
ASESOR_RECHECK=1 run_eval_job noche multi,single 0,5,10 --evidence both
uv run python -m eval.failures results/noche.jsonl --arch multi --budget 10 --out "$OUT/fallos.md" > /dev/null

# jobs/031_rag_reescritura.sh — E3 con la reescritura del modelo
source deploy/job_lib.sh
uv run python -m eval.rag_rewrite_eval --llm --out "$OUT/rag_rewrite.md"

# jobs/032_sin_recheck.sh — ablación del bucle del orquestador
source deploy/job_lib.sh
ASESOR_RECHECK=0 run_eval_job sin-recheck multi 5,10 --evidence both

# jobs/033_solo_fichas.sh — E4: evidencia solo fichas
source deploy/job_lib.sh
run_eval_job solo-fichas multi 10 --evidence cards
```

`deploy/job_lib.sh` comprueba el modelo (`check_llm.py`), construye el corpus del RAG si falta y
deja los `.jsonl`, los `.md` de `analyze` y `fallos.md` en `jobs/done/<job>/`. Tiempo estimado de
la 030: unas 3 h. Se puede parar un job con `jobs/<nombre>.stop` (commit y push).

**Plan B (no lanzado):** si el modelo del curso no aparece, `job_lib.sh` sabe servir un modelo
propio con vLLM en la porción MIG 1g.18gb de la sesión: poner en el job
`export LOCAL_LLM=Qwen/Qwen3-8B-FP8 LOCAL_LLM_NAME=qwen3-8b-fp8` antes del `source`. No está
probado en la DGX; el informe tendría que decir que el modelo es otro.

Sin runner también vale: en una terminal de la DGX con el endpoint en `.env`,
`bash deploy/run_eval_noche.sh` (lanza humo + evaluación completa con nohup).

## La demo en directo

```bash
# DGX, en otro tmux (la API en el 8080 para no chocar con el modelo en el 8000)
cd ~ && git clone https://github.com/Asfaloth25/asesor-ayudas.git asesor-main && cd asesor-main
printf 'ASESOR_LLM_BASE_URL=<URL>\nASESOR_OWNER=main\nASESOR_API_PORT=8080\n' >> .env
grep -hE '^(NGROK_AUTHTOKEN|NGROK_ARGS)=' ~/arca-runner/.env >> .env   # el ngrok de ARCA
source deploy/dgx_env.sh && tmux new -s api 'bash deploy/serve_ngrok.sh'
```

Después, en `web/backends.json`, poner la URL de ngrok en `main` y publicar la web en Streamlit
Community Cloud (share.streamlit.io → repo `Asfaloth25/asesor-ayudas`, rama `main`, fichero
`web/app.py`; usa `web/requirements.txt`). Sin modelo, la API responde como demo y la web lo dice.

## Qué falta, por orden

1. **Endpoint del modelo** y lanzar la evaluación (arriba). Es lo que más pesa en la nota.
2. **Rellenar resultados**:
   - `report/informe.tex`: tabla E1/E2, E3 con Qwen, análisis y los 5 fallos (buscar `pend{`).
   - `web/resultados.md` (la landing lo muestra si existe): la tabla de `analyze`.
   - Diapositivas: 17 escritas con notas del orador. El original es una presentación de Claude
     privada de Javier (compartir o exportar a PPTX/PDF); copia legible en `slides/borrador/`
     (ver `slides/README.md`).
3. **Fichas del Ayuntamiento** (ninguna): bajar a mano estos PDF de madrid.es (bloquea bots) y
   hacer fichas como las de la Comunidad: la Ordenanza de prestaciones económicas, el Decreto de
   28/10/2024 de la Instrucción (Tarjeta Familias) y su Anexo I.
4. ~~Revisión humana de las 15 fichas~~: hecha el 28/11 (`reviewed: true`).
5. **Publicar**: backend + ngrok, `web/backends.json`, Streamlit Cloud.
6. Pendientes menores del informe: apellido de Marcos, URLs, una cifra de no solicitud con fuente.

## Ramas

`main` es la buena. `dgx` = `main` + cola de jobs y logs de la DGX (no se mezcla en `main` salvo
resultados). `integracion`, `w1-*`, `w6-api`, `w7-web-streamlit`, `w8-eval-fixes`, `w9-informe`
ya están dentro de `main` y se pueden borrar.
