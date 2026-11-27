# Ablación del bucle del orquestador: multi con 5 y 10 preguntas SIN repregunta
# (ASESOR_RECHECK=0). Se compara con las filas multi de la 003 (con repregunta).
# est-minutes: 60
source deploy/job_lib.sh
ASESOR_RECHECK=0 run_eval_job sin-recheck multi 5,10 --evidence both
