# Default vLLM on an RTX 5070 Ti and a separate RTX 3060 under WSL2

Measured 2026-12-12 with Qwen2.5-0.5B-Instruct, full weights, FP16, vllm_greedy_v1, vLLM 0.32.0,
PyTorch 2.13.0+cu132 and a 0.55 worker memory share. Both hosts used Linux Worker runtime
f4b86d49f513 with separate vLLM dependencies. The 3060 (12 GiB) used a temporary WSL2 environment
with the WSL driver libraries on its library path. The first CUDA probe failed before that change.
The coordinator ran on the 5070 Ti host. The two hosts communicated over Tailscale.

## Standalone Recipe v3 measurement

The runs in [throughput.json](throughput.json) have matching recipe, plan and input hashes.
Each used 30 candidates per generation, 200 Countdown prompts per candidate, a limit of 512 new
tokens per prompt, the esgoc-countdown scorer, sigma 0.001 and alpha 0.0005.
Intervals are differences between consecutive coordinator generation_done timestamps.
We exclude the first generation to reduce startup effects. Each mean covers two intervals.

| Workers | Generation 1 (s) | Generation 2 (s) | Mean (s) | Results committed |
| --- | ---: | ---: | ---: | --- |
| 5070 Ti alone | 83.48 | 83.45 | 83.47 | 90 |
| 5070 Ti and 3060 | 68.56 | 63.72 | 66.14 | 71 and 19 |

The mean interval fell by 20.8%. The 3060 contributed 4, 8 and 7 results.
Peak sampled device memory was 10,865 MiB on the 5070 Ti in both runs and 7,770 MiB on the 3060.
Samples include other processes and driver allocations. The local Tailscale interface received
2,704,389 bytes and sent 1,471,567 bytes over about 132 seconds spanning the last two intervals.
These counters include monitoring and SSH traffic and exclude initial model and runtime staging.

### How the two runs differed

Generation 0 started from the same weights, seeds, signs and batch. All 5,200 answer strings
for the 26 candidates evaluated on the 5070 Ti in both runs matched. Of the other 800 answers,
278 differed when the 3060 evaluated those four candidates. All four mean rewards changed.
The first updates therefore produced different child hashes. Comparisons at later generations
would start from different weights. The comparison uses stored answer strings grouped by candidate
index and prompt order. It does not count token differences.

With audit rate 1.0, the coordinator closed all three audit rounds in each run with
insufficient_workers. The two GPU types belong to different scoring classes. Neither run has
any audit verdict, quarantine or expired attempt. See the [same-GPU check](../2026-12-12-vllm-default/README.md)
for the separate 16/16 matching audit result.

Each worker verified the first two updates against its own run's coordinator before taking work
in the next generation. Offline evaluation rebuilt all three checkpoints of each run on the 5070 Ti
and scored 100 validation rows per checkpoint. Each SHA-256 matched the corresponding ledger entry.
The initial offline evaluation failed because the loader omitted the recorded decoder. Commit
91f702b7 fixes the evaluation command and adds a regression test. Reverting that line in a scratch
copy failed the test. The training runs used the packaged runtime throughout.

## Interruption during an active lease

[recovery.json](recovery.json) covers a separate private managed coordinator and two run_worker
processes. Each generation had 20 candidates, 64 training prompts and a 256-token cap. The
declarative Countdown scorer used integer targets. Workers ran with replay always and no bulk
downloads. Both reported executor_ready before generation 0.

We terminated the 3060 test process during the first attempt on g0/c1. The coordinator reassigned
that candidate to the 5070 Ti 60.101 seconds after the initial lease began. Attempt 2 supplied the
only committed reward, 0.0171875. The restarted 3060 worker used the same worker ID and an empty
cache. It verified two updates and supplied six results in the remaining two generations.

The ledger contains 61 attempts, one expiry, 60 distinct results and no quarantines. Audit pairing
was unavailable in all three generations. Validation selected generation 2. Export and independent
reload passed on 32 test prompts. The temporary WSL2 environment was removed after receipt checks.

## What this does NOT show

This exercise bypassed public signup, device approval and the browser. It covered the standalone
runtime and the managed computation path with a fixed two-worker roster. Restarting a process
does not test dynamic enrollment, coordinator failure or a machine reboot. It leaves same-class
cross-host audits, native Windows vLLM and the full November acceptance matrix untested.
These short runs provide no estimate of learning quality or general speedup. The two hosts differ
in hardware and operating environment, and generation lengths can change with their answers.
