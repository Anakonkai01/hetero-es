"""Deterministic v3 text audits, using the existing ledger audit transaction.

Operational leases stay outside the numerical ledger. Canonical completed audits
are recovered by reading its audit table under its connection lock; all ledger
writes go through the existing public methods. Audit work uses the current
parent/context and is drained before that generation's numerical update.
"""

from collections import OrderedDict
import hashlib
import math
import secrets
import time
from pathlib import Path

from heteroes.ledger import LedgerError, FailureKind
from heteroes.product.files import read_json, write_json
from heteroes.worker_api import _decode_lease, _decode_result, _decode_heartbeat, _decode_failure, _error, _code_of
from heteroes.v3.options import validate_audit_rate, audit_selected


def freeze_audit_config(directory, rate):
    """Pin operational coverage beside the run without changing recipe, plan or recorded update hashes."""
    from pathlib import Path

    value = {"formatVersion": 1, "auditRate": validate_audit_rate(rate)}
    path = Path(directory) / "audit-config.json"
    exists = path.exists()
    prior = read_json(path) if exists else None
    if exists and prior != value:
        raise ValueError("audit settings differ from this run's frozen audit configuration")
    if not exists:
        write_json(path, value)
    return value["auditRate"]


def selected_for_audit(candidate_id, rate=0.05):
    return audit_selected(candidate_id, rate)


DRAIN_REASONS = ("complete", "timeout", "insufficient_workers", "cancelled")
# Committed text candidates of one generation and the lowest stored audit verdict (None: no audit row yet)
OUTCOME_ROWS = (
    "SELECT c.candidate_id, (SELECT min(u.matched) FROM audit u WHERE u.candidate_id=c.candidate_id) "
    "FROM candidate c JOIN completion t ON t.candidate_id = c.candidate_id "
    "WHERE c.experiment_id = ? AND c.generation = ?"
)


def generation_outcomes(rows, rate, reason):
    """One generation's audit outcomes from `OUTCOME_ROWS` and its drain closure reason (None: still open).

    A selected candidate is counted once; any mismatching audit makes it mismatched. Missing evidence never matches.
    """
    chosen = [matched for cid, matched in rows if selected_for_audit(cid, rate)]
    matched, mismatched = chosen.count(1), chosen.count(0)
    incomplete = len(chosen) - matched - mismatched
    return {
        "enabled": rate > 0,
        "selected": len(chosen),
        "completed": matched + mismatched,
        "matched": matched,
        "mismatched": mismatched,
        "pending": incomplete if reason is None else 0,
        "timed_out": incomplete if reason == "timeout" else 0,
        "skipped": incomplete if reason in {"insufficient_workers", "cancelled"} else 0,
        "incomplete": incomplete,
        "drain_reason": reason,
    }


def run_outcomes(db, root, experiment_id, *, fallback_rate, active):
    """The whole run's audit outcomes for the lab, read from a read-only ledger connection and the run's sidecars.

    Rate and drain closure come from the frozen `audit-config.json` and `audit-state/gN.json`. When either is missing
    or conflicts (a run older than these files, a damaged file), `known` is false: the canonical ledger rows still
    count, but incomplete candidates of a recorded generation are `unknown`, never matched. An open drain is `pending`
    while the run is `active` and `unknown` after it ended. Nothing here writes to the run.
    """
    from heteroes.catalog import STRICT_DECODERS

    root = Path(root)
    known = True
    config = read_json(root / "audit-config.json", None)
    try:
        frozen = isinstance(config, dict) and set(config) == {"formatVersion", "auditRate"}
        rate = validate_audit_rate(config["auditRate"]) if frozen and config["formatVersion"] == 1 else None
    except ValueError:
        rate = None
    if rate is None:
        known, rate = False, fallback_rate
    totals = {"selected": 0, "matched": 0, "mismatched": 0, "pending": 0, "timedOut": 0, "skipped": 0, "unknown": 0}
    reasons = {}
    recorded = {
        g for (g,) in db.execute("SELECT generation FROM generation_update WHERE experiment_id=?", (experiment_id,))
    }
    generations = [
        g
        for (g,) in db.execute(
            "SELECT DISTINCT generation FROM candidate WHERE experiment_id=? ORDER BY generation", (experiment_id,)
        )
    ]
    for generation in generations:
        state = read_json(root / "audit-state" / f"g{generation}.json", None)
        identity = {"formatVersion": 1, "experimentId": experiment_id, "generation": generation, "auditRate": rate}
        if state is None:
            reason, label = None, "unknown" if generation in recorded else "open"
        elif (
            isinstance(state, dict)
            and state == {**identity, "reason": state.get("reason")}
            and state["reason"] in DRAIN_REASONS
        ):
            reason = label = state["reason"]
        else:
            reason, label = None, "unknown"
        if label == "unknown":
            known = False
        shown = generation_outcomes(db.execute(OUTCOME_ROWS, (experiment_id, generation)).fetchall(), rate, reason)
        reasons[label] = reasons.get(label, 0) + 1
        for key in ("selected", "matched", "mismatched", "skipped"):
            totals[key] += shown[key]
        totals["timedOut"] += shown["timed_out"]
        totals["pending" if label == "open" and active else "unknown"] += shown["pending"]  # zero once closed
    stop = read_json(root / "audit-stop.json", None)
    strict = None
    if isinstance(stop, dict):
        try:
            descriptor = stop["descriptor"]
            strict = {
                "candidateId": f"{experiment_id}/g{descriptor['generation']}/c{descriptor['index']}",
                "generation": descriptor["generation"],
                "originalWorker": stop["original"]["worker_id"],
                "auditorWorker": stop["auditor"]["worker_id"],
            }
        except (KeyError, TypeError):
            known, strict = False, {"unreadable": True}
    recipe = read_json(root / "recipe.json", None)
    decoder = recipe.get("evaluation", {}).get("decoder") if isinstance(recipe, dict) else None
    faults = read_json(root / "audit-faults.json", {})
    return {
        **totals,
        "enabled": rate > 0,
        "rate": rate,
        "known": known,
        "policy": None if decoder is None else "strict-stop" if decoder in STRICT_DECODERS else "historical",
        "drainReasons": reasons,
        "strictStop": strict,
        "restoreFaults": sorted(faults) if isinstance(faults, dict) else [],
    }


class AuditAPI:
    def __init__(
        self,
        base,
        ledger,
        experiment_id,
        generation,
        *,
        rate=0.05,
        workers=None,
        lease_seconds=60,
        clock=time.time,
        fault_path=None,
        state_path=None,
        guard=None,
        log=lambda event: None,
        cancel_requested=lambda: False,
        match_scoring_class=False,
    ):
        selected_for_audit("validate", rate)
        if (
            not isinstance(lease_seconds, (int, float))
            or isinstance(lease_seconds, bool)
            or not math.isfinite(lease_seconds)
            or lease_seconds <= 0
        ):
            raise ValueError("audit lease must be finite and positive")
        self.base, self.ledger = base, ledger
        self.experiment_id, self.generation, self.rate = experiment_id, generation, rate
        self.workers = None if workers is None else frozenset(workers)
        self.lease_seconds, self.clock, self.log = lease_seconds, clock, log
        self.fault_path = fault_path
        from heteroes.v3.audit_guard import AuditRunGuard

        if guard is not None and (guard.ledger is not ledger or guard.experiment_id != experiment_id):
            raise ValueError("audit guard belongs to another ledger or experiment")
        self.guard = (
            guard
            if guard is not None
            else AuditRunGuard(
                ledger,
                experiment_id,
                fault_path=fault_path,
                stop_path=Path(fault_path).with_name("audit-stop.json") if fault_path is not None else None,
            )
        )
        self._seen, self._leases, self._requests = set(), self.guard.audit_leases, OrderedDict()
        self._asked = {}  # worker -> the last time it asked for work in this generation (see `auditable`)
        # ADR-015 (vLLM decoder): an audit pairs two workers only when both reported the same scoring class, since only
        # then are their answers expected to be equal; a worker that reported none is never paired
        self.match_scoring_class = match_scoring_class
        self._classes = {}  # worker -> the scoring class of its last lease in this generation
        self._activity = 0  # audit leases, heartbeats, results and failures (see WorkerAPI.activity)
        self._lock = self.guard.audit_lock
        self.cancel_requested = cancel_requested
        self.state_path = state_path
        self._drain_identity = {
            "formatVersion": 1,
            "experimentId": experiment_id,
            "generation": generation,
            "auditRate": rate,
        }
        self._drain = read_json(state_path) if state_path is not None else None
        if (
            state_path is not None
            and Path(state_path).exists()
            and (
                not isinstance(self._drain, dict)
                or self._drain != {**self._drain_identity, "reason": self._drain.get("reason")}
                or self._drain.get("reason") not in DRAIN_REASONS
            )
        ):
            raise ValueError("invalid or conflicting audit drain state")

    @property
    def scoring_error(self):
        return self.base.scoring_error

    @property
    def faults(self):
        return self.guard.faults

    @property
    def fatal_error(self):
        return self.guard.fatal_error

    @property
    def quarantined_workers(self):
        return set(self.faults) | {q.worker_id for q in self.ledger.list_quarantined()}

    @property
    def activity(self):
        return self.base.activity + self._activity

    def audit_counts(self):
        """Compatibility projection: completed includes matches and mismatches, once per candidate."""
        summary = self.audit_summary()
        return summary["selected"], summary["completed"]

    def audit_summary(self):
        """Canonical outcomes supersede drain dispositions, including results arriving after a timeout.

        A selected candidate is counted once. If more than one ledger audit exists, any mismatch makes that
        candidate mismatched. Missing execution evidence never counts as a match.
        """
        with self._lock:
            return self._audit_summary()

    def _audit_summary(self):
        with self.ledger._lock:
            rows = self.ledger._db.execute(OUTCOME_ROWS, (self.experiment_id, self.generation)).fetchall()
        return generation_outcomes(rows, self.rate, self._drain["reason"] if self._drain is not None else None)

    @property
    def drain_closed(self):
        with self._lock:
            return self._drain is not None

    def close_drain(self, reason):
        """Persist why further audits were not admitted; retain already leased results and canonical history."""
        if reason not in DRAIN_REASONS:
            raise ValueError("invalid audit drain reason")
        with self._lock:
            if self._drain is not None:
                return
            if reason == "complete" and self.pending:
                raise ValueError("audit drain still has pending candidates")
            value = {**self._drain_identity, "reason": reason}
            if self.state_path is not None:
                write_json(self.state_path, value)
            self._drain = value

    def auditable(self, window):
        """Whether a pending audit can still be done soon: an audit lease is still running, or a worker other than the
        candidate's original asked for work within `window` seconds. A member that stopped asking (it is leaving, or it
        rejoined and is still downloading the weights) cannot audit; waiting for the timeout would only idle every GPU
        (26/11: about 130 s per generation)."""
        with self._lock:
            now, records = self.clock(), self._records()
            pending = {cid for cid, _ in records}
            if any(cid in pending and not e["done"] and e["work"]["deadline"] > now for cid, e in self._leases.items()):
                return True
            active = {w for w, t in self._asked.items() if now - t <= window} - self.quarantined_workers
            return any(self._may_audit(w, original) for _, original in records for w in active)

    def unpairable(self):
        """ADR-015: True when no pending audit can ever find an auditor in this generation: scoring classes are matched,
        every admitted worker reported its class, and none shares the class of a pending candidate's original worker.
        A run on mixed GPU models then closes its audits at once instead of idling every GPU for the auditor wait."""
        if not self.match_scoring_class:
            return False
        with self._lock:
            members = self.available_workers
            if any(w not in self._classes for w in members):
                return False
            return not any(self._may_audit(w, original) for _, original in self._records() for w in members)

    def _may_audit(self, worker, original):
        if worker == original:
            return False
        if not self.match_scoring_class:
            return True
        mine = self._classes.get(worker)
        return mine is not None and mine == self._classes.get(original)

    @property
    def available_workers(self):
        return (self._seen if self.workers is None else self.workers) - self.quarantined_workers

    def _records(self):
        # Read-only projection of the live ledger; no historical WAL files are opened.
        with self.ledger._lock:
            rows = self.ledger._db.execute(
                "SELECT c.candidate_id,a.worker_id FROM candidate c JOIN result r USING(candidate_id) "
                "JOIN attempt a ON a.candidate_id=r.candidate_id AND a.attempt_number=r.attempt_number "
                "JOIN completion t ON t.candidate_id=c.candidate_id "
                "WHERE c.experiment_id=? AND c.generation=? "
                "AND NOT EXISTS (SELECT 1 FROM audit u WHERE u.candidate_id=c.candidate_id) ORDER BY c.candidate_index",
                (self.experiment_id, self.generation),
            ).fetchall()
        return [(cid, original) for cid, original in rows if selected_for_audit(cid, self.rate)]

    @property
    def pending(self):
        with self._lock:
            return len(self._records())

    def handle(self, operation, request, authenticated_worker_id=None):
        if operation != "lease" and not (isinstance(request, dict) and "audit_id" in request):
            # Candidate results/heartbeats/failures are the base API's: its own lock keeps them consistent, and
            # holding the audit lock here would make heartbeats wait behind the experiment's scorer.
            return self.base.handle(operation, request, authenticated_worker_id=authenticated_worker_id)
        with self._lock:
            try:
                if isinstance(request, dict) and "audit_id" in request:
                    return self._audit(operation, request, authenticated_worker_id)
                worker, request_id, generation = _decode_lease(request)
                if authenticated_worker_id is not None and worker != authenticated_worker_id:
                    return _error("forbidden", "Credential does not own this worker")
                if self.workers is not None and worker not in self.workers:
                    return _error("forbidden", "Worker was not admitted for this run")
                if worker in self.quarantined_workers:
                    return _error("worker_quarantined", "Worker is quarantined")
                if self.fatal_error:
                    return _error("audit_stopped", self.fatal_error)
                self._seen.add(worker)
                self._asked[worker] = self.clock()
                self._classes[worker] = request.get("scoring_class")
                reply = self.base.handle(operation, request, authenticated_worker_id=authenticated_worker_id)
                if (
                    not reply["ok"]
                    or reply.get("work") is not None
                    or self.cancel_requested()
                    or (generation is not None and generation != self.generation)
                ):
                    return reply
                work = self._lease(worker, request_id, request.get("max_chunk"))
                return {
                    "ok": True,
                    "generation_state": "OPEN"
                    if work or (self.pending and not self.drain_closed)
                    else reply["generation_state"],
                    "work": work,
                }
            except (TypeError, ValueError, KeyError) as error:
                return _error("bad_request", str(error))
            except LedgerError as error:
                return _error(_code_of(error), str(error))

    def _lease(self, worker, request_id, max_chunk=None):
        if self._drain is not None:
            return None
        now = self.clock()
        if request_id is not None:
            cid = self._requests.get((worker, request_id))
            entry = self._leases.get(cid)
            if entry and entry["worker"] == worker and not entry["done"] and entry["work"]["deadline"] > now:
                return dict(entry["work"])
        for cid, original in self._records():
            if not self._may_audit(worker, original):
                continue
            # ADR-010: re-run at the chunk the result used, by a worker that may use it (else it fails for memory)
            chunk = self.ledger.completion_chunk(cid)
            if chunk is not None and (max_chunk is None or chunk > max_chunk):
                continue
            entry = self._leases.get(cid)
            if entry and not entry["done"] and entry["work"]["deadline"] > now:
                continue
            if entry is None and not self.guard.room_for_lease():
                return None
            descriptor = self.ledger.get_candidate(cid).descriptor
            number = 1 if entry is None else entry["work"]["attempt_number"] + 1
            work = {
                "descriptor": descriptor.to_dict(),
                "attempt_number": number,
                "token": secrets.token_urlsafe(32),
                "deadline": now + self.lease_seconds,
                "audit_id": hashlib.sha256(cid.encode()).hexdigest(),
                **({"chunk": chunk} if chunk is not None else {}),
            }
            self._leases[cid] = {"worker": worker, "work": work, "done": False, "hash": None}
            if request_id is not None:
                self._requests[worker, request_id] = cid
                while len(self._requests) > 256:
                    self._requests.popitem(last=False)
            self.log(
                {"event": "audit_leased", "candidate_id": cid, "worker_id": worker, "original_worker_id": original}
            )
            self._activity += 1
            return dict(work)
        return None

    def _audit(self, operation, request, authenticated_worker_id):
        decoders = {"submit_result": _decode_result, "heartbeat": _decode_heartbeat, "report_failure": _decode_failure}
        if operation not in decoders:
            return _error("bad_request", "Unsupported audit operation")
        body = {k: v for k, v in request.items() if k != "audit_id"}
        decoded = decoders[operation](body)
        descriptor, number, token = decoded[:3]
        if operation == "submit_result" and "completions" not in body:
            return _error("bad_request", "Audits require completions, not rewards")
        entry = self._leases.get(descriptor.candidate_id)
        if entry is None:
            return _error("stale_attempt", "No audit lease for this candidate")
        if authenticated_worker_id is not None and authenticated_worker_id != entry["worker"]:
            return _error("forbidden", "Credential does not own this audit")
        work = entry["work"]
        if (
            descriptor.to_dict() != work["descriptor"]
            or number != work["attempt_number"]
            or not secrets.compare_digest(token, work["token"])
            or request["audit_id"] != work["audit_id"]
        ):
            return _error("stale_attempt", "Audit identity differs from the lease")
        if entry["done"]:
            if operation == "submit_result" and body["completions_sha256"] == entry["hash"]:
                self.base.record_usage(descriptor, number, entry["worker"], getattr(decoded[3], "usage", None), "audit")
                return {
                    "ok": True,
                    "outcome": "ALREADY_COMMITTED",
                    "matched": entry["matched"],
                    "quarantined_workers": sorted(self.quarantined_workers),
                }
            return _error("conflicting_result", "Completed audit cannot change")
        worker = entry["worker"]
        if worker in self.quarantined_workers:
            if operation == "report_failure" and decoded[3] is FailureKind.RESTORE_MISMATCH:
                # The preceding report may have stopped locally but failed to persist. Do not ACK that retry early.
                self.guard.record_restore_fault(worker, descriptor.candidate_id)
            return _error("worker_quarantined", "Worker is quarantined")
        self._activity += 1
        if operation == "heartbeat":
            work["deadline"] = self.clock() + self.lease_seconds
            return {"ok": True, "deadline": work["deadline"]}
        if operation == "report_failure":
            work["deadline"] = 0
            kind = decoded[3]
            self.log(
                {
                    "event": "audit_execution_failed",
                    "candidate_id": descriptor.candidate_id,
                    "worker_id": worker,
                    "failure": kind.value,
                }
            )
            if kind is FailureKind.RESTORE_MISMATCH:
                self.guard.record_restore_fault(worker, descriptor.candidate_id)
                return _error("worker_quarantined", self.fatal_error)
            return {"ok": True}
        digest = body["completions_sha256"]
        matched = self.guard.record_audit(descriptor, worker, number, decoded[3])
        self.base.record_usage(descriptor, number, worker, getattr(decoded[3], "usage", None), "audit")
        entry.update(done=True, hash=digest, matched=matched)
        self.log(
            {
                "event": "audit_completed" if matched else "audit_mismatch",
                "candidate_id": descriptor.candidate_id,
                "worker_id": worker,
                "matched": matched,
            }
        )
        quarantined = sorted(self.quarantined_workers)
        for name in quarantined:
            self.log({"event": "audit_worker_quarantined", "worker_id": name, "reason": "AUDIT_MISMATCH"})
        return {"ok": True, "outcome": "COMMITTED", "matched": matched, "quarantined_workers": quarantined}
