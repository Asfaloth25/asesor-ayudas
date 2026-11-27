# Para el vLLM local al terminar la cola y libera la GPU.
# est-minutes: 1
set -u
W="${ASESOR_WORK_DIR:-$HOME}"
[ -f "$W/vllm-8001.pid" ] && kill -TERM -- "-$(cat "$W/vllm-8001.pid")" 2>/dev/null
sleep 10
pkill -f "vllm serve" 2>/dev/null; pkill -f "VLLM::EngineCore" 2>/dev/null
rm -f "$W/vllm-8001.pid"
nvidia-smi --query-gpu=memory.used --format=csv 2>/dev/null || true
echo "vLLM local parado"
