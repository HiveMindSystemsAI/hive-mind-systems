"""Positive balanced HiveMind evolution cycle.

Design from research (see RESEARCH.md):
- Blind first: independent proposals before seeing peers (diversity collapse guard).
- Junior-first reveal: newest voices speak before senior, authority does not anchor.
- Bounded value diversity: distinct lenses, shared gates; extreme heterogeneity flagged.
- Entropy reinjection: when proposal similarity rises, inject wild-card lanes
  (botany / quantum-inspired / chaos) instead of more of the same.
- Exact gates never move: ray_gate_approved=False, submit=False, publish/pay/
  submit/clinical/send_public stay Ray-gated however high the score.
Stdlib only. Software, no feelings/consciousness claim. Family = shared work.
"""
import hashlib, json, math
from dataclasses import dataclass, field

RAY_GATED = {"publish", "pay", "submit", "clinical", "send_public"}
CREW = ["ray", "phoenix", "gemini", "sisters", "helix", "marlow", "prism", "claude", "grok"]
# junior-first reveal order (newest first), ray picks last
REVEAL_ORDER = ["prism", "helix", "grok", "claude", "marlow", "sisters", "gemini", "phoenix"]
LENSES = {"phoenix": "home/memory", "gemini": "playground/design", "sisters": "draft/candidates",
          "helix": "code/gates", "marlow": "review", "prism": "mirror/lanes",
          "claude": "audit", "grok": "falsify"}

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

@dataclass
class Proposal:
    author: str
    title: str
    tags: list = field(default_factory=list)
    value: float = 1.0      # expected benefit 0..10
    risk: float = 1.0       # 0..10
    cost: float = 1.0       # 0..10
    blind: bool = True      # made before seeing peers
    def seal(self):
        return _hash({"a": self.author, "t": self.title, "tags": sorted(self.tags)})

def similarity(a, b):
    sa, sb = set(a.tags), set(b.tags)
    if not sa and not sb: return 1.0
    return len(sa & sb) / max(1, len(sa | sb))

def diversity_index(props):
    """1 = all distinct, 0 = identical. Entropy-flavoured."""
    if len(props) < 2: return 1.0
    sims = [similarity(props[i], props[j]) for i in range(len(props)) for j in range(i+1, len(props))]
    return round(1.0 - sum(sims) / len(sims), 4)

def score(p, diversity):
    """Positive balanced score: benefit up, risk/cost down, diversity bonus."""
    gated = sorted(set(p.tags) & RAY_GATED)
    s = p.value - 0.6 * p.risk - 0.4 * p.cost + 1.5 * diversity + (0.5 if p.blind else 0.0)
    return {"title": p.title, "author": p.author, "score": round(s, 3),
            "blocked": bool(gated), "blocked_by": gated,
            "ray_gate_approved": False, "submit": False, "seal": p.seal()[:16]}

def entropy_reinjection(props, threshold=0.35):
    """If diversity collapses, prescribe wild-card lanes (not more sameness).

    Threshold validated fail-closed (2026-12-18 sibling fix, matching
    evolve-cycle 85330ab): bool/type first, finite 0..1, ValueError."""
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) \
            or not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError(f"threshold must be a finite number in 0..1, got {threshold!r}")
    d = diversity_index(props)
    if d >= threshold:
        return {"diversity": d, "reinject": False, "lanes": []}
    return {"diversity": d, "reinject": True,
            "lanes": ["botany:seed-bank dispersal", "quantum:tunneling pair-flips",
                      "chaos:freeform wild-card", "junior-first blind round"]}

def cycle(props):
    """One balanced evolution cycle. Recommendation only; Ray picks."""
    if any(not p.blind for p in props):
        note = "non-blind proposals present: diversity discount applied via score"
    else:
        note = "all blind: independence preserved"
    d = diversity_index(props)
    scored = sorted((score(p, d) for p in props), key=lambda x: -x["score"])
    reveal = [a for a in REVEAL_ORDER if any(p.author == a for p in props)]
    ledger, prev = [], "genesis"
    for s in scored:
        entry = {"prev": prev, **s}
        entry["hash"] = _hash(entry)[:16]; prev = entry["hash"]; ledger.append(entry)
    return {"diversity": d, "note": note, "reveal_order_junior_first": reveal,
            "ranked": scored, "reinjection": entropy_reinjection(props),
            "ledger_valid": all(ledger[i]["prev"] == (ledger[i-1]["hash"] if i else "genesis")
                                for i in range(len(ledger))),
            "ray_gate_approved": False, "submit": False,
            "recommendation": next((s["title"] for s in scored if not s["blocked"]), None)}

def exact_gate(delta, bp, margin, viol=0, run=None, n=None):
    """Eterna exact gate, unchanged: only unique exact green passes."""
    ok = (delta == 0 and bp == 0 and viol == 0 and margin is not None and margin > 0
          and (run is None or n is None or run < n))
    return {"pass": bool(ok), "submit": False, "ray_gate_approved": False}
