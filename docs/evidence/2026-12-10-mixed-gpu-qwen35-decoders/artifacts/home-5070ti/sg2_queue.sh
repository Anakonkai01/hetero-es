#!/bin/bash
# S-v2 (10/12): strict_generic v2 (spike/strict-generic 35664572, copy in generic-v2/) on 4 LayerNorm+GELU/ReLU models
# (GPT-2, Pythia-160M, OPT-125M, Phi-1.5), 4 prompts x 32 greedy steps, then the self-made models (GeluLN now has
# recipes). Tokens + SHA-256 of every step's float32 logits, to compare devices bit for bit.
# usage: sg2_queue.sh TAG PY HFHUB DEVICE
cd "$(dirname "$0")"
TAG=$1 PY=$2 HFHUB=$3 DEVICE=$4
while read -r repo rev; do
    p="$HFHUB/models--${repo//\//--}/snapshots/$rev"; short=${repo##*/}
    echo "== $(date +%T) start sg2-$short-$TAG"
    HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=generic-v2/src timeout 7200 $PY generic-v2/probe_strict_generic.py \
        --model "$p" --device $DEVICE --steps 32 --out "sg2-$short-$TAG.json" > "sg2-$short-$TAG.log" 2>&1
    echo "== $(date +%T) end sg2-$short-$TAG exit $?"
done < models-v2.txt
echo "== $(date +%T) start custom-v2-$TAG"
PYTHONPATH=generic-v2/src timeout 1800 $PY custom_probe.py run custom-weights.pt custom-v2-$TAG.json $DEVICE > custom-v2-$TAG.log 2>&1
echo "== $(date +%T) end custom-v2-$TAG exit $?"
echo "== $(date +%T) SG2-DONE"
