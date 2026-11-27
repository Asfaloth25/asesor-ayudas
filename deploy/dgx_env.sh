#!/usr/bin/env bash
# Entorno para trabajar en la DGX. Ejecutad al principio de CADA sesión, desde la raíz del repo:
#
#     source deploy/dgx_env.sh
#
# Adaptado de ARCA (smoke/dgx_env.sh). Sitúa las cachés de uv y Hugging Face dentro de la
# carpeta de trabajo (/home/<usuario>/clusters/dgx), la única que se conserva entre sesiones,
# instala uv ahí si falta y carga el .env del repo.

if [ -n "${ASESOR_WORK_DIR:-}" ]; then
    WORK_DIR="$ASESOR_WORK_DIR"
elif [ -d "$HOME/clusters/dgx" ]; then
    WORK_DIR="$HOME/clusters/dgx"
else
    WORK_DIR="$HOME"   # en algunas DGX el home ya es persistente
fi

if [ ! -d "$WORK_DIR" ]; then
    echo "No encuentro $WORK_DIR. Exporta ASESOR_WORK_DIR con tu carpeta de trabajo."
    return 1 2>/dev/null || exit 1
fi
echo "Carpeta de trabajo: $WORK_DIR"

export UV_INSTALL_DIR="$WORK_DIR/.uv/bin"
export UV_CACHE_DIR="$WORK_DIR/.uv/cache"
export UV_PYTHON_INSTALL_DIR="$WORK_DIR/.uv/python"
export HF_HOME="$WORK_DIR/.hf_cache"
# La configuración global de git (identidad, credenciales) también dentro del espacio persistente.
export GIT_CONFIG_GLOBAL="$WORK_DIR/.gitconfig"
touch "$GIT_CONFIG_GLOBAL"
export TOKENIZERS_PARALLELISM=false
mkdir -p "$UV_INSTALL_DIR" "$UV_CACHE_DIR" "$UV_PYTHON_INSTALL_DIR" "$HF_HOME"
export PATH="$UV_INSTALL_DIR:$PATH"

if ! command -v uv >/dev/null 2>&1; then
    echo "Instalando uv en $UV_INSTALL_DIR ..."
    curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$UV_INSTALL_DIR" UV_NO_MODIFY_PATH=1 sh
fi

if [ -f .env ]; then
    set -a; . ./.env; set +a
fi

echo "uv:        $(uv --version 2>/dev/null || echo 'no disponible')"
echo "HF_HOME:   $HF_HOME"
echo "git:       $(git config --global user.name 2>/dev/null || echo 'sin identidad')"
echo "LLM:       ${ASESOR_LLM_BASE_URL:-ASESOR_LLM_BASE_URL sin definir (ver .env.example)}"
