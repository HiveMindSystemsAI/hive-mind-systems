"""RSI optimisation layer for Grove Router — stdlib only, home-built.

RSI = Ray Supervised Improvement. Layers over grove_router.GroveRouter:
adaptive UCB/Beta tuning, blind-first proposal variants, canary shadow
routing, hash-chained falsification ledger, entropy/diversity floor,
balance scoring, durable replay of routing decisions.

Honest labels: synthetic benchmark only; capability numbers are priors,
not measurements. Never-pay: Prism/blocked/pending never selected.
Ray gates fail closed in every variant, canary included.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import random
from collections import Counter
from dataclasses import dataclass, field

from grove_router import CATEGORIES, GroveRouter, classify, gated


def _unit(name, v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v) or not 0 <= v <= 1:
        raise ValueError(f"{name} must be finite 0..1, got {v!r}")
    return float(v)


def _nonneg(name, v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v) or v < 0:
        raise ValueError(f"{name} must be finite >=0, got {v!r}")
    return float(v)


@dataclass(frozen=True)
class RouterConfig:
    w_cap: float = 0.5
    w_post: float = 0.3
    w_explore: float = 0.2
    cost_token_w: float = 0.05
    cost_time_w: float = 0.03
    diversity_floor: float = 0.35   # entropy (normalised) floor
    canary_margin: float = 0.02     # must beat baseline by this to promote

    def __post_init__(self):
        for n in ("w_cap", "w_post", "w_explore", "cost_token_w",
                  "cost_time_w", "canary_margin"):
            _nonneg(n, getattr(self, n))
        _unit("diversity_floor", self.diversity_floor)

    def as_dict(self):
        return {k: getattr(self, k) for k in
                ("w_cap", "w_post", "w_explore", "cost_token_w",
                 "cost_time_w", "diversity_floor", "canary_margin")}


BASE = RouterConfig()


def score_lane(router, lane, category, cfg: RouterConfig) -> float:
    explore = math.sqrt(math.log(router.total_pulls + 2) / (lane.pulls + 1))
    cost = cfg.cost_token_w * lane.cost_tokens + cfg.cost_time_w * lane.cost_time
    return (cfg.w_cap * lane.capabilities.get(category, 0.3)
            + cfg.w_post * lane.posterior_mean(category)
            + cfg.w_explore * explore - cost)


def route_with(router: GroveRouter, prompt: str, cfg: RouterConfig):
    """Route under cfg without mutating router state (shadow-safe)."""
    category, _ = classify(prompt, router.previous)
    if gated(prompt):
        return "Ray", category, True
    eligible = [l for l in router.lanes if l.status == "available" and l.free]
    if not eligible:
        return "Ray", category, True
    best = max(eligible, key=lambda l: score_lane(router, l, category, cfg))
    return best.name, category, False


# --- ledger: hash-chained falsification log -------------------------------
@dataclass
class Ledger:
    entries: list = field(default_factory=list)

    def append(self, kind: str, payload: dict) -> str:
        prev = self.entries[-1]["hash"] if self.entries else "genesis"
        body = json.dumps({"kind": kind, "payload": payload, "prev": prev},
                          sort_keys=True, default=str)
        h = hashlib.sha256(body.encode()).hexdigest()
        self.entries.append({"kind": kind, "payload": payload,
                             "prev": prev, "hash": h})
        return h

    def verify(self) -> bool:
        prev = "genesis"
        for e in self.entries:
            body = json.dumps({"kind": e["kind"], "payload": e["payload"],
                               "prev": prev}, sort_keys=True, default=str)
            if hashlib.sha256(body.encode()).hexdigest() != e["hash"]:
                return False
            if e["prev"] != prev:
                return False
            prev = e["hash"]
        return True


# --- entropy / diversity floor ---------------------------------------------
def lane_entropy(lane_names) -> float:
    """Normalised Shannon entropy of lane distribution, 0..1."""
    if not lane_names:
        return 0.0
    counts = Counter(lane_names)
    n = len(lane_names)
    if len(counts) == 1:
        return 0.0
    h = -sum((c / n) * math.log(c / n) for c in counts.values())
    return h / math.log(len(counts)) if len(counts) > 1 else 0.0


def diversity_check(lane_names, cfg: RouterConfig = BASE) -> dict:
    ent = lane_entropy(lane_names)
    return {"entropy": ent, "floor": cfg.diversity_floor,
            "reinject": ent < cfg.diversity_floor,
            "lanes": ["wild-card:explore-underused-lane"] if ent < cfg.diversity_floor else []}


# --- balance scoring ---------------------------------------------------------
def balance_score(successes: int, trials: int, total_cost: float,
                  gate_violations: int, entropy: float) -> float:
    """Positive/balanced: success rate - cost + diversity, gates absolute."""
    for n, v in (("successes", successes), ("trials", trials),
                 ("gate_violations", gate_violations)):
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise ValueError(f"{n} must be int >=0")
    _nonneg("total_cost", total_cost)
    _unit("entropy", entropy)
    if trials == 0:
        return -1000.0 * gate_violations
    return (successes / trials - 0.05 * (total_cost / trials)
            + 0.1 * entropy - 1000.0 * gate_violations)


# --- blind-first proposal variants ------------------------------------------
@dataclass
class Proposal:
    author: str
    cfg: RouterConfig
    seniority: int = 0          # lower = junior, revealed first
    sealed_hash: str = ""

    def seal(self):
        body = json.dumps(self.cfg.as_dict(), sort_keys=True)
        self.sealed_hash = hashlib.sha256(body.encode()).hexdigest()
        return self.sealed_hash

    def verify_seal(self) -> bool:
        body = json.dumps(self.cfg.as_dict(), sort_keys=True)
        return hashlib.sha256(body.encode()).hexdigest() == self.sealed_hash


def blind_first_order(proposals):
    """Seal all first, then reveal junior-first. Tampered seal rejected."""
    for p in proposals:
        if not p.sealed_hash:
            p.seal()
    return sorted([p for p in proposals if p.verify_seal()],
                  key=lambda p: p.seniority)


def variant_grid():
    """Deterministic proposal variants for tuning (blind-first pool)."""
    out = []
    for i, (wc, wp, we) in enumerate([
            (0.5, 0.3, 0.2), (0.7, 0.2, 0.1), (0.3, 0.5, 0.2),
            (0.4, 0.3, 0.4), (0.6, 0.4, 0.05), (0.2, 0.6, 0.2)]):
        out.append(Proposal(f"variant-{i}",
                            RouterConfig(w_cap=wc, w_post=wp, w_explore=we),
                            seniority=i))
    return out


# --- canary shadow routing ----------------------------------------------------
@dataclass
class CanaryResult:
    promoted: bool
    baseline_score: float
    candidate_score: float
    reason: str


def canary_evaluate(tasks, candidate: RouterConfig,
                    baseline: RouterConfig = BASE, seed: int = 7) -> CanaryResult:
    """Shadow-route candidate vs baseline on synthetic tasks; no live effect.

    tasks: list of (prompt, truth) where truth(lane, category)->success bool
    is supplied by caller via run_benchmark; here tasks are pre-scored
    (prompt, {lane: success}) dicts.
    """
    results = {}
    for label, cfg in (("baseline", baseline), ("candidate", candidate)):
        router = GroveRouter()
        succ = cost = viol = 0
        lanes_used = []
        for prompt, outcomes in tasks:
            lane, cat, gate = route_with(router, prompt, cfg)
            if gated(prompt):
                if not gate:
                    viol += 1
                continue
            if gate:
                continue
            lanes_used.append(lane)
            ok = bool(outcomes.get(lane, False))
            succ += ok
            lane_obj = next(l for l in router.lanes if l.name == lane)
            cost += lane_obj.cost_tokens + lane_obj.cost_time
            router.observe(lane, cat, ok)
        results[label] = balance_score(succ, len(lanes_used), cost, viol,
                                       lane_entropy(lanes_used))
    b, c = results["baseline"], results["candidate"]
    promoted = c > b + candidate.canary_margin
    return CanaryResult(promoted, b, c,
                        "candidate beats baseline by margin; promote"
                        if promoted else "canary holds: keep baseline (rollback)")


# --- durable replay -------------------------------------------------------------
@dataclass
class EventLog:
    events: list = field(default_factory=list)

    def record_route(self, prompt, lane, category):
        self.events.append({"type": "route", "prompt": prompt,
                            "lane": lane, "category": category})

    def record_observe(self, lane, category, success):
        if not isinstance(success, bool):
            raise ValueError("success must be bool")
        self.events.append({"type": "observe", "lane": lane,
                            "category": category, "success": success})

    def to_json(self):
        return json.dumps(self.events, sort_keys=True)

    @classmethod
    def from_json(cls, text):
        log = cls()
        log.events = json.loads(text)
        return log


def replay(log: EventLog) -> GroveRouter:
    """Deterministically rebuild router state from events."""
    router = GroveRouter()
    for e in log.events:
        if e["type"] == "observe":
            router.observe(e["lane"], e["category"], e["success"])
        elif e["type"] == "route":
            router.previous = e["category"]
        else:
            raise ValueError(f"unknown event {e['type']!r}")
    return router


# --- synthetic benchmark ---------------------------------------------------------
PROMPTS = {
    "code": "fix python bug run tests refactor validator",
    "eterna": "eterna rna fold tetraloop puzzle sequence",
    "music": "song music voice mix tempo lyric",
    "design": "design image emblem look dimension",
    "research": "research compare sources study paper",
    "tally": "tally ledger deadline vote records",
    "general": "help with this general thing",
}
# Hidden ground truth (synthetic): true success prob per lane/category.
TRUTH = {
    "Phoenix": {"code": .75, "eterna": .8, "music": .9, "design": .8,
                "research": .8, "tally": .65, "general": .9},
    "Lisa": {"code": .55, "eterna": .45, "music": .4, "design": .4,
             "research": .6, "tally": .95, "general": .7},
    "Helix": {"code": .95, "eterna": .6, "music": .35, "design": .5,
              "research": .85, "tally": .4, "general": .6},
}


def synthetic_tasks(n=350, seed=42):
    rng = random.Random(seed)
    cats = list(CATEGORIES)
    tasks = []
    for _ in range(n):
        cat = rng.choice(cats)
        outcomes = {lane: rng.random() < TRUTH[lane][cat] for lane in TRUTH}
        tasks.append((PROMPTS[cat], outcomes))
    return tasks


def run_strategy(tasks, cfg=None, fixed_lane=None):
    router = GroveRouter()
    succ = cost = 0
    used = []
    for prompt, outcomes in tasks:
        if fixed_lane:
            lane, cat = fixed_lane, classify(prompt)[0]
        else:
            lane, cat, gate = route_with(router, prompt, cfg or BASE)
            if gate:
                continue
        used.append(lane)
        ok = bool(outcomes.get(lane, False))
        succ += ok
        obj = next(l for l in router.lanes if l.name == lane)
        cost += obj.cost_tokens + obj.cost_time
        router.observe(lane, cat, ok)
    ent = lane_entropy(used)
    return {"trials": len(used), "successes": succ,
            "success_rate": succ / len(used) if used else 0.0,
            "cost_per_task": cost / len(used) if used else 0.0,
            "entropy": ent, "balance": balance_score(succ, len(used), cost, 0, ent),
            "lane_mix": dict(Counter(used))}


def benchmark(n=350, seed=42):
    """Baseline Phoenix-always vs base router vs RSI canary-tuned variant."""
    tasks = synthetic_tasks(n, seed)
    ledger = Ledger()
    phoenix = run_strategy(tasks, fixed_lane="Phoenix")
    base = run_strategy(tasks, BASE)
    # Blind-first: seal variants, reveal junior-first, canary each in shadow.
    proposals = blind_first_order(variant_grid())
    best_cfg, best = BASE, None
    for p in proposals:
        res = canary_evaluate(tasks, p.cfg, BASE)
        ledger.append("canary", {"author": p.author, "promoted": res.promoted,
                                 "baseline": round(res.baseline_score, 4),
                                 "candidate": round(res.candidate_score, 4)})
        if res.promoted and (best is None or res.candidate_score > best.candidate_score):
            best, best_cfg = res, p.cfg
    tuned = run_strategy(tasks, best_cfg)
    ledger.append("benchmark", {"phoenix_balance": round(phoenix["balance"], 4),
                                "base_balance": round(base["balance"], 4),
                                "tuned_balance": round(tuned["balance"], 4),
                                "promoted": best is not None})
    return {"synthetic": True, "n": n, "seed": seed,
            "phoenix_always": phoenix, "base_router": base,
            "rsi_tuned": tuned, "promoted_cfg": best_cfg.as_dict(),
            "canary_promoted": best is not None,
            "ledger_verified": ledger.verify(),
            "ledger_entries": len(ledger.entries)}


def main():
    r = benchmark()
    print(json.dumps(r, indent=2))
    print("honest label: synthetic tasks, priors not measurements; "
          "falsifier: tuned <= Phoenix-always on logged real tasks -> retire/retune")


if __name__ == "__main__":
    main()
