# Mixed GPUs, vLLM and strict_generic decoders, Qwen3.5-4B distributed ES, 2026-12-09/10

Measurements behind §2.4.2, §5.2.7, §5.2.8, §5.4 and §5.7 of the v2 course reports
([`../2026-12-10-final-report-v2/`](../2026-12-10-final-report-v2/README.md)). The full lab notebook with every number
and command is [`EXPERIMENT-NOTES.md`](EXPERIMENT-NOTES.md); a Vietnamese defense summary is
[`TOM-TAT-BANG-CHUNG.md`](TOM-TAT-BANG-CHUNG.md).

Code (merged into `main` through `integrate/2026-12-10`):

- `feat/vllm-decoder`: `f2b91a1e` (experimental vLLM decoder), `61167d82`, `d032ed21` (context/sequence caps,
  language-model-only multimodal checkpoints, `language_model.` prefix), `3963f44b` (exact FP16 mirrors for small FP32
  tensors such as Qwen3.5 `A_log`), `fc5af709` (generation config derived like `from_pretrained` when the checkpoint has
  none).
- `spike/strict-generic`: `b34a52cd`, `2a7e75b9`, `35664572` (v2 recipes: LayerNorm, GELU, tanh, sigmoid, erf, pow,
  integer cumsum; eval-mode dropout no longer refused), `28a7b4e1` (probe `--date-string`, prompt SHA).

Machines: RTX 5070 Ti (this workstation, Linux), RTX 3060 (borrowed, Windows 11 + WSL2), RTX 4070 Ti (rented on vast.ai,
destroyed; `artifacts/vast-4070ti/destroy-receipt.json`). CPU: Intel Core i7-14700KF.

## Layout

| Folder | Contents |
| --- | --- |
| `artifacts/home-5070ti/` | Scripts, per-run receipts (`*.json`, `*.json.gz`), logs and comparisons made on the 5070 Ti; all analysis outputs (`compare-*`, `a-analysis-*`, `m1-compare-3gpu.json`, `sg-compare-*`, `sg2-compare-*`, `q35-*`). |
| `artifacts/thao-3060/` | Everything the 3060 produced (receipts, logs, worker-side run folders), copied back before the borrowed machine was cleaned on 2026-12-10. |
| `artifacts/vast-4070ti/` | The 4070 Ti receipts (A, M1, S) and the destroy receipt. |
| `artifacts/runs/` | HeteroES coordinator and worker folders of the real two-machine runs (ledger, events, recipe, plan, summaries). Published weight files are omitted (8.4 GB per generation for Qwen3.5-4B); they are rebuildable from the ledgers, and their SHA-256 values are in the notes. |
| `artifacts/inputs/` | Run specs (`vllm35.json`, `vllm.json`, `strict.json`, ...), the Countdown splits and the reward function. |
| `artifacts/original-es-two-machines/` | Original ES (ES at Scale) on 5070 Ti + 3060 through Ray: launcher, the 2-line timing patch, logs, `summarize_timing.py` (measurement B). |

Large tensors (`*.pt`: perturbed weights, RNG dumps, 3 GB) are not committed; they stay in the workstation's experiment
folder `~/heteroes-experiments/vllm-reward-noise-20261209/`.

## Results (measured)

| Id | Question | Result | Notes section |
| --- | --- | --- | --- |
| V1–V5 | What does vLLM reward noise across GPUs do to one ES step? | 5070 Ti vs 3060 on the same 30 perturbed weight sets (SHA equal 30/30): 23% of answers differ, z-score cosine 0.998; vLLM default mode differs even run to run on one GPU. | V1–V5 |
| Why exact | Does the original ES stay consistent without its broadcast? | Its `torch.randn` noise differs by GPU model; BF16 add/subtract restore drifts on 6 models; without the broadcast two machines drift apart. | "Why the weight layer must be exact" |
| A | Same 120 candidates scored by vLLM on 5070 Ti, 4070 Ti, 3060 | HeteroES weights: reward correlation 0.96–0.97 across GPUs; original-ES weights (GPU-specific noise): −0.07–0.04. | A |
| M1 | HeteroES weight layer on 3 GPU models | Every perturbed/restored/updated weight SHA identical on 5070 Ti, 4070 Ti, 3060 for 6 models up to Qwen3.5-4B. | M1, M2, S; 10/12 |
| S | strict_generic on 3 GPUs | Qwen2.5-0.5B, Qwen3-0.6B, SmolLM2, Llama-3.2-1B logits bit-identical (Llama after pinning the chat-template date). | 10/12 |
| strict_generic v2 | New recipes on other architectures | GPT-2, Pythia-160M, OPT-125M, Phi-1.5: bit-identical on CPU, 5070 Ti, 3060 over 128 steps; tokens equal plain FP32 (128/128 each). | 10/12 |
| B | Where the original ES spends time on 5070 Ti + 3060 | 519/541 s per iteration: ~71% weight broadcast (988 MB), ~18% waiting for the 3060. | B |
| V5 two machines | Real HeteroES runs, Qwen2.5-0.5B | Two machines vs one: strict 25% and vLLM 20% faster per generation; the original ES on the same pair is ~5× slower than on one GPU. | V5 |
| Q35 R1–R3 | Distributed ES on Qwen3.5-4B with the vLLM decoder | 1538/1494 s (1 GPU) vs 1382/1330 and 1389/1304 s (2 GPUs); split 25/5 and 24/6; both workers verified every update; same-GPU candidates identical (25/25, 19/19, 24/24); cross-GPU reward diff 0.004–0.005, z cosine ≥ 0.9998. | Q35 |
| Q35 R4 | Kill and restart the 3060 mid-generation | Lease expired, cut candidate re-scored on the 5070 Ti; restarted worker rebuilt and verified the weights (313eaa82) and continued; ~3% longer generation; no quarantine. | Q35 |

## What this does NOT show

- No learning claim. Qwen3.5 runs have 2 generations; the vLLM noise study covers generation 0 and a few short runs.
- vLLM answers are reproducible only per GPU model (and not always run to run); the vLLM decoder gives exact weights,
  not exact rewards. A mixed-GPU vLLM run cannot be replayed bit for bit on another GPU mix.
- strict_generic is a spike: about 80–95× slower than plain eager, not wired into lab qualification or audits; checked on
  9 HF models of 7 architectures only. Ops without a recipe (convolutions, log, GroupNorm, the Qwen3.5 linear-attention
  ops) are refused, so Qwen3.5 does not run under it yet.
- The 3060 is one borrowed WSL2 machine on Wi-Fi; times depend on that link. The 4070 Ti was a rented host.
- The original ES could not run Qwen3.5 (its vLLM 0.11 has no Qwen3.5); its broadcast cost for 8.4 GB is inferred from
  the 988 MB measurement, not measured.
- The coordinator update for 4B models runs on the CPU (~20% of a generation); a GPU update was not tried.
- The first R4 attempt died on a full disk (published weights, 8.4 GB per generation); kept as
  `artifacts/runs/q35-fault-1-diskfull` for the record, not as a result.
