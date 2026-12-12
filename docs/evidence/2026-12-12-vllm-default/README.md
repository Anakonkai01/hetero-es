# Recipe v3 default decoder on one RTX 5070 Ti (2026-12-12)

## Speed

The comparison used Qwen2.5-0.5B-Instruct, 30 candidates, 200 Countdown prompts per candidate,
a 512-token limit, greedy decoding and no audits. It used the earlier standalone experimental
vLLM integration. The coordinator logs give consecutive generation completion times. All three
HeteroES configurations have identical rewards and weight hashes for each of three generations.
ES at Scale performed four iterations when asked for three. Compare iterations 2 and 3 for both.

| Setup | Iteration 2 (s) | Iteration 3 (s) |
| --- | ---: | ---: |
| ES at Scale, BF16, vLLM 0.11 | 105.65 | 103.62 |
| HeteroES, FP16, vLLM 0.32, 1 worker | 83.37 | 82.10 |
| 2 workers sharing the same GPU | 84.29 | 81.79 |
| 3 workers sharing the same GPU | 83.97 | 82.65 |

The h1/h2/h3 and es-at-scale JSON files contain the timing extracts. The other speed files
measure four calls per configuration without updating weights. Their means omit the first call.
Even direct BF16 calls differ in length (76,422 versus 79,168 tokens) and software stack
(PyTorch 2.8/CUDA 12.8 versus 2.13/13.0).

## Integration

The standalone audit checks on ed7162c6 used two workers, two generations, eight candidates
per generation and audit rate 1.0. Equal vLLM memory shares (0.28 each) yielded 16 matches.
Shares 0.28 and 0.27 produced two insufficient_workers closures and no audits.
The two audit files contain candidate ID, auditor, match flag and closure records.

The separate coordinator probe called prepare_run and Tracker on 64/32/32 integer-target rows.
One worker generated 16 tokens beside the coordinator. Validation ran before and after one
synthetic 30-seed update with alternating coefficients. The selected weights were exported,
reloaded on CPU, copied into vLLM and checked against test outputs and scores.
Both probes passed, first on CUDA 13.0 and then on the staged Linux Worker with CUDA 13.2.
The first exploratory probe rejected a decimal target. The packaged environment initially
lacked torchvision, then a mismatched optional torchaudio build failed to load. The successful
staged check used the pinned worker stack with vLLM 0.32 and torchvision, without torchaudio.
The Linux bundle contains the worker code only. vLLM dependencies are installed separately.
The Chromium fixture receipt covers the web form at a029843c, including changing decoders.

## What this does NOT show

These short timings cannot isolate a library effect, establish an algorithmic speedup or
compare learning quality. The synthetic update checks export integrity only. Varying memory
shares on one physical GPU does not verify a new mixed-machine deployment, Windows support
for vLLM, or reproducibility across devices. This is not a rerun of the November acceptance matrix.
