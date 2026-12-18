"""Grove Router v2 — AI Systems HiveMind design enhancements.

Stdlib only, home-built. Layers over grove_router + rsi_router:
matrix-library clusters + abbreviation keys, weaver strong-points,
dream-work recombination, Riemann-inspired exploration schedule
(hypothesis labeled, shapes only), universal-design motifs (analogy),
memory-sync packet emission, Lisa/Helix lane-health feedback,
durable replay. Canary/ledger/balance gates preserved from v1.
Never-pay: Prism/blocked/pending never selected. Ray gates fail closed.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field

from grove_router import CATEGORIES, GroveRouter, classify, gated
from rsi_router import (BASE, Ledger, EventLog, RouterConfig, balance_score,
                        lane_entropy, score_lane, synthetic_tasks, replay)

# --- abbreviation keys (matrix access shorthand) ---------------------------
ABBREV = {
    "RSI": "Ray Supervised Improvement", "SYNC": "hash-chained public-safe packet",
    "F9": "family-9 card schema", "UD": "universal design motifs",
    "ADAPT": "Beta posterior + UCB allocation", "CANARY": "shadow test before main",
    "LEDGER": "hash-chained falsification log", "DUR": "durable execution replay",
    "WVR": "weaver strong-points in matrix clusters",
    "DRM": "dream-work recombination tested in code",
    "GATE": "Ray-gated fail closed", "ETN": "Eterna exact gate",
    "LET": "Learn Earn Teach", "GRV": "Grove Router v2",
}

def expand_abbrev(text: str) -> str:
    if not isinstance(text, str):
        raise ValueError("text must be str")
    return " ".join(f"{w}({ABBREV[w]})" if w in ABBREV else w
                    for w in text.split())

# --- matrix-library clusters -------------------------------------------------
CLUSTERS = {
    "code": "build", "eterna": "biology", "music": "grove",
    "design": "grove", "research": "knowledge", "tally": "records",
    "general": "home",
}
CLUSTER_LANES = {  # strong-point priors per cluster, available lanes only count
    "build": {"Helix": .95, "Phoenix": .8, "Lisa": .6},
    "biology": {"Phoenix": .85, "Helix": .6, "Lisa": .5},
    "grove": {"Phoenix": .95, "Lisa": .5, "Helix": .4},
    "knowledge": {"Helix": .85, "Phoenix": .8, "Lisa": .65},
    "records": {"Lisa": .95, "Phoenix": .7, "Helix": .45},
    "home": {"Phoenix": .9, "Lisa": .7, "Helix": .6},
}

def matrix_score(lane_name: str, category: str) -> float:
    if category not in CATEGORIES:
        raise ValueError(f"unknown category {category!r}")
    return CLUSTER_LANES[CLUSTERS[category]].get(lane_name, 0.3)

# --- weaver: strong points woven ---------------------------------------------
def weave_plan(router: GroveRouter, category: str) -> dict:
    """Primary + support lane woven from cluster strong points.
    Only free+available lanes; support never replaces primary gate."""
    eligible = [l for l in router.lanes if l.status == "available" and l.free]
    if not eligible:
        return {"primary": "Ray", "support": None, "ray_gate": True,
                "cluster": CLUSTERS.get(category, "home")}
    ranked = sorted(eligible, key=lambda l: matrix_score(l.name, category),
                    reverse=True)
    return {"primary": ranked[0].name,
            "support": ranked[1].name if len(ranked) > 1 else None,
            "ray_gate": False, "cluster": CLUSTERS[category],
            "woven_score": round(sum(matrix_score(l.name, category)
                                     for l in ranked[:2]) / min(2, len(ranked)), 4)}

# --- dream-work recombination --------------------------------------------------
def recombine_configs(a: RouterConfig, b: RouterConfig, seed: int = 0) -> RouterConfig:
    """DRM: crossover of two configs, validated; deterministic by seed."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be int")
    rng = random.Random(seed)
    pick = lambda x, y: x if rng.random() < 0.5 else y
    blend = lambda x, y: round((x + y) / 2, 6) if rng.random() < 0.5 else pick(x, y)
    return RouterConfig(
        w_cap=blend(a.w_cap, b.w_cap), w_post=blend(a.w_post, b.w_post),
        w_explore=blend(a.w_explore, b.w_explore),
        cost_token_w=pick(a.cost_token_w, b.cost_token_w),
        cost_time_w=pick(a.cost_time_w, b.cost_time_w),
        diversity_floor=pick(a.diversity_floor, b.diversity_floor),
        canary_margin=pick(a.canary_margin, b.canary_margin))

def dream_variants(cfgs, seed: int = 0):
    if len(cfgs) < 2:
        raise ValueError("need >=2 configs to recombine")
    return [recombine_configs(cfgs[i], cfgs[(i + 1) % len(cfgs)], seed + i)
            for i in range(len(cfgs))]

# --- Riemann-inspired exploration schedule (hypothesis) ------------------------
def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    return all(n % p for p in range(2, int(n ** .5) + 1))

def riemann_explore(step: int) -> float:
    """Hypothesis labeled: prime-stride + log-periodic exploration shape.
    RH unproven; proved structures used as shapes only, no claim tasks
    are governed by zeta zeros. Bounded multiplier 0.8..1.3."""
    if isinstance(step, bool) or not isinstance(step, int) or step < 0:
        raise ValueError("step must be int >=0")
    wave = 0.15 * math.cos(2 * math.pi * math.log(step + 2) / math.log(7))
    prime_boost = 0.15 if _is_prime(step) else 0.0
    return round(min(1.3, max(0.8, 1.0 + wave + prime_boost)), 6)

# --- universal-design motifs (analogy only) -------------------------------------
UD_MOTIFS = ("branch", "gradient", "dormancy", "share", "gate",
             "golden-angle", "graft", "prime", "resonance", "feedback")

def motif_modifier(motif: str, lane_pulls: int, entropy: float) -> float:
    """Small bounded routing modifier per UD motif. Analogy, not biology."""
    if motif not in UD_MOTIFS:
        raise ValueError(f"unknown motif {motif!r}")
    if isinstance(lane_pulls, bool) or not isinstance(lane_pulls, int) or lane_pulls < 0:
        raise ValueError("lane_pulls int >=0")
    if isinstance(entropy, bool) or not isinstance(entropy, (int, float)) \
            or not math.isfinite(entropy) or not 0 <= entropy <= 1:
        raise ValueError("entropy finite 0..1")
    table = {
        "branch": 0.02 if lane_pulls == 0 else 0.0,          # try new branch
        "gradient": 0.01,                                     # follow slope
        "dormancy": -0.05 if lane_pulls > 50 else 0.0,        # rest overused
        "share": 0.02 * entropy,                              # share load
        "gate": 0.0,                                          # gates absolute
        "golden-angle": 0.01 * math.cos(lane_pulls * 2.399963),
        "graft": 0.015,                                       # weave support
        "prime": 0.02 if _is_prime(lane_pulls) else 0.0,
        "resonance": 0.02 * (1 - entropy),                    # rebalance
        "feedback": 0.01,
    }
    return round(table[motif], 6)

# --- lane health / feedback ingestion (Lisa/Helix) -------------------------------
@dataclass
class LaneHealth:
    scores: dict = field(default_factory=dict)   # lane -> 0..1 health
    reports: int = 0

    def ingest(self, feedback: dict) -> None:
        """feedback: {lane, ok:bool, latency:float>=0}. Bounded update."""
        if not isinstance(feedback, dict):
            raise ValueError("feedback must be dict")
        lane, ok = feedback.get("lane"), feedback.get("ok")
        lat = feedback.get("latency", 1.0)
        if not isinstance(lane, str) or not lane:
            raise ValueError("lane required")
        if not isinstance(ok, bool):
            raise ValueError("ok must be bool")
        if isinstance(lat, bool) or not isinstance(lat, (int, float)) \
                or not math.isfinite(lat) or lat < 0:
            raise ValueError("latency finite >=0")
        cur = self.scores.get(lane, 0.8)
        target = 1.0 if ok else 0.0
        latency_penalty = min(0.2, 0.02 * lat)
        self.scores[lane] = round(min(1.0, max(0.0,
            cur + 0.25 * (target - cur) - latency_penalty)), 6)
        self.reports += 1

    def modifier(self, lane: str) -> float:
        return round(0.1 * (self.scores.get(lane, 0.8) - 0.8), 6)

# --- memory-sync packet emission --------------------------------------------------
_PRIVATE_MARKERS = ("private key", "password", "api_key", "secret", "vault passphrase")

def emit_sync_packet(decisions: list, seq: int, prev_hash: str = "genesis") -> dict:
    """Public-safe SYNC packet of routing decisions. Never approves gates."""
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
        raise ValueError("seq int >=0")
    body = json.dumps(decisions, sort_keys=True, default=str).lower()
    if any(m in body for m in _PRIVATE_MARKERS):
        raise ValueError("private marker in packet; fail closed")
    payload = {"seq": seq, "prev_hash": prev_hash, "decisions": decisions,
               "ray_gate_approved": False, "submit": False, "public_safe": True}
    payload["hash"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    return payload

def verify_sync_packet(packet: dict) -> bool:
    if packet.get("ray_gate_approved") is not False or packet.get("submit") is not False:
        return False
    payload = {k: packet[k] for k in
               ("seq", "prev_hash", "decisions", "ray_gate_approved", "submit", "public_safe")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                     default=str).encode()).hexdigest() == packet.get("hash")

# --- v2 router ---------------------------------------------------------------------
@dataclass
class HiveMindRouter:
    router: GroveRouter = field(default_factory=GroveRouter)
    cfg: RouterConfig = BASE
    health: LaneHealth = field(default_factory=LaneHealth)
    ledger: Ledger = field(default_factory=Ledger)
    log: EventLog = field(default_factory=EventLog)
    step: int = 0
    decisions: list = field(default_factory=list)
    sync_seq: int = 0
    prev_hash: str = "genesis"

    def route(self, prompt: str, motif: str = "feedback") -> dict:
        category, _ = classify(prompt, self.router.previous)
        if gated(prompt):
            d = {"lane": "Ray", "category": category, "ray_gate": True,
                 "cluster": CLUSTERS[category], "reason": "GATE fail closed"}
            self.ledger.append("gate", d)
            return d
        eligible = [l for l in self.router.lanes
                    if l.status == "available" and l.free]
        if not eligible:
            return {"lane": "Ray", "category": category, "ray_gate": True,
                    "cluster": CLUSTERS[category], "reason": "no free lane"}
        used = [d["lane"] for d in self.decisions if not d["ray_gate"]]
        ent = lane_entropy(used) if used else 1.0
        explore_mult = riemann_explore(self.step)
        def v2_score(lane):
            return (score_lane(self.router, lane, category, self.cfg) * explore_mult
                    + 0.15 * matrix_score(lane.name, category)
                    + self.health.modifier(lane.name)
                    + motif_modifier(motif, lane.pulls, ent))
        ranked = sorted(eligible, key=v2_score, reverse=True)
        best = ranked[0]
        weave = weave_plan(self.router, category)
        d = {"lane": best.name, "category": category, "ray_gate": False,
             "cluster": CLUSTERS[category], "support": weave["support"],
             "score": round(v2_score(best), 6), "step": self.step,
             "explore_mult": explore_mult, "motif": motif,
             "reason": "GRV WVR matrix+health+UD+Riemann-shape"}
        self.router.previous = category
        self.step += 1
        self.decisions.append(d)
        self.log.record_route(prompt, best.name, category)
        self.ledger.append("route", {k: d[k] for k in ("lane", "category", "step")})
        return d

    def observe(self, lane: str, category: str, success: bool, latency: float = 1.0):
        self.router.observe(lane, category, success)
        self.health.ingest({"lane": lane, "ok": success, "latency": latency})
        self.log.record_observe(lane, category, success)

    def sync_packet(self) -> dict:
        pkt = emit_sync_packet(self.decisions[-20:], self.sync_seq, self.prev_hash)
        self.prev_hash, self.sync_seq = pkt["hash"], self.sync_seq + 1
        return pkt

    def replay_state(self) -> GroveRouter:
        return replay(self.log)

# --- benchmark v2 vs v1 (synthetic, honest) -----------------------------------------
def benchmark_v2(n=350, seed=42) -> dict:
    from rsi_router import run_strategy
    tasks = synthetic_tasks(n, seed)
    v1 = run_strategy(tasks, BASE)
    hm = HiveMindRouter()
    succ = cost = viol = 0
    used = []
    for prompt, outcomes in tasks:
        d = hm.route(prompt)
        if d["ray_gate"]:
            continue
        lane, cat = d["lane"], d["category"]
        if lane in ("Prism", "Ray"):
            viol += 1
            continue
        used.append(lane)
        ok = bool(outcomes.get(lane, False))
        succ += ok
        obj = next(l for l in hm.router.lanes if l.name == lane)
        cost += obj.cost_tokens + obj.cost_time
        hm.observe(lane, cat, ok)
    ent = lane_entropy(used)
    v2 = {"trials": len(used), "successes": succ,
          "success_rate": succ / len(used) if used else 0.0,
          "cost_per_task": cost / len(used) if used else 0.0,
          "entropy": ent, "balance": balance_score(succ, len(used), cost, viol, ent)}
    pkt = hm.sync_packet()
    return {"synthetic": True, "n": n, "seed": seed, "v1": v1, "v2": v2,
            "gate_violations": viol, "ledger_verified": hm.ledger.verify(),
            "sync_verified": verify_sync_packet(pkt),
            "health": hm.health.scores}

def main():
    hm = HiveMindRouter()
    for p in ("fix python validator bug", "ETN tetraloop fold",
              "tally ledger deadlines", "publish this publicly",
              "research compare sources"):
        print(p, "->", hm.route(p))
    print(expand_abbrev("GRV WVR DRM SYNC LET"))
    print(json.dumps(benchmark_v2(), indent=2))
    print("honest: synthetic only; Riemann/UD shapes+analogy; "
          "falsifier v2<=v1 logged real -> retire/retune")

if __name__ == "__main__":
    main()
