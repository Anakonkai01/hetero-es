#!/bin/bash
# usage: esgoc_mixed.sh NAME [ITERATIONS]
# Original ES (github.com/VsonicV/es-at-scale @ 574a9d13, train.py defaults: Countdown, Qwen2.5-0.5B-Instruct, N=30,
# sigma 1e-3, alpha 5e-4, batch 200, 512 tokens, BF16, vLLM 0.11.0) on a 2-node Ray cluster over Tailscale:
#   node 1 = this machine, RTX 5070 Ti, Ray head, engine 0 (it computes the update and broadcasts the weights);
#   node 2 = Thảo's machine, RTX 3060 (WSL2), joins after engine 0's placement group is on the head.
# The ONLY code change (src/es_at_scale/trainer/es_trainer.py, 2 lines): the Ray address and the NCCL master address
# come from ESGOC_RAY_ADDRESS / ESGOC_MASTER_ADDRESS instead of "local" / the default-route IP.
set -u
W=~/heteroes-experiments/esgoc-mixed-20261209; cd $W; mkdir -p logs runs
name=$1; iters=${2:-3}
RAY=~/heteroes-experiments/esgoc-20261203/venv/bin/ray
PY=~/heteroes-experiments/esgoc-20261203/venv/bin/python
REMOTE=thao_nguyen@100.92.20.58
HEAD=100.110.165.40; PORT=6390
NET="NCCL_SOCKET_IFNAME=tailscale0 GLOO_SOCKET_IFNAME=tailscale0 NCCL_IB_DISABLE=1 NCCL_DEBUG=INFO RAY_DEDUP_LOGS=0 HF_HUB_OFFLINE=1"
cleanup() {
    timeout 60 ssh -o BatchMode=yes $REMOTE "RAY_AUTH_MODE=token RAY_AUTH_TOKEN_PATH=$RTOK ~/vllm-probe-20261209/venv-esgoc/bin/ray stop --force; rm -f ~/vllm-probe-20261209/ray-token" > logs/$name.ray-stop-3060.log 2>&1
    $RAY stop --force > logs/$name.ray-stop-local.log 2>&1
    rm -f $TOK
}
trap cleanup EXIT
TOK=$W/logs/$name.raytoken; RTOK=\$HOME/vllm-probe-20261209/ray-token
(umask 077; $PY -c 'import secrets; print(secrets.token_hex(32), end="")' > $TOK)
timeout 60 ssh -o BatchMode=yes $REMOTE "umask 077; cat > ~/vllm-probe-20261209/ray-token" < $TOK || exit 1
export RAY_AUTH_MODE=token RAY_AUTH_TOKEN_PATH=$TOK
env $NET VLLM_HOST_IP=$HEAD CUDA_VISIBLE_DEVICES=0 $RAY start --head --node-ip-address=$HEAD --port=$PORT --num-gpus=1 \
    --num-cpus=8 --disable-usage-stats --include-dashboard=false > logs/$name.ray-head.log 2>&1 || exit 1
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv,noheader -lms 1000 > logs/$name.vram.csv &
sampler=$!
(
    # join once engine 0's placement group holds the head's GPU, so that engine 0 (update + broadcast) is the 5070 Ti
    for i in $(seq 300); do $RAY status --address=$HEAD:$PORT 2>/dev/null | grep -q "of 1.0 reserved in placement groups" && break; sleep 1; done
    $RAY status --address=$HEAD:$PORT > logs/$name.ray-status-before-join.txt 2>&1
    timeout 120 ssh -o BatchMode=yes $REMOTE "cd ~/vllm-probe-20261209 && env $NET VLLM_HOST_IP=100.92.20.58 \
        HF_HOME=\$HOME/vllm-probe-20261209/hf PYTHONPATH=\$HOME/vllm-probe-20261209/esgoc-src \
        LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/lib/wsl/drivers/nv_dispi.inf_amd64_feedb8c0271ca811 \
        RAY_AUTH_MODE=token RAY_AUTH_TOKEN_PATH=$RTOK venv-esgoc/bin/ray start --address=$HEAD:$PORT --node-ip-address=100.92.20.58 --num-gpus=1 --num-cpus=8 \
        --disable-usage-stats" > logs/$name.ray-3060.log 2>&1
) &
start=$(date +%s.%N)
cd ${ESGOC_SRC:-src}
env $NET VLLM_HOST_IP=$HEAD ESGOC_RAY_ADDRESS=$HEAD:$PORT ESGOC_MASTER_ADDRESS=$HEAD $PY -m es_at_scale.train \
    --task countdown --model-name Qwen/Qwen2.5-0.5B-Instruct --n-vllm-engines 2 --use-gpus 0 --n-iterations $iters \
    --eval-dataset /nonexistent --logging none --output-directory ../runs/$name/ > ../logs/$name.log 2>&1
code=$?
cd ..
end=$(date +%s.%N)
kill $sampler
echo "exit=$code wall=$(echo "$end - $start" | bc) s" | tee logs/$name.summary
grep "finished in" logs/$name.log | tee -a logs/$name.summary
