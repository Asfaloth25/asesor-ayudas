# E1 + E2: multi-agente (B) frente a agente único (A) con 0, 5 y 10 preguntas, 30 personas,
# evidencia fichas + RAG y bucle del orquestador activado. Reanudable: si se corta, un job
# nuevo con el mismo --run sigue donde se quedó.
# est-minutes: 180
source deploy/job_lib.sh
ASESOR_RECHECK=1 run_eval_job noche multi,single 0,5,10 --evidence both
uv run python -m eval.failures results/noche.jsonl --arch multi --budget 10 --out "$OUT/fallos.md" > /dev/null
