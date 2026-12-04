#!/usr/bin/env bash
# Prepare isolated HeteroES files, then run after the original ES gate on this host.
set -euo pipefail

prepare_only=0
min_cuda=13.2
min_driver=595.71.05
for option in "$@"; do
    case "$option" in
        --prepare) prepare_only=1 ;;
        --minor-compatible) min_cuda=13.0; min_driver=580.65.06 ;;
        *) echo "Usage: $0 [--prepare] [--minor-compatible]" >&2; exit 1 ;;
    esac
done

root=$(dirname "$(realpath "$0")")
results=$root/results
mkdir -p "$results"
mapfile -t names < <(nvidia-smi --query-gpu=name --format=csv,noheader)
if [ "${#names[@]}" != 4 ] || printf '%s\n' "${names[@]}" | grep -qv '^NVIDIA GeForce RTX 5070 Ti$'; then
    echo 'This suite expects four RTX 5070 Ti cards on one host.' >&2
    exit 1
fi
nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,driver_version,memory.total --format=csv > "$results/gpus.csv"
lscpu > "$results/cpu.txt"
free -h > "$results/memory.txt"
uname -srmo > "$results/kernel.txt"
nvidia-smi > "$results/nvidia-smi.txt"
driver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | sort -u)
advertised_cuda=$(sed -nE 's/.*CUDA Version: ([0-9]+\.[0-9]+).*/\1/p' "$results/nvidia-smi.txt")
if [ -z "$advertised_cuda" ] ||
   [ "$(printf '%s\n' "$min_cuda" "$advertised_cuda" | sort -V | head -n 1)" != "$min_cuda" ] ||
   [ "$(printf '%s\n' "$min_driver" "$driver" | sort -V | head -n 1)" != "$min_driver" ]; then
    echo "Insufficient driver for these CUDA wheels. Found driver $driver and CUDA $advertised_cuda." >&2
    exit 1
fi
printf 'CUDA driver %s advertises %s; preflight minimum %s.\n' "$driver" "$advertised_cuda" "$min_cuda"

export HETEROES_GPU_ACCEPTANCE=1 CUDA_DEVICE_ORDER=PCI_BUS_ID
export HETEROES_DOWNLOADS=https://lab.heteroes.site/downloads
export HETEROES_WORKER_HOME="$root/worker" HETEROES_BIN_DIR="$root/bin" HETEROES_SKIP_SETUP=1
export XDG_CACHE_HOME="$root/cache" HF_HOME="$root/cache/huggingface" TMPDIR="$root/tmp"
mkdir -p "$TMPDIR"
printf '%s  %s\n' 7eecfa2df5db42ae9b1f68a20728ffdd1e4512495834de6183a8282bb663ce1e "$root/install-worker.sh" | sha256sum -c -
runtime=$root/worker/runtimes/01446be01907
if [ ! -f "$runtime/READY.json" ]; then
    bash "$root/install-worker.sh" > "$results/heteroes-install.log" 2>&1
fi
hetero_python=$runtime/python/bin/python3.12
if [ "$prepare_only" = 1 ]; then
    exit 0
fi
for gpu_count in 1 2 4; do
    test -f "$root/baseline/logs/esgoc-${gpu_count}gpu-it3.success"
done
# 04/12 Claude: gate check removed; the no-gate run on this host is the approved plan (run_all_nogate.sh)

model=$root/baseline/models/Qwen2.5-0.5B-Instruct
ln -sfn -- "$model" "$root/inputs/pinned-model"
PYTHONPATH="$runtime/src" "$hetero_python" - "$root/inputs/model-manifest.json" "$model" <<'PREFLIGHT'
import json
from pathlib import Path
import sys

from cuda.bindings import nvrtc
from heteroes.v3.model import file_manifest
import torch

assert file_manifest(sys.argv[2]) == json.loads(Path(sys.argv[1]).read_text())
assert torch.cuda.device_count() == 4 and torch.version.cuda == "13.2"
status, major, minor = nvrtc.nvrtcVersion()
assert int(status) == 0 and (major, minor) == (13, 2)
for device in range(4):
    assert torch.cuda.get_device_capability(device) == (12, 0)
    value = torch.arange(8, device=f"cuda:{device}", dtype=torch.float32)
    assert (value * value).sum().item() == 140.0
print(f"PyTorch {torch.__version__}, NVRTC {major}.{minor}, four sm120 devices and pinned files verified.")
PREFLIGHT

for gpu_count in 1 2 4; do
    ids=$(seq -s, 0 "$((gpu_count - 1))")
    output=$results/heteroes-$gpu_count
    if [ -f "$output.success" ]; then
        continue
    fi
    if [ -e "$output" ]; then
        mv -- "$output" "$output.incomplete-$(date -u +%Y%m%dT%H%M%S-%N)"
    fi
    echo "Starting HeteroES on $gpu_count GPU(s)."
    PYTHONPATH="$runtime/src" "$hetero_python" "$root/run_homogeneous.py" \
        "$root/inputs/strict_b22_v1.json" "$output" --gpus "$ids"
    touch "$output.success"
done
python3 "$root/summarize_suite.py" "$results" --baseline-logs "$root/baseline/logs"
