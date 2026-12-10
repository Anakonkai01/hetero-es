"""Experiment B: split each original-ES iteration on 5070 Ti (engine 0) + 3060 (engine 1) into its parts.

Reads the [TIMING] lines of logs/<name>.log (src-timed patch) and prints, per iteration: sum of pair totals,
5070 Ti generation, time the 5070 Ti waits for the 3060 (engine1 - engine0 per pair), update, weight broadcast,
and the iteration wall time printed by the trainer itself. Usage: python summarize_timing.py mixed-timed
"""
import json
import re
import sys

name = sys.argv[1]
text = open(f"logs/{name}.log", encoding="utf-8", errors="replace").read()
iterations, current = [], None
for line in text.splitlines():
    if "=== Epoch" in line and "finished in" not in line:
        current = {"pairs": []}
    m = re.search(r"\[TIMING\] pair (\d+): perturb ([\d.]+) s, generate engine0 ([\d.]+) s, engine1 ([\d.]+) s, total ([\d.]+) s", line)
    if m and current is not None:
        current["pairs"].append([float(x) for x in m.groups()[1:]])
    m = re.search(r"\[TIMING\] update ([\d.]+) s, broadcast ([\d.]+) s", line)
    if m and current is not None:
        current["update"], current["broadcast"] = float(m.group(1)), float(m.group(2))
    m = re.search(r"Iteration (\d+) finished in ([\d.]+)", line)
    if m and current is not None:
        current["wall"] = float(m.group(2))
        iterations.append(current)
        current = None
rows = []
for i, it in enumerate(iterations, 1):
    pairs = it["pairs"]
    row = {
        "iteration": i,
        "pairs": len(pairs),
        "wall_s": round(it["wall"], 1),
        "pairs_total_s": round(sum(p[3] for p in pairs), 1),
        "gen_5070ti_s": round(sum(p[1] for p in pairs), 1),
        "gen_3060_s": round(sum(p[2] for p in pairs), 1),
        "wait_for_3060_s": round(sum(max(p[2] - p[1], 0) for p in pairs), 1),
        "perturb_s": round(sum(p[0] for p in pairs), 2),
        "update_s": it["update"],
        "broadcast_s": it["broadcast"],
    }
    row["other_s"] = round(row["wall_s"] - row["pairs_total_s"] - row["update_s"] - row["broadcast_s"], 1)
    for key in ("broadcast_s", "wait_for_3060_s", "gen_5070ti_s"):
        row[key.replace("_s", "_pct")] = round(100 * row[key] / row["wall_s"], 1)
    rows.append(row)
print(json.dumps(rows, indent=1))
