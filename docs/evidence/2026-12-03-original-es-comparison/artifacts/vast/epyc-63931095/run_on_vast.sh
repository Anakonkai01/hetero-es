#!/bin/bash
# Run on the RENTED vast.ai node, inside tmux. Public code only, no credentials on the host.
# Original ES (github.com/VsonicV/es-at-scale @ 574a9d13), Countdown, Qwen2.5-0.5B-Instruct, train.py defaults
# (N=30, sigma=1e-3, alpha=sigma/2, batch 200, 512 tokens, bf16, vLLM gpu_memory_utilization 0.7):
# the same settings as the 1x RTX 5070 Ti run at home (125/105/103 s per iteration, ~/heteroes-experiments/esgoc-20261203).
# Runs 1, 2 and 4 GPUs when present. Each GPU gets one vLLM engine.
set -euo pipefail
script_dir=$(dirname "$(realpath "$0")")
W=${ESGOC_RUN_DIR:-$HOME/esgoc}
mkdir -p "$W/logs" "$W/runs"
cd "$W"
export CUDA_DEVICE_ORDER=PCI_BUS_ID
exec > >(tee -a logs/run_on_vast.log) 2>&1
echo "== start $(date -u '+%F %T') UTC"
nvidia-smi --query-gpu=index,name,memory.total,driver_version,pcie.link.gen.current,pcie.link.width.current --format=csv | tee logs/gpus.csv
nproc; free -g | head -2; df -h ~ | tail -1

command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH=$HOME/.local/bin:$PATH
[ -d src ] || git clone -q https://github.com/VsonicV/es-at-scale.git src
git -C src checkout -q --detach 574a9d134da1ffce2a8bb812019899e5c96b588a && git -C src log --oneline -1
[ -x venv/bin/python ] || uv venv -q -p 3.12 venv
t0=$(date +%s)
uv pip install -q --python venv/bin/python "vllm==0.11.0" "transformers==4.57.6" "ray[default]==2.60.1" accelerate datasets matplotlib psutil || exit 1
echo "install took $(( $(date +%s) - t0 )) s"
venv/bin/python -c "import vllm, torch, transformers, ray; print('vllm', vllm.__version__, 'torch', torch.__version__, torch.version.cuda, 'tf', transformers.__version__, 'ray', ray.__version__); print(torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0))" || exit 1
model=$(venv/bin/python - "$script_dir/inputs/model-manifest.json" <<'MANIFEST'
import hashlib
import json
from pathlib import Path
import sys
from huggingface_hub import snapshot_download

expected = json.loads(Path(sys.argv[1]).read_text())
snapshot = Path(snapshot_download(
    "Qwen/Qwen2.5-0.5B-Instruct", revision="7ae557604adf67be50417f59c2c2f167def9a775",
    allow_patterns=list(expected),
))
for name, digest in expected.items():
    with (snapshot / name).open("rb") as source:
        assert hashlib.file_digest(source, "sha256").hexdigest() == digest, name
print(snapshot)
MANIFEST
)
mkdir -p models
ln -sfn -- "$model" models/Qwen2.5-0.5B-Instruct

NG=$(nvidia-smi -L | wc -l)
for n in 1 2 4; do
  [ $n -le $NG ] || continue
  name=esgoc-${n}gpu-it3; gpus=$(seq -s, 0 $((n-1)))
  [ ! -f "logs/$name.success" ] || continue
  echo "== $name on GPUs $gpus  $(date -u '+%T')"
  nvidia-smi --query-gpu=timestamp,index,memory.used,utilization.gpu --format=csv,noheader -lms 500 > logs/$name.vram.csv &
  sampler=$!
  start=$(date +%s.%N)
  code=0
  (cd src && exec env RAY_DEDUP_LOGS=0 HF_HUB_OFFLINE=1 NCCL_DEBUG=INFO NCCL_DEBUG_SUBSYS=INIT \
     ../venv/bin/python -u -m es_at_scale.train --task countdown \
     --model-name "$W/models/Qwen2.5-0.5B-Instruct" --n-vllm-engines "$n" --use-gpus "$gpus" --seed 42 --n-iterations 2 \
     --eval-dataset /nonexistent --logging none --output-directory ../runs/$name/ > "../logs/$name.log" 2>&1) &
  trainer=$!
  rejected=0
  if [ "$n" = 1 ] && [ -n "${ESGOC_1GPU_MAX_SECONDS:-}" ]; then
    while kill -0 "$trainer" 2>/dev/null; do
      if first=$(awk '/Iteration 1 finished in/{print $(NF-1); exit}' "logs/$name.log") && [ -n "$first" ]; then
        if awk -v time="$first" -v limit="$ESGOC_1GPU_MAX_SECONDS" 'BEGIN {exit !(time > limit)}'; then
          echo "1-GPU gate exceeded $ESGOC_1GPU_MAX_SECONDS s after the first iteration: $first s"
          rejected=1
          kill -TERM "$trainer" 2>/dev/null || true
        fi
        break
      fi
      sleep 2
    done
  fi
  wait "$trainer" || code=$?

  end=$(date +%s.%N)
  kill "$sampler" || true
  wait "$sampler" 2>/dev/null || true
  rm -rf runs/$name/*/checkpoint-es_fine_tuned_iteration_* 2>/dev/null
  echo "exit=$code wall=$(awk "BEGIN{printf \"%.1f\", $end - $start}") s peakMiB=$(awk -F , '$3 + 0 > peak {peak = $3 + 0} END {print peak}' "logs/$name.vram.csv")" | tee logs/$name.summary
  if [ "$rejected" = 1 ]; then
    grep -a "Iteration 1 finished in" "logs/$name.log" | tee -a "logs/$name.summary"
    exit 42
  fi
  grep -a "finished in" "logs/$name.log" | tee -a "logs/$name.summary"
  test "$code" = 0
  test "$(grep -ac "Iteration [0-9]* finished in" "logs/$name.log")" = 3
  if [ "$n" = 1 ] && [ -n "${ESGOC_1GPU_MAX_SECONDS:-}" ]; then
    python3 - "$ESGOC_1GPU_MAX_SECONDS" "logs/$name.log" <<'GATE'
from pathlib import Path
import re
import sys

times = [float(value) for value in re.findall(r"Iteration \d+ finished in ([0-9.]+)", Path(sys.argv[2]).read_text(errors="replace"))]
assert len(times) == 3, times
limit = float(sys.argv[1])
if times[0] > limit or sum(times) / len(times) > limit:
    print(f"1-GPU gate exceeded {limit:g} s: {times}")
    sys.exit(42)
print(f"1-GPU gate passed {limit:g} s: {times}")
GATE
  fi
  touch "logs/$name.success"
done
tar -czf "$W/esgoc-results.tgz" logs runs
ls -lh "$W/esgoc-results.tgz"
echo "== done $(date -u '+%F %T') UTC — copy esgoc-results.tgz home, then DESTROY the instance"
