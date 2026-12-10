#!/bin/bash
# Usage: queue_v3.sh <machine-tag> [repeat]; needs PY011 (vLLM 0.11.0) and PY032 (vLLM 0.32.0); waits for queue.sh
set -u
cd "$(dirname "$0")"
TAG=$1; REPEAT=${2:-}
until grep -q QUEUE-DONE queue-$TAG.log 2>/dev/null; do sleep 20; done
run() { local name=$1 py=$2; shift 2; echo "== $(date +%T) start $name"; $py probe_v3.py --out "$name.json.gz" "$@" > "$name.log" 2>&1; echo "== $(date +%T) end $name exit $?"; }
run v3-bf16-esgoc-$TAG "$PY011" --task esgoc --dtype bfloat16
export VLLM_BATCH_INVARIANT=1 VLLM_USE_FLASHINFER_SAMPLER=0
run v3-bi-seg04-$TAG "$PY032" --task heteroes --model $PWD/ckpt/vllm-model-segment-04
[ -n "$REPEAT" ] && run v3-bi-seg04-$TAG-b "$PY032" --task heteroes --model $PWD/ckpt/vllm-model-segment-04
echo "== $(date +%T) QUEUE3-DONE"
