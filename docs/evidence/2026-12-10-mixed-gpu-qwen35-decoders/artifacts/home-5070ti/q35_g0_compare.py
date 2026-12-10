"""Generation 0 of two runs from the same parent: reward differences on candidates scored by different GPU models,
and the cosine of the two z-score vectors. usage: python3 q35_g0_compare.py RUN_A RUN_B"""
import sqlite3, statistics, sys
def rewards(run):
    db = sqlite3.connect(f"file:hruns/{run}/coordinator/ledger.sqlite?mode=ro", uri=True)
    return {i: (r, w) for i, r, w in db.execute(
        "select c.candidate_index, r.reward, a.worker_id from candidate c join result r using (candidate_id) join attempt a "
        "on a.candidate_id = r.candidate_id and a.attempt_number = r.attempt_number where c.generation = 0")}
a, b = rewards(sys.argv[1]), rewards(sys.argv[2])
moved = sorted(i for i in a if a[i][1] != b[i][1])
diffs = [abs(b[i][0] - a[i][0]) for i in moved]
def z(d):
    m, s = statistics.mean(v[0] for v in d.values()), statistics.pstdev([v[0] for v in d.values()])
    return [(d[i][0] - m) / s for i in sorted(d)]
za, zb = z(a), z(b)
cos = sum(x * y for x, y in zip(za, zb)) / (sum(x * x for x in za) * sum(y * y for y in zb)) ** 0.5
print(f"{sys.argv[1]} vs {sys.argv[2]}: {len(moved)} candidates scored on another GPU model {moved}; "
      f"mean |reward diff| {statistics.mean(diffs):.5f} (max {max(diffs):.5f}); reward std across candidates "
      f"{statistics.pstdev([v[0] for v in a.values()]):.5f}; same-GPU candidates equal: "
      f"{sum(a[i][0] == b[i][0] for i in a if i not in moved)}/{len(a) - len(moved)}; z-score cosine {cos:.5f}")
