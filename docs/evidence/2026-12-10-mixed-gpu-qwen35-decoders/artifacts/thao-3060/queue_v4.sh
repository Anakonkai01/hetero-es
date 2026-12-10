#!/bin/bash
# Usage: queue_v4.sh <machine-tag> [repeat]; needs PY011 (vLLM 0.11.0); waits for queue_v3.sh.
# The original ES runs vLLM with VLLM_ENABLE_V1_MULTIPROCESSING=0 (engine in the same process, all requests added before
# the first step). queue.sh/queue_v3.sh ran with the default (engine core in a separate process). Same probes, that setting only.
set -u
cd "$(dirname "$0")"
TAG=$1; REPEAT=${2:-}
until grep -q QUEUE3-DONE queue3-$TAG.log 2>/dev/null; do sleep 20; done
export VLLM_ENABLE_V1_MULTIPROCESSING=0
run() { local name=$1; shift; echo "== $(date +%T) start $name"; $PY011 probe_v3.py --out "$name.json.gz" "$@" > "$name.log" 2>&1; echo "== $(date +%T) end $name exit $?"; }
run v4-mp0-seg04-$TAG --task heteroes --model $PWD/ckpt/vllm-model-segment-04
run v4-mp0-seg04-$TAG-b --task heteroes --model $PWD/ckpt/vllm-model-segment-04
run v4-mp0-esgoc-bf16-$TAG --task esgoc --dtype bfloat16
[ -n "$REPEAT" ] && run v4-mp0-esgoc-bf16-$TAG-b --task esgoc --dtype bfloat16
echo "== $(date +%T) QUEUE4-DONE"
