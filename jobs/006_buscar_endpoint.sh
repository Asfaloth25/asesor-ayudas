# Busca el endpoint del servicio central de inferencia (Qwen3.8-27B-FP8) en esta sesión de la DGX.
# Solo informa de NOMBRES de variables y de VALORES que sean URLs (http...): nunca claves ni tokens.
# est-minutes: 2
set -u
OUT="$(realpath "$OUT")"
# scheme://host[:port]/path only: userinfo (user:pass@), query and fragment removed, and any
# path segment that looks like a token (16+ letters/digits) replaced by <redacted>.
urls_only() {
    grep -oE 'https?://[^[:space:]"'"'"'<>]+' \
        | sed -E 's#^(https?://)[^/]*@#\1#; s#[?#].*$##' \
        | grep -oE '^https?://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9._/-]*)?' \
        | sed -E 's#/[A-Za-z0-9_-]{16,}#/<redacted>#g' | sort -u
}
{
  echo "== variables de entorno relacionadas (solo nombres)"
  env | cut -d= -f1 | grep -iE 'VLLM|OPENAI|LLM|INFER|ENDPOINT|QWEN|MODEL|BASE_URL' | sort
  echo "== URLs en esas variables"
  env | grep -iE '^(VLLM|OPENAI|LLM|INFER|ENDPOINT|QWEN)[A-Z_]*=|BASE_URL=' | cut -d= -f2- | urls_only
  echo "== URLs con /v1 en ficheros de configuración del shell y del sistema"
  cat ~/.bashrc ~/.profile ~/.bash_profile /etc/profile /etc/profile.d/*.sh /etc/environment 2>/dev/null \
      | grep -iE 'v1|vllm|llm|infer' | urls_only
  echo "== URLs bajo claves *URL* en .env de ARCA y del curso"
  for f in ~/arca-runner/.env ~/navegador-ayudas-prestaciones-sociales/.env ~/clusters/dgx/.env ~/.env; do
      [ -f "$f" ] && { echo "-- $f"; grep -E '^[A-Z_]*URL[A-Z_]*=' "$f" | cut -d= -f1; grep -E '^[A-Z_]*URL[A-Z_]*=' "$f" | cut -d= -f2- | urls_only; }
  done
  echo "== hosts con llm/vllm/infer en /etc/hosts"
  grep -iE 'llm|vllm|infer' /etc/hosts 2>/dev/null || true
  echo "== ficheros de la guía del curso en el home (nombres)"
  ls ~ ~/clusters/dgx 2>/dev/null | grep -iE 'guia|guide|gpu|llm|vllm|readme' || true
} > "$OUT/endpoint.txt" 2>&1
cat "$OUT/endpoint.txt"
