#!/bin/bash
# On the RTX 3060 (Thảo): A (0.5B), then pause for B (the original ES over both machines, run from the 5070 Ti), then M1.
cd ~/vllm-probe-20261209
export HF_HOME=$HOME/vllm-probe-20261209/hf HFHUB=$HOME/vllm-probe-20261209/hf/hub PY011=$PWD/venv/bin/python PY032=$PWD/venv032/bin/python SRC=$PWD/heteroes-src TAG=3060
export LD_LIBRARY_PATH=/usr/lib/wsl/lib:/usr/lib/wsl/drivers/nv_dispi.inf_amd64_feedb8c0271ca811
source multi_common.sh
until grep -q QC-DONE qc-flag 2>/dev/null; do sleep 15; done
run_a a-$TAG
echo "== $(date +%T) A-DONE"
until [ -f b-done-flag ]; do sleep 15; done
run_m1
echo "== $(date +%T) THAO-QUEUE-DONE"
