# Original ES comparison and HeteroES lab evidence, 2026-12-03

## Cross-device weight reproducibility

The unmodified numerical settings of the home Countdown reference reproduce the full generation-0 and generation-1 weight SHA-256 values on both the two-GPU and three-GPU lab runs. All selected GPUs contributed committed candidates in every generation of these two runs. The three-GPU run combined native Linux, Windows and WSL2. Worker startup events show a private Tailscale route and a public HTTPS tunnel within the same run.

| Worker | GPU | OS | Observed connection to the coordinator |
| --- | --- | --- | --- |
| Nhân `cli-3dacd1745773` | RTX 5070 Ti | Linux | Tailscale address on the local coordinator machine |
| Quang `desktop-e9e5ff64b01e` | RTX 3060 | Windows | Public HTTPS tunnel, replay-only transport |
| Thảo `cli-bbd779bea62f` | RTX 3060 | Linux under WSL2 | Tailscale between machines |

| Lab run | Generation | Seconds | Committed candidates | Audit selected / completed / matched | Child SHA-256 |
| --- | ---: | ---: | --- | --- | --- |
| [2gpu-smoke-1g](artifacts/lab/2gpu-smoke-1g-result.json) | 0 | 315.715 | Nhân 24, Quang 6 | 0/0/0 | `7b8534e12410cb49d043a7dc4fa0e69f00e7989415460a7d65caf3fb1f86f3e5` |
| [2gpu-2g](artifacts/lab/2gpu-2g-result.json) | 0 | 323.053 | Nhân 25, Quang 5 | 0/0/0 | `7b8534e12410cb49d043a7dc4fa0e69f00e7989415460a7d65caf3fb1f86f3e5` |
| [2gpu-2g](artifacts/lab/2gpu-2g-result.json) | 1 | 297.545 | Nhân 24, Quang 6 | 0/0/0 | `66b7de87d92a76dba40a6092a614ac7aad5ec8e924fc0b15653671eae033057d` |
| [3gpu-2g](artifacts/lab/3gpu-2g-result.json) | 0 | 248.245 | Nhân 19, Thảo 6, Quang 5 | 0/0/0 | `7b8534e12410cb49d043a7dc4fa0e69f00e7989415460a7d65caf3fb1f86f3e5` |
| [3gpu-2g](artifacts/lab/3gpu-2g-result.json) | 1 | 236.309 | Nhân 19, Thảo 6, Quang 5 | 0/0/0 | `66b7de87d92a76dba40a6092a614ac7aad5ec8e924fc0b15653671eae033057d` |

The source spec uses `auditRate: 0.0`, and the generation log records the audit counters at zero. The reference checkpoint comparison is against the complete parent and child hashes. The public-tunnel worker performs its own inference and applies the pinned update records. Nhựt's GPU was occupied by another project, so the strict two-GPU run used Nhân and Quang, and the third GPU was Thảo's. The four-GPU configuration awaits an available fourth physical GPU.

The lab imported the three Countdown splits directly to preserve the full dataset document SHA-256 `c4647b95e9d6c9046aa8ba5a4c11fa65e40664176ce8305a5f2158e26e08827c` and the exact evaluation-row order. The two revision fields in the lab recipe identify the Hugging Face revision, while the standalone recipe uses a revision derived from the same local files. All seven model and tokenizer file SHA-256 values coincide. The fixed candidate seed namespace and Python scorer digest were also verified. [Dataset receipt](artifacts/lab/dataset.json), [lab configuration](artifacts/lab/3gpu-2g-config.json), [local recipe](artifacts/heteroes/runs/strict-c64-g1/recipe.json), [worker routes](artifacts/lab/3gpu-2g-routes.json).

### Worker occupancy and network counters

Busy time is the union of lease intervals in the coordinator ledger within each generation window. Idle time is the remainder of the window. The metrics files also record executor-reported CUDA seconds and receipt coverage. Use generation wall time from the matching generation event.

| Run | Gen | Worker | Candidates | Lease busy (s) | Lease idle (s) | Interface | RX bytes | TX bytes |
| --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 2gpu-smoke-1g | 0 | Nhân | 24 | 311.010 | 3.566 | — | — | — |
| 2gpu-smoke-1g | 0 | Quang | 6 | 272.105 | 42.471 | — | — | — |
| 2gpu-2g | 0 | Nhân | 25 | 317.759 | 3.587 | — | — | — |
| 2gpu-2g | 0 | Quang | 5 | 208.364 | 112.982 | — | — | — |
| 2gpu-2g | 1 | Nhân | 24 | 290.997 | 6.534 | tailscale0 | 321,466 | 2,204,286 |
| 2gpu-2g | 1 | Quang | 6 | 257.425 | 40.106 | WiFi | 1,538,520 | 6,927,773 |
| 3gpu-2g | 0 | Nhân | 19 | 243.555 | 3.482 | tailscale0 | 1,643,062 | 2,380,725 |
| 3gpu-2g | 0 | Quang | 5 | 201.588 | 45.449 | WiFi | 1,044,737 | 5,240,795 |
| 3gpu-2g | 0 | Thảo | 6 | 225.922 | 21.114 | tailscale0 | 486,399 | 1,272,232 |
| 3gpu-2g | 1 | Nhân | 19 | 229.577 | 6.984 | tailscale0 | 1,498,512 | 1,933,904 |
| 3gpu-2g | 1 | Quang | 5 | 193.821 | 42.740 | WiFi | 958,162 | 4,970,454 |
| 3gpu-2g | 1 | Thảo | 6 | 221.057 | 15.504 | tailscale0 | 127,802 | 1,193,770 |

Linux and WSL2 use `/proc/net/dev` through the lab's host telemetry. Native Windows uses `Get-NetAdapterStatistics`. Deltas come from samples nearest the open and completion timestamps, with offsets retained in the metric files. These are host-interface byte counts over approximately one generation, including concurrent traffic on each interface. The sampling started after the smoke run and after generation 0 of the second run had opened. The three-GPU run has both endpoints measured for every worker in both generations. [Two-GPU metrics](artifacts/lab/2gpu-2g-metrics.json), [three-GPU metrics](artifacts/lab/3gpu-2g-metrics.json).

A full BF16 tensor set with 494,032,768 scalars is 988,065,536 bytes. This is the computed model-weight payload for a receiving GPU in one ES-at-Scale broadcast. It is a payload calculation based on the source broadcast and model size.

### Controlled worker withdrawal and rejoin (E4)

Run `bafdddbc5db64cd892dbb2fe46d402bf` began with all three workers. The lab requested contribution OFF 0.405 s after Thảo received candidate `g0/c0`, and requested contribution ON 60.126 s later. Thảo's worker completed its in-flight candidate before exiting. The membership ledger applied LEAVE and JOIN at the start of generation 1. Thảo returned to producing committed candidates in that generation. This is a controlled withdrawal using the lab's normal lifecycle operation.

| Generation | Seconds | Nhân candidates | Quang candidates | Thảo candidates | Audit selected / completed / matched | Child SHA-256 |
| ---: | ---: | ---: | ---: | ---: | --- | --- |
| 0 | 296.980 | 23 | 6 | 1 | 0/0/0 | `7b8534e12410cb49d043a7dc4fa0e69f00e7989415460a7d65caf3fb1f86f3e5` |
| 1 | 250.243 | 19 | 5 | 6 | 0/0/0 | `66b7de87d92a76dba40a6092a614ac7aad5ec8e924fc0b15653671eae033057d` |

[Run result](artifacts/lab/3gpu-fault-2g-result.json), [intervention receipt](artifacts/lab/3gpu-fault-2g-fault.json), [lease and membership evidence](artifacts/lab/3gpu-fault-2g-membership-proof.json), [worker metrics](artifacts/lab/3gpu-fault-2g-metrics.json).

## Benchmark and implementation

The training configuration is Countdown, Qwen2.5-0.5B-Instruct revision `7ae557604adf67be50417f59c2c2f167def9a775`, population 30, sigma 0.001, alpha 0.0005, 200 prompts per candidate, up to 512 generated tokens, greedy decoding and z-score coefficients. The Countdown prompt and reward come from the upstream ES repository. HeteroES uses the prompt text as supplied, with a pinned copy of the Python reward and a fixed candidate seed namespace. ES-at-Scale logs record seed 42. Separate numerical recipes define the two implementations.

The published ES-at-Scale setup at `574a9d134da1ffce2a8bb812019899e5c96b588a` documents Linux as a prerequisite. The trainer selects local CUDA devices and starts a local Ray instance. Its vLLM workers form a PyNccl group, and the trainer broadcasts the updated weights each iteration. The published entry point is designed for one Linux host. Its evaluation loop schedules fixed rounds and waits for the engines in each round. [Published requirements](https://github.com/VsonicV/es-at-scale/blob/574a9d134da1ffce2a8bb812019899e5c96b588a/README.md#L56-L60), [CUDA and Ray setup](https://github.com/VsonicV/es-at-scale/blob/574a9d134da1ffce2a8bb812019899e5c96b588a/es_at_scale/trainer/es_trainer.py#L67-L73), [weight broadcast](https://github.com/VsonicV/es-at-scale/blob/574a9d134da1ffce2a8bb812019899e5c96b588a/es_at_scale/trainer/es_trainer.py#L422-L450), [PyNccl workers](https://github.com/VsonicV/es-at-scale/blob/574a9d134da1ffce2a8bb812019899e5c96b588a/es_at_scale/utils/worker_extension.py#L7-L20), [candidate rounds](https://github.com/VsonicV/es-at-scale/blob/574a9d134da1ffce2a8bb812019899e5c96b588a/es_at_scale/trainer/es_trainer.py#L460-L490).

## Home baselines

| Implementation | Device | Recorded training times (s) | Peak memory from nvidia-smi (MiB) |
| --- | --- | --- | --- |
| ES-at-Scale, vLLM 0.11.0 and BF16 | RTX 5070 Ti, Core i7-14700KF | 124.656, 104.538, 103.135 | 13,552 |
| HeteroES strict FP16, chunk 32 | Same home GPU | 488, 464 | 3,404 |
| HeteroES strict FP16, chunk 64 | Same home GPU | 386 | 4,492 |

The home reference child SHA-256 after generation 0 is `7b8534e12410cb49d043a7dc4fa0e69f00e7989415460a7d65caf3fb1f86f3e5` for both HeteroES chunk settings. The generation-1 reference with chunk 32 is `66b7de87d92a76dba40a6092a614ac7aad5ec8e924fc0b15653671eae033057d`. Full generation records and candidate rewards are in the HeteroES reference files. The original sources live under `~/heteroes-experiments/esgoc-20261203/`, with logs in `logs/`, `heteroes/logs/` and `heteroes/runs/strict-c{32-g2,64-g1}/`.

## Original ES on the rented host

The host had a 12-core Xeon E5-2680 v3, 62 GiB RAM, four RTX 5070 Ti cards with 16,303 MiB reported per card, driver `580.126.09`, and Linux `5.15.0-171-generic`. The log records vLLM 0.11.0, PyTorch 2.8.0+cu128, transformers 4.57.6 and Ray 2.60.1. Timing ratios below are within this host. Three iterations were recorded. The recovered launcher passes `--n-iterations 2`, and upstream checks the stop condition after incrementing the counter. [Upstream stopping condition](https://github.com/VsonicV/es-at-scale/blob/574a9d134da1ffce2a8bb812019899e5c96b588a/es_at_scale/trainer/es_trainer.py#L618-L631).

| RTX 5070 Ti count | Recorded iteration times (s) | Mean of iteration 2 and 3 (s) | Within-host ratio, 1 GPU divided by this mean |
| ---: | --- | ---: | ---: |
| 1 | 314.107, 253.091, 249.281 | 251.186 | 1.00× |
| 2 | 142.700, 139.417, 135.560 | 137.489 | 1.83× |
| 4 | 78.678, 79.444, 76.204 | 77.824 | 3.23× |

### Reward reproducibility

Compared by candidate seed, all 30 seeds match the home one-GPU run in each of the three iterations. Differing candidate rewards per iteration are `0/30, 0/30, 0/30` for the rented one-GPU run, `29/30, 30/30, 28/30` for two GPUs, and `29/30, 30/30, 30/30` for four GPUs. This measures sensitivity to GPU count on this original ES configuration. The mechanisms behind the differences require a separate experiment.

Sources on the workstation are `vast/esgoc/logs/{host-info.txt,gpus.csv,run_on_vast.log,esgoc-*}` and `vast/reproducibility-original-es.txt`. The reward counts were checked independently against the raw logs.

## Same-host comparison on a second rented host (EPYC, 2026-12-04)

Host 63931095: AMD EPYC 7R32 (48 cores, 96 threads), four RTX 5070 Ti (16,303 MiB each), driver `580.95.05` (CUDA 13.0). HeteroES ran with `run_suite.sh --minor-compatible` (CUDA 13.2 NVRTC on a 13.0 driver; preflight passed), spec `strict_b22_v1`, eval chunk 64, one generation per GPU count. Original ES ran three iterations per GPU count with the same launcher as on the first host. Two launcher bugs were fixed on the host during the run and are recorded in the copied scripts: the 1-GPU success marker was touched by hand because the iteration counter also matched vLLM's "Graph capturing finished in" line ([note](artifacts/vast/epyc-63931095/baseline-logs/esgoc-1gpu-it3.success-note)), and the 150 s gate line was removed from `run_suite.sh`. The host was destroyed afterwards ([receipt](artifacts/vast/epyc-63931095/destroy-receipt.json)).

| GPUs | Original ES iterations (s) | Original ES mean of iter. 2–3 (s), ratio | HeteroES generation 0 (s), ratio | HeteroES candidates per GPU | HeteroES weight SHA-256 after gen. 0 |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | 185.22, 178.35, 175.75 | 177.05, 1.00× | 798.14, 1.00× | 30 | `7b8534e1…` |
| 2 | 101.44, 99.01, 96.85 | 97.93, 1.81× | 396.28, 2.01× | 15 / 15 | `7b8534e1…` |
| 4 | 57.78, 57.86, 57.10 | 57.48, 3.08× | 233.29, 3.42× | 8 / 8 / 7 / 7 | `7b8534e1…` |

`7b8534e1…` is the same generation-0 hash as the home one-GPU run and every lab run. Original ES also split 8/8/7/7 on four GPUs, so 30/8 = 3.75× is the ceiling for both. Both systems ran slower on this host than at home (original ES 177 vs 104 s, HeteroES 798 vs 386 s); the cause was not isolated, so only within-host ratios and within-host comparisons between the two systems are used. [comparison.json](artifacts/vast/epyc-63931095/comparison.json).

Original ES rewards, compared by seed: for each GPU count (1, 2, 4) the per-candidate rewards on this host equal those of the first rented host in all three iterations (0/30 differing). Against one GPU, two GPUs differ in 29/30, 30/30, 28/30 and four GPUs in 29/30, 30/30, 30/30, as on the first host. The dependence on GPU count is therefore deterministic for a fixed GPU count, not run-to-run noise.

## Four-GPU lab run with a rented Ada GPU (run 605d7234, 2026-12-04)

Workers: RTX 5070 Ti (Linux, coordinator host), RTX 3060 (native Windows Worker app, Cloudflare Tunnel), RTX 3060 (WSL2, Tailscale), RTX 4070 Ti Super rented (vast 63925768, Linux, Cloudflare Tunnel). Two generations, 213 and 190 s; candidates per worker 16/3/5/6 then 15/4/5/6; weight hashes after generations 0 and 1 equal the home one-GPU reference (`7b8534e1…`, `66b7de87…`). The Ada host alone gave the generation-0 hash in 853 s ([parity log](artifacts/vast/ada-63925768/parity.log)). The rental was destroyed ([receipt](artifacts/vast/ada-63925768/destroy-receipt.json)) and worker contributions were restored afterwards. [result](artifacts/lab/4gpu-ada-2g-result.json), [routes](artifacts/lab/4gpu-ada-2g-routes.json), [metrics](artifacts/lab/4gpu-ada-2g-metrics.json).

## Decoder ladder on one Countdown generation (E6)

Generation 0 of the same configuration with each HeteroES decoder, RTX 5070 Ti and RTX 3060 (WSL2): `strict_b22_v1` 392 s, 6,000/6,000 identical answers; `hf_compact` 1,105 s and `hf_generate` 1,426 s, 5,997/6,000 (the same three answers differ in both); `hf_fp32_cpu_guard_v1` 5,506 s, 6,000/6,000 with 6,571 and 6,575 CPU recomputations. All 30 rewards match across the two GPUs for every decoder; the three `hf_*` decoders share weight hash `eed4d4dd…`, distinct from the strict decoder's. [summary.json](artifacts/heteroes/e6-decoders/summary.json).

## Precision, scheduling simulation and GRPO memory

- `precision-qwen05.json` covers 494,032,768 parameters. Relative rounding error for the requested update (L2) was 32.26% for BF16 and 4.40% for FP16 with FP32 accumulation as modeled in the probe. The BF16 add/subtract probe left 8.44% of elements changed after one cycle and 50.57% after 30 cycles. The 30-cycle drift was 76.01% of the L2 norm of one requested update.
- `schedule-sim.json` is a **simulation**. Adding one RTX 3060 to two RTX 5070 Ti cards changes modeled fixed-round time from 235.5 s to 385.4 s (+63.7%), and modeled pull time from 234.6 s to 201.3 s (−14.2%). The simulated RTX 3060 candidate cost is 2.5 times that of the RTX 5070 Ti.
- The local TRL 0.24 GRPO probe on RTX 5070 Ti used the same Countdown task with group size 8 and a 512-token cap. Qwen2.5-0.5B completed three steps with gradient checkpointing and microbatch 2, reaching 9.50 GiB allocated and 11.11 GiB reserved in PyTorch. The tested 0.5B configuration without checkpointing reached OOM at 13.96 GiB allocated. Both tested 1.5B configurations reached OOM on the 16 GiB device, at about 14.23 GiB allocated. The JSON results and VRAM traces are under `logs/grpo-*` in the original experiment.

## What this does NOT show

The weight results cover two generations of the pinned Countdown configuration on the devices and paths listed above. The lifecycle test covers controlled withdrawal and rejoin. The component and end-to-end times document these runs. Learning quality and controlled speed comparisons require dedicated experiments.
