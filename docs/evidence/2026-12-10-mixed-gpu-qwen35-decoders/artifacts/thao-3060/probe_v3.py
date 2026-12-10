"""(v3 copy: FP16 or BF16 weights, for vLLM 0.32 batch-invariant and BF16 runs.) How much do ES rewards change when vLLM scores the SAME candidates on a different GPU?

Scores ES generations with vLLM, identically on several machines. Perturbations come from an integer bit stream (numpy
PCG64 bytes, Irwin-Hall of four bytes) and exact float32 multiply/add on the CPU, then FP16 round-to-nearest, so they do
not depend on the GPU; the SHA-256 of every perturbed weight set is recorded so machines can prove they scored
identical models.

Tasks:
  esgoc     the 200 training questions of ES at scale, its raw prompt and grader (0.1 x format + answer), 512 tokens
  heteroes  the 250 validation questions of the HeteroES Countdown campaign, chat template, HeteroES scorer
            (1 correct, 0.1 other answer, 0 none), 384 tokens, repetition penalty 1.1 (as HeteroES greedy decoding)

--generations 1 (default) scores one generation around the given weights (no update). --generations K > 1 runs K ES
generations: z-scored rewards, update (alpha / N) * sum z_i eps_i accumulated in float32 in candidate order on the
CPU, FP16 publication (ES at scale's update rule with HeteroES's exact accumulation). Each machine follows its OWN
rewards, so the weight SHA chains show whether runs on different GPUs stay identical.

    python probe_vllm_rewards.py --out run.json.gz [--task esgoc] [--model DIR] [--generations 1]
"""

import argparse
import gzip
import hashlib
import json
import math
import os
import platform
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
BASE_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
SIGMA = 0.001
CHUNK = 1 << 24  # elements per noise chunk (even, so 4-byte draws stay aligned to PCG64 64-bit outputs)
IRWIN_HALL_STD = float(np.sqrt(4 * (256**2 - 1) / 12))


def _noise_chunk(rng, count, scale):
    """sigma-scaled float32 noise: Irwin-Hall of four bytes, centred, exact integers, one IEEE float32 product."""
    words = np.frombuffer(rng.bytes(4 * count), dtype=np.uint32)
    sums = (words & 0xFF) + ((words >> 8) & 0xFF) + ((words >> 16) & 0xFF) + (words >> 24)
    return (sums.astype(np.int32) - 510).astype(np.float32) * scale


def _bits(tensor):
    """Storage bytes of a CPU tensor as a numpy array (bfloat16 as its int16 bits)."""
    import torch

    return tensor.view(torch.int16).numpy() if tensor.dtype == torch.bfloat16 else tensor.numpy()


def _widen(tensor):
    """Exact float32 values of an FP16 or BF16 CPU tensor, flattened."""
    import torch

    if tensor.dtype == torch.bfloat16:
        return (tensor.view(torch.int16).numpy().reshape(-1).astype(np.uint16).astype(np.uint32) << 16).view(np.float32)
    return tensor.numpy().reshape(-1).astype(np.float32)


def _narrow(values, dtype):
    """Round float32 to the storage dtype, nearest-even; BF16 by integer arithmetic on the bits (finite values)."""
    import torch

    if dtype == torch.bfloat16:
        u = values.view(np.uint32)
        return ((u + np.uint32(0x7FFF) + ((u >> 16) & np.uint32(1))) >> 16).astype(np.uint16).view(np.int16)
    return values.astype(np.float16)


def _tensor(array, like):
    import torch

    out = torch.from_numpy(array).view(like.shape)
    return out.view(torch.bfloat16) if like.dtype == torch.bfloat16 else out


def _rng(generation, candidate, index):
    key = [20261209, int(candidate), int(index)] if generation == 0 else [20261209, int(generation), int(candidate), int(index)]
    return np.random.Generator(np.random.PCG64(key))


class NoiseExtension:
    """Mixed into vLLM's worker (worker_extension_cls)."""

    def _digest(self, tensors):
        digest = hashlib.sha256()
        for n in self._probe_names:
            digest.update(n.encode())
            digest.update(_bits(tensors[n]).tobytes())
        return digest.hexdigest()

    def probe_snapshot(self):
        model = self.model_runner.model
        self._probe_names = sorted(name for name, _ in model.named_parameters())
        params = dict(model.named_parameters())
        self._probe_base = {n: params[n].detach().to("cpu", copy=True).contiguous() for n in self._probe_names}
        digest = hashlib.sha256()
        for n in self._probe_names:  # v1 receipts included the dtype string; keep that identity
            digest.update(n.encode())
            digest.update(str(self._probe_base[n].dtype).encode())
            digest.update(_bits(self._probe_base[n]).tobytes())
        return {"sha256": digest.hexdigest(), "elements": sum(t.numel() for t in self._probe_base.values()),
                "tensors": len(self._probe_names), "dtype": str(next(iter(self._probe_base.values())).dtype)}

    def probe_perturb(self, generation, candidate, sigma):
        import torch

        params = dict(self.model_runner.model.named_parameters())
        digest = hashlib.sha256()
        scale = np.float32(sigma / IRWIN_HALL_STD)
        for index, name in enumerate(self._probe_names):
            like = self._probe_base[name]
            base = _widen(like)
            rng = _rng(generation, candidate, index)
            parts = []
            for start in range(0, base.size, CHUNK):
                stop = min(start + CHUNK, base.size)
                parts.append(_narrow(base[start:stop] + _noise_chunk(rng, stop - start, scale), like.dtype))
            out = np.concatenate(parts)
            digest.update(name.encode())
            digest.update(out.tobytes())
            params[name].data.copy_(_tensor(out, like))
        torch.cuda.synchronize()
        return digest.hexdigest()

    def probe_restore(self):
        import torch

        params = dict(self.model_runner.model.named_parameters())
        for name in self._probe_names:
            params[name].data.copy_(self._probe_base[name])
        torch.cuda.synchronize()
        return True

    def probe_update(self, generation, coefficients, sigma):
        """base <- fp16(fp32(base) + sum_i coefficients[i] * eps_i), float32, candidate order; returns the new SHA."""
        import torch

        scale = np.float32(sigma / IRWIN_HALL_STD)
        weights = [np.float32(c / sigma) for c in coefficients]  # eps_i = (sigma-scaled noise) / sigma
        for index, name in enumerate(self._probe_names):
            like = self._probe_base[name]
            base = _widen(like)
            rngs = [_rng(generation, candidate, index) for candidate in range(len(coefficients))]
            parts = []
            for start in range(0, base.size, CHUNK):
                stop = min(start + CHUNK, base.size)
                total = np.zeros(stop - start, dtype=np.float32)
                for rng, weight in zip(rngs, weights):
                    total += _noise_chunk(rng, stop - start, scale) * weight
                parts.append(_narrow(base[start:stop] + total, like.dtype))
            self._probe_base[name] = _tensor(np.concatenate(parts), like).clone()
        self.probe_restore()
        return self._digest(self._probe_base)

    def probe_save(self, path):
        import torch

        torch.save({n: self._probe_base[n] for n in self._probe_names}, path)
        return True


def load_task(task, tokenizer):
    if task == "esgoc":
        from countdown_grader import countdown_reward_fn

        rows = json.load(open(os.path.join(HERE, "countdown200.json")))

        def grade(text, row):
            info, reward = countdown_reward_fn(text, {"numbers": row["numbers"], "target": row["target"]})
            return reward, info["answer_reward"], info["format_reward"]

        return rows, [r["context"] for r in rows], grade, 512, "countdown200.json", 1.0
    if task == "heteroes":
        import heteroes_countdown

        rows = json.load(open(os.path.join(HERE, "heteroes_validation.json")))
        prompts = [tokenizer.apply_chat_template([{"role": "user", "content": r["prompt"]}], tokenize=False,
                                                 add_generation_prompt=True) for r in rows]

        def grade(text, row):
            reward = heteroes_countdown.score(text, row)
            return reward, 1.0 if reward == 1.0 else 0.0, 1.0 if reward > 0 else 0.0

        # HeteroES greedy decoding applies the generation config's repetition penalty (Qwen2.5: 1.1)
        return rows, prompts, grade, 384, "heteroes_validation.json", 1.1
    raise SystemExit(f"unknown task {task}")


def zscores(values):
    mean = sum(values) / len(values)
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))
    return [0.0 if std == 0 else (v - mean) / std for v in values]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--task", default="esgoc", choices=["esgoc", "heteroes"])
    parser.add_argument("--model", default=BASE_MODEL)
    parser.add_argument("--candidates", type=int, default=30)
    parser.add_argument("--questions", type=int, default=0, help="0 = all of the task")
    parser.add_argument("--generations", type=int, default=1)
    parser.add_argument("--alpha", type=float, default=SIGMA / 2)
    parser.add_argument("--dtype", default="float16")
    parser.add_argument("--save-weights", default=None)
    args = parser.parse_args()

    import torch
    import vllm
    from vllm import LLM, SamplingParams

    revision = BASE_REVISION if args.model == BASE_MODEL else None
    llm = LLM(model=args.model, revision=revision, dtype=args.dtype, enable_prefix_caching=False, enforce_eager=False,
              gpu_memory_utilization=0.7, seed=0, worker_extension_cls="probe_v3.NoiseExtension")
    rows, prompts, grade, max_tokens, data_file, penalty = load_task(args.task, llm.get_tokenizer())
    if args.questions:
        rows, prompts = rows[: args.questions], prompts[: args.questions]
    params = SamplingParams(temperature=0.0, max_tokens=max_tokens, repetition_penalty=penalty)
    base = llm.collective_rpc("probe_snapshot")[0]
    receipt = {
        "task": args.task, "model": args.model, "revision": revision, "sigma": SIGMA, "alpha": args.alpha,
        "maxTokens": max_tokens, "repetitionPenalty": penalty, "questions": len(prompts), "vllm": vllm.__version__, "torch": torch.__version__,
        "dtype": args.dtype, "gpu": torch.cuda.get_device_name(0), "host": platform.node(),
        "probeSha256": hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest(),
        "datasetSha256": hashlib.sha256(open(os.path.join(HERE, data_file), "rb").read()).hexdigest(),
        "batchInvariant": os.environ.get("VLLM_BATCH_INVARIANT"), "baseWeights": base, "candidates": [],
        "generations": [],
    }
    started = time.perf_counter()
    for generation in range(args.generations):
        cands = []
        for candidate in range(args.candidates):
            t0 = time.perf_counter()
            weight_sha = llm.collective_rpc("probe_perturb", args=(generation, candidate, SIGMA))[0]
            t1 = time.perf_counter()
            outputs = llm.generate(prompts, params, use_tqdm=False)
            t2 = time.perf_counter()
            llm.collective_rpc("probe_restore")
            answers = []
            for row, output in zip(rows, outputs):
                reward, answer, fmt = grade(output.outputs[0].text, row)
                ids = list(output.outputs[0].token_ids)
                answers.append({"reward": reward, "answer": answer, "format": fmt, "tokens": len(ids),
                                "idsSha256": hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
                                "text": output.outputs[0].text})
            mean = sum(a["reward"] for a in answers) / len(answers)
            cands.append({"candidate": candidate, "weightSha256": weight_sha, "meanReward": mean,
                          "perturbSeconds": t1 - t0, "generateSeconds": t2 - t1, "answers": answers})
            print(json.dumps({"generation": generation, "candidate": candidate, "meanReward": round(mean, 5),
                              "weightSha": weight_sha[:12], "generateSeconds": round(t2 - t1, 1)}), flush=True)
        record = {"generation": generation, "candidates": cands}
        if args.generations > 1:
            z = zscores([c["meanReward"] for c in cands])
            coefficients = [args.alpha / args.candidates * value for value in z]
            record["zscores"] = z
            record["weightsAfterSha256"] = llm.collective_rpc("probe_update", args=(generation, coefficients, SIGMA))[0]
            print(json.dumps({"generation": generation, "weightsAfter": record["weightsAfterSha256"][:16]}), flush=True)
        receipt["generations"].append(record)
    if args.generations == 1:
        receipt["candidates"] = receipt["generations"][0]["candidates"]  # v1 receipt layout for compare.py
        del receipt["generations"]
    if args.save_weights:
        llm.collective_rpc("probe_save", args=(os.path.abspath(args.save_weights),))
    receipt["wallSeconds"] = time.perf_counter() - started
    with gzip.open(args.out, "wt") as handle:
        json.dump(receipt, handle)


if __name__ == "__main__":
    main()
