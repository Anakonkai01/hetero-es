#!/bin/bash
# Tonight until ~20:30 (owner): after the running A on 1.5B, S (strict_generic, 5 models) then M1; then results home and destroy.
cd /root/hx/work
export HF_HOME=/root/hx/hf HFHUB=/root/hx/hf/hub PY011=/root/hx/venv011/bin/python PY032=/root/hx/venv032/bin/python SRC=/root/hx/work/heteroes-src TAG=4070ti
source multi_common.sh
while kill -0 "$1" 2>/dev/null; do sleep 5; done
echo "== $(date +%T) end a15-$TAG (process $1 gone)"
grep -v "Qwen3.5-4B" models.txt | while read -r repo rev; do
    p="$HFHUB/models--${repo//\//--}/snapshots/$rev"; short=${repo##*/}; step "sg-$short-$TAG"
    HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=generic/src timeout 1800 $PY032 generic/probe_strict_generic.py \
        --model "$p" --device cuda --steps 32 --out "sg-$short-$TAG.json" > "sg-$short-$TAG.log" 2>&1; done_ "sg-$short-$TAG" $?
done
run_m1
echo "== $(date +%T) VAST-QUEUE-DONE"
