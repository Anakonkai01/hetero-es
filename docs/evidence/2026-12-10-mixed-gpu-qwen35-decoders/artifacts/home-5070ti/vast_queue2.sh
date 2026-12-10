#!/bin/bash
# Replaces vast_queue.sh (owner: drop what is long and not needed): after the running A (0.5B), A on Qwen2.5-1.5B with
# 30 seeds and M1; no M2 here (the decoder check depends on the model, not the GPU; it runs on the 5070 Ti).
cd /root/hx/work
export HF_HOME=/root/hx/hf HFHUB=/root/hx/hf/hub PY011=/root/hx/venv011/bin/python PY032=/root/hx/venv032/bin/python SRC=/root/hx/work/heteroes-src TAG=4070ti
source multi_common.sh
while kill -0 "$1" 2>/dev/null; do sleep 10; done
echo "== $(date +%T) end a-$TAG (process $1 gone; $(ls -la a-$TAG.json.gz 2>&1 | awk '{print $5}') bytes)"
run_a a15-$TAG $A15
run_m1
echo "== $(date +%T) VAST-QUEUE-DONE"
