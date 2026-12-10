"""Compare two probe_vllm_rewards receipts answer by answer and candidate by candidate.

    python3 compare.py run-a.json.gz run-b.json.gz
"""

import gzip
import json
import math
import sys


def load(path):
    with gzip.open(path, "rt") as handle:
        return json.load(handle)


def zscores(values):
    mean = sum(values) / len(values)
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))
    return [(v - mean) / std for v in values], mean, std


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0] * len(values)
    for rank, index in enumerate(order):
        result[index] = rank
    return result


def correlation(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return cov / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def main():
    a, b = load(sys.argv[1]), load(sys.argv[2])
    report = {"a": {k: a[k] for k in ("gpu", "host", "vllm", "torch")}, "b": {k: b[k] for k in ("gpu", "host", "vllm", "torch")}}
    report["sameBaseWeights"] = a["baseWeights"]["sha256"] == b["baseWeights"]["sha256"]
    report["sameDataset"] = a["datasetSha256"] == b["datasetSha256"]
    pairs = list(zip(a["candidates"], b["candidates"]))
    report["sameCandidateWeights"] = sum(x["weightSha256"] == y["weightSha256"] for x, y in pairs)
    answers = [(p, q) for x, y in pairs for p, q in zip(x["answers"], y["answers"])]
    report["answers"] = len(answers)
    report["answersDifferentTokens"] = sum(p["idsSha256"] != q["idsSha256"] for p, q in answers)
    report["answersDifferentReward"] = sum(p["reward"] != q["reward"] for p, q in answers)
    report["answersCorrectnessFlipped"] = sum(p["answer"] != q["answer"] for p, q in answers)
    report["correctA"] = sum(p["answer"] > 0 for p, _ in answers)
    report["correctB"] = sum(q["answer"] > 0 for _, q in answers)
    ra = [x["meanReward"] for x, _ in pairs]
    rb = [y["meanReward"] for _, y in pairs]
    report["candidates"] = len(pairs)
    report["candidatesRewardChanged"] = sum(x != y for x, y in zip(ra, rb))
    diffs = [x - y for x, y in zip(ra, rb)]
    report["rewardDiffMaxAbs"] = max(abs(d) for d in diffs)
    report["rewardDiffInCorrectAnswers"] = [round(d * a["questions"], 2) for d in diffs]
    za, mean_a, std_a = zscores(ra)
    zb, mean_b, std_b = zscores(rb)
    report["signalStdA"] = std_a
    report["signalStdB"] = std_b
    # Per-machine noise: Var(a - b) = 2 * noise variance if both machines carry independent noise of equal size.
    noise = math.sqrt(sum(d * d for d in diffs) / len(diffs) / 2)
    report["noiseStdPerMachineEstimate"] = noise
    report["noiseOverSignal"] = noise / ((std_a + std_b) / 2)
    report["effectivePopulationEstimate"] = len(pairs) / (1 + report["noiseOverSignal"] ** 2)
    report["zscoreCorrelation"] = correlation(za, zb)  # cosine of the two ES update directions (epsilons ~orthogonal)
    report["rankCorrelation"] = correlation(ranks(ra), ranks(rb))
    report["zscoreDiffMaxAbs"] = max(abs(x - y) for x, y in zip(za, zb))
    top_a = set(sorted(range(len(ra)), key=lambda i: -ra[i])[:5])
    top_b = set(sorted(range(len(rb)), key=lambda i: -rb[i])[:5])
    report["top5Overlap"] = len(top_a & top_b)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
