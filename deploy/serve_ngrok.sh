#!/usr/bin/env bash
# Levanta el backend en una sesión de la DGX y lo expone con ngrok en tu dominio fijo (W6).
# La DGX no abre puertos, pero ngrok solo necesita conexión saliente. Adaptado de ARCA
# (smoke/serve_ngrok.sh). Desde la raíz del repo:
#
#     source deploy/dgx_env.sh
#     bash deploy/serve_ngrok.sh
#
# Lee de .env: NGROK_AUTHTOKEN y NGROK_ARGS (--url=<tu-dominio>.ngrok-free.app), obligatorios;
# ASESOR_OWNER, ASESOR_API_PORT y la configuración del modelo (ASESOR_LLM_*).
# Ctrl+C cierra el túnel y el backend.

set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f .env ]; then
    set -a; . ./.env; set +a
fi

: "${NGROK_AUTHTOKEN:?Falta NGROK_AUTHTOKEN en .env (https://dashboard.ngrok.com/get-started/your-authtoken)}"
: "${NGROK_ARGS:?Falta NGROK_ARGS=--url=<tu-dominio>.ngrok-free.app en .env (el dominio debe coincidir con web/backends.json)}"
export ASESOR_API_PORT="${ASESOR_API_PORT:-8080}"  # nunca 8000/8001: puertos del servicio del curso

WORK_DIR="${ASESOR_WORK_DIR:-$HOME/clusters/dgx}"
NGROK_DIR="$WORK_DIR/.ngrok/bin"
if ! command -v ngrok >/dev/null 2>&1 && [ ! -x "$NGROK_DIR/ngrok" ]; then
    echo "Instalando ngrok en $NGROK_DIR ..."
    mkdir -p "$NGROK_DIR"
    curl -fsSL https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz \
        | tar -xz -C "$NGROK_DIR"
fi
export PATH="$NGROK_DIR:$PATH"

if curl -s "localhost:$ASESOR_API_PORT/health" >/dev/null; then
    echo "Algo ya escucha en el puerto $ASESOR_API_PORT; exporta ASESOR_API_PORT con otro." >&2
    exit 1
fi

mkdir -p runs
uv run uvicorn asesor.api.app:app --host 127.0.0.1 --port "$ASESOR_API_PORT" > runs/api.log 2>&1 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT

echo "Esperando al backend en el puerto $ASESOR_API_PORT (log en runs/api.log) ..."
until curl -s "localhost:$ASESOR_API_PORT/health" >/dev/null; do
    kill -0 "$API_PID" 2>/dev/null || { echo "El backend no arrancó:" >&2; tail -20 runs/api.log >&2; exit 1; }
    sleep 2
done
echo "Backend listo. Abriendo túnel; la URL pública sale en la línea 'Forwarding'."

# shellcheck disable=SC2086
ngrok http "$ASESOR_API_PORT" --authtoken "$NGROK_AUTHTOKEN" $NGROK_ARGS
