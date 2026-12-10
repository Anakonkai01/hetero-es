#!/bin/bash
# 10/12: M2 again on the five models that passed on 09/12, with the mirror code (feat/vllm-decoder), same settings (0.6).
cd "$(dirname "$0")"
HFHUB=$HOME/.cache/huggingface/hub
grep -v "Qwen3.5-4B" models.txt | while read -r repo rev; do
    short=${repo//\//--}; p="$HFHUB/models--$short/snapshots/$rev"
    echo "== $(date +%T) start m2-mirror-$short"
    PYTHONPATH=$HOME/projects/heteroes-vllm/runtime/src HF_HUB_OFFLINE=1 HF_HOME=$HOME/.cache/huggingface timeout 900 \
        venv032/bin/python m2_vllm_attach.py "$p" "m2-mirror-$short-5070ti.json" > "m2-mirror-$short-5070ti.log" 2>&1
    echo "== $(date +%T) end m2-mirror-$short exit $?"
done
echo "== $(date +%T) M2-REGRESS-DONE"
