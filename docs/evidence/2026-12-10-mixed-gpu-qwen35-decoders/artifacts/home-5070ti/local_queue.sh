#!/bin/bash
# On the RTX 5070 Ti, after C: A smoke + A (0.5B), M1, M2; then B (needs the 3060 free: after Thảo's A); then A on 1.5B.
cd "$(dirname "$0")"
export HF_HOME=$HOME/.cache/huggingface HFHUB=$HOME/.cache/huggingface/hub PY011=$HOME/heteroes-experiments/esgoc-20261203/venv/bin/python PY032=$PWD/venv032/bin/python SRC=$HOME/projects/heteroes-vllm/runtime/src TAG=5070ti
source multi_common.sh
REMOTE=thao_nguyen@100.92.20.58
until grep -q QC-DONE queue_c.log; do sleep 15; done
timeout 60 ssh -o BatchMode=yes $REMOTE 'echo QC-DONE > ~/vllm-probe-20261209/qc-flag'
run_a a-smoke-$TAG --limit 1
run_a a-$TAG
run_m1
run_m2
until timeout 60 ssh -o BatchMode=yes $REMOTE 'grep -q A-DONE ~/vllm-probe-20261209/thao-queue.log'; do sleep 30; done
step B; (cd $HOME/heteroes-experiments/esgoc-mixed-20261209 && ESGOC_SRC=src-timed ./esgoc_mixed.sh mixed-timed 1); done_ B $?
timeout 60 ssh -o BatchMode=yes $REMOTE 'touch ~/vllm-probe-20261209/b-done-flag'
run_a a15-$TAG $A15
echo "== $(date +%T) LOCAL-QUEUE-DONE"
