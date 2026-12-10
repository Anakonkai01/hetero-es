"""Experiment A, the update direction with the real noise: python a_cosine.py a-analysis.json out.json  (on the 5070 Ti)

For each population of the esgoc mode, builds both updates exactly as the original ES's engine 0 does
(update_weights_from_seeds: per vLLM parameter shape, randn(seed) in BF16 on this GPU, float32, sum of coefficient x
noise), once with the all-5070-Ti z-scores and once with the mixed ones, and reports the cosine between the two update
vectors over all 494 M weights, next to the coefficient-space cosine of a_analyze.py.
"""

import json
import sys

import torch

from rng_probe import shapes


def main():
    analysis, out = sys.argv[1:3]
    report = json.load(open(analysis))
    seeds = None
    rows = []
    for mode in ("esgoc",):
        for pop in report["modes"][mode]["populations"]:
            start, stop = pop["seeds"]
            if seeds is None:
                seeds = json.load(open("seeds-a.json"))["seeds"]
            s = seeds[start:stop]
            ca, cm = pop["zAll5070"], pop["zMixed"]
            dot = na = nm = 0.0
            for _, shape in shapes():
                ua = torch.zeros(shape, dtype=torch.float32, device="cuda")
                um = torch.zeros(shape, dtype=torch.float32, device="cuda")
                for seed, a, m in zip(s, ca, cm):
                    gen = torch.Generator(device="cuda")
                    gen.manual_seed(int(seed))
                    noise = torch.randn(shape, dtype=torch.bfloat16, device="cuda", generator=gen).to(torch.float32)
                    ua.add_(noise * a)
                    um.add_(noise * m)
                dot += float((ua.double() * um.double()).sum())
                na += float((ua.double() ** 2).sum())
                nm += float((um.double() ** 2).sum())
            cos = dot / (na * nm) ** 0.5
            rows.append({"seeds": [start, stop], "weightSpaceCosine": cos, "coefficientCosine": pop["coefficientCosine"]})
            print(f"esgoc seeds {start}-{stop}: update cosine with the real noise {cos:.4f} (coefficient space {pop['coefficientCosine']:.4f})", flush=True)
    json.dump({"gpu": torch.cuda.get_device_name(0), "rows": rows}, open(out, "w"), indent=1)


main()
