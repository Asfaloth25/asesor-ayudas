# E4: evidencia del evaluador solo fichas (sin RAG), multi con 10 preguntas. Se compara con la
# fila multi/10 de la 003 (fichas + RAG).
# est-minutes: 45
source deploy/job_lib.sh
ASESOR_RECHECK=1 run_eval_job solo-fichas multi 10 --evidence cards
