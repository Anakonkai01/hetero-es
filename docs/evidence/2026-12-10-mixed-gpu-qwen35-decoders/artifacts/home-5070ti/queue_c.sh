#!/bin/bash
# C: HeteroES with the vLLM decoder on 5070 Ti + 3060, 15 generations, run twice; then the divergence per generation.
cd "$(dirname "$0")"
H=$PWD/hinputs
run() { echo "== $(date +%T) start $2 ($3)"; ./two_machine_run.sh "$H/$1" "$2" "$3" > "hruns-$2.log" 2>&1; echo "== $(date +%T) end $2: $(grep 'coordinator exit' hruns-$2.log)"; }
run vllm15.json vllm15-a both
run vllm15.json vllm15-b both
PYTHONPATH=$HOME/projects/heteroes-vllm/runtime/src $HOME/miniforge3/envs/heteroes-match/bin/python divergence_replay.py \
    hinputs/pinned-model hruns/vllm15-a hruns/vllm15-b divergence-vllm15-a-vs-b.json > divergence-vllm15.log 2>&1
echo "== $(date +%T) divergence exit $?"
echo "== $(date +%T) QC-DONE"
