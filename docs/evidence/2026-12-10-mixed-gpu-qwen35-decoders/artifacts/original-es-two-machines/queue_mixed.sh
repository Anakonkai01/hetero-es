#!/bin/bash
# After the HeteroES queue: original ES on 5070 Ti + 3060 (Ray over Tailscale), 3 iterations.
cd "$(dirname "$0")"
until grep -q HQUEUE-DONE ~/heteroes-experiments/vllm-reward-noise-20261209/hqueue.log 2>/dev/null; do sleep 20; done
sleep 20
echo "== $(date +%T) start mixed-a"; ./esgoc_mixed.sh mixed-a 3; echo "== $(date +%T) end mixed-a exit $?"
echo "== $(date +%T) QMIXED-DONE"
