# E1 + E2 con el modelo local (Qwen3-8B): multi frente a único, 0/5/10 preguntas, 30 personas,
# fichas + RAG, bucle del orquestador activado. Reanudable con el mismo --run. Saca fallos.md.
# est-minutes: 240
export LOCAL_LLM=Qwen/Qwen3-8B-FP8 LOCAL_LLM_NAME=qwen3-8b-fp8
source deploy/job_lib.sh
ASESOR_RECHECK=1 run_eval_job noche-qwen3-8b multi,single 0,5,10 --evidence both
uv run python -m eval.failures results/noche-qwen3-8b.jsonl --arch multi --budget 10 \
    --out "$OUT/fallos.md" > /dev/null
