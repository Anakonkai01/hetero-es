"""Compare S (strict_generic probe receipts) and M1 (weight layer) across devices; numbers for the README.

    python device_compare.py sg  NAME=receipt.json NAME=receipt.json ...   # one model, several devices
    python device_compare.py m1  NAME=m1.json NAME=m1.json ...

sg: per device, whether every prompt's tokens and every step's float32 logit SHA equal the first device's, the
number of steps compared, and the median seconds per step. m1: per model, whether every HeteroES SHA (base,
perturb, restore, update) is equal across devices, restore = base everywhere, and whether the original ES's BF16
perturbed SHA is equal across devices.
"""
import json
import statistics
import sys

kind, pairs = sys.argv[1], [a.split("=", 1) for a in sys.argv[2:]]
loaded = [(name, json.load(open(path))) for name, path in pairs]
if kind == "sg":
    first = loaded[0][1]["results"]
    out = {"model": loaded[0][1]["model"].split("models--")[-1].split("/")[0], "devices": {}}
    for name, receipt in loaded:
        results = receipt["results"]
        steps = sum(len(r["logitSha256"]) for r in results)
        same = len(results) == len(first) and all(
            r["tokens"] == f["tokens"] and r["logitSha256"] == f["logitSha256"] for r, f in zip(results, first))
        seconds = [s for r in results for s in r["secondsPerStep"][1:]]  # first step is the prefill
        out["devices"][name] = {"device": receipt["device"], "identity": receipt["identity"]["decoder"],
                                "sameTokensAndStepShaAsFirst": same, "steps": steps,
                                "medianSecondsPerDecodeStep": round(statistics.median(seconds), 3),
                                "text0": results[0]["text"][:60]}
    print(json.dumps(out, indent=1, ensure_ascii=False))
else:
    models = {}
    for name, receipt in loaded:
        for model, row in receipt["models"].items():
            models.setdefault(model, {})[name] = row
    out = {}
    for model, rows in models.items():
        keys = ("base", "perturb11", "restore11", "perturb12", "restore12", "update30")
        h = {n: tuple(r.get("heteroes", {}).get(k) for k in keys) for n, r in rows.items()}
        e = {n: r.get("esgoc", {}).get("perturb11") for n, r in rows.items()}
        out[model] = {
            "devices": sorted(rows),
            "heteroesAllShaEqual": len(set(h.values())) == 1 and None not in next(iter(h.values())),
            "restoreEqualsBaseEverywhere": all(r.get("heteroes", {}).get("restoreEqualsBase") for r in rows.values()),
            "esgocPerturbedShaDistinct": len({v for v in e.values() if v}),
            "esgocRanOn": sorted(n for n, v in e.items() if v),
            "errors": {n: (r.get("heteroes", {}).get("error") or r.get("esgoc", {}).get("error") or "")[:80]
                       for n, r in rows.items() if r.get("heteroes", {}).get("error") or r.get("esgoc", {}).get("error")},
        }
    print(json.dumps(out, indent=1))
