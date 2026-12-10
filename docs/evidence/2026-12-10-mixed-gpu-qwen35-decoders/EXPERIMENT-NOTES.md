# vLLM reward noise across GPUs, one ES generation (09/12/2026)

Question (owner): ES tolerates noise, so what would scoring with vLLM change, and by how much?

Setup: original ES-at-scale Countdown generation 0. Qwen2.5-0.5B-Instruct (revision 7ae55760), 30 candidates,
sigma 0.001, the 200 training questions of ES at scale (`countdown200.json`), greedy, 512 tokens. vLLM 0.11.0, torch
2.8.0+cu128, FP16, prefix caching off, CUDA graphs on, gpu_memory_utilization 0.7. Grader: ES at scale's
`countdown_grader.py` (0.1 x format + answer). Perturbations: numpy PCG64 bytes -> Irwin-Hall(4) -> float32 multiply/add
on the CPU -> FP16. The SHA-256 of every perturbed weight set matches on both machines (30/30), as does the base.

Runs: `run-5070ti-a`, `run-5070ti-b` (this PC, RTX 5070 Ti, twice), `run-3060` (Thao's PC, RTX 3060, WSL2).
Comparisons: `compare-*.json` (from `compare.py`).

| | 5070 Ti run A vs run B (same machine) | 5070 Ti vs 3060 |
|---|---:|---:|
| answers with different tokens | 634 / 6000 | 1392 / 6000 (23%) |
| answers with different reward | 142 | 362 |
| correctness flips | 0 | 3 (16 vs 15 correct) |
| candidates whose mean reward changed | 23 / 30 | 28 / 30 |
| largest reward change | 0.0010 | 0.0044 (0.88 correct answers) |
| per-machine noise std (estimate) | 0.0003 | 0.0007 |
| signal std (spread of the 30 rewards) | 0.0141 | 0.0141 / 0.0138 |
| z-score correlation (cosine of the two updates) | 0.9996 | 0.9976 |
| largest z-score change | 0.07 | 0.24 |
| top-5 candidates in common | 5 | 4 |

Two different candidates on the same GPU differ in 100% of the answers; the GPU change alters 23%. Generation time:
92 s (5070 Ti) vs 275 s (3060) for the 6000 answers.

## What this does NOT show
- Only generation 0: accuracy is 16/6000 (0.27%), so the spread between candidates is mostly the format score and
  correctness flips are rare. Later in training (more correct answers) flips grow; not measured here.
- One model, one task, one generation, two GPU types, vLLM default mode only (no batch-invariant mode in 0.11.0 here).
- No learning run: the effect on the learning curve is inferred from the update correlation, not measured.
- The same-machine difference (run A vs B) shows vLLM default mode is not run-to-run reproducible here; the cause
  (scheduling vs kernels) was not investigated.

## V1: later training stages (09/12, 15:12–15:36)

Checkpoints of the HeteroES Countdown campaign on Qwen2.5-0.5B (archive `countdown-followup-20261124`): base,
`model-g89` (after 89 generations) and `model-segment-04` (the selected model). The tied embedding is renamed for
vLLM in `ckpt/vllm-model-*`. Task `heteroes`: the 250 validation questions, chat template, HeteroES scorer, 384 tokens,
repetition penalty 1.1 (HeteroES greedy decoding uses the generation config; without it the trained model scores
1–8/250 instead of 33–45/250). 30 candidates x 250 = 7500 answers; perturbed weight SHA identical on both machines (30/30).

| case | answers with different tokens | correctness flips | correct A / B | rewards changed | noise std | signal std | noise/signal | z-score corr. | top-5 common |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gen 0, ES-at-scale task, 5070 Ti vs 3060 | 1392/6000 | 3 | 16/15 | 28/30 | 0.0007 | 0.0141 | 0.053 | 0.9976 | 4 |
| gen 0, ES-at-scale task, 5070 Ti run A vs B | 634/6000 | 0 | 16/16 | 23/30 | 0.0003 | 0.0141 | 0.022 | 0.9996 | 5 |
| base, HeteroES task, 5070 Ti vs 3060 | 1928/7500 | 1 | 3/2 | 23/30 | 0.0010 | 0.0220 | 0.045 | 0.9980 | 5 |
| g89, 5070 Ti vs 3060 | 460/7500 | 22 | 634/642 | 14/30 | 0.0027 | 0.0136 | 0.199 | 0.9625 | 5 |
| segment-04, 5070 Ti vs 3060 | 285/7500 | 16 | 1072/1074 | 11/30 | 0.0018 | 0.0187 | 0.097 | 0.9909 | 4 |
| segment-04, 5070 Ti run A vs B | 215/7500 | 13 | 1072/1067 | 10/30 | 0.0014 | 0.0187 | 0.075 | 0.9949 | 4 |

Reading: the scoring noise of vLLM grows when the model answers more questions correctly (flips 1 → 22), but stays
well below the spread between candidates: effective population 30/(1+(n/s)^2) >= 28.9 of 30 in every case. On the
trained model the same 5070 Ti run twice differs almost as much as the two GPUs (10/30 vs 11/30 rewards changed).

Scope note (owner, 09/12): HeteroES assumes trusted machines; the reward-tampering simulation `attack_sim.py` (V6) is
kept only as a scratch result and is not a project claim.

## Why the weight layer must be exact even though ES tolerates reward noise (09/12, 15:40–16:10)

Question to answer: "ES tolerates noise, so why must the weights be bit-exact?" The answer needs three measurements.

### 1. The original ES noise depends on the GPU model (`rng_probe.py`, `rng_compare.py`)

The original ES makes the noise of a candidate with `torch.randn(shape, dtype=bf16, device=cuda, generator=seeded)`
on the GPU that scores it. We generated it for every parameter shape of Qwen2.5-0.5B as vLLM holds it (170 tensors,
494,032,768 numbers), with 2 seeds, torch 2.8.0+cu128 on both machines.

| pair | tensors identical | numbers in identical tensors | element agreement in large tensors | correlation |
|---|---:|---:|---:|---:|
| RTX 5070 Ti (70 SMs) run A vs run B | 170/170 | all | 100% | 1 |
| RTX 5070 Ti vs RTX 3060 (28 SMs) | 73/170 | 71,552 of 494,032,768 (0.014%) | 0.6–4.3% | 0.005–0.043 |

The two GPUs agree only on the first 43,008 numbers of each tensor (= 28 SMs x 6 blocks x 256 threads, the 3060's
grid). Every tensor of 802,816 or more numbers differs. On a mixed cluster, the original ES therefore scores a
candidate on the 3060 with noise that is unrelated to the noise engine 0 (the 5070 Ti) uses for that seed in the update.
That candidate's reward is then attached to a direction it never measured. This is not small reward noise: it is like
wasting the candidate and adding a random term to the update.
(This last consequence is inferred from the measured correlation; we did not run the original ES on a mixed cluster.)

### 2. Without its weight broadcast, two original-ES machines drift apart (`drift_sim.py`)

The original ES keeps its engines in step only by broadcasting all weights from engine 0 after every update. We
simulated two machines of the same GPU type that skip the broadcast, as a seed-only system would:
- perturb and restore by add/subtract in BF16, candidates round-robin over the two machines;
- both machines apply the same update with the same z-scores (synthetic, identical on both);
- 30 generations; parameters of layers 0, 12 and 23 (44.6 M numbers, vLLM shapes); 5070 Ti.

| after generation | weights differing between the machines | distance between machines / one update step |
|---:|---:|---:|
| 1 | 42% | 0.84 |
| 5 | 69% | 1.80 |
| 10 | 78% | 2.49 |
| 20 | 85% | 3.45 |
| 30 | 87% | 4.17 |

The gap grows roughly like the square root of the number of generations and is never corrected. (The distance relative
to the total movement of the model is about 0.74. That figure is not meaningful here, because synthetic rewards make the
model move as a random walk.) The perturb/restore drift alone, on one machine, is 0.60 update steps after one generation.
This is consistent with the earlier full-model measurement: 0.76 steps after 30 cycles.

In HeteroES every machine restores from an exact copy, makes the same noise on every GPU and sums the update in a fixed
order. The measured weight SHA chains are identical across machines in E1 (2 and 3 GPUs, home and lab) and in the
acceptance suite (37/37 pairs). So it needs no broadcast.

### 3. What exactness costs and what the broadcast would cost

`layer1_cost.py`, Qwen2.5-0.5B FP16 (494 M parameters), RTX 5070 Ti, the repo's own functions (noise engine v2):
- HeteroES: perturb 0.088 s, restore from the CPU copy plus a bit-by-bit check 0.153 s per candidate; update of one
  generation (30 candidates) 2.19 s; parent copy 988 MB of CPU RAM.
- Original ES on the same tensors: perturb 0.013 s, restore 0.011 s, update 0.76 s.
- Caveat: these timings were taken while a vLLM V2 run shared the GPU, so they may be somewhat high. Re-measure on an
  idle GPU.

Extra cost of exactness per generation ~ 30 x 0.22 + 1.4 ~ 8 s.
- Next to strict scoring of 200 questions per candidate (E6: 392 s per generation) that is ~2%.
- Next to vLLM-speed scoring (V1: ~1 s of generation per candidate for 250 questions) it is a large share. The cost is
  fixed per candidate and grows with model size, so it matters most when scoring is fast.

Broadcast instead (measured): `scp` of the 988 MB FP16 checkpoint over Tailscale to the RTX 3060 machine took 219 s and 226 s,
and back 314 s and 274 s, in two runs. Tailscale reported a direct path on the same home network (192.168.1.x, the
3060 is on WiFi), so this is the LAN, not the Internet: ~35 Mbit/s. The original ES needs this transfer to every GPU after every generation. HeteroES receives at most
1.7 MB per machine per generation (Table 5.8 of the report).

## V2: five ES generations on each GPU with its own vLLM rewards (09/12, 15:28–16:08)

Each machine starts from `model-segment-04` and runs 5 generations of ES (N=30, sigma 1e-3, alpha 5e-4). Weight layer:
CPU-made noise, FP32 sum, one FP16 rounding, the same on both machines. Scoring: vLLM 0.11 default mode on that
machine's GPU, so each machine follows its own rewards. Weights saved after generation 5.

| generation | rewards changed (5070 Ti vs 3060) | z-score correlation | correct 5070 Ti / 3060 (of 7500) |
|---:|---:|---:|---:|
| 0 | 15/30 | 0.984 | 1076 / 1074 |
| 1 | 15/30 | 0.996 | 1090 / 1088 |
| 2 | 14/30 | 0.989 | 1095 / 1090 |
| 3 | 20/30 | 0.982 | 1174 / 1167 |
| 4 | 18/30 | 0.950 | 1181 / 1199 |

Final weights: 90.8% of the 494 M parameters differ between the two machines. The L2 difference is 0.94, which is 21%
of the distance the model moved from the start (4.55). Both models learned (validation correct 1076 → 1181 and 1199).
From generation 1 the candidates of the two machines are no longer the same weights, because the parents differ.
(The same-machine pair `v2-seg04-5070ti-b` ran under the default multiprocessing mode; see V4.)

## V3: batch-invariant vLLM 0.32 and BF16 (09/12, 16:08–16:28)

`VLLM_BATCH_INVARIANT=1`, vLLM 0.32.0 (torch 2.13), task `heteroes`, `model-segment-04`:

| pair | answers with different tokens | correctness flips | rewards changed | z-score corr. |
|---|---:|---:|---:|---:|
| 5070 Ti run A vs B | 0/7500 | 0 | 0/30 | 1.0000 |
| 5070 Ti vs 3060 | 302/7500 | 23 | 13/30 | 0.9880 |

Batch-invariant mode makes vLLM repeat itself exactly on one GPU, but not across GPU models. Generation time was the same
as the default mode on this 0.5B model (~1.0 s per candidate for 250 questions on the 5070 Ti).

BF16 (ES-at-scale task): the 5070 Ti run failed at vLLM's memory profiling. My own GPU test ran at the same time and
released memory (`v3-bf16-esgoc-5070ti.failed-concurrent-gpu-use.log`). It is rerun by `queue_v5.sh`.

## V4: vLLM run as the original ES runs it (`VLLM_ENABLE_V1_MULTIPROCESSING=0`) (09/12, 16:23–16:50)

The original ES sets `VLLM_ENABLE_V1_MULTIPROCESSING=0`: the engine runs in the calling process, and every request is
added before the first step. V1–V3 ran with vLLM's default instead (engine core in a separate process). V4 repeats the
probes in the original setting (vLLM 0.11.0).

| task, precision | pair | answers with different tokens | flips | rewards changed | z-score corr. |
|---|---|---:|---:|---:|---:|
| HeteroES, FP16, segment-04 | 5070 Ti run A vs B | 0/7500 | 0 | 0/30 | 1.0000 |
| HeteroES, FP16, segment-04 | 3060 run A vs B | 0/7500 | 0 | 0/30 | 1.0000 |
| HeteroES, FP16, segment-04 | 5070 Ti vs 3060 | 292/7500 | 21 | 13/30 | 0.9817 |
| ES-at-scale, **BF16**, base | 5070 Ti run A vs B | 0/6000 | 0 | 0/30 | 1.0000 |
| ES-at-scale, **BF16**, base | 5070 Ti vs 3060 | **4999/6000** | 15 | **30/30** | 0.9497 |
| ES-at-scale, BF16, base | 5070 Ti, default mode vs original mode | 3974/6000 | 8 | 30/30 | 0.9750 |

Correction of V1: the "same machine, run twice" differences in V1 (and in `run-5070ti-a/b`) come from vLLM's default
multiprocessing mode. In the original ES setting, vLLM repeats itself exactly on one GPU. This matches the earlier
observation that the original ES on 1 GPU gave 0/30 different rewards at home and on vast.ai (both RTX 5070 Ti). Across
GPU models it does not repeat itself, and in BF16, the original ES precision, 83% of the answers and all 30 rewards
differ at generation 0.
(V3 in the default mode gave the same picture: 4983/6000, 28/30.)

## V5: real runs on 5070 Ti + 3060 (09/12, 16:49–18:19), Countdown task of the original ES, Qwen2.5-0.5B, N=30

HeteroES (`two_machine_run.sh`, branch feat/vllm-decoder 61167d82), 3 generations, seconds per generation (g0 includes start-up):

| run | chain g0→g1→g2→g3 | s/gen | rerun same chain? |
|---|---|---:|---|
| strict, 5070 Ti alone (03/12, chunk 64) | c9118c8a → 7b8534e1 | 386 | — |
| strict, 5070 Ti + 3060 (strict-a) | c9118c8a → **7b8534e1 → 66b7de87** → 9ad1d640 | 319/293/284 | equals 03/12 1-GPU chain |
| vLLM, 5070 Ti alone (local-a, local-b) | c9118c8a → c2fb3113 → 9e64a204 → 89d96d44 | ~82 | yes, 30/30 answers same every gen |
| vLLM, 5070 Ti + 3060 (vllm-a) | c9118c8a → 2387a3d1 → 51fed081 → a6120cd4 | 127/67/65 | — |
| vLLM, 5070 Ti + 3060 (vllm-b) | c9118c8a → 44a0bfe9 → 94dd17db → a142a341 | 78/68/67 | **no**: g0 22/22 same when same GPU model scored, 0/8 when not |

In vllm-a both workers replayed every update and verified the same SHAs (`verified: true`, 0 restore mismatches): the
weight layer stays exact; only the scores depend on which GPU model scored a candidate.

Original ES, 2 engines over Ray on Tailscale (`~/heteroes-experiments/esgoc-mixed-20261209`, 2-line address patch):
442/438/457/568 s per iteration (5070 Ti alone, 03/12: 104–125 s). Iteration-1 rewards against the 2×5070 Ti vast run:
engine 0 (5070 Ti) 15/15 equal (corr 1.000); engine 1 (3060) 0/15 equal, corr 0.204. For comparison, the same weights
scored on the two GPU models (V4, BF16) correlate 0.95: the rest is the 3060 drawing different noise for the same seed
while the update (engine 0) uses the 5070 Ti's noise. Exit code 1 only from the final checkpoint save (relative path in a
remote Ray worker); all iterations finished.
Not shown: the split of the 440 s between lock-step waiting and the 988 MB broadcast (inferred, not timed).

### Weight-layer cost, re-measured on an idle 5070 Ti (18:30, torch 2.13, `layer1-cost-5070ti-idle.json`)

| per | HeteroES (exact) | original ES |
|---|---:|---:|
| candidate: perturb | 0.087 s | 0.006 s |
| candidate: restore (+ bit check for HeteroES) | 0.137 s | 0.006 s |
| generation: update (30 candidates) | 2.11 s | 0.42 s |

Inside the real run vllm-a (5070 Ti worker): perturb 0.09 s + restore 0.14 s per candidate and 2.1 s replay + 0.6 s
SHA check per generation, about 8 s of a 66 s generation (~12%). The original ES's own weight work is ~1 s per
iteration, but with two engines it then needs the weight broadcast, and on mixed GPUs its noise differs (V5).

### V5b: how far vllm-a and vllm-b drift apart (measured from the published weights and the ledgers)

- **Generation 0:** 8 of 30 candidates were scored on the other GPU model in run B. Their rewards moved by 0.0007 on average, while candidates differ from each other by 0.012 (std). z-score correlation a vs b: 0.9995.
- **Weights after generation 0:** L2 0.112 apart (one update step is 2.03), 38.8% of FP16 elements differ.
- **Weights after generation 2:** L2 0.469 apart, 82% of elements differ. Run A moved 2.87 over generations 1–2.
- **Mean reward a / b:** 0.0356/0.0355, 0.0372/0.0371, 0.0426/0.0429.

## A: the same 120 candidates scored by vLLM on different GPUs (09/12, 19:17–19:44 local, `probe_a.py`, `a_analyze.py`)

Qwen2.5-0.5B-Instruct, BF16, vLLM 0.11, Countdown, 120 seeds (`seeds-a.json`) in 4 populations of 30. Mode `exact` =
HeteroES weight layer (same bits on every GPU), mode `esgoc` = the original ES noise (`torch.randn` on each GPU).
The update cosine compares the population's z-score coefficients on one GPU against a mixed population (even seeds on
the 5070 Ti, odd on the other GPU), as the original ES's round-robin would mix them.

| 5070 Ti vs 4070 Ti (`a-analysis-5070ti-vs-4070ti.json`) | exact | esgoc |
|---|---|---|
| same weights | 120/120 | 0/120 |
| token-identical answers | 4067/24000 | 0/24000 |
| reward correlation (95% bootstrap) | 0.962 [0.938, 0.981] | 0.041 [-0.139, 0.223] |
| mean abs reward difference (spread across candidates 0.0138) | 0.00259 | 0.01528 |
| update cosine vs one GPU, per population | 0.948, 0.981, 0.990, 0.996 | 0.569, 0.782, 0.450, 0.374 |

Other pairs (`a-analysis-5070ti-vs-3060.json`, `a-analysis-4070ti-vs-3060.json`, 3060 run 19:17–20:11 on Thảo) and
Qwen2.5-1.5B, 30 seeds, one population (`a15-analysis-5070ti-vs-4070ti.json`; 5070 Ti 20:00–20:15, 4070 Ti 19:41–20:11):

| pair | exact: reward corr | exact: update cosine | esgoc: reward corr | esgoc: update cosine |
|---|---|---|---|---|
| 5070 Ti vs 3060 | 0.974 [0.961, 0.984] | 0.980, 0.984, 0.993, 0.989 | -0.062 [-0.252, 0.132] | 0.598, -0.090, 0.593, 0.561 |
| 4070 Ti vs 3060 | 0.969 [0.956, 0.979] | 0.982, 0.981, 0.992, 0.993 | -0.071 [-0.249, 0.110] | 0.232, 0.113, 0.436, 0.768 |
| 1.5B, 5070 Ti vs 4070 Ti | 0.870 [0.766, 0.929] | 0.914 | -0.089 [-0.379, 0.147] | 0.332 |

Token-identical answers in exact mode: 4158/24000 (5070 Ti vs 3060), 4062/24000 (4070 Ti vs 3060), 2342/6000 (1.5B).
Same weights: exact 120/120 (30/30) on every pair, esgoc 0.

vLLM on two GPU generations changes 83% of the answers yet, with the same weights, the update stays close to the
single-GPU one; with GPU-dependent noise the two GPUs score different models and the rewards barely correlate.

## M1, M2, S: six real models (09/12, 19:44–20:30)

M1 (`m1_layer1.py`, FP16, engine v2, `m1-5070ti.json`, `vast-4070ti/m1-4070ti.json`): base, perturb seed 11 and 12,
restores, 30-candidate update. Every SHA is the same on the 5070 Ti and the 4070 Ti for Qwen2.5-0.5B, Qwen2.5-1.5B,
Qwen3-0.6B, Llama-3.2-1B, SmolLM2-360M and Qwen3.5-4B, and every restore equals the base. The original ES's BF16
add/subtract on the 5070 Ti leaves these weights changed after 1 / 30 perturb-restore cycles: 41.7M / 250M of 494M
(0.5B), 97.6M / 671M of 1544M (1.5B), 38.4M / 260M of 596M (Qwen3-0.6B), 98.4M / 579M of 1236M (Llama-1B), 6.0M /
58.6M of 362M (SmolLM2); Qwen3.5-4B: OOM (its extra BF16 base copy does not fit 16 GB). Its perturbed SHA differs
between the two GPUs for each of the five models it ran on (Qwen3.5-4B: OOM on both). M1 was not run on the 3060 (stopped at 20:11 to return the machine).

M2 (`m2_vllm_attach.py`, 5070 Ti, vLLM 0.32 at 0.6 GPU memory): for the five models up to 1.5B, the weights inside vLLM
have the same schema and the same SHA as the Hugging Face copy, before and after a perturbation, and the answers change
with the weights. Qwen3.5-4B: "No available memory for the cache blocks" at 0.6, to rerun higher.

S (strict_generic, branch spike/strict-generic with the 2a7e75b9 fix, 4 prompts x 32 greedy steps, FP32 eager):
tokens and every step's logit SHA are the same on the 5070 Ti and the 4070 Ti for Qwen2.5-0.5B, Qwen3-0.6B,
Llama-3.2-1B and SmolLM2-360M. Median seconds per step, 5070 Ti / 4070 Ti: 0.54 / 1.70, 0.83 / 2.68, 0.36 / 1.17,
0.71 / 2.27. Qwen2.5-1.5B: 0.63 on the 5070 Ti, CUDA OOM on the 4070 Ti (12 GB: FP32 weights + int8 limb cache).

The vast 4070 Ti (instance 64922480, 1x RTX 4070 Ti 12 GB) was destroyed at 20:31 local: Vast DELETE 200,
success true (`vast-4070ti/destroy-receipt.json`); SSH refused afterwards. All its outputs are in `vast-4070ti/`.

## Self-made models through both layers (09/12, 19:20–19:40, `custom_probe.py`, weights `custom-weights.pt`)

Three plain-PyTorch models, no Hugging Face, FP16 weights from one file (sha256 6a50bb01…): ParallelGPT (learned
positions, multi-query attention, parallel attention+MLP blocks, hand-written RMSNorm and SwiGLU), MixerLM (no
attention: MLP across positions and channels, 10-class head), GeluLN (nn.LayerNorm + GELU). Run on CPU (x86_64),
RTX 5070 Ti, RTX 3060 (Thảo) and RTX 4070 Ti (vast), torch 2.13.0+cu130 (venv032) on all four.

| | ParallelGPT | MixerLM | GeluLN |
|---|---|---|---|
| weight layer: base, perturb, restore = base, 30-candidate update SHA | same on all 4 | same on all 4 | same on all 4 |
| strict_generic logits SHA | same on all 4 | same on all 4 | refused: no recipe for layer_norm |
| strict_generic 16 greedy tokens + per-step logit SHA | same on all 4 | — | — |
| plain FP32 PyTorch logits | 4 different | 4 different | 4 different |

First run found a bug in the spike: `torch._int_mm` with a row-major right operand fails with
CUBLAS_STATUS_NOT_SUPPORTED on the 3060 and the 4070 Ti (the spike had only run on the 5070 Ti and CPU). Fixed by
passing it column-major: commit 2a7e75b9 on spike/strict-generic (not pushed); the results above are after the fix.

## B: where the original ES's time goes on 5070 Ti + 3060 (10/12, 12:49–13:08, `esgoc-mixed-20261209`)

`ESGOC_SRC=src-timed ./esgoc_mixed.sh mixed-timed 1` (the `[TIMING]` patch only; the trainer's loop runs
`n_iterations + 1` iterations, so this gave 2). Parsed by `esgoc-mixed-20261209/summarize_timing.py` →
`b-timing-mixed-timed.json`. Engine 0 = 5070 Ti (update + broadcast), engine 1 = 3060.

| Part | Iteration 1 | Iteration 2 |
|---|---:|---:|
| wall (trainer's own print) | 519.1 s | 541.1 s |
| NCCL weight broadcast to the 3060 (988 MB, Tailscale over home WiFi) | 364.0 s (70.1%) | 388.9 s (71.9%) |
| 5070 Ti waiting for the 3060, sum over 15 pairs of (engine1 − engine0) | 97.6 s (18.8%) | 98.6 s (18.2%) |
| 5070 Ti generation, sum over 15 pairs | 54.0 s (10.4%) | 50.6 s (9.4%) |
| update on engine 0 | 0.43 s | 0.44 s |
| perturb + restore + other | ~1.9 s | ~1.6 s |

Per pair the 5070 Ti finishes in 2.9–3.8 s and the 3060 in 8.7–11.0 s. Exit code 1 is the final checkpoint save
(relative path on the remote worker), after both iterations finished, as in `mixed-a`.

What this does NOT show: the broadcast time is for this network (Tailscale, WiFi, same house); a wired LAN would be
faster, the Internet slower. The split is for one batch of 200 prompts and 512 tokens; longer generations shift
weight from the broadcast to the waiting.

## 10/12: S and M1 on the 3060, strict_generic v2 on four more architectures, Qwen3.5-4B in vLLM, a_cosine

All on torch 2.13.0+cu130 / transformers 5.19.0 (`venv032`, same on both machines). Comparisons by `device_compare.py`.

**M1 on the RTX 3060** (`thao-3060/m1-3060.json`, 13:21–13:26; `m1-compare-3gpu.json`): for all six models every
HeteroES SHA (base, perturb 11 and 12, restores, 30-candidate update) is the same on the 5070 Ti, the 4070 Ti and the
3060, and every restore equals the base. The original ES's BF16 perturbed SHA is different on each GPU it ran on.
Qwen3.5-4B's original-ES part ran on the 3060 although it OOMed on the 16 GB 5070 Ti and the 12 GB 4070 Ti on 09/12 (inference: the Windows driver lets CUDA spill into system memory under WSL; not checked).

**S on the RTX 3060** (strict_generic v1 = 2a7e75b9, `generic/`, 13:09–13:21): tokens and every step's logit SHA equal
to the 5070 Ti and 4070 Ti runs of 09/12 for Qwen2.5-0.5B, Qwen3-0.6B and SmolLM2-360M (`sg-compare-3gpu-*.json`).
Llama-3.2-1B first differed in every step's logit SHA with identical tokens: its chat template prints today's date
("Today Date: 10 Dec 2026" against "09 Dec 2026", both 51 tokens), so the input differed. Rerun with the date pinned
(`llama_dated.sh`, probe `--date-string "09 Dec 2026"`, commit 28a7b4e1 adds it and a promptSha256 per prompt): the 3060
and today's 5070 Ti equal the 09/12 5070 Ti and 4070 Ti bit for bit, with equal prompt SHAs (`sg-compare-llama-dated.json`).
Median seconds per decode step, 5070 Ti / 4070 Ti / 3060: 0.54 / 1.70 / 1.49 (0.5B), 0.83 / 2.68 / 2.33 (Qwen3-0.6B),
0.36 / 1.17 / 1.01 (Llama-1B), 0.71 / 2.27 / 1.94 (SmolLM2).

**strict_generic v2** (spike/strict-generic 35664572, copy `generic-v2/`): recipes for layer_norm, gelu (erf and
tanh forms), tanh, sigmoid, erf, pow 1/2/3/0.5, relu and integer-valued cumsum, plus a fix (dropout was refused even in
eval mode when p > 0). Accuracy against float64 on ~13k float32 points: tanh 1.2, sigmoid 1.4, erf 2.2, erfc 3.5 ulps
at most; GELU median 0.2 ulp, up to 71 ulps only for x < -3.3, where PyTorch's own float32 kernel is worse at every
such point. 57 CPU tests; mutation check 22/22 killed (4 survivors of a first round led to tighter tests).

Four public models, revisions in `models-v2.txt`, `sg2_queue.sh` (4 prompts x 32 greedy steps, no chat template):

| model (architecture, new ops used) | CPU | 5070 Ti | 3060 | strict tokens = plain FP32 tokens (5070 Ti) |
|---|---|---|---|---|
| GPT-2 124M (LayerNorm, gelu_new = tanh + pow 3, Conv1D addmm) | same | same | same | 128/128 |
| Pythia-160M (GPT-NeoX: LayerNorm, exact GELU, partial rotary) | same | same | same | 128/128 |
| OPT-125M (LayerNorm, ReLU, float cumsum positions) | same | same | same | 128/128 |
| Phi-1.5 1.4B (LayerNorm, gelu_new, partial rotary, parallel block) | same | same | same | 128/128 |

"same" = every prompt's tokens and every step's float32 logit SHA equal to the 5070 Ti (`sg2-compare-*.json`). Median
seconds per decode step 5070 Ti / 3060 / CPU: 0.288 / 0.877 / 0.749 (GPT-2), 0.356 / 1.017 / 0.752 (Pythia), 0.228 / 0.611 / 0.692 (OPT),
0.479 / 1.329 / 10.151 (Phi-1.5). Plain runs: `sg2plain-*-5070ti.json`.

Self-made models with v2 (`custom-v2-*.json`): GeluLN (nn.LayerNorm + GELU), refused by v1, now gives the same strict
logits on the CPU, the 5070 Ti and the 3060 (plain FP32: three different results); ParallelGPT and MixerLM give exactly the v1 bits (logits,
greedy steps), so the new recipes change nothing for models that do not use them.

**M2, Qwen3.5-4B** (5070 Ti, vLLM 0.32; every attempt kept as `m2-Qwen--Qwen3.5-4B-5070ti-*.json`): 0.6 GPU memory → no
KV room; 0.85 → the default 262,144-token context needs 8.06 GiB of KV cache; + context 4096 → 256 default sequences
exceed the 129 hybrid (Mamba-style) state blocks; + 64 sequences → vLLM loads the vision tower, which the causal LM
lacks; + language-model-only → vLLM names the text model `language_model.*`; + that prefix mapped → refused, correctly:
vLLM keeps the linear-attention `A_log` in float32 (`qwen_gdn_linear_attn.py`), and no FP16 view can carry it. The
first five are now options of the vLLM decoder (feat/vllm-decoder d032ed21, defaults unchanged, tests + mutants 6/6).
Supporting the last one needed a design change, done after the owner's OK (10/12 ~14:30, feat/vllm-decoder 3963f44b):
such a small tensor (at most 65,536 elements, FP32/FP64, not fused) gets its own FP16 parameter, the value the weight
layer perturbs, restores and hashes, and the decoder writes it widened (exact) into vLLM's tensor at attach and before
every generate call. Qwen3.5-4B then passes M2 (`m2-Qwen--Qwen3.5-4B-5070ti.json`, run twice, same SHAs): schema
equal, weight SHA equal to Hugging Face before (de3c218a…) and after (695ca0da…) the perturbation over 4.2 B
parameters; 24 mirrored tensors (all `A_log`, 768 numbers); changing only them changes vLLM's answers, restoring them
gives the same answers again, and vLLM holds exactly the widened FP16 values. The five models that passed on 09/12
pass again with this code (`m2-mirror-*-5070ti.json`, 14:17–14:19): no mirrors, base and perturbed SHAs identical
to their 09/12 receipts.

**a_cosine** (`a-cosine-5070ti-vs-3060.json`, 5070 Ti, the original ES's torch 2.8 BF16 noise): the cosine between the
all-5070-Ti and the mixed original-ES updates over all 494 M weights is 0.5988, -0.0895, 0.5933, 0.5613 for the four
populations, equal to the coefficient-space values in A (0.5985, -0.0895, 0.5934, 0.5612) to 3-4 decimals.

What this does NOT show: strict_generic v2 is checked on four small public models (largest 1.4B) and one self-made
LayerNorm model, greedy, 128 steps each; not on long generations, sampling, or models with ops still refused (conv,
log, logsumexp, group_norm, softcapping). Qwen3.5-4B in vLLM: M2 checks the weights and that vLLM reads them, on one GPU,
with 2 prompts x 24 tokens; no ES run with it yet.

## Q35: distributed ES on Qwen3.5-4B with the vLLM decoder (10/12, 14:50–19:10)

Code: feat/vllm-decoder 3963f44b (FP16 mirrors for the FP32 `A_log`) + fc5af709 (generation config derived as
from_pretrained does when the model has no generation_config.json; the first attempt `hruns/q35-local-a-failed-genconfig`
was refused by the worker with "Generation configuration differs from the pinned recipe"). Spec `hinputs/vllm35.json`
(original-ES Countdown, N=30, 200 prompts, 512 tokens, sigma 1e-3, alpha 5e-4, 2 generations), model
`hinputs/pinned-model-q35` (Qwen/Qwen3.5-4B @ 851bf6e8). Runner `q35_run.sh`: coordinator on the CPU of the 5070 Ti
machine (a GPU coordinator needs another 8.4 GB); w5070: vLLM 0.85 memory, context 1024, 64 sequences; w3060 (WSL2):
0.90, 1024, 32. One-candidate sizing (`smoke_q35.py`): 40 s on the 5070 Ti, 198 s on the 3060; same weights twice ->
identical answers on each. CPU update of 30 candidates on 4.2 B weights: 215 s in isolation, 263–317 s in the runs.
Analysis: `q35_analyze.py` (per run, `q35-analysis-*.json`), `hruns_compare.py` (`q35-compare-*.txt`),
`q35_g0_compare.py` (`q35-g0-compare.txt`), `q35_drift.py` (`q35-drift.json`).

| run | machines | s/gen (g0; g1) | candidates 5070 Ti / 3060 | CPU update | chain de3c218a -> |
|---|---|---:|---|---:|---|
| R1 q35-local-a | 5070 Ti | 1538; 1494 | 30 / – | 285; 263 s | a5790c34 -> 4aa24216 |
| R2 q35-a | 5070 Ti + 3060 | 1382; 1330 | 25 / 5 | 317; 274 s | f6ddd6ac -> 84ac69fa |
| R3 q35-b | 5070 Ti + 3060 | 1389; 1304 | 24 / 6 | 316; 267 s | 21aedcd3 -> d037d2fd |

- Both workers replayed and verified every update (`verified: true`; 5070 Ti 15 s, 3060 51 s); no quarantine. Update
  record 1.85–1.91 KB per generation. Mean reward R1: 0.244 -> 0.266 (not a learning claim).
- Two machines vs one: 10–13% faster per generation, 14–16% on the candidate phase; idle tail at most 63 s.
- Same GPU model -> identical answers and rewards: 25/25 (R1 vs R2), 19/19 (R2 vs R3), 24/24 (R1 vs R3). Other GPU
  model -> 0/5, 0/11 answers same; mean |reward diff| 0.0035–0.0053 vs reward std 0.164; z-score cosine 0.9998–0.9999.
- Published weights (all six re-hashed = their names): R2 vs R3 differ in 37.3% / 67.0% of FP16 elements after g0 / g1,
  L2 0.193 / 0.440; R1 vs R2: 32.7% / 71.6%, L2 0.171 / 0.518; one update step: L2 5.92 (97% of elements).
- **Disk incident:** the coordinator publishes 8.4 GB per generation for this model. After four runs the disk was
  full and the first fault run (`hruns/q35-fault-1-diskfull`) stopped at the generation-0 publication with
  `OSError: [Errno 28] No space left on device` (coordinator exit 1; nothing wrong was recorded). Its generation 0
  still shows the fault handling: the 3060 was killed at +575 s while scoring c16; the lease expired and the 5070 Ti
  re-scored c16 at +670–712 s; the 3060, restarted at +756 s, took c22 at +789 s and c27; 30/30 results, 1 expiry, no
  quarantine. The published .bin files of all q35 runs were then deleted (rebuildable from the ledgers; SHAs recorded
  above) and the fault run was repeated as R4.
- R4 (q35-fault, repeat, 18:17–19:05): chain de3c218a -> 313eaa82 -> 549e169a, 1427 / 1357 s per generation, CPU
  update 256 / 258 s, split 25/5 and 24/6. The 3060 was killed at +577 s while scoring c16 (leased +531 s); the lease
  expired and the 5070 Ti re-scored c16 at +709–751 s; the 3060, restarted at +758 s, took c23 at +791 s (33 s later)
  and c28; after generation 0 the restarted worker replayed the update (50.7 s) and verified 313eaa82, then scored 6
  candidates of generation 1. 1 expiry, no duplicate, no quarantine. Generation 0 cost 38–45 s more than R2/R3 (~3%).
  Same-GPU candidates vs R1: 25/25 rewards equal; other-GPU: mean |diff| 0.0084, z cosine 0.9994. Figure
  `img/v2/fig-v2-q35-fault-vi.png` in the report folder.

What this does NOT show: 2 generations per run, one task; vLLM answers are reproducible only per GPU model, so a mixed
re-run is not the same model; the original ES could not be run on Qwen3.5 (vLLM 0.11 has no Qwen3.5), so the 50-minute
estimate for its 8.4 GB broadcast is inferred from the 988 MB measurement of B, not measured.
