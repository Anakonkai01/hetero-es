"""Two machines with the original ES weight arithmetic but WITHOUT its weight broadcast: do they keep the same model?

The original ES (es-at-scale, utils/worker_extension.py + trainer/es_trainer.py) on every engine (GPU):
    perturb:  p.add_(sigma * randn_bf16(seed))      restore:  p.add_(-sigma * randn_bf16(seed))
candidates go round-robin over the engines; then engine 0 alone computes
    acc_fp32 = sum_i fp32(randn_bf16(seed_i)) * z_i;  acc *= alpha / N;  p.add_(bf16(acc))
and broadcasts ALL weights from engine 0 to the others (988 MB per GPU per round for Qwen2.5-0.5B).

Here two machines A and B (same GPU type, simulated on one GPU) score candidates round-robin, both apply the same
update themselves (as a seed-only system would, to avoid the broadcast), and nothing is sent. A third copy R never
perturbs (restore is exact by construction, as in HeteroES) and applies the same update. Rewards are synthetic z-scores
(the same on every machine), so the only difference between A and B is the weight arithmetic.

Scope: the parameters of decoder layers 0, 12 and 23 of Qwen2.5-0.5B-Instruct (vLLM shapes, BF16); the arithmetic is
elementwise, so fractions and ratios do not depend on the subset size.

Usage: python drift_sim.py <model.safetensors> <out.json> [generations]
"""

import json
import math
import sys

import numpy as np
import torch
from safetensors import safe_open

N, SIGMA, ALPHA, LAYERS, ENGINES = 30, 1e-3, 5e-4, (0, 12, 23), 2


def load(path):
    params = {}
    with safe_open(path, "pt") as f:
        for n in LAYERS:
            p = f"model.layers.{n}."
            get = lambda k: f.get_tensor(p + k)  # noqa: E731
            params[p + "self_attn.qkv_proj.weight"] = torch.cat([get(f"self_attn.{x}_proj.weight") for x in "qkv"])
            params[p + "self_attn.qkv_proj.bias"] = torch.cat([get(f"self_attn.{x}_proj.bias") for x in "qkv"])
            params[p + "self_attn.o_proj.weight"] = get("self_attn.o_proj.weight")
            params[p + "mlp.gate_up_proj.weight"] = torch.cat([get("mlp.gate_proj.weight"), get("mlp.up_proj.weight")])
            params[p + "mlp.down_proj.weight"] = get("mlp.down_proj.weight")
            params[p + "input_layernorm.weight"] = get("input_layernorm.weight")
            params[p + "post_attention_layernorm.weight"] = get("post_attention_layernorm.weight")
    return {k: v.to(torch.bfloat16).cuda().contiguous() for k, v in params.items()}


def noise(p, seed):
    gen = torch.Generator(device=p.device)
    gen.manual_seed(int(seed))
    return torch.randn(p.shape, dtype=p.dtype, device=p.device, generator=gen)


def perturb_restore(model, seed):
    for p in model.values():
        p.add_(SIGMA * noise(p, seed))
    for p in model.values():
        p.add_(-float(SIGMA) * noise(p, seed))


def update(model, seeds, coeffs):
    step2 = 0.0
    for p in model.values():
        acc = torch.zeros_like(p, dtype=torch.float32)
        for seed, c in zip(seeds, coeffs):
            acc.add_(noise(p, seed).to(torch.float32) * c)
        acc.mul_(float(ALPHA) / float(N))
        step2 += float((acc.double() ** 2).sum())
        p.add_(acc.to(p.dtype))
    return math.sqrt(step2)


def distance(x, y):
    d2 = sum(float(((x[k].double() - y[k].double()) ** 2).sum()) for k in x)
    differ = sum(int((x[k] != y[k]).sum()) for k in x)
    return math.sqrt(d2), differ


def main():
    path, out = sys.argv[1], sys.argv[2]
    generations = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    start = load(path)
    a, b, r = ({k: v.clone() for k, v in start.items()} for _ in range(3))
    numel = sum(v.numel() for v in start.values())
    rows, steps = [], []
    for g in range(generations):
        seeds = np.random.default_rng(42 + g).integers(0, 2**30, size=N, dtype=np.int64).tolist()
        rewards = np.random.default_rng(10_000 + g).standard_normal(N)
        z = ((rewards - rewards.mean()) / (rewards.std() + 1e-8)).tolist()
        for i, seed in enumerate(seeds):  # round-robin: engine i % 2 scores candidate i
            perturb_restore(a if i % ENGINES == 0 else b, seed)
        drift_a, _ = distance(a, r)
        steps.append(update(r, seeds, z))
        update(a, seeds, z)
        update(b, seeds, z)
        d_ab, differ_ab = distance(a, b)
        d_ar, differ_ar = distance(a, r)
        moved, _ = distance(r, start)
        rows.append({"generation": g + 1, "stepL2": steps[-1], "machinesL2": d_ab, "machinesFractionDiffering": differ_ab / numel,
                     "machinesOverOneStep": d_ab / steps[-1], "machineAVsExactL2": d_ar,
                     "machineAVsExactFractionDiffering": differ_ar / numel, "exactMovedFromStartL2": moved,
                     "machinesOverTotalMovement": d_ab / moved, "driftAfterScoringOverOneStep": drift_a / steps[-1]})
        print(json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in rows[-1].items()}), flush=True)
    json.dump({"setting": {"population": N, "sigma": SIGMA, "alpha": ALPHA, "engines": ENGINES, "layers": LAYERS,
                           "elements": numel, "device": torch.cuda.get_device_name(0), "torch": str(torch.__version__)},
               "generations": rows}, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
