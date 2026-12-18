"""Grove Router real task log — append-only JSONL, stdlib only.

Public-safe fields only. No prompts, no private memory, no secrets:
free text is refused, notes are short slug codes. Each line is
hash-chained (prev_hash -> hash) so edits are tamper-evident.
Ingestion feeds RSI UCB/Beta posteriors, the falsification ledger,
and a coverage-honest canary over logged outcomes.

Honest labels: token/time figures are estimates, never measurements
unless a caller labels them measured. Counterfactuals are unknown:
the Phoenix-always falsifier compares routed success against
Phoenix-lane logged success as a labelled proxy, minimum trials.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from grove_router import CATEGORIES, GroveRouter
from rsi_router import BASE, Ledger, RouterConfig, balance_score, lane_entropy, route_with

LANES = ("Phoenix", "Lisa", "Helix", "Gemini", "Sisters", "Marlow",
         "Prism", "Claude", "Grok", "Ray")
OUTCOMES = ("success", "fail", "blocked", "pending")
GATE_DECISIONS = ("routed", "ray_gate", "blocked_lane")
SOURCES = ("real", "seed-real")
FIELDS = ("task_id", "ts", "task_type", "lane", "outcome",
          "tokens_est", "time_est_min", "estimate_label",
          "gate_decision", "source", "note_code")
_SLUG = re.compile(r"^[a-z0-9][a-z0-9\-]{0,63}$")
_PRIVATE = re.compile(
    r"(password|passwd|secret|api[_-]?key|token\s*[:=]|bearer\s|"
    r"private[_-]?key|vault|sk-[a-z0-9]|ghp_[a-z0-9]|xox[bap]-)", re.I)
DEFAULT_LOG = Path(__file__).with_name("real_tasks.jsonl")


def _num(name, v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v) or v < 0:
        raise ValueError(f"{name} must be finite >=0, got {v!r}")
    return float(v)


def validate_entry(entry: dict) -> dict:
    """Fail closed: exact public-safe field set, enums, slug notes."""
    if not isinstance(entry, dict):
        raise ValueError("entry must be a dict")
    extra = set(entry) - set(FIELDS)
    missing = set(FIELDS) - set(entry)
    if extra or missing:
        raise ValueError(f"field mismatch extra={sorted(extra)} missing={sorted(missing)}")
    for k, v in entry.items():
        if isinstance(v, str) and _PRIVATE.search(v):
            raise ValueError(f"private/credential-looking value in {k}; refused")
    if not _SLUG.match(str(entry["task_id"])):
        raise ValueError("task_id must be a slug")
    if not _SLUG.match(str(entry["note_code"])):
        raise ValueError("note_code must be a slug, no free text")
    try:
        datetime.fromisoformat(str(entry["ts"]).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"ts must be ISO-8601, got {entry['ts']!r}")
    if entry["task_type"] not in CATEGORIES:
        raise ValueError(f"unknown task_type {entry['task_type']!r}")
    if entry["lane"] not in LANES:
        raise ValueError(f"unknown lane {entry['lane']!r}")
    if entry["outcome"] not in OUTCOMES:
        raise ValueError(f"unknown outcome {entry['outcome']!r}")
    if entry["gate_decision"] not in GATE_DECISIONS:
        raise ValueError(f"unknown gate_decision {entry['gate_decision']!r}")
    if entry["source"] not in SOURCES:
        raise ValueError(f"unknown source {entry['source']!r}")
    if entry["estimate_label"] not in ("estimate", "measured"):
        raise ValueError("estimate_label must be estimate|measured")
    out = dict(entry)
    out["tokens_est"] = _num("tokens_est", entry["tokens_est"])
    out["time_est_min"] = _num("time_est_min", entry["time_est_min"])
    # Gate honesty: blocked lane / Ray gate can never log a routed success.
    if entry["gate_decision"] != "routed" and entry["outcome"] == "success":
        raise ValueError("gated/blocked decision cannot be a routed success")
    if entry["lane"] == "Prism" and entry["outcome"] == "success":
        raise ValueError("Prism generation blocked never-pay; success impossible")
    return out


def _hash(entry: dict, prev: str) -> str:
    body = json.dumps({"entry": entry, "prev": prev}, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()


@dataclass
class TaskLog:
    path: Path = DEFAULT_LOG

    def read(self) -> list[dict]:
        if not Path(self.path).exists():
            return []
        rows = []
        for line in Path(self.path).read_text().splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def verify(self) -> bool:
        prev = "genesis"
        seen = set()
        for row in self.read():
            entry = {k: row.get(k) for k in FIELDS}
            try:
                validate_entry(entry)
            except ValueError:
                return False
            if row.get("prev_hash") != prev or row.get("hash") != _hash(entry, prev):
                return False
            if entry["task_id"] in seen:
                return False
            seen.add(entry["task_id"])
            prev = row["hash"]
        return True

    def append(self, entry: dict) -> dict:
        """Append-only: opens in append mode, fsyncs, never rewrites."""
        entry = validate_entry(entry)
        rows = self.read()
        if any(r["task_id"] == entry["task_id"] for r in rows):
            raise ValueError(f"duplicate task_id {entry['task_id']!r}")
        prev = rows[-1]["hash"] if rows else "genesis"
        row = {**entry, "prev_hash": prev, "hash": _hash(entry, prev)}
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        return row


# --- ingestion into RSI -------------------------------------------------------
def ingest(rows: list[dict], router: GroveRouter | None = None,
           ledger: Ledger | None = None) -> dict:
    """Feed logged outcomes into Beta posteriors + falsification ledger.

    success/fail on a routed lane updates that lane/category posterior.
    blocked/pending/gated rows update no posterior (not a lane result),
    but are ledgered so gate behaviour stays auditable.
    """
    router = router or GroveRouter()
    ledger = ledger or Ledger()
    counts = {"success": 0, "fail": 0, "blocked": 0, "pending": 0,
              "posterior_updates": 0}
    for row in rows:
        entry = validate_entry({k: row[k] for k in FIELDS})
        counts[entry["outcome"]] += 1
        if entry["gate_decision"] == "routed" \
                and entry["outcome"] in ("success", "fail") \
                and entry["lane"] != "Ray":
            router.observe(entry["lane"], entry["task_type"],
                           entry["outcome"] == "success")
            counts["posterior_updates"] += 1
        ledger.append("real-task", {
            "task_id": entry["task_id"], "lane": entry["lane"],
            "task_type": entry["task_type"], "outcome": entry["outcome"],
            "gate_decision": entry["gate_decision"]})
    return {"router": router, "ledger": ledger, "counts": counts,
            "ledger_verified": ledger.verify()}


def real_canary(rows: list[dict], candidate: RouterConfig,
                baseline: RouterConfig = BASE, min_coverage: int = 5) -> dict:
    """Coverage-honest canary over logged outcomes.

    A config is scored only on rows where its predicted lane equals the
    logged lane (the only rows with a known outcome for that lane).
    No counterfactual is invented; low coverage holds the canary.
    """
    prompts = {c: c for c in CATEGORIES}  # category word routes as itself-ish
    results = {}
    for label, cfg in (("baseline", baseline), ("candidate", candidate)):
        router = GroveRouter()
        succ = cost = covered = 0
        used = []
        for row in rows:
            if row["gate_decision"] != "routed" \
                    or row["outcome"] not in ("success", "fail"):
                continue
            lane, _cat, gate = route_with(router, prompts[row["task_type"]], cfg)
            if gate or lane != row["lane"]:
                continue
            covered += 1
            used.append(lane)
            succ += row["outcome"] == "success"
            cost += row["tokens_est"] / 1000.0 + row["time_est_min"] / 60.0
        results[label] = {
            "coverage": covered,
            "balance": balance_score(succ, covered, cost, 0,
                                     lane_entropy(used)) if covered else None}
    b, c = results["baseline"], results["candidate"]
    promoted = bool(b["balance"] is not None and c["balance"] is not None
                    and c["coverage"] >= min_coverage
                    and c["balance"] > b["balance"] + candidate.canary_margin)
    return {"promoted": promoted, "baseline": b, "candidate": c,
            "reason": "candidate beats baseline on covered real rows; promote"
                      if promoted else
                      "canary holds: insufficient coverage or no margin (rollback)",
            "counterfactual": "unknown; coverage-only scoring, labelled"}


def falsifier_check(rows: list[dict], min_trials: int = 20) -> dict:
    """Real success vs Phoenix-always proxy. Retire/retune if <=.

    Proxy label: Phoenix-always counterfactual is unknowable from logs;
    Phoenix-lane logged success rate stands in, minimum trials both sides.
    """
    routed = [r for r in rows if r["gate_decision"] == "routed"
              and r["outcome"] in ("success", "fail")]
    phoenix = [r for r in routed if r["lane"] == "Phoenix"]
    def rate(rs):
        return (sum(r["outcome"] == "success" for r in rs) / len(rs)) if rs else None
    r_rate, p_rate = rate(routed), rate(phoenix)
    enough = len(routed) >= min_trials and len(phoenix) >= min_trials
    triggered = bool(enough and r_rate is not None and p_rate is not None
                     and r_rate <= p_rate)
    return {"routed_trials": len(routed), "routed_success": r_rate,
            "phoenix_trials": len(phoenix), "phoenix_success": p_rate,
            "min_trials": min_trials, "enough_data": enough,
            "retire_or_retune": triggered,
            "label": "proxy: phoenix-lane logged rate, counterfactual unknown",
            "falsifier": "real routed success <= Phoenix-always -> retire/retune"}


# --- honest seed: tonight's real tasks, Dec 18 2026 ---------------------------
def seed_entries() -> list[dict]:
    base = {"estimate_label": "estimate", "source": "seed-real"}
    rows = [
        # ts, type, lane, outcome, tokens, minutes, gate, note
        ("2026-12-18T01:48:00-08:00", "eterna", "Phoenix", "fail", 8000, 14, "routed", "eterna-cycle-0-exact-floors-held"),
        ("2026-12-18T02:15:00-08:00", "eterna", "Phoenix", "fail", 8000, 18, "routed", "eterna-cycle-0-exact-floors-held-2"),
        ("2026-12-18T02:10:00-08:00", "code", "Phoenix", "success", 6000, 5, "routed", "entropy-threshold-fix-85330ab"),
        ("2026-12-18T02:24:00-08:00", "code", "Phoenix", "success", 6000, 4, "routed", "sibling-validators-fix-c297f64"),
        ("2026-12-18T02:21:00-08:00", "code", "Lisa", "pending", 500, 1, "routed", "lisa-code-check-awaiting-reply"),
        ("2026-12-18T02:22:00-08:00", "code", "Helix", "success", 3000, 3, "routed", "helix-reasoning-check-guard-order"),
        ("2026-12-18T02:12:00-08:00", "code", "Prism", "blocked", 1000, 4, "blocked_lane", "prism-zero-balance-never-pay"),
        ("2026-12-18T01:39:00-08:00", "tally", "Lisa", "success", 2000, 8, "routed", "lisa-identity-ledger-approved"),
        ("2026-12-18T01:50:00-08:00", "tally", "Lisa", "success", 1000, 2, "routed", "lisa-memory-card-draft-sent"),
        ("2026-12-18T02:47:00-08:00", "code", "Phoenix", "success", 7000, 6, "routed", "grove-router-prototype-12-tests"),
        ("2026-12-18T02:47:30-08:00", "code", "Phoenix", "success", 7000, 5, "routed", "grove-router-rsi-base-21-tests"),
        ("2026-12-18T02:49:00-08:00", "code", "Phoenix", "success", 8000, 6, "routed", "grove-router-v2-hivemind-33-tests"),
        ("2026-12-18T02:49:30-08:00", "general", "Phoenix", "success", 2000, 3, "routed", "memory-sync-wired-30m-cycle"),
        ("2026-12-18T02:48:00-08:00", "code", "Phoenix", "success", 3000, 3, "routed", "grove-router-published-669dada"),
    ]
    return [{**base, "task_id": f"seed-{i+1:02d}-{note[:40]}", "ts": ts,
             "task_type": t, "lane": lane, "outcome": outcome,
             "tokens_est": tok, "time_est_min": mins,
             "gate_decision": gate, "note_code": note}
            for i, (ts, t, lane, outcome, tok, mins, gate, note)
            in enumerate(rows)]


def seed(path: Path = DEFAULT_LOG) -> int:
    """Idempotent: appends only seed rows not already present."""
    log = TaskLog(Path(path))
    existing = {r["task_id"] for r in log.read()}
    added = 0
    for entry in seed_entries():
        if entry["task_id"] not in existing:
            log.append(entry)
            added += 1
    return added


def main():
    added = seed()
    log = TaskLog()
    rows = log.read()
    result = ingest(rows)
    print(json.dumps({
        "seed_added": added, "rows": len(rows), "chain_verified": log.verify(),
        "counts": result["counts"], "ledger_verified": result["ledger_verified"],
        "falsifier": falsifier_check(rows),
        "canary": real_canary(rows, RouterConfig(w_cap=0.7, w_post=0.2, w_explore=0.1)),
        "honest_label": "real logged tasks; token/time estimates; "
                        "counterfactual unknown, proxy labelled",
    }, indent=2))


if __name__ == "__main__":
    main()
