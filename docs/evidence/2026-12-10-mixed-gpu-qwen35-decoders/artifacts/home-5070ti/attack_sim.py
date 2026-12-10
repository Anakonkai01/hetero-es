"""V6: can a cheating worker steer ES while hiding inside the audit tolerance that vLLM forces?

Model (dimension-free): ES update  delta = (alpha / N) * sum_i z_i eps_i.  For a secret unit direction d, the attacker
knows p_i = <eps_i, d> ~ N(0, 1) (eps from public seeds) and adds shift * sign(p_i) to the rewards it reports for the
candidates it scores (a quarter of them). Honest rewards: N(mean, signal_std) per generation, independent of d.
Honest cross-GPU reward differences: the EMPIRICAL distribution measured (reported minus re-scored on another GPU).

Audit: each candidate is re-scored on another machine with probability `audit_rate`.
  tolerance audit (needed with vLLM): flagged if |reported - rescored| > tau, tau = largest honest difference measured
  exact audit (strict decoder):        flagged if reported != rescored (honest difference is 0)

Output: the attacker's push along d after G generations, in units of the random drift an honest run makes along the
same direction (a z-statistic), and the probability that the attacker has been flagged by then.

    python3 attack_sim.py compare-a-vs-b.json run-a.json.gz run-b.json.gz
"""

import gzip
import json
import math
import random
import sys


def load(path):
    with gzip.open(path, "rt") as handle:
        return json.load(handle)


def candidates(receipt):
    if "candidates" in receipt:
        return [receipt["candidates"]]
    return [g["candidates"] for g in receipt["generations"]]


def zscores(values):
    mean = sum(values) / len(values)
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / len(values)) or 1.0
    return [(v - mean) / std for v in values]


def simulate(diffs, signal_std, mean, shift, tau, generations, audit_rate, trials, seed, population=30, share=4):
    rng = random.Random(seed)
    attacked = set(range(0, population, share))  # one worker of `share` scores every share-th candidate
    pushes, honest, caught_tol, caught_exact = [], [], 0, 0
    for _ in range(trials):
        total_attack = total_honest = 0.0
        flagged_tol = flagged_exact = False
        for _ in range(generations):
            p = [rng.gauss(0, 1) for _ in range(population)]
            rewards = [rng.gauss(mean, signal_std) for _ in range(population)]
            reported = [r + (shift * (1 if p[i] > 0 else -1) if i in attacked else 0.0) for i, r in enumerate(rewards)]
            total_honest += sum(z * q for z, q in zip(zscores(rewards), p)) / population
            total_attack += sum(z * q for z, q in zip(zscores(reported), p)) / population
            for i in attacked:
                if rng.random() < audit_rate:
                    tampering = shift * (1 if p[i] > 0 else -1)
                    if abs(rng.choice(diffs) + tampering) > tau:
                        flagged_tol = True
                    if tampering != 0:
                        flagged_exact = True
        pushes.append(total_attack)
        honest.append(total_honest)
        caught_tol += flagged_tol
        caught_exact += flagged_exact
    spread = math.sqrt(sum(h * h for h in honest) / len(honest))
    return {"generations": generations, "push_in_honest_std": (sum(pushes) / len(pushes)) / spread,
            "caughtTolerance": caught_tol / trials, "caughtExact": caught_exact / trials}


def main():
    a, b = load(sys.argv[2]), load(sys.argv[3])
    diffs, stds, means = [], [], []
    for ga, gb in zip(candidates(a), candidates(b)):
        ra = [c["meanReward"] for c in ga]
        rb = [c["meanReward"] for c in gb]
        diffs += [x - y for x, y in zip(ra, rb)] + [y - x for x, y in zip(ra, rb)]  # either machine may report
        mean = sum(ra) / len(ra)
        means.append(mean)
        stds.append(math.sqrt(sum((x - mean) ** 2 for x in ra) / len(ra)))
    signal_std, mean = sum(stds) / len(stds), sum(means) / len(means)
    # Honest difference ~ N(0, sd): the tolerance that flags an honest worker once in 10,000 audits.
    sd = math.sqrt(sum(d * d for d in diffs) / len(diffs))
    tau = 3.89 * sd
    out = {"source": sys.argv[1], "honestDiffStd": sd, "largestHonestDiff": max(abs(d) for d in diffs), "tau": tau,
           "signalStd": signal_std, "tauOverSignal": tau / signal_std, "auditRate": 0.05, "attackerShare": 0.25,
           "rows": []}
    audits_per_generation = 30 / 4 * 0.05
    normal = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    for generations in (10, 100, 500, 1000):
        # push is linear in the shift: measure it once by Monte Carlo at shift = tau
        reference = simulate([0.0], signal_std, mean, tau, float("inf"), generations, 0.0, 300 if generations <= 100 else 60,
                             seed=generations)["push_in_honest_std"]
        audits = generations * audits_per_generation
        best = (0.0, 0.0, 0.0)
        for step in range(1, 401):
            shift = tau * step / 200  # up to 2 tau
            per_audit = 1 - (normal((tau - shift) / sd) - normal((-tau - shift) / sd))
            caught = 1 - (1 - per_audit) ** audits
            if caught <= 0.05:
                best = (shift, reference * shift / tau, caught)
        row = {"generations": generations, "auditsOfAttacker": audits, "hiddenShift": best[0],
               "hiddenShiftOverSignal": best[0] / signal_std, "hiddenPushInHonestStd": best[1],
               "caughtTolerance": best[2], "caughtExactAnyShift": 1 - (1 - 0.05) ** (generations * 30 / 4)}
        out["rows"].append(row)
        print(json.dumps(row), flush=True)
    json.dump(out, open(sys.argv[1].replace(".json", "-attack.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
