#!/bin/bash
# usage: q35_run.sh <run-name> both|local [KILL_AT_S RESTART_AT_S]
# HeteroES ES on Qwen3.5-4B with the vLLM decoder (feat/vllm-decoder: FP16 mirrors for A_log + generation-config fix), spec
# hinputs/vllm35.json (original-ES Countdown, N=30, 200 prompts, 512 tokens, 2 generations).
# Coordinator on the CPU of the 5070 Ti machine (a GPU coordinator needs another 8.4 GB beside the worker's vLLM).
# Worker w5070: vLLM 0.85 memory, context 1024, 64 sequences. Worker w3060 (Thảo, WSL2): 0.90, 1024, 32.
# Optional fault: kill w3060 KILL_AT_S seconds after the coordinator is ready, start it again at RESTART_AT_S.
# Samplers: GPU memory/utilization and RAM every 5 s on both machines.
set -u
EXP=~/heteroes-experiments/vllm-reward-noise-20261209
SRC=~/projects/heteroes-vllm/runtime/src
PY=$EXP/venv032/bin/python
REMOTE=thao_nguyen@100.92.20.58
name=$1; mode=$2; kill_at=${3:-}; restart_at=${4:-}
RUN=$EXP/hruns/$name
mkdir "$RUN" || exit 1
umask 077
"$PY" -c 'import secrets; print(secrets.token_urlsafe(32), end="")' > "$RUN/token"
export HETEROES_TOKEN=$(cat "$RUN/token") HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=$SRC
ids=w5070; [ "$mode" = both ] && ids=w5070,w3060
(while true; do echo "$(date +%s) $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits | tr -d ' ') $(free -m | awk '/Mem:/{print $3}')"; sleep 5; done) > "$RUN/sampler-5070.txt" &
sampler=$!
remote_worker() {
    ssh -o BatchMode=yes $REMOTE "tmux new-session -d -s hrun-$name 'cd ~/vllm-probe-20261209 && HETEROES_TOKEN=\$(cat hruns/token) HETEROES_VLLM_GPU_MEMORY=0.90 HETEROES_VLLM_MAX_MODEL_LEN=1024 HETEROES_VLLM_MAX_NUM_SEQS=32 HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=heteroes-src-q35 LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/lib/wsl/drivers/nv_dispi.inf_amd64_feedb8c0271ca811 venv032/bin/python -m heteroes.v3 worker --coordinator $url --model-path pinned-model-q35 --worker-id w3060 --out hruns/$name$1 --device cuda --recipe-hash $hash >> hruns/$name.log 2>&1'"
}
start=$(date +%s.%N)
"$PY" -m heteroes.v3 serve "$EXP/hinputs/vllm35.json" --out "$RUN/coordinator" --host 100.110.165.40 --port 8791 --device cpu \
    --worker-ids "$ids" > "$RUN/coordinator.log" 2>&1 &
coord=$!
for i in $(seq 1200); do [ -f "$RUN/coordinator/server.json" ] && break; kill -0 $coord 2>/dev/null || { echo "coordinator died"; kill $sampler; exit 1; }; sleep 1; done
url=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["url"])' "$RUN/coordinator/server.json")
hash=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["recipeHash"])' "$RUN/coordinator/server.json")
ready=$(date +%s)
echo "== $(date +%T) coordinator ready $url recipe ${hash:0:12} (startup $(echo "$ready - $start" | bc) s)"
HETEROES_VLLM_GPU_MEMORY=0.85 HETEROES_VLLM_MAX_MODEL_LEN=1024 HETEROES_VLLM_MAX_NUM_SEQS=64 \
    "$PY" -m heteroes.v3 worker --coordinator "$url" --model-path "$EXP/hinputs/pinned-model-q35" --worker-id w5070 \
    --out "$RUN/w5070" --device cuda --recipe-hash "$hash" > "$RUN/w5070.log" 2>&1 &
if [ "$mode" = both ]; then
    ssh -o BatchMode=yes $REMOTE 'umask 077; mkdir -p ~/vllm-probe-20261209/hruns; cat > ~/vllm-probe-20261209/hruns/token' < "$RUN/token"
    ssh -o BatchMode=yes $REMOTE "tmux new-session -d -s samp-$name 'while true; do echo \"\$(date +%s) \$(/usr/lib/wsl/lib/nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits | tr -d \" \") \$(free -m | awk \"/Mem:/{print \\\$3}\")\"; sleep 5; done > ~/vllm-probe-20261209/hruns/$name-sampler-3060.txt'"
    remote_worker ""
    if [ -n "$kill_at" ]; then
        (
            sleep $(( ready + kill_at - $(date +%s) ))
            echo "$(date +%s) KILL w3060" >> "$RUN/fault.txt"
            ssh -o BatchMode=yes $REMOTE "tmux kill-session -t hrun-$name"
            sleep $(( restart_at - kill_at ))
            echo "$(date +%s) RESTART w3060" >> "$RUN/fault.txt"
            remote_worker "-restart"
        ) &
    fi
fi
wait $coord; code=$?
end=$(date +%s.%N)
echo "== $(date +%T) coordinator exit $code wall $(echo "$end - $start" | bc) s"
sleep 30
kill $sampler
if [ "$mode" = both ]; then
    ssh -o BatchMode=yes $REMOTE "rm -f ~/vllm-probe-20261209/hruns/token; tmux kill-session -t hrun-$name 2>/dev/null; tmux kill-session -t samp-$name 2>/dev/null; tail -n 3 ~/vllm-probe-20261209/hruns/$name.log"
    scp -q -o BatchMode=yes "$REMOTE:vllm-probe-20261209/hruns/$name.log" "$REMOTE:vllm-probe-20261209/hruns/$name-sampler-3060.txt" "$RUN/" 2>/dev/null
fi
rm -f "$RUN/token"
echo "== RUN-DONE $name"
