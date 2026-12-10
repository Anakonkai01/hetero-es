#!/bin/bash
# 10/12 on the RTX 3060 (Thảo): S (strict_generic 2a7e75b9, same generic/ as the 5070 Ti and 4070 Ti runs) on the 4 models
# that fit in 12 GB, then M1 (weight layer, 6 models). Ampere data point for S and M1.
cd ~/vllm-probe-20261209
export HF_HOME=$HOME/vllm-probe-20261209/hf HFHUB=$HOME/vllm-probe-20261209/hf/hub PY011=$PWD/venv/bin/python PY032=$PWD/venv032/bin/python SRC=$PWD/heteroes-src TAG=3060
export LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/lib/wsl/drivers/nv_dispi.inf_amd64_feedb8c0271ca811
source multi_common.sh
grep -v -E "Qwen3.5-4B|Qwen2.5-1.5B" models.txt | while read -r repo rev; do
    p="$HFHUB/models--${repo//\//--}/snapshots/$rev"; short=${repo##*/}
    step "sg-$short-$TAG"
    HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=generic/src timeout 2400 $PY032 generic/probe_strict_generic.py \
        --model "$p" --device cuda --steps 32 --out "sg-$short-$TAG.json" > "sg-$short-$TAG.log" 2>&1
    done_ "sg-$short-$TAG" $?
done
run_m1
echo "== $(date +%T) THAO-Q2-DONE"
