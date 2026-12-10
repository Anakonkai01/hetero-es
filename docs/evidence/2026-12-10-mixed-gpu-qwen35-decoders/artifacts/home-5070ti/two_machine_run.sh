#!/bin/bash
# usage: two_machine_run.sh <spec.json> <run-name> [both|local]
# HeteroES distributed run: coordinator + worker w5070 on this machine (RTX 5070 Ti), worker w3060 on Thảo (RTX 3060,
# WSL2) over Tailscale. Code: the feat/vllm-decoder worktree; Python: venv032 (vLLM 0.32, torch 2.13) on both machines.
set -u
EXP=~/heteroes-experiments/vllm-reward-noise-20261209
SRC=~/projects/heteroes-vllm/runtime/src
PY=$EXP/venv032/bin/python
REMOTE=thao_nguyen@100.92.20.58
spec=$1; name=$2; mode=${3:-both}
RUN=$EXP/hruns/$name
mkdir -p "$RUN" || exit 1
umask 077
"$PY" -c 'import secrets; print(secrets.token_urlsafe(32), end="")' > "$RUN/token"
export HETEROES_TOKEN=$(cat "$RUN/token") HETEROES_VLLM_GPU_MEMORY=0.55 HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=$SRC
ids=w5070; [ "$mode" = both ] && ids=w5070,w3060
start=$(date +%s.%N)
"$PY" -m heteroes.v3 serve "$spec" --out "$RUN/coordinator" --host 100.110.165.40 --port 8790 --device cuda \
    --worker-ids "$ids" > "$RUN/coordinator.log" 2>&1 &
coord=$!
for i in $(seq 600); do [ -f "$RUN/coordinator/server.json" ] && break; kill -0 $coord 2>/dev/null || { echo "coordinator died"; exit 1; }; sleep 1; done
url=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["url"])' "$RUN/coordinator/server.json")
hash=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["recipeHash"])' "$RUN/coordinator/server.json")
echo "== $(date +%T) coordinator ready $url recipe ${hash:0:12}"
"$PY" -m heteroes.v3 worker --coordinator "$url" --model-path "$EXP/hinputs/pinned-model" --worker-id w5070 \
    --out "$RUN/w5070" --device cuda --recipe-hash "$hash" > "$RUN/w5070.log" 2>&1 &
if [ "$mode" = both ]; then
    ssh -o BatchMode=yes $REMOTE 'umask 077; mkdir -p ~/vllm-probe-20261209/hruns; cat > ~/vllm-probe-20261209/hruns/token' < "$RUN/token"
    ssh -o BatchMode=yes $REMOTE "tmux new-session -d -s hrun-$name 'cd ~/vllm-probe-20261209 && HETEROES_TOKEN=\$(cat hruns/token) HETEROES_VLLM_GPU_MEMORY=0.55 HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=heteroes-src LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/lib/wsl/drivers/nv_dispi.inf_amd64_feedb8c0271ca811 venv032/bin/python -m heteroes.v3 worker --coordinator $url --model-path pinned-model --worker-id w3060 --out hruns/$name --device cuda --recipe-hash $hash > hruns/$name.log 2>&1'"
fi
wait $coord; code=$?
end=$(date +%s.%N)
echo "== $(date +%T) coordinator exit $code wall $(echo "$end - $start" | bc) s"
sleep 30
[ "$mode" = both ] && ssh -o BatchMode=yes $REMOTE "rm -f ~/vllm-probe-20261209/hruns/token; tmux kill-session -t hrun-$name 2>/dev/null; tail -n 3 ~/vllm-probe-20261209/hruns/$name.log"
rm -f "$RUN/token"
echo "== RUN-DONE $name"
