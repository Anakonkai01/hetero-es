#!/bin/bash
# 20:00-20:32 (owner stops at 20:30): A on Qwen2.5-1.5B, 30 seeds, on the idle 5070 Ti, to pair with a15-4070ti.
cd "$(dirname "$0")"
export HF_HOME=$HOME/.cache/huggingface HFHUB=$HOME/.cache/huggingface/hub PY011=$HOME/heteroes-experiments/esgoc-20261203/venv/bin/python TAG=5070ti
source multi_common.sh
step a15-$TAG
VLLM_ENABLE_V1_MULTIPROCESSING=0 HF_HUB_OFFLINE=1 timeout --signal=INT $(( $(date -d 20:32 +%s) - $(date +%s) )) $PY011 probe_a.py --out a15-$TAG.json.gz $A15 > a15-$TAG.log 2>&1
done_ a15-$TAG $?
