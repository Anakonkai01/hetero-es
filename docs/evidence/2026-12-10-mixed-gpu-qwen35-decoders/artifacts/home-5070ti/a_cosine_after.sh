#!/bin/bash
# Optional item 4 (10/12): weight-space cosine of the original-ES updates, 5070 Ti vs 3060 populations of experiment A.
cd "$(dirname "$0")"
until grep -q "end sg-dated-Llama" llama-dated-5070ti.log 2>/dev/null; do sleep 20; done
echo "== $(date +%T) start a-cosine"
HF_HUB_OFFLINE=1 timeout 3600 $HOME/heteroes-experiments/esgoc-20261203/venv/bin/python a_cosine.py a-analysis-5070ti-vs-3060.json a-cosine-5070ti-vs-3060.json > a-cosine-5070ti-vs-3060.log 2>&1
echo "== $(date +%T) end a-cosine exit $?"
