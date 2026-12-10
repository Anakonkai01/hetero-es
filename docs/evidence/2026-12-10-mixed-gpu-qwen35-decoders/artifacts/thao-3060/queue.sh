#!/bin/bash
# Usage: queue.sh <machine-tag> [repeat]   (runs from this folder; PYTHON, extra env set by the caller)
set -u
cd "$(dirname "$0")"
TAG=$1; REPEAT=${2:-}
run() { local name=$1; shift; echo "== $(date +%T) start $name"; $PYTHON probe_vllm_rewards.py --out "$name.json.gz" "$@" > "$name.log" 2>&1; echo "== $(date +%T) end $name exit $?"; }
run v1-base-$TAG --task heteroes
run v1-g89-$TAG --task heteroes --model $PWD/ckpt/vllm-model-g89
run v1-seg04-$TAG --task heteroes --model $PWD/ckpt/vllm-model-segment-04
[ -n "$REPEAT" ] && run v1-seg04-$TAG-b --task heteroes --model $PWD/ckpt/vllm-model-segment-04
run v2-seg04-$TAG --task heteroes --model $PWD/ckpt/vllm-model-segment-04 --generations 5 --save-weights v2-seg04-$TAG.pt
[ -n "$REPEAT" ] && run v2-seg04-$TAG-b --task heteroes --model $PWD/ckpt/vllm-model-segment-04 --generations 5 --save-weights v2-seg04-$TAG-b.pt
echo "== $(date +%T) QUEUE-DONE"
