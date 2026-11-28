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
export ASESOR_WORK_DIR="${ASESOR_WORK_DIR:-$HOME}"
for _ in $(seq 60); do
    if [ -f .env ]; then set -a; . ./.env; set +a; fi
    [ -n "${LOCAL_LLM:-}" ] && break  # serves its own model below
    [ -n "${ASESOR_LLM_BASE_URL:-${VLLM_BASE_URL:-}}" ] && break
    echo "esperando ASESOR_LLM_BASE_URL en $(pwd)/.env ..."; sleep 60
done
uv sync --frozen -q

# Fallback when the course service is unreachable: a job that sets LOCAL_LLM=<HF model id> before
# sourcing this file gets its own vLLM on this session's GPU (MIG slice), on 127.0.0.1:8011 (8001 is the course service: never use it), in a
# separate venv. Reused by later jobs only if the port is held by OUR vLLM (PID file + ss) and it
# answers with OUR random key (0600 file): on a shared host, never trust whatever is on a port.
LOCAL_PORT=8011
LOCAL_NAME="${LOCAL_LLM_NAME:-local-llm}"
_local_pidf() { echo "$ASESOR_WORK_DIR/vllm-$LOCAL_PORT.pid"; }
_local_keyf() { echo "$ASESOR_WORK_DIR/vllm-$LOCAL_PORT.key"; }
_local_ours() {  # true if our recorded vLLM process holds the port and answers with our key
    local pidf; pidf="$(_local_pidf)"
    [ -f "$pidf" ] && [ -f "$(_local_keyf)" ] || return 1
    ss -ltnpH "sport = :$LOCAL_PORT" 2>/dev/null | grep -q "pid=$(cat "$pidf")," || return 1
    local key; key="$(<"$(_local_keyf)")"
    # Header through stdin (printf is a builtin): the key never appears in any process's argv.
    printf 'header = "Authorization: Bearer %s"\n' "$key" \
        | curl -sf -m 5 -K - "http://127.0.0.1:$LOCAL_PORT/v1/models" >/dev/null
}
start_local_llm() {
    local venv="$ASESOR_WORK_DIR/.venvs/vllm" log="$ASESOR_WORK_DIR/vllm-$LOCAL_PORT.log"
    if ! _local_ours; then
        if ss -ltnH "sport = :$LOCAL_PORT" 2>/dev/null | grep -q .; then
            echo "El puerto $LOCAL_PORT está ocupado por otro proceso: no lo uso"; exit 3
        fi
        if [ ! -x "$venv/bin/vllm" ]; then
            echo "== Instalando vLLM en $venv (una vez)"
            uv venv -q --python 3.12 "$venv"
            uv pip install -q --python "$venv/bin/python" "vllm>=0.9"
        fi
        (umask 077; python3 -c 'import secrets; print(secrets.token_hex(24))' > "$(_local_keyf)")
        echo "== Arrancando vLLM con $LOCAL_LLM (log en $log)"
        VLLM_API_KEY="$(cat "$(_local_keyf)")" setsid nohup "$venv/bin/vllm" serve "$LOCAL_LLM" \
            --host 127.0.0.1 --port "$LOCAL_PORT" --served-model-name "$LOCAL_NAME" \
            --max-model-len 20480 --gpu-memory-utilization 0.85 --kv-cache-dtype fp8 \
            --enable-prefix-caching > "$log" 2>&1 < /dev/null &
        echo $! > "$(_local_pidf)"
        for _ in $(seq 120); do  # up to 20 min: download + load + compile
            _local_ours && break
            kill -0 "$(cat "$(_local_pidf)")" 2>/dev/null || { tail -40 "$log"; exit 3; }
            sleep 10
        done
    fi
    _local_ours || { tail -40 "$log"; exit 3; }
    export ASESOR_LLM_BASE_URL="http://127.0.0.1:$LOCAL_PORT/v1" ASESOR_LLM_MODEL="$LOCAL_NAME"
    ASESOR_LLM_API_KEY="$(cat "$(_local_keyf)")"; export ASESOR_LLM_API_KEY
    echo "== vLLM local listo: $LOCAL_LLM como $LOCAL_NAME"
}
stop_local_llm() {
    local pidf; pidf="$(_local_pidf)"
    [ -f "$pidf" ] && kill -TERM -- "-$(cat "$pidf")" 2>/dev/null
    sleep 10; pkill -u "$(id -u)" -f "vllm serve" 2>/dev/null; pkill -u "$(id -u)" -f "VLLM::EngineCore" 2>/dev/null
    rm -f "$pidf" "$(_local_keyf)"
    echo "vLLM local parado"
}


if [ -n "${LOCAL_LLM:-}" ]; then
    start_local_llm
fi

# Endpoint: ASESOR_LLM_BASE_URL, else VLLM_BASE_URL (course walkthrough). Never guessed: set it in
# .env (course service: http://0.0.0.0:8001/v1 on the DGX with ASESOR_LLM_API_KEY, model qwen3.8-27b-fp8).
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
