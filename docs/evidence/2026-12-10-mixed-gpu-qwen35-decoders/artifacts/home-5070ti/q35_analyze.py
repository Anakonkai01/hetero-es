"""One HeteroES run, measured from its own records: python3 q35_analyze.py RUN_DIR [WORKER_EVENTS ...] > out.json

Coordinator events (generation_done): seconds per generation split into waiting for candidates, the coordinator's
update, publishing; mean/max reward; usage. Ledger: SHA chain, update-record size (what goes over the network per
generation), per worker the candidates committed, attempts that expired, busy seconds (lease to end) and the idle tail
(its last end to the last result of the generation). Worker events (events.jsonl of each worker's --out dir): each
replay's from/to SHA, whether the worker verified it, and its apply/check seconds; per-candidate perturb/rollout/restore
medians. Membership changes and quarantines are listed as recorded."""
import json, sqlite3, statistics, sys
from collections import defaultdict
from pathlib import Path

run = Path(sys.argv[1])
events = [json.loads(l) for l in open(run / "coordinator" / "events.jsonl")]
db = sqlite3.connect(f"file:{run / 'coordinator' / 'ledger.sqlite'}?mode=ro", uri=True)
out = {"run": run.name, "generations": [], "workers": {}, "replays": [], "membership": [], "quarantine": []}
records = {g: (len(r), c) for g, r, c in db.execute("select generation, record_json, child_weights_sha256 from generation_update")}
attempts = db.execute("select c.generation, a.worker_id, a.leased_at, a.ended_at, a.failure_kind, "
                      "(r.candidate_id is not null and r.attempt_number = a.attempt_number) from attempt a "
                      "join candidate c using (candidate_id) left join result r on r.candidate_id = a.candidate_id").fetchall()
last_result = dict(db.execute("select c.generation, max(r.committed_at) from result r join candidate c using (candidate_id) group by c.generation"))
for e in events:
    if e.get("event") != "generation_done":
        continue
    g = int(e["generation"])
    per = defaultdict(lambda: {"committed": 0, "attempts": 0, "expiredOrFailed": 0, "busySeconds": 0.0, "lastEnd": 0.0})
    for gen, worker, leased, ended, failure, committed in attempts:
        if gen != g:
            continue
        w = per[worker]
        w["attempts"] += 1
        w["committed"] += int(bool(committed))
        w["expiredOrFailed"] += int(not committed)
        if ended:
            w["busySeconds"] += ended - leased
            w["lastEnd"] = max(w["lastEnd"], ended)
    for w in per.values():
        w["idleTailSeconds"] = round(last_result[g] - w.pop("lastEnd"), 1) if w["committed"] else None
        w["busySeconds"] = round(w["busySeconds"], 1)
    usage = e.get("usage", {})
    out["generations"].append({
        "generation": g, "parent": e["parent_sha256"][:12], "child": e["child_sha256"][:12],
        "totalSeconds": round(e["total_seconds"], 1), "waitCandidatesSeconds": round(e["wait_seconds"], 1),
        "updateSeconds": round(e["update_seconds"], 1), "publishSeconds": round(e["publish_seconds"], 1),
        "meanReward": round(e["mean_reward"], 5), "maxReward": round(e["max_reward"], 5),
        "changedWeights": e.get("changed"), "appliedL2": e.get("applied_l2"),
        "generatedTokens": usage.get("generatedTokens"), "updateRecordBytes": records[g][0],
        "workers": dict(per)})
for path in sys.argv[2:]:
    wev = [json.loads(l) for l in open(path)]
    wid = next((e["worker_id"] for e in wev if "worker_id" in e), path)
    steps = [e for e in wev if e.get("event") == "step" and e.get("kind") == "COMMITTED" and e.get("timing")]
    out["workers"][f"{wid}:{Path(path).parent.name}"] = {
        "committedSteps": len(steps),
        "medianSeconds": {k: round(statistics.median(s["timing"][k] for s in steps), 2) for k in ("perturb", "rollout", "restore", "total")} if steps else None,
        "exit": next((e.get("reason") for e in wev if e.get("event") == "exit"), None)}
    for e in wev:
        if e.get("event") == "replay":
            out["replays"].append({"worker": wid, "from": e["from_sha256"][:12], "to": e["to_sha256"][:12],
                                   "verified": e["verified"], "applySeconds": round(e["apply_seconds"], 1),
                                   "checkSeconds": round(e["check_seconds"], 1), "steps": e.get("steps")})
children = {r[1][:12] for r in records.values()}
out["allReplaysVerifiedAndOnChain"] = all(r["verified"] and r["to"] in children for r in out["replays"])
out["membership"] = [list(r) for r in db.execute("select worker_id, action, effective_generation, actor from membership")]
out["quarantine"] = [list(r) for r in db.execute("select worker_id, candidate_id, reason from quarantine")]
print(json.dumps(out, indent=1))
