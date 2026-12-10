#!/bin/bash
# Ray 2-node preflight without the local GPU: head here (0 GPUs advertised), the 3060 joins, a task on the 3060 imports
# es_at_scale + vLLM and reads its GPU. Stops both Ray nodes at the end.
W=~/heteroes-experiments/esgoc-mixed-20261209; cd $W; mkdir -p logs
RAY=~/heteroes-experiments/esgoc-20261203/venv/bin/ray; PY=~/heteroes-experiments/esgoc-20261203/venv/bin/python
REMOTE=thao_nguyen@100.92.20.58; HEAD=100.110.165.40; PORT=6390
TOK=$W/logs/preflight.raytoken; RTOK=\$HOME/vllm-probe-20261209/ray-token
(umask 077; $PY -c 'import secrets; print(secrets.token_hex(32), end="")' > $TOK)
timeout 60 ssh -o BatchMode=yes $REMOTE "umask 077; cat > ~/vllm-probe-20261209/ray-token" < $TOK || exit 1
export RAY_AUTH_MODE=token RAY_AUTH_TOKEN_PATH=$TOK
$RAY start --head --node-ip-address=$HEAD --port=$PORT --num-gpus=0 --num-cpus=2 --disable-usage-stats --include-dashboard=false > logs/preflight-head.log 2>&1 || { tail -n 5 logs/preflight-head.log; exit 1; }
timeout 120 ssh -o BatchMode=yes $REMOTE "cd ~/vllm-probe-20261209 && env HF_HOME=\$HOME/vllm-probe-20261209/hf PYTHONPATH=\$HOME/vllm-probe-20261209/esgoc-src LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/lib/wsl/drivers/nv_dispi.inf_amd64_feedb8c0271ca811 HF_HUB_OFFLINE=1 RAY_AUTH_MODE=token RAY_AUTH_TOKEN_PATH=$RTOK venv-esgoc/bin/ray start --address=$HEAD:$PORT --node-ip-address=100.92.20.58 --num-gpus=1 --num-cpus=8 --disable-usage-stats" > logs/preflight-3060.log 2>&1 || tail -n 5 logs/preflight-3060.log
$PY - <<'PY'
import ray
ray.init(address="100.110.165.40:6390")
print("nodes", [(n["NodeManagerAddress"], n["Resources"].get("GPU", 0)) for n in ray.nodes() if n["Alive"]])
@ray.remote(num_gpus=1)
def probe():
    import os, socket, torch, vllm, es_at_scale.utils.worker_extension as w, sys
    from huggingface_hub import snapshot_download
    path = snapshot_download("Qwen/Qwen2.5-0.5B-Instruct", local_files_only=True)
    return socket.gethostname(), torch.cuda.get_device_name(0), vllm.__version__, sys.version.split()[0], path[-60:], os.environ.get("CUDA_VISIBLE_DEVICES")
print(ray.get(probe.remote(), timeout=300))
PY
timeout 60 ssh -o BatchMode=yes $REMOTE "RAY_AUTH_MODE=token RAY_AUTH_TOKEN_PATH=$RTOK ~/vllm-probe-20261209/venv-esgoc/bin/ray stop --force; rm -f ~/vllm-probe-20261209/ray-token" > /dev/null 2>&1
$RAY stop --force > /dev/null 2>&1
rm -f $TOK
echo PREFLIGHT-END
