# E4 con el modelo local: evidencia solo fichas (sin RAG), multi con 10 preguntas.
# est-minutes: 60
export LOCAL_LLM=Qwen/Qwen3-8B-FP8 LOCAL_LLM_NAME=qwen3-8b-fp8
source deploy/job_lib.sh
ASESOR_RECHECK=1 run_eval_job solo-fichas-qwen3-8b multi 10 --evidence cards
