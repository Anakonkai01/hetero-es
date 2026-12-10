"""V2: do two ES runs from the same weights and seeds stay identical when vLLM scores on different GPUs?

    python v2_compare.py run-a.json.gz run-b.json.gz weights-a.pt weights-b.pt [start-model-dir]
Needs torch (and safetensors for the start weights).
"""

import gzip
import json
import math
import sys


def load(path):
    with gzip.open(path, "rt") as handle:
        return json.load(handle)


def correlation(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return cov / den if den else float("nan")


def main():
    a, b = load(sys.argv[1]), load(sys.argv[2])
    report = {"a": a["gpu"], "b": b["gpu"], "generations": []}
    for ga, gb in zip(a["generations"], b["generations"]):
        ra = [c["meanReward"] for c in ga["candidates"]]
        rb = [c["meanReward"] for c in gb["candidates"]]
        report["generations"].append({
            "generation": ga["generation"],
            "sameCandidateWeights": sum(x["weightSha256"] == y["weightSha256"] for x, y in zip(ga["candidates"], gb["candidates"])),
            "rewardsChanged": sum(x != y for x, y in zip(ra, rb)),
            "meanRewardA": sum(ra) / len(ra), "meanRewardB": sum(rb) / len(rb),
            "correctA": sum(ans["answer"] > 0 for c in ga["candidates"] for ans in c["answers"]),
            "correctB": sum(ans["answer"] > 0 for c in gb["candidates"] for ans in c["answers"]),
            "zscoreCorrelation": correlation(ga["zscores"], gb["zscores"]),
            "sameWeightsAfter": ga["weightsAfterSha256"] == gb["weightsAfterSha256"],
        })
    if len(sys.argv) > 4:
        import torch

        wa, wb = torch.load(sys.argv[3]), torch.load(sys.argv[4])
        start = None
        if len(sys.argv) > 5:
            from safetensors.torch import load_file

            raw = load_file(sys.argv[5] + "/model.safetensors")
            start = raw
        diff = moved = total = differ = 0.0
        for name in wa:
            x, y = wa[name].double(), wb[name].double()
            diff += float(((x - y) ** 2).sum())
            differ += float((wa[name] != wb[name]).sum())
            total += x.numel()
        report["finalWeights"] = {"elementsDiffering": differ, "elements": total, "fractionDiffering": differ / total,
                                  "l2Difference": math.sqrt(diff)}
        if start is not None:
            fused = {}
            for name in wa:  # vLLM names: q/k/v and gate/up are concatenated along the output dimension
                if ".qkv_proj." in name:
                    parts = [name.replace("qkv_proj", p) for p in ("q_proj", "k_proj", "v_proj")]
                elif ".gate_up_proj." in name:
                    parts = [name.replace("gate_up_proj", p) for p in ("gate_proj", "up_proj")]
                else:
                    parts = [name]
                fused[name] = torch.cat([start[p] for p in parts]) if len(parts) > 1 else start[parts[0]]
            for name in wa:
                moved += float(((wa[name].double() - fused[name].double()) ** 2).sum())
            changed = sum(float((wa[n] != fused[n]).sum()) for n in wa)
            report["finalWeights"]["l2MovedFromStartA"] = math.sqrt(moved)
            report["finalWeights"]["fractionChangedFromStartA"] = changed / total
            report["finalWeights"]["differenceOverMovement"] = math.sqrt(diff) / math.sqrt(moved)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
