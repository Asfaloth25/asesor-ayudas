# Comprueba el entorno: modelo central (check_llm), corpus del RAG y dominio de ngrok (para
# web/backends.json; solo el --url, nunca el token).
# est-minutes: 10
source deploy/job_lib.sh
echo "${NGROK_ARGS:-sin NGROK_ARGS}" | sed 's/--url=//' > "$OUT/ngrok_url.txt"
echo "ASESOR_OWNER=${ASESOR_OWNER:-}" > "$OUT/owner.txt"
echo "$(wc -l < data/corpus/chunks/chunks.jsonl) fragmentos en el corpus" | tee "$OUT/corpus.txt"
