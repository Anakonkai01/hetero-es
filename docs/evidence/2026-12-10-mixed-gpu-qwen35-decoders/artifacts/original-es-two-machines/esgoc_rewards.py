"""Per-candidate rewards of original-ES logs: python3 esgoc_rewards.py BASE.log OTHER.log [N_ENGINES_OF_OTHER]

For each iteration in both logs: seeds equal?, and for each engine of OTHER (candidate i runs on engine i % N, in
lock-step pairs), how many rewards are equal to BASE's and the correlation of the rewards."""

import re
import sys

import numpy as np


def parse(path):
    its, cur = [], None
    for line in open(path, errors="replace"):
        if re.search(r"=== Epoch \d+; Iteration \d+ ===", line):
            cur = []
            its.append(cur)
        m = re.search(r"Seed (\d+); avg reward: ([-0-9.e]+);", line)
        if m and cur is not None:
            cur.append((int(m.group(1)), float(m.group(2))))
    return [it for it in its if it]


def main():
    base, other = parse(sys.argv[1]), parse(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    for k, (a, b) in enumerate(zip(base, other), 1):
        sa, sb = [s for s, _ in a], [s for s, _ in b]
        ra, rb = np.array([r for _, r in a]), np.array([r for _, r in b])
        print(f"iteration {k}: seeds {'same' if sa == sb else 'DIFFERENT'}; mean reward {ra.mean():.5f} vs {rb.mean():.5f}; "
              f"equal {int((ra == rb).sum())}/{len(ra)}; correlation {np.corrcoef(ra, rb)[0, 1]:.3f}")
        for e in range(n):
            ia, ib = ra[e::n], rb[e::n]
            print(f"    engine {e}: equal {int((ia == ib).sum())}/{len(ia)}; correlation {np.corrcoef(ia, ib)[0, 1]:.3f}; "
                  f"mean |difference| {np.abs(ia - ib).mean():.5f}")


main()
