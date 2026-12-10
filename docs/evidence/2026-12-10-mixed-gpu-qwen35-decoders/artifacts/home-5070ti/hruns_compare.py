"""Compare HeteroES runs: python3 hruns_compare.py RUN_DIR [RUN_DIR ...] (each holds coordinator/ledger.sqlite).

Per run: weight SHA chain, seconds per generation, candidates per worker. For each later run against the first: per
generation, whether the parent weights are the same, and for each candidate whether the answers (completion SHA) and
the reward are the same, split by whether the same GPU model scored the candidate in both runs."""

import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

GPU = {"w5070": "5070 Ti", "w3060": "3060"}


def read(run):
    db = sqlite3.connect(f"file:{Path(run) / 'coordinator' / 'ledger.sqlite'}?mode=ro", uri=True)
    chain = {g: (p, c) for g, p, c in db.execute(
        "select g.generation, g.parent_weights_sha256, u.child_weights_sha256 from generation g "
        "join generation_update u using (experiment_id, generation) order by g.generation")}
    cands = {}
    for gen, idx, reward, worker, sha in db.execute(
        "select c.generation, c.candidate_index, r.reward, a.worker_id, x.sha256 from candidate c "
        "join result r using (candidate_id) join attempt a on a.candidate_id = r.candidate_id "
        "and a.attempt_number = r.attempt_number join completion x on x.candidate_id = c.candidate_id"):
        cands[(gen, idx)] = (reward, GPU.get(worker, worker), sha)
    opened, done = {}, {}
    for line in open(Path(run) / "coordinator" / "events.jsonl"):
        e = json.loads(line)
        if e["event"] == "generation_open":
            opened[e["generation"]] = e["t"]
        elif e["event"] == "generation_done":
            done[e["generation"]] = e["t"]
    seconds = {g: done[g] - opened[g] for g in done}
    return chain, cands, seconds


def main():
    runs = sys.argv[1:]
    data = {r: read(r) for r in runs}
    for r, (chain, cands, seconds) in data.items():
        print(f"== {Path(r).name}")
        for g, (p, c) in chain.items():
            who = Counter(w for (gg, _), (_, w, _) in cands.items() if gg == g)
            print(f"  g{g}: {p[:12]} -> {c[:12]}  {seconds[g]:6.1f} s  {dict(who)}")
    first = runs[0]
    for other in runs[1:]:
        (ca, xa, _), (cb, xb, _) = data[first], data[other]
        print(f"== {Path(first).name} vs {Path(other).name}")
        for g in sorted(set(ca) & set(cb)):
            same_parent = ca[g][0] == cb[g][0]
            stats = Counter()
            for (gg, i), (ra, wa, sa) in xa.items():
                if gg != g or (g, i) not in xb:
                    continue
                rb, wb, sb = xb[(g, i)]
                key = "same GPU model" if wa == wb else "different GPU model"
                stats[(key, "n")] += 1
                stats[(key, "answers same")] += sa == sb
                stats[(key, "reward same")] += ra == rb
            parts = [f"{k}: {stats[(k, 'answers same')]}/{stats[(k, 'n')]} answers same, "
                     f"{stats[(k, 'reward same')]}/{stats[(k, 'n')]} rewards same"
                     for k in ("same GPU model", "different GPU model") if stats[(k, "n")]]
            print(f"  g{g}: parent {'same' if same_parent else 'DIFFERENT'}, child "
                  f"{'same' if ca[g][1] == cb[g][1] else 'DIFFERENT'}; " + "; ".join(parts))


main()
