#!/bin/bash
# On the rented RTX 4070 Ti: A (0.5B, 120 seeds), A on Qwen2.5-1.5B (60 seeds), M1 (weight layer, 6 models), M2 (vLLM decoder, 6 models).
cd /root/hx/work
export HF_HOME=/root/hx/hf HFHUB=/root/hx/hf/hub PY011=/root/hx/venv011/bin/python PY032=/root/hx/venv032/bin/python SRC=/root/hx/work/heteroes-src TAG=4070ti
until grep -q VAST-SETUP-DONE /root/hx/setup.log; do sleep 10; done
source multi_common.sh
run_a a-$TAG
run_a a15-$TAG $A15
run_m1
run_m2
echo "== $(date +%T) VAST-QUEUE-DONE"
