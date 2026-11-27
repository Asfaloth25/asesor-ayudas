# E3 con el LLM: reescritura de las 16 consultas coloquiales con Qwen frente a la original y a
# la reescritura manual (cota superior). hit@3 y MRR@5 por BM25 / denso / híbrido.
# est-minutes: 10
source deploy/job_lib.sh
start=$(date +%s)
uv run python -m eval.rag_rewrite_eval --llm --out "$OUT/rag_rewrite.md"
echo "rag wall: $(( $(date +%s) - start )) s"
