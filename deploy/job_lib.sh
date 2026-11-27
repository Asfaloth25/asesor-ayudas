#!/usr/bin/env bash
# Shared start of every jobs/*.sh run by deploy/dgx_runner.sh: env, deps, model check, corpus.
#     source deploy/job_lib.sh
set -euo pipefail
OUT="$(realpath "${OUT:?run me from deploy/dgx_runner.sh}")"
mkdir -p "$OUT" results runs
export ASESOR_INCLUDE_UNREVIEWED=1
# Re-read the clone's .env on every job, so a line added after the runner started counts. With no
# endpoint yet, wait up to an hour for someone to add it instead of failing (a failed job never
# re-runs).
for _ in $(seq 60); do
    if [ -f .env ]; then set -a; . ./.env; set +a; fi
    [ -n "${ASESOR_LLM_BASE_URL:-${VLLM_BASE_URL:-}}" ] && break
    echo "esperando ASESOR_LLM_BASE_URL en $(pwd)/.env ..."; sleep 60
done
uv sync --frozen -q
# Endpoint: ASESOR_LLM_BASE_URL, else VLLM_BASE_URL (course walkthrough). Never guessed: set it in
# .env (the course documents http://localhost:8000/v1 on the DGX, model qwen3.8-27b-fp8).
# Model: ASESOR_LLM_MODEL / VLLM_MODEL, else the first Qwen the configured server lists.
if [ -z "${ASESOR_LLM_BASE_URL:-${VLLM_BASE_URL:-}}" ]; then
    echo "FALTA ASESOR_LLM_BASE_URL en ~/asesor-runner/.env (endpoint del servicio central)"; exit 2
fi
export ASESOR_LLM_BASE_URL="${ASESOR_LLM_BASE_URL:-$VLLM_BASE_URL}"
if [ -z "${ASESOR_LLM_MODEL:-${VLLM_MODEL:-}}" ]; then
    models_json="$(curl -sf -m 10 "$ASESOR_LLM_BASE_URL/models" || true)"
    m=""
    [ -n "$models_json" ] && m="$(printf '%s' "$models_json" | python3 -c 'import json,sys; ids=[m["id"] for m in json.load(sys.stdin)["data"]]; print(next((i for i in ids if "qwen" in i.lower()), ids[0]))' 2>/dev/null || true)"
    [ -n "$m" ] && export ASESOR_LLM_MODEL="$m"
fi
echo "LLM: $(printf %s "$ASESOR_LLM_BASE_URL" | sed -E 's#//[^/]*@#//***@#; s#[?#].*##') modelo=${ASESOR_LLM_MODEL:-${VLLM_MODEL:-qwen3.8-27b-fp8}}"
uv run python deploy/check_llm.py
if [ ! -f data/corpus/chunks/chunks.jsonl ]; then
    echo "== Construyendo el corpus del RAG (BOE + embeddings MiniLM)"
    uv run python -m asesor.rag.corpus
fi

# run_eval_job <run> <arch> <budgets> [extra run_eval args...]: resumable, analysed, copied to $OUT
run_eval_job() {
    local run="$1" arch="$2" budgets="$3"; shift 3
    local start; start=$(date +%s)
    uv run python -m eval.run_eval --run "$run" --arch "$arch" --budget "$budgets" \
        --workers "${WORKERS:-4}" --include-unreviewed "$@"
    uv run python -m eval.analyze "results/$run.jsonl" --out "results/$run.md"
    cp "results/$run.jsonl" "results/$run.md" "$OUT/"
    echo "$run wall: $(( $(date +%s) - start )) s"
}
