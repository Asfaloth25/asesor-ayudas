# Plan B (el servicio central del curso no responde desde esta sesión): Qwen3-8B FP8 servido con
# vLLM en la porción MIG 1g.18gb de la sesión. Instala vLLM (una vez), arranca el servidor y hace
# el humo: 2 personas, multi y único, 0 y 10 preguntas.
# est-minutes: 45
export LOCAL_LLM=Qwen/Qwen3-8B-FP8 LOCAL_LLM_NAME=qwen3-8b-fp8
source deploy/job_lib.sh
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv 2>/dev/null | tee "$OUT/gpu.txt" || true
run_eval_job local-humo multi,single 0,10 --limit 2
