#!/usr/bin/env bash
# Todos los experimentos del informe en cola, desde una terminal de la DGX (sin runner).
#
#     bash deploy/run_todo.sh                 # comprueba, hace humo y lanza la cola en segundo plano
#     tail -f runs/todo.log                   # seguimiento
#
# v2 (29/11/2026): umbrales de 2026, oráculo de habitaciones corregido y las cifras comparadas por
# código (asesor.checks). Los resultados de la v1 quedan en results/v1/ (el «antes»); E3 y el
# coste del thinking no dependen de estos cambios y no se repiten (results/rag_rewrite.md,
# results/pensando.md).
# Orden (lo que más pesa primero; cada paso deja su .md al terminar, así que si la sesión muere a
# mitad, lo acabado ya sirve):
#   E1+E2 noche       multi vs single × 0/5/10 preguntas, evidencia both, con repregunta (~3 h)
#         fallos      los falsos «Puedes» de multi b=10 para el informe
#   abl sin-cifras    multi y single b=10 con ASESOR_NUMERIC_CHECK=0: el modelo compara las cifras
#         IC          intervalos de confianza y comparaciones pareadas (eval.ci)
#   E4  solo-fichas   multi b=10 con evidencia solo fichas
#   abl sin-recheck   multi b=5,10 sin el bucle del orquestador
# Cada ejecución es reanudable: relanzar el script salta lo que ya esté hecho.
set -euo pipefail
cd "$(dirname "$0")/.."

source deploy/dgx_env.sh
export WORKERS="${WORKERS:-4}"
mkdir -p runs results

uv sync --frozen
if [ ! -f data/corpus/chunks/chunks.jsonl ]; then
    echo "== Construyendo el corpus del RAG (BOE + embeddings MiniLM, ~1 min)"
    uv run python -m asesor.rag.corpus
fi
echo "== Comprobando el modelo"
uv run python deploy/check_llm.py

echo "== Humo: 1 persona, todas las configuraciones"
ASESOR_RECHECK=1 uv run python -m eval.run_eval --run humo --arch multi,single --budget 0,5,10 \
    --limit 1 --workers "$WORKERS" --evidence both --include-unreviewed
if grep -q '"errors":\["' results/humo.jsonl; then
    echo "El humo tiene errores; mira results/humo.jsonl antes de lanzar la cola."
    exit 1
fi

cat > runs/todo-queue.sh <<'EOF'
set -u
step() { echo; echo "===== $(date '+%H:%M') $*"; }
ev() {  # ev <run> <arch> <budgets> [run_eval args...]
    local run="$1" arch="$2" budgets="$3"; shift 3
    uv run python -m eval.run_eval --run "$run" --arch "$arch" --budget "$budgets" \
        --workers "$WORKERS" --include-unreviewed "$@" &&
    uv run python -m eval.analyze "results/$run.jsonl" --out "results/$run.md"
}
step "E1+E2 noche";              ASESOR_RECHECK=1 ev noche multi,single 0,5,10 --evidence both
step "fallos";                   uv run python -m eval.failures results/noche.jsonl --arch multi --budget 10 --out results/fallos.md > /dev/null
step "ablación sin cifras en código"; ASESOR_NUMERIC_CHECK=0 ASESOR_RECHECK=1 ev sin-cifras multi,single 10 --evidence both
step "intervalos de confianza"
uv run python -m eval.ci results/noche.jsonl --out results/ci.md > /dev/null
uv run python -m eval.ci results/noche.jsonl --pair multi:10 single:10 --out results/ci_b10_frente_a10.md > /dev/null
uv run python -m eval.ci results/noche.jsonl results/sin-cifras.jsonl --pair multi:10 multi:10 --out results/ci_cifras_b10.md > /dev/null
uv run python -m eval.ci results/noche.jsonl results/sin-cifras.jsonl --pair single:10 single:10 --out results/ci_cifras_a10.md > /dev/null
step "E4 solo fichas";           ASESOR_RECHECK=1 ev solo-fichas multi 10 --evidence cards
step "ablación sin repregunta";  ASESOR_RECHECK=0 ev sin-recheck multi 5,10 --evidence both
step "tablas del informe y de la landing";  uv run python -m eval.to_report
step "TERMINADO"; ls -la results/ report/tabla_*.tex web/resultados.md
EOF

echo "== Lanzando la cola en segundo plano: runs/todo.log"
nohup bash runs/todo-queue.sh > runs/todo.log 2>&1 &
echo "PID $!  ->  tail -f runs/todo.log"
echo "Si se corta, relanza: bash deploy/run_todo.sh  (salta lo ya hecho)"
