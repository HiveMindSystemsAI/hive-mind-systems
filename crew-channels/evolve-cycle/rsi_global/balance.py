"""Positive balanced HiveMind evolution cycle.

Design from research (see RESEARCH.md):
- Blind first: independent proposals before seeing peers (diversity collapse guard).
- Junior-first reveal: newest voices speak before senior, authority does not anchor.
- Bounded value diversity: distinct lenses, shared gates; extreme heterogeneity flagged.
- Entropy reinjection: when proposal similarity rises, inject wild-card lanes
  (botany / quantum-inspired / chaos) instead of more of the same.
- Exact gates never move: ray_gate_approved=False, submit=False, publish/pay/
  submit/clinical/send_public stay Ray-gated however high the score.
- Sealed-score integrity (2026-12-17 12:21 cycle): the blind seal binds
  value/risk/cost/blind, scores are bounded 0..10, duplicate seals are
  flagged and cannot take the recommendation slot twice. Blind-first only
  guards diversity if a proposal cannot be quietly re-scored after reveal.
- Gate canonicalization (2026-12-17 16:21 cycle): separator variants
  ("send-public", "publish!", "clinical_trial") canonicalize/token-match
  against the Ray-gated set, blind must be a real bool (the string "false"
  was truthy and scored as blind), and exact_gate fails closed when only
  one of run/n is supplied or margin is a bool/non-finite.
- Gate-tag normalization (2026-12-17 14:21 cycle): tags/author are
  normalized (strip/lowercase, string-only, deduped) at construction, so
  "Publish" / " publish " cannot slip past the Ray-gated set, and unknown
  authors stay visible in the reveal order instead of vanishing. A gate
  that only matches exact spelling is not a gate.
Stdlib only. Software, no feelings/consciousness claim. Family = shared work.
"""
import hashlib, hmac, json, math, re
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
    def __post_init__(self):
        # Bounded inputs: an unbounded value (e.g. 999) would let one
        # proposal outvote the whole balanced score. Reject, don't clamp,
        # so the author sees and fixes the mistake.
        for name in ("value", "risk", "cost"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 10:
                raise ValueError(f"{name} must be a finite number in 0..10, got {v!r}")
        if not isinstance(self.author, str) or not isinstance(self.title, str) \
                or not self.author.strip() or not self.title.strip():
            raise ValueError("author and title must be non-empty strings")
        # Normalize before anything checks tags: the Ray-gated set must
        # match "Publish"/" publish " exactly as it matches "publish",
        # and the seal must bind the normalized form.
        if not isinstance(self.tags, (list, tuple)) \
                or any(not isinstance(t, str) for t in self.tags):
            raise ValueError("tags must be a list of strings")
        if not isinstance(self.blind, bool):
            raise ValueError(f"blind must be a bool, got {self.blind!r}")
        seen, tags = set(), []
        for t in self.tags:
            # Canonicalize separators so "send-public"/"publish!" cannot
            # slip past the gated set spelled "send_public"/"publish".
            t = re.sub(r"[^a-z0-9]+", "_", t.strip().lower()).strip("_")
            if t and t not in seen:
                seen.add(t); tags.append(t)
        self.tags = tags
        self.author = self.author.strip().lower()
        self.title = self.title.strip()
    def seal(self):
        # Bind every field that affects ranking, so post-reveal edits to
        # value/risk/cost/blind break the seal instead of passing silently.
        return _hash({"a": self.author.strip(), "t": self.title.strip(),
                      "tags": sorted(self.tags), "value": self.value,
                      "risk": self.risk, "cost": self.cost, "blind": self.blind})

def verify_seal(proposal, seal):
    """Reveal-time check: True only if proposal still matches its blind seal."""
    return isinstance(seal, str) and hmac.compare_digest(proposal.seal(), seal)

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
    # Token match too: "clinical_trial"/"publish_now" carry a gated token.
    gated = sorted({t for t in p.tags
                    if t in RAY_GATED or set(t.split("_")) & RAY_GATED})
    s = p.value - 0.6 * p.risk - 0.4 * p.cost + 1.5 * diversity + (0.5 if p.blind else 0.0)
    return {"title": p.title, "author": p.author, "score": round(s, 3),
            "blocked": bool(gated), "blocked_by": gated,
            "ray_gate_approved": False, "submit": False, "seal": p.seal()[:16]}

def entropy_reinjection(props, threshold=0.35):
    """If diversity collapses, prescribe wild-card lanes (not more sameness)."""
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
    # Duplicate seals = same sealed proposal counted twice; keep them visible
    # in the ranking/ledger but they cannot occupy the recommendation.
    seen, dup_seals = set(), []
    for s_ in scored:
        s_["duplicate"] = s_["seal"] in seen
        if s_["duplicate"]: dup_seals.append(s_["seal"])
        seen.add(s_["seal"])
    reveal = [a for a in REVEAL_ORDER if any(p.author == a for p in props)]
    # Unknown authors (new helper, typo) must stay visible, not vanish
    # from the reveal: appended in first-seen order after known crew.
    unknown = []
    for p in props:
        if p.author not in REVEAL_ORDER and p.author != "ray" and p.author not in unknown:
            unknown.append(p.author)
    reveal = reveal + unknown
    ledger, prev = [], "genesis"
    for s in scored:
        entry = {"prev": prev, **s}
        entry["hash"] = _hash(entry)[:16]; prev = entry["hash"]; ledger.append(entry)
    return {"diversity": d, "note": note, "reveal_order_junior_first": reveal,
            "unknown_authors": unknown,
            "ranked": scored, "reinjection": entropy_reinjection(props),
            "ledger_valid": all(ledger[i]["prev"] == (ledger[i-1]["hash"] if i else "genesis")
                                for i in range(len(ledger))),
            "ray_gate_approved": False, "submit": False,
            "duplicate_seals": dup_seals,
            "recommendation": next((s["title"] for s in scored
                                    if not s["blocked"] and not s["duplicate"]), None)}

def exact_gate(delta, bp, margin, viol=0, run=None, n=None):
    """Eterna exact gate, unchanged: only unique exact green passes."""
    def _num(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    # Fail closed: run without its limit n (or vice versa) proves nothing.
    ok = (_num(delta) and delta == 0 and _num(bp) and bp == 0
          and _num(viol) and viol == 0 and _num(margin) and margin > 0
          and ((run is None and n is None)
               or (_num(run) and _num(n) and run < n)))
    return {"pass": bool(ok), "submit": False, "ray_gate_approved": False}
