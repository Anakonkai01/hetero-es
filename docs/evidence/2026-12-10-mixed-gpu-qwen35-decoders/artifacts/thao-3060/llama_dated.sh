#!/bin/bash
# After this machine's S-v2 queue: Llama-3.2-1B under strict_generic 2a7e75b9 (generic/, as on 09/12) with the chat
# template's date pinned to "09 Dec 2026", the date of the 5070 Ti and 4070 Ti runs. usage: llama_dated.sh TAG PY HFHUB
cd "$(dirname "$0")"
TAG=$1 PY=$2 HFHUB=$3
until grep -q SG2-DONE "sg2-$TAG.log" 2>/dev/null; do sleep 20; done
p="$HFHUB/models--unsloth--Llama-3.2-1B-Instruct/snapshots/5a8abab4a5d6f164389b1079fb721cfab8d7126c"
echo "== $(date +%T) start sg-dated-Llama-$TAG"
HETEROES_GPU_ACCEPTANCE=1 HF_HUB_OFFLINE=1 PYTHONPATH=generic/src timeout 2400 $PY generic/probe_strict_generic_dated.py \
    --model "$p" --device cuda --steps 32 --date-string "09 Dec 2026" --out "sg-dated-Llama-3.2-1B-Instruct-$TAG.json" \
    > "sg-dated-Llama-3.2-1B-Instruct-$TAG.log" 2>&1
echo "== $(date +%T) end sg-dated-Llama-$TAG exit $?"
