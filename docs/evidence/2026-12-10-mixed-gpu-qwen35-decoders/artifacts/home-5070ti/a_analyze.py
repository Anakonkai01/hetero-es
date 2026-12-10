"""Experiment A analysis: python3 a_analyze.py a-5070ti.json.gz a-3060.json.gz out.json

Per mode (exact = bit-identical weights on both GPUs; esgoc = the original ES's GPU noise):
  how many candidates hold the same weights on both GPUs (SHA), how many answers are token-identical, the correlation of
  the candidates' mean rewards between the GPUs (95% bootstrap interval), the mean |reward difference| next to the
  spread of rewards across candidates.
Per population of 30 consecutive seeds, with the original ES's round-robin (even index on the 5070 Ti = engine 0, odd
on the 3060): the cosine between the z-score coefficients of the all-5070-Ti population and the mixed one. As the noise
vectors are nearly orthogonal, this is the cosine between the update the mixed run applies and the one a single GPU
model would apply (a_cosine.py checks it with the real noise for the esgoc mode).
"""

import gzip
import json
import sys

import numpy as np


def z(values):
    v = np.asarray(values, dtype=np.float64)
    return (v - v.mean()) / v.std()


def boot_corr(x, y, n=10000, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n, len(x)))
    vals = [np.corrcoef(x[i], y[i])[0, 1] for i in idx]
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def main():
    a, b, out = sys.argv[1:4]
    ra, rb = json.load(gzip.open(a, "rt")), json.load(gzip.open(b, "rt"))
    assert ra["seeds"] == rb["seeds"] and ra["baseWeights"]["sha256"] == rb["baseWeights"]["sha256"]
    report = {"gpuA": ra["gpu"], "gpuB": rb["gpu"], "smA": ra["sm"], "smB": rb["sm"], "modes": {}}
    for mode in ra["modes"]:
        ca, cb = ra["modes"][mode], rb["modes"][mode]
        n = min(len(ca), len(cb))
        ca, cb = ca[:n], cb[:n]
        x = np.array([c["meanReward"] for c in ca])
        y = np.array([c["meanReward"] for c in cb])
        same_w = sum(p["weightSha256"] == q["weightSha256"] for p, q in zip(ca, cb))
        same_ans = sum(p["idsSha"] == q["idsSha"] for p, q in zip(ca, cb))
        q_same = sum(sum(s == t for s, t in zip(p["idsSha"], q["idsSha"])) for p, q in zip(ca, cb))
        q_all = sum(len(p["idsSha"]) for p in ca)
        lo, hi = boot_corr(x, y)
        pops = []
        for start in range(0, n - 29, 30):
            xa, xb = x[start:start + 30], y[start:start + 30]
            mixed = np.array([xa[i] if i % 2 == 0 else xb[i] for i in range(30)])
            za, zm = z(xa), z(mixed)
            pops.append({"seeds": [start, start + 30], "coefficientCosine": float(za @ zm / (np.linalg.norm(za) * np.linalg.norm(zm))),
                         "zAll5070": za.tolist(), "zMixed": zm.tolist()})
        report["modes"][mode] = {
            "candidates": n, "sameWeights": same_w, "candidatesAllAnswersSame": same_ans,
            "answersSame": q_same, "answers": q_all,
            "rewardCorrelation": float(np.corrcoef(x, y)[0, 1]), "rewardCorrelation95": [lo, hi],
            "meanAbsRewardDiff": float(np.abs(x - y).mean()), "rewardStdAcrossCandidatesA": float(x.std()),
            "meanRewardA": float(x.mean()), "meanRewardB": float(y.mean()), "populations": pops,
        }
        m = report["modes"][mode]
        print(f"{mode}: same weights {same_w}/{n}; all answers same {same_ans}/{n}; answers same {q_same}/{q_all}; "
              f"reward corr {m['rewardCorrelation']:.3f} [{lo:.3f}, {hi:.3f}]; mean |diff| {m['meanAbsRewardDiff']:.5f} "
              f"(spread {m['rewardStdAcrossCandidatesA']:.5f}); update cosine per population "
              + ", ".join(f"{p['coefficientCosine']:.3f}" for p in pops))
    json.dump(report, open(out, "w"), indent=1)


main()
