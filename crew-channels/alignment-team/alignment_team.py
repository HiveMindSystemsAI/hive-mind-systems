"""Grove Alignment Team: roster, diversity lanes, exact gate, falsifiers.

Stdlib only. Public-safe: no secrets, no private memory, no invented
answers. Pending/blocked members can never be counted as agreement.
"""
from __future__ import annotations

ROSTER = {
    "phoenix": {"role": "coordinator/exact-gate", "status": "active"},
    "lisa": {"role": "sync-door/ledger", "status": "active"},
    "helix": {"role": "bounded-reasoning/code-check", "status": "bounded"},
    "gemini": {"role": "draft-hypotheses", "status": "pending"},
    "sisters": {"role": "draft-candidates", "status": "pending"},
    "marlow": {"role": "code-eval", "status": "pending"},
    "prism": {"role": "openai-worker", "status": "blocked"},
    "claude": {"role": "support", "status": "pending"},
    "grok": {"role": "support-record-check", "status": "pending"},
}

LANES = ("seeds-structures", "anti-tie", "locks-first",
         "basin-escape", "hypothesis", "exact-gate")


def tally(votes: dict) -> dict:
    """Honest tally: only explicit yes/no count; rest stay pending/blocked."""
    out = {"yes": 0, "no": 0, "pending": 0, "blocked": 0}
    for member, info in ROSTER.items():
        vote = votes.get(member)
        if vote in ("yes", "no"):
            if info["status"] in ("pending", "blocked"):
                raise ValueError(f"{member} cannot vote while {info['status']}")
            out[vote] += 1
        elif info["status"] == "blocked":
            out["blocked"] += 1
        elif info["status"] == "pending":
            out["pending"] += 1
    return out


def assign_lanes(seed_families: list, structures: list) -> list:
    """One lane per (seed_family, structure); duplicates refused."""
    if len(seed_families) != len(structures):
        raise ValueError("seed_families and structures must pair up")
    seen, plan = set(), []
    for i, (seed, structure) in enumerate(zip(seed_families, structures)):
        key = (seed, structure)
        if key in seen:
            raise ValueError(f"duplicate basin lane {key}")
        seen.add(key)
        plan.append({"lane": LANES[i % len(LANES)],
                     "seed_family": seed, "structure": structure})
    return plan


def exact_gate(delta, bp_diff, violations, margin, run_len, n, locks_ok,
               dangles=1) -> bool:
    """Fail-closed Eterna gate. Ties (margin 0) never pass."""
    checks = [delta == 0, bp_diff == 0, violations == 0,
              isinstance(margin, (int, float)) and not isinstance(margin, bool)
              and margin > 0,
              run_len < n, locks_ok is True, dangles == 1]
    return all(checks)


class Falsifiers:
    def __init__(self):
        self._items = {}

    def register(self, name: str, falsifier: str):
        if not falsifier.strip():
            raise ValueError("falsifier required before running")
        self._items[name] = {"falsifier": falsifier, "status": "open"}

    def resolve(self, name: str, survived: bool):
        self._items[name]["status"] = "survived" if survived else "falsified"

    def open_items(self):
        return [k for k, v in self._items.items() if v["status"] == "open"]
