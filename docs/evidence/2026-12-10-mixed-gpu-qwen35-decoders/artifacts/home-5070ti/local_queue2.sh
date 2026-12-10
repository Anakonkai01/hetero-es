#!/bin/bash
# Tonight until ~20:30 (owner): after the running M1, M2 and S on the 5070 Ti only. B and A on 1.5B here: tomorrow.
cd "$(dirname "$0")"
export HF_HOME=$HOME/.cache/huggingface HFHUB=$HOME/.cache/huggingface/hub PY011=$HOME/heteroes-experiments/esgoc-20261203/venv/bin/python PY032=$PWD/venv032/bin/python SRC=$HOME/projects/heteroes-vllm/runtime/src TAG=5070ti
source multi_common.sh
while kill -0 "$1" 2>/dev/null; do sleep 5; done
echo "== $(date +%T) end m1-$TAG (process $1 gone)"
run_m2
grep -v "Qwen3.5-4B" models.txt | while read -r repo rev; do
    p="$HFHUB/models--${repo//\//--}/snapshots/$rev"; short=${repo##*/}; step "sg-$short-$TAG"
    HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=generic/src timeout 1800 $PY032 generic/probe_strict_generic.py \
        --model "$p" --device cuda --steps 32 --out "sg-$short-$TAG.json" > "sg-$short-$TAG.log" 2>&1; done_ "sg-$short-$TAG" $?
done
echo "== $(date +%T) LOCAL2-DONE"
