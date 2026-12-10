#!/bin/bash
# HeteroES real runs, one after the other: (1) vLLM decoder on both GPUs again, (2) vLLM decoder on the 5070 Ti alone
# twice, (3) strict decoder on both GPUs. Same spec as vllm-a otherwise.
cd "$(dirname "$0")"
H=$PWD/hinputs
run() { echo "== $(date +%T) start $2 ($3)"; ./two_machine_run.sh "$H/$1" "$2" "$3" > "hruns-$2.log" 2>&1; echo "== $(date +%T) end $2: $(grep 'coordinator exit' hruns-$2.log)"; }
run vllm.json vllm-b both
run vllm.json vllm-local-a local
run vllm.json vllm-local-b local
run strict.json strict-a both
echo "== $(date +%T) HQUEUE-DONE"
