"""Progress of a HeteroES run from its ledger (read-only): python3 q35_progress.py RUN_DIR"""
import sqlite3, sys, time
from collections import Counter
db = sqlite3.connect(f"file:{sys.argv[1]}/coordinator/ledger.sqlite?mode=ro", uri=True)
rows = db.execute("select c.generation, a.worker_id, r.committed_at from result r join candidate c using (candidate_id) "
                  "join attempt a on a.candidate_id = r.candidate_id and a.attempt_number = r.attempt_number").fetchall()
done = Counter((g, w) for g, w, _ in rows)
updates = db.execute("select generation, recorded_at from generation_update order by generation").fetchall()
expired = db.execute("select count(*) from expiry").fetchone()[0]
print(f"{time.strftime('%H:%M:%S')} results {len(rows)}, per (generation, worker) {dict(sorted(done.items()))}, "
      f"updates recorded for generations {[g for g, _ in updates]}, expired leases {expired}")
