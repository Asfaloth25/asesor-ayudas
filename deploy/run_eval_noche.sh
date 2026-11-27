#!/usr/bin/env bash
# Evaluación completa desatendida en la DGX: B (multi) vs A (single) × presupuesto 0/5/10.
#
#     bash deploy/run_eval_noche.sh            # nombre de ejecución por defecto: noche-<fecha>
#     RUN=noche-27nov bash deploy/run_eval_noche.sh   # mismo nombre = reanuda lo que falte
#
# Corre en segundo plano con nohup y sobrevive a que cierres la terminal del portal.
# OJO: muere si termina la sesión de la DGX. Pide una sesión con tiempo suficiente
# (30 personas × 6 configuraciones; mira el ritmo en el log tras el humo).
# Seguimiento:  tail -f runs/<RUN>.log      Resultados: results/<RUN>.jsonl y results/<RUN>.md
set -euo pipefail
cd "$(dirname "$0")/.."

source deploy/dgx_env.sh
RUN="${RUN:-noche-$(date +%Y%m%d-%H%M)}"
ARCHS="${ARCHS:-multi,single}"
BUDGETS="${BUDGETS:-0,5,10}"
WORKERS="${WORKERS:-4}"
LIMIT="${LIMIT:-0}"   # 0 = todas las personas; p. ej. LIMIT=15 para una noche más corta
# Evidencia del evaluador: cards (solo fichas) | rag (solo BOE recuperado) | both (por defecto)
EVIDENCE="${EVIDENCE:-both}"
# Bucle del orquestador (repregunta una vez si quedan "?" que cambian una sección): 1 | 0 (ablación)
export ASESOR_RECHECK="${ASESOR_RECHECK:-1}"
mkdir -p runs results

uv sync --frozen
if [ "$EVIDENCE" != "cards" ] && [ ! -f data/corpus/chunks/chunks.jsonl ]; then
    echo "== Construyendo el corpus del RAG (BOE + embeddings MiniLM, ~1 min)"
    uv run python -m asesor.rag.corpus
fi
echo "== Comprobando el modelo"
uv run python deploy/check_llm.py

echo "== Humo: 1 persona, todas las configuraciones (results/${RUN}-humo.jsonl)"
uv run python -m eval.run_eval --run "${RUN}-humo" --arch "$ARCHS" --budget "$BUDGETS" \
    --limit 1 --workers "$WORKERS" --evidence "$EVIDENCE" --include-unreviewed
if grep -q '"errors":\["' "results/${RUN}-humo.jsonl"; then
    echo "El humo tiene errores; mira results/${RUN}-humo.jsonl antes de lanzar la noche."
    exit 1
fi

echo "== Lanzando la evaluación completa en segundo plano: runs/${RUN}.log"
nohup bash -c "
  uv run python -m eval.run_eval --run '$RUN' --arch '$ARCHS' --budget '$BUDGETS' \
      --workers '$WORKERS' --limit '$LIMIT' --evidence '$EVIDENCE' --include-unreviewed &&
  uv run python -m eval.analyze 'results/$RUN.jsonl' --out 'results/$RUN.md'
" > "runs/${RUN}.log" 2>&1 &
echo "PID $!  ->  tail -f runs/${RUN}.log"
echo "Si se corta, relanza con: RUN=$RUN bash deploy/run_eval_noche.sh  (reanuda)"
