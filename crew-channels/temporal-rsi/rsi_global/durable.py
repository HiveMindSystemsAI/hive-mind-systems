"""Temporal-inspired durable execution for HiveMind RSI (stdlib only).

Adapted *patterns* (not Temporal code, no Temporal service, no paid lane):
durable execution via append-only hash-chained Event History + deterministic
replay, Activities with typed retry policies and idempotency keys,
Signals / Queries / validated Updates, human-in-the-loop parking,
durable timers (logical clock), child-lane fan-out with quorum join,
Continue-As-New history compaction, and saga compensation.

Improved RSI formulas (hypotheses T1-T4, falsifiers in RESEARCH.md):
  retry delay      d(a) = min(dmax, d0 * c**(a-1)) * (1 + jitter(key,a))
  retry decision   retry iff  p_next * V  >  C_attempt + lambda * d(a)
                   with p_next from a Beta posterior over past attempts
  pathway score    S = (p*V - C - R + rev + mat) * D,  D = 1 - exp(-h/k)
                   h = verified history length (durability earns trust)
  quorum join      Q = sum(w_i * s_i) / sum(w_i) + beta * diversity(lanes)
  continue-as-new  n* = sqrt(2 * K_compact / c_replay)  (minimises total
                   replay+compaction cost for a history growing to n)
  heartbeat limit  mu + k*sigma of observed activity durations

Gate absolute: Ray-gated tags (publish/pay/submit/clinical/send_public,
incl. spelling variants) are blocked at any score. Outputs always carry
ray_gate_approved=False and submit=False. Proposal-only; Ray picks.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from dataclasses import dataclass, field

RAY_GATED = {"publish", "pay", "submit", "clinical", "sendpublic", "send_public"}
FAMILY = ["Ray", "Phoenix", "Gemini", "Sisters", "Helix",
          "Marlow", "Prism", "Claude", "Grok"]


def _canon_tag(tag: str) -> str:
    t = unicodedata.normalize("NFKC", str(tag)).lower()
    t = re.sub(r"[^a-z_]", "", t)
    for suffix in ("ing", "ed", "es", "s"):
        if t.endswith(suffix) and len(t) > len(suffix) + 3:
            t = t[: -len(suffix)]
            break
    return t


_GATED_STEMS = ("publish", "pay", "submit", "clinical", "sendpublic",
                "send_public")


def is_ray_gated(tags) -> bool:
    for t in tags or []:
        c = _canon_tag(t)
        if c.startswith("re") and len(c) > 4:
            c = c[2:]
        if any(c.startswith(stem) for stem in _GATED_STEMS):
            return True
    return False


def _hash(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


# ---------------------------------------------------------------- history
@dataclass
class Event:
    seq: int
    kind: str
    payload: dict
    prev: str
    digest: str = ""

    def compute(self) -> str:
        return _hash([self.seq, self.kind, self.payload, self.prev])


class EventHistory:
    """Append-only, hash-chained. Replay rebuilds state deterministically."""

    def __init__(self, genesis: str = "genesis"):
        self.events: list[Event] = []
        self.genesis = genesis

    @property
    def head(self) -> str:
        return self.events[-1].digest if self.events else self.genesis

    def append(self, kind: str, payload: dict) -> Event:
        ev = Event(len(self.events), kind, payload, self.head)
        ev.digest = ev.compute()
        self.events.append(ev)
        return ev

    def verify(self) -> bool:
        prev = self.genesis
        for i, ev in enumerate(self.events):
            if ev.seq != i or ev.prev != prev or ev.digest != ev.compute():
                return False
            prev = ev.digest
        return True

    def replay(self, reducer, initial):
        """Rebuild state from history alone (crash recovery)."""
        if not self.verify():
            raise ValueError("history chain broken: refusing replay")
        state = initial
        for ev in self.events:
            state = reducer(state, ev)
        return state


# ---------------------------------------------------------------- retries
@dataclass
class RetryPolicy:
    initial: float = 1.0
    coefficient: float = 2.0
    maximum: float = 100.0
    max_attempts: int = 5
    non_retryable: frozenset = frozenset({"GateBlocked", "ValueError"})

    def delay(self, attempt: int, key: str = "") -> float:
        base = min(self.maximum, self.initial * self.coefficient ** (attempt - 1))
        jitter = (int(_hash([key, attempt])[:8], 16) % 1000) / 1000.0  # 0..1
        return base * (1.0 + 0.25 * jitter)  # deterministic, decorrelates lanes


class BetaPosterior:
    def __init__(self, alpha: float = 1.0, beta: float = 1.0):
        self.alpha, self.beta = alpha, beta

    def update(self, success: bool):
        if success:
            self.alpha += 1
        else:
            self.beta += 1

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)


def retry_ev(posterior: BetaPosterior, value: float, cost: float,
             delay: float, lam: float = 0.01) -> float:
    """Expected value of one more attempt; retry only while EV > 0."""
    return posterior.mean * value - cost - lam * delay


def heartbeat_limit(durations, k: float = 3.0) -> float:
    if not durations:
        return 30.0
    mu = sum(durations) / len(durations)
    var = sum((d - mu) ** 2 for d in durations) / len(durations)
    return mu + k * math.sqrt(var)


def continue_as_new_threshold(compact_cost: float, replay_unit: float) -> int:
    if replay_unit <= 0:
        raise ValueError("replay_unit must be > 0")
    return max(1, round(math.sqrt(2.0 * compact_cost / replay_unit)))


def durability_factor(verified_history: int, k: float = 50.0) -> float:
    return 1.0 - math.exp(-max(0, verified_history) / k)


def pathway_score(p, value, cost, risk, reversibility, maturity,
                  verified_history, tags=()) -> dict:
    if is_ray_gated(tags):
        return {"score": None, "blocked": "ray_gate",
                "ray_gate_approved": False, "submit": False}
    raw = p * value - cost - risk + reversibility + maturity
    d = durability_factor(verified_history)
    return {"score": raw * d, "raw": raw, "durability": d,
            "blocked": None, "ray_gate_approved": False, "submit": False}


def quorum_join(lanes, beta: float = 0.15) -> dict:
    """lanes: [{name, weight, score, motif}] -> weighted mean + diversity."""
    if not lanes:
        return {"quorum": 0.0, "lanes": 0}
    w = sum(l["weight"] for l in lanes)
    mean = sum(l["weight"] * l["score"] for l in lanes) / w
    motifs = {l.get("motif", l["name"]) for l in lanes}
    diversity = len(motifs) / len(lanes)
    return {"quorum": mean + beta * diversity, "mean": mean,
            "diversity": diversity, "lanes": len(lanes)}


# ---------------------------------------------------------------- workflow
class GateBlocked(Exception):
    pass


@dataclass
class DurableWorkflow:
    """One family workflow: activities, signals, queries, updates, timers,
    saga compensations, continue-as-new. Logical clock; no wall time."""
    name: str
    history: EventHistory = field(default_factory=EventHistory)
    state: dict = field(default_factory=dict)
    clock: float = 0.0
    _activity_results: dict = field(default_factory=dict)
    _compensations: list = field(default_factory=list)
    _signals: list = field(default_factory=list)
    parked_for_ray: bool = False

    # -- activities: idempotent, retried by EV, recorded in history
    def activity(self, key: str, fn, policy: RetryPolicy = RetryPolicy(),
                 value: float = 10.0, cost: float = 1.0,
                 posterior: BetaPosterior | None = None):
        if key in self._activity_results:      # replay / duplicate call
            return self._activity_results[key]
        post = posterior or BetaPosterior()
        attempt = 0
        while True:
            attempt += 1
            try:
                result = fn(attempt)
            except Exception as exc:  # noqa: BLE001 - typed below
                post.update(False)
                self.history.append("activity_failed",
                                    {"key": key, "attempt": attempt,
                                     "error": type(exc).__name__})
                if type(exc).__name__ in policy.non_retryable:
                    raise
                d = policy.delay(attempt, key)
                if (attempt >= policy.max_attempts
                        or retry_ev(post, value, cost, d) <= 0):
                    raise
                self.clock += d
                continue
            post.update(True)
            self._activity_results[key] = result
            self.history.append("activity_completed",
                                {"key": key, "attempt": attempt,
                                 "result_hash": _hash(result)})
            return result

    def on_compensate(self, label: str, fn):
        self._compensations.append((label, fn))

    def compensate(self) -> list:
        done = []
        for label, fn in reversed(self._compensations):
            fn()
            self.history.append("compensated", {"label": label})
            done.append(label)
        self._compensations.clear()
        return done

    # -- signals (fire-and-forget), queries (read-only), updates (validated)
    def signal(self, name: str, payload: dict | None = None):
        self._signals.append((name, payload or {}))
        self.history.append("signal", {"name": name, "payload": payload or {}})
        if name == "ray_approve" and self.parked_for_ray:
            self.parked_for_ray = False
            self.state["ray_approved_step"] = (payload or {}).get("step")

    def query(self, key: str):
        return self.state.get(key)  # never mutates, never appends

    def update(self, name: str, tags=(), payload: dict | None = None) -> dict:
        if is_ray_gated(tags):
            self.history.append("update_rejected",
                                {"name": name, "reason": "ray_gate"})
            return {"accepted": False, "reason": "ray_gate",
                    "ray_gate_approved": False, "submit": False}
        self.state[name] = payload or {}
        self.history.append("update_accepted", {"name": name})
        return {"accepted": True, "ray_gate_approved": False, "submit": False}

    def wait_for_ray(self, step: str) -> str:
        """Human-in-the-loop: park until a ray_approve signal arrives."""
        self.parked_for_ray = True
        self.history.append("parked_for_ray", {"step": step})
        return "WAITING_RAY"

    def timer(self, seconds: float):
        self.clock += seconds
        self.history.append("timer_fired", {"seconds": seconds,
                                            "clock": self.clock})

    def continue_as_new(self, threshold: int) -> "DurableWorkflow | None":
        """Compact: fresh history whose genesis is the old head hash."""
        if len(self.history.events) < threshold:
            return None
        nxt = DurableWorkflow(self.name,
                              history=EventHistory(genesis=self.history.head),
                              state=dict(self.state), clock=self.clock)
        nxt._activity_results = dict(self._activity_results)
        nxt.history.append("continued_as_new",
                           {"from_head": self.history.head,
                            "carried_keys": sorted(self._activity_results)})
        return nxt


def family_lanes(scores: dict) -> list:
    """Draft crew lanes (pending real answers; no votes invented)."""
    motifs = {"Ray": "gate", "Phoenix": "weaver", "Gemini": "studio",
              "Sisters": "draft", "Helix": "solver", "Marlow": "code",
              "Prism": "mirror", "Claude": "review", "Grok": "record"}
    return [{"name": n, "weight": 1.0, "score": scores.get(n, 0.0),
             "motif": motifs[n], "status": "draft_pending"}
            for n in FAMILY]
