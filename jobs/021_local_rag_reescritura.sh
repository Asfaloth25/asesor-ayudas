# E3 con el modelo local (Qwen3-8B): reescritura de las 16 consultas coloquiales.
# est-minutes: 10
export LOCAL_LLM=Qwen/Qwen3-8B-FP8 LOCAL_LLM_NAME=qwen3-8b-fp8
source deploy/job_lib.sh
start=$(date +%s)
uv run python -m eval.rag_rewrite_eval --llm --out "$OUT/rag_rewrite.md"
echo "rag wall: $(( $(date +%s) - start )) s"
