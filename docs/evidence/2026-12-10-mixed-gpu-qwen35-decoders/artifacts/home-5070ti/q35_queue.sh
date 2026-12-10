#!/bin/bash
# 10/12 Qwen3.5-4B ES runs, one after another: R1 5070 Ti alone, R2/R3 5070 Ti + 3060 (rerun), R4 fault.
cd ~/heteroes-experiments/vllm-reward-noise-20261209
for job in "q35-local-a local" "q35-a both" "q35-b both" "q35-fault both 600 780"; do
    set -- $job
    echo "== $(date +%T) start $1"; ./q35_run.sh "$@" > "hruns-$1.log" 2>&1; echo "== $(date +%T) end $1 exit $?"
done
echo "== $(date +%T) Q35-QUEUE-DONE"
