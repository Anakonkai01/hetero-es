#!/bin/bash
# Rerun of v3-bf16-esgoc-5070ti: the first attempt failed at vLLM's memory profiling because another process (my own GPU
# test) released GPU memory during it. Waits for queue_v4.sh.
set -u
cd "$(dirname "$0")"
until grep -q QUEUE4-DONE queue4-5070ti.log 2>/dev/null; do sleep 20; done
echo "== $(date +%T) start v3-bf16-esgoc-5070ti"; $PY011 probe_v3.py --out v3-bf16-esgoc-5070ti.json.gz --task esgoc --dtype bfloat16 > v3-bf16-esgoc-5070ti.log 2>&1; echo "== $(date +%T) end v3-bf16-esgoc-5070ti exit $?"
echo "== $(date +%T) QUEUE5-DONE"
