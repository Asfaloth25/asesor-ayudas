#!/usr/bin/env bash
# Shared start of every jobs/*.sh run by deploy/dgx_runner.sh: env, deps, model check, corpus.
#     source deploy/job_lib.sh
set -euo pipefail
OUT="$(realpath "${OUT:?run me from deploy/dgx_runner.sh}")"
mkdir -p "$OUT" results runs
export ASESOR_INCLUDE_UNREVIEWED=1
uv sync --frozen -q
# Endpoint: ASESOR_LLM_BASE_URL, else VLLM_BASE_URL (course walkthrough). Never guessed: on a
# shared host a port on localhost may belong to someone else. Model: ASESOR_LLM_MODEL /
# VLLM_MODEL, else the first Qwen the configured server lists.
# The DGX session itself presets `base_url` (the central service, without /v1): use it if nothing
# else is configured, with /v1 when that is where the OpenAI API answers.
if [ -z "${ASESOR_LLM_BASE_URL:-${VLLM_BASE_URL:-}}" ] && [ -n "${base_url:-}" ]; then
    for cand in "${base_url%/}/v1" "${base_url%/}"; do
        if curl -sf -m 10 "$cand/models" >/dev/null; then VLLM_BASE_URL="$cand"; break; fi
    done
fi
if [ -z "${ASESOR_LLM_BASE_URL:-${VLLM_BASE_URL:-}}" ]; then
    echo "FALTA ASESOR_LLM_BASE_URL en ~/asesor-runner/.env (endpoint del servicio central)"; exit 2
fi
export ASESOR_LLM_BASE_URL="${ASESOR_LLM_BASE_URL:-$VLLM_BASE_URL}"
if [ -z "${ASESOR_LLM_MODEL:-${VLLM_MODEL:-}}" ]; then
    m="$(curl -sf -m 10 "$ASESOR_LLM_BASE_URL/models" | python3 -c 'import json,sys; ids=[m["id"] for m in json.load(sys.stdin)["data"]]; print(next((i for i in ids if "qwen" in i.lower()), ids[0]))' || true)"
    [ -n "$m" ] && export ASESOR_LLM_MODEL="$m"
fi
echo "LLM: $(printf %s "$ASESOR_LLM_BASE_URL" | sed -E 's#//[^/]*@#//***@#; s#[?#].*##') modelo=${ASESOR_LLM_MODEL:-${VLLM_MODEL:-Qwen3.8-27B-FP8}}"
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
