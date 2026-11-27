# Comprueba el entorno: modelo central (check_llm), corpus del RAG y dominio de ngrok (para
# web/backends.json; solo el --url, nunca el token).
# est-minutes: 10
source deploy/job_lib.sh
# Only the --url value: NGROK_ARGS may carry other flags (e.g. --basic-auth) that must not be committed.
url="$(printf '%s\n' ${NGROK_ARGS:-} | sed -n 's/^--url=//p' | head -1)"
case "$url" in *[!A-Za-z0-9.-]*) url="" ;; esac  # a bare hostname or nothing
echo "${url:-sin url}" > "$OUT/ngrok_url.txt"
echo "ASESOR_OWNER=${ASESOR_OWNER:-}" > "$OUT/owner.txt"
echo "$(wc -l < data/corpus/chunks/chunks.jsonl) fragmentos en el corpus" | tee "$OUT/corpus.txt"
