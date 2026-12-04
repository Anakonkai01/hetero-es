# strict_generic spike: same logits bit for bit on CPU and RTX 5070 Ti, 2026-12-04

Code: branch `spike/strict-generic`, commit `1addfad0` (`runtime/src/heteroes/strict/generic_mode.py`,
`runtime/scripts/probe_strict_generic.py`, `runtime/tests/eval/test_strict_generic_mode.py`). Source identity in every
receipt: `strict_generic_spike_v0`, sourceSha256 `dd6e2820…`, `hardwareQualified: false`.

## Method

The model's own Hugging Face eager code (transformers 5.17, PyTorch 2.13.0+cu132, `attn_implementation="eager"`, float32
weights widened exactly from the checkpoint) runs under a `TorchDispatchMode` that rewrites floating-point ops:

- matrix products (`linear`, `matmul`, `mm`, `addmm`, `bmm`) and reductions (`sum`, `mean`, the softmax denominator) use
  the B22 row contract: each row is quantized to signed 22-bit integers with one power-of-two scale, and the dot or sum is
  computed exactly in integers (int8 limbs with `torch._int_mm` for linear layers; 11-bit limbs in FP64 for attention,
  where every partial sum is an integer below 2^53). Integer addition is associative, so the result does not depend on
  summation order, hardware, batch size or padding. The exact integer becomes FP32 by one fixed recipe.
- `exp`, `sin`/`cos`, `rsqrt` and `silu` use the existing reference sequences in `reference_ops`, built only from IEEE
  add and multiply; division runs in FP64 with a device-tensor divisor; RoPE frequencies are recomputed with decimal
  arithmetic instead of the CPU `pow`.
- Data movement, comparisons and IEEE add/sub/mul/sqrt pass through. Any other floating-point op raises
  `UnsupportedOp` (fail closed); the tests check `tanh`, `sigmoid`, `log_softmax`, `layer_norm`, `pow(x, 3)`, floor
  division, training-mode dropout and FP16 arithmetic are refused.

An early version let `linear`/`matmul` decompose while the mode was inactive, which silently used vendor GEMM. The op
census exposed it; those ops now have explicit exact handlers and other composites are refused.

## Results

Greedy decoding, KV cache, batch 1, 4 chat prompts, up to 32 new tokens each. Each receipt stores every generated token
and the SHA-256 of the full float32 logit vector (151,936 values) at every step.

| Model | Steps compared | Same token, CPU vs GPU | Same logit SHA-256, CPU vs GPU | Same tokens as plain HF FP32 (GPU) |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5-0.5B-Instruct (`qwen2`) | 101 | 101/101 | 101/101 | 101/101 |
| Qwen3-0.6B (`qwen3`, q/k norm; not supported by `strict_b22_v1`) | 94 | 94/94 | 94/94 | 94/94 |

CPU: Intel Core i7-14700KF (PyTorch CPU capability AVX2). GPU: RTX 5070 Ti (SM120). Unit tests: 17 CPU tests pass; the
opt-in GPU test (`HETEROES_GPU_ACCEPTANCE=1`) checks that exact mm, bmm, softmax and mean give the same bits on CPU and GPU.

Speed (median seconds per generated token after the first, batch 1): spike 0.548 s (Qwen2.5-0.5B) and 0.842 s (Qwen3-0.6B)
on the GPU, 0.66 s and 0.876 s on the CPU; plain HF FP32 eager on the GPU 0.0066 s and 0.0088 s. The spike is about 80–95
times slower than plain eager at batch 1: it is unoptimized Python (dozens of small kernels per quantization) and was
written to test correctness, not speed.

## What this does NOT show

- Only one GPU architecture (SM120) and one CPU were compared, on the same machine. No RTX 3060, no Ada, no Windows.
- Only greedy decoding at batch 1, four prompts, at most 32 tokens. Batch and padding invariance are shown by unit tests
  on the components, not by a model-level run with padded batches.
- Agreement with plain HF FP32 on these 195 tokens is not a quality guarantee; the 22-bit row quantization changes logits
  slightly, and on other inputs a near-tie can produce a different token than FP32.
- Not integrated with the ES runtime, the lab, qualification or audits; no ES generation was run with it.
- The speed numbers are for this unoptimized spike only, not a projection for an optimized decoder.
- Two model families (Qwen2, Qwen3). Gemma, Phi, Llama 3.x scaling, sliding window, MoE were not tried.
