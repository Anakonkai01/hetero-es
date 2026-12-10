"""Experiment A: same seeds, two ways of making the candidate, scored with vLLM in the original ES's setting.

For each seed of seeds-a.json, starting every time from the unchanged base weights (no add/subtract drift):
  exact   HeteroES-style noise: integer bit stream + exact float arithmetic on the CPU (probe_v3.NoiseExtension), so
          every GPU holds bit-identical perturbed weights (their SHA-256 is recorded);
  esgoc   the original ES's perturbation, copied from es_at_scale/utils/worker_extension.py perturb_self_weights:
          torch.Generator(device).manual_seed(seed); randn(p.shape, dtype=p.dtype) on the GPU; p.add_(sigma * noise).
Then 200 Countdown questions of the original ES (its raw prompt and grader), greedy, 512 tokens, BF16, vLLM 0.11 with
VLLM_ENABLE_V1_MULTIPROCESSING=0 (set by the caller), restore = copy of the base weights.

    VLLM_ENABLE_V1_MULTIPROCESSING=0 python probe_a.py --out a-<gpu>.json.gz [--modes exact,esgoc] [--limit N]
"""

import argparse
import gzip
import hashlib
import json
import os
import platform
import time

from probe_v3 import BASE_MODEL, BASE_REVISION, HERE, SIGMA, NoiseExtension, _bits, load_task


class NoiseExtensionA(NoiseExtension):
    def probe_perturb_esgoc(self, seed, sigma):
        import torch

        # the original ES's perturb_self_weights(seed, sigma): its _set_seed, then per parameter a fresh generator
        torch.manual_seed(int(seed))
        torch.cuda.manual_seed_all(int(seed))
        digest = hashlib.sha256()
        for name, p in self.model_runner.model.named_parameters():
            gen = torch.Generator(device=p.device)
            gen.manual_seed(int(seed))
            noise = torch.randn(p.shape, dtype=p.dtype, device=p.device, generator=gen)
            p.data.add_(1.0 * float(sigma) * noise)
            del noise
        torch.cuda.synchronize()
        params = dict(self.model_runner.model.named_parameters())
        for name in self._probe_names:  # same digest layout as probe_perturb
            digest.update(name.encode())
            digest.update(_bits(params[name].detach().to("cpu")).tobytes())
        return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--modes", default="exact,esgoc")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--model", default=BASE_MODEL)
    parser.add_argument("--revision", default=BASE_REVISION)
    args = parser.parse_args()

    import torch
    import vllm
    from vllm import LLM, SamplingParams

    seeds = json.load(open(os.path.join(HERE, "seeds-a.json")))["seeds"]
    if args.limit:
        seeds = seeds[: args.limit]
    llm = LLM(model=args.model, revision=args.revision, dtype="bfloat16", enable_prefix_caching=False,
              enforce_eager=False, gpu_memory_utilization=0.7, seed=0, worker_extension_cls="probe_a.NoiseExtensionA")
    rows, prompts, grade, max_tokens, data_file, penalty = load_task("esgoc", llm.get_tokenizer())
    params = SamplingParams(temperature=0.0, max_tokens=max_tokens, repetition_penalty=penalty)
    base = llm.collective_rpc("probe_snapshot")[0]
    receipt = {
        "experiment": "A", "model": args.model, "revision": args.revision, "sigma": SIGMA, "dtype": "bfloat16",
        "maxTokens": max_tokens, "questions": len(prompts), "vllm": vllm.__version__, "torch": torch.__version__,
        "gpu": torch.cuda.get_device_name(0), "sm": torch.cuda.get_device_properties(0).multi_processor_count,
        "host": platform.node(), "multiprocessing": os.environ.get("VLLM_ENABLE_V1_MULTIPROCESSING"),
        "probeSha256": hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest(),
        "datasetSha256": hashlib.sha256(open(os.path.join(HERE, data_file), "rb").read()).hexdigest(),
        "baseWeights": base, "seeds": seeds, "modes": {},
    }
    started = time.perf_counter()
    for mode in args.modes.split(","):
        cands = []
        for index, seed in enumerate(seeds):
            t0 = time.perf_counter()
            if mode == "exact":
                weight_sha = llm.collective_rpc("probe_perturb", args=(0, seed, SIGMA))[0]
            elif mode == "esgoc":
                weight_sha = llm.collective_rpc("probe_perturb_esgoc", args=(seed, SIGMA))[0]
            else:
                raise SystemExit(f"unknown mode {mode}")
            t1 = time.perf_counter()
            outputs = llm.generate(prompts, params, use_tqdm=False)
            t2 = time.perf_counter()
            llm.collective_rpc("probe_restore")
            rewards, ids_sha = [], []
            for row, output in zip(rows, outputs):
                rewards.append(grade(output.outputs[0].text, row)[0])
                ids_sha.append(hashlib.sha256(json.dumps(list(output.outputs[0].token_ids)).encode()).hexdigest()[:16])
            mean = sum(rewards) / len(rewards)
            cands.append({"index": index, "seed": seed, "weightSha256": weight_sha, "meanReward": mean,
                          "rewards": rewards, "idsSha": ids_sha, "perturbSeconds": t1 - t0, "generateSeconds": t2 - t1})
            print(json.dumps({"mode": mode, "index": index, "seed": seed, "meanReward": round(mean, 5),
                              "weightSha": weight_sha[:12], "seconds": round(t2 - t0, 1)}), flush=True)
        receipt["modes"][mode] = cands
    receipt["wallSeconds"] = time.perf_counter() - started
    with gzip.open(args.out, "wt") as handle:
        json.dump(receipt, handle)


if __name__ == "__main__":
    main()
