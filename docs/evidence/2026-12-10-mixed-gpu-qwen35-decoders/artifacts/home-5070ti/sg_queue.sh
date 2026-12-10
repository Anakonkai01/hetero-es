#!/bin/bash
# S: strict_generic (branch spike/strict-generic b34a52cd) greedy decoding, 4 prompts x 32 steps, on 5 models; tokens and
# the SHA-256 of every step's full float32 logits, to compare GPUs bit for bit. Runs after this machine's main queue.
# usage: sg_queue.sh TAG PY HFHUB WAIT_LOG WAIT_PATTERN
cd "$(dirname "$0")"
TAG=$1 PY=$2 HFHUB=$3
until grep -q "$5" "$4" 2>/dev/null; do sleep 20; done
grep -v "Qwen3.5-4B" models.txt | while read -r repo rev; do
    p="$HFHUB/models--${repo//\//--}/snapshots/$rev"; short=${repo##*/}
    echo "== $(date +%T) start sg-$short-$TAG"
    HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=generic/src timeout 1800 $PY generic/probe_strict_generic.py \
        --model "$p" --device cuda --steps 32 --out "sg-$short-$TAG.json" > "sg-$short-$TAG.log" 2>&1
    echo "== $(date +%T) end sg-$short-$TAG exit $?"
done
echo "== $(date +%T) SG-DONE"
