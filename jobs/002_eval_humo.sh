# Humo antes de la evaluación completa: 2 personas, multi y único, 0 y 10 preguntas. Si aquí
# hay errores, la 003 los tendrá también: mirar results/humo.md.
# est-minutes: 20
source deploy/job_lib.sh
run_eval_job humo multi,single 0,10 --limit 2
grep -c '"errors": \[\]\|"errors":\[\]' "results/humo.jsonl" || true
