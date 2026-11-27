# Ablación del bucle del orquestador con el modelo local: multi 5 y 10 sin repregunta.
# est-minutes: 90
export LOCAL_LLM=Qwen/Qwen3-8B-FP8 LOCAL_LLM_NAME=qwen3-8b-fp8
source deploy/job_lib.sh
ASESOR_RECHECK=0 run_eval_job sin-recheck-qwen3-8b multi 5,10 --evidence both
