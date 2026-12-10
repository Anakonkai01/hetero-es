"""Compare two rng_probe.py outputs: share of parameters whose noise is identical, and element-level agreement."""
import json
import sys

import torch

a, b = (torch.load(p, weights_only=False) for p in sys.argv[1:3])  # files written by rng_probe.py
out = {"a": a["device"], "b": b["device"], "smA": a["multiProcessorCount"], "smB": b["multiProcessorCount"], "seeds": {}}
for seed in a["seeds"]:
    ta, tb = a["seeds"][seed]["tensors"], b["seeds"][seed]["tensors"]
    total = sum(r["numel"] for r in ta.values())
    same = [n for n in ta if ta[n]["sha256"] == tb[n]["sha256"]]
    row = {"tensors": len(ta), "tensorsIdentical": len(same), "elements": total,
           "elementsInIdenticalTensors": sum(ta[n]["numel"] for n in same),
           "largestIdenticalTensor": max((ta[n]["numel"] for n in same), default=0),
           "smallestDifferentTensor": min((ta[n]["numel"] for n in ta if n not in same), default=0), "samples": {}}
    for name, x in a["seeds"][seed]["samples"].items():
        y = b["seeds"][seed]["samples"][name]
        xf, yf = x.float().flatten(), y.float().flatten()
        row["samples"][name] = {"compared": xf.numel(), "equalFraction": float((x == y).float().mean()),
                                "firstDifferentIndex": int((x.flatten() != y.flatten()).nonzero()[0]) if (x != y).any() else None,
                                "correlation": float(torch.corrcoef(torch.stack([xf, yf]))[0, 1])}
    out["seeds"][str(seed)] = row
print(json.dumps(out, indent=1))
