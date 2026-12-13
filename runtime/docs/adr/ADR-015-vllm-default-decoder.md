# ADR-015 — `vllm_greedy_v1`: the vLLM decoder is the default Recipe v3 decoder

Status: accepted, owner decision of 2026-12-12 ("đưa vLLM thành bộ chính luôn"; the CPU-reference decoder is dropped).
Builds on the experimental decoder of 2026-12-09 (`heteroes.eval.vllm_backend`, evidence
`docs/evidence/2026-12-10-mixed-gpu-qwen35-decoders` on `evidence-archive`) and on the two-layer view of a generation.

## Context

A generation has two layers. The WEIGHT layer (noise, perturbation, restore, update, weight hash) must be bit-exact on
every machine, because machines rebuild the weights from seeds instead of receiving them. The ANSWER layer turns a
candidate's weights into answers and a reward. The strict decoder makes the answer layer exact on every GPU tried, but
is about 4–5 times slower than vLLM and supports the Qwen2, Llama and Mistral families only. vLLM over the bit-exact
weights gave, on 0.5B–4B models and three GPU generations: the same weight hashes everywhere, answers equal between two
workers of the same GPU model, and between different GPU models rewards that differ by 0.0035–0.0053 against a spread of
0.164 between candidates (update direction cosine 0.9998–0.9999 for Qwen3.5-4B).

## Decision

1. The decoder value is `vllm_greedy_v1` (formerly `vllm_greedy_experimental`, never offered by the lab; its recorded
   runs stay readable at their own commits). It is the first entry of `V3_DECODE_ENGINES` and `DEFAULT_V3_DECODER`:
   the SDK, the lab CLI, the lab API and the web form use it when a Recipe v3 run names no decoder. `strict_b22_v1`,
   `hf_compact` and `hf_generate` stay selectable. `hf_fp32_cpu_guard_v1` is removed (an experiment; its evidence stays
   on `evidence-archive`).
2. Recipe rules are unchanged: FP16 evaluation of the live weights, full or subset weight space (no LoRA), dataset
   workloads, greedy decoding with the pinned generation config.
3. Audits run at the usual rate but pair two workers only when both reported the same SCORING CLASS with their lease:
   GPU model, vLLM, PyTorch and CUDA builds, and the engine settings that decide batching
   (`vllm_backend.scoring_class`). A pending audit with no admitted worker of the original's class is closed at once
   (`insufficient_workers`) instead of idling every GPU for the auditor wait.
4. The lab offers it. Every selected device must report vLLM in its self-test (`vllmVersion`, Linux or WSL2), and the
   coordinator must have a GPU: it holds the model inside a small vLLM engine of its own (`role="coordinator"`, sized
   to leave a worker room on the same GPU for small models), validates and tests with it, and exports through a
   Hugging Face copy rebuilt on the CPU. Device qualification for a vLLM run is the weight-layer one (the engine's key):
   what must agree across devices is the weight layer.

## Consequences

- A run on mixed GPU models is not reproducible exactly: which GPU scores a candidate decides its reward. The weight
  chain of the run is still bit-exact and replayable from the ledger, which stores the rewards. Cross-GPU-model audits
  are impossible with this decoder; a run that needs them chooses `strict_b22_v1`.
- A device without vLLM (native Windows, no CUDA) cannot join a vLLM run; the lab says so and suggests another decoder.
- A local SDK run defaults to the GPU (`train(device=None)`); a CPU run names a Hugging Face decoder.
- The command-line Worker for Linux and WSL2 installs vLLM 0.32.0 from its pinned lock file (2026-12-13, `--no-deps`:
  vLLM declares a torchaudio built for another torch and runs without it). A device reports `vllmVersion` only when a
  C compiler is there for Triton. The native Windows app does not install vLLM.
- Not done here: a coordinator engine shared with a worker for models whose
  two weight sets do not fit on one GPU (such a worker then fails to start and the lab reports it).
