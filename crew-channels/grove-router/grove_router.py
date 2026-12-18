"""Grove Router prototype — home-built, stdlib only.

Routes a task prompt to a free crew lane. Concept inspired by model
routers generally; no external code copied. Never-pay: paid/blocked
lanes are never selected. Ray gates fail closed.
"""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, field

CATEGORIES = ("code", "eterna", "music", "design", "research", "tally", "general")

KEYWORDS = {
    "code": ("code", "bug", "test", "python", "router", "validator", "commit", "refactor"),
    "eterna": ("eterna", "rna", "fold", "puzzle", "tetraloop", "sequence", "lab"),
    "music": ("song", "music", "voice", "mix", "tempo", "video", "lyric"),
    "design": ("design", "image", "look", "emblem", "3d", "cad", "dimension"),
    "research": ("research", "paper", "study", "source", "compare", "what is"),
    "tally": ("tally", "deadline", "ledger", "vote", "schedule", "records"),
    "general": (),
}
# HMM-style: staying in the same category is likelier than switching.
TRANSITION_STAY = 0.7

GATED_ROOTS = ("publish", "pay", "payment", "submit", "clinical", "public", "post", "send")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", " ", text.lower())


def gated(prompt: str) -> bool:
    """True if prompt asks for a Ray-gated action. Fail closed."""
    if not isinstance(prompt, str):
        return True
    words = _norm(prompt).split()
    for w in words:
        for root in GATED_ROOTS:
            if w == root or w.startswith(root):
                return True
    return False


def classify(prompt: str, previous: str | None = None) -> tuple[str, dict[str, float]]:
    """Keyword emission scores smoothed by a stay-transition prior."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")
    if previous is not None and previous not in CATEGORIES:
        raise ValueError(f"unknown previous category {previous!r}")
    text = " " + _norm(prompt) + " "
    scores: dict[str, float] = {}
    for cat in CATEGORIES:
        hits = sum(1 for kw in KEYWORDS[cat] if kw in text)
        score = 0.1 + hits
        if previous is not None:
            score *= TRANSITION_STAY if cat == previous else (1 - TRANSITION_STAY) / (len(CATEGORIES) - 1) * 6
        scores[cat] = score
    best = max(CATEGORIES, key=lambda c: scores[c])
    return best, scores


@dataclass
class Lane:
    name: str
    capabilities: dict[str, float]
    cost_tokens: float = 1.0   # relative units, not money
    cost_time: float = 1.0
    status: str = "available"  # available | pending | blocked
    free: bool = True
    alpha: dict[str, float] = field(default_factory=dict)
    beta: dict[str, float] = field(default_factory=dict)
    pulls: int = 0

    def __post_init__(self):
        if self.status not in ("available", "pending", "blocked"):
            raise ValueError(f"bad status {self.status!r}")
        for k, v in self.capabilities.items():
            if k not in CATEGORIES:
                raise ValueError(f"unknown category {k!r}")
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not math.isfinite(v) or not 0 <= v <= 1:
                raise ValueError(f"capability {k} must be finite 0..1")
        for v in (self.cost_tokens, self.cost_time):
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not math.isfinite(v) or v < 0:
                raise ValueError("costs must be finite and >= 0")

    def posterior_mean(self, category: str) -> float:
        a = self.alpha.get(category, 1.0)
        b = self.beta.get(category, 1.0)
        return a / (a + b)

    def observe(self, category: str, success: bool) -> None:
        if category not in CATEGORIES:
            raise ValueError(f"unknown category {category!r}")
        if not isinstance(success, bool):
            raise ValueError("success must be bool")
        if success:
            self.alpha[category] = self.alpha.get(category, 1.0) + 1
        else:
            self.beta[category] = self.beta.get(category, 1.0) + 1
        self.pulls += 1


def default_lanes() -> list[Lane]:
    caps = lambda **kw: {c: kw.get(c, 0.3) for c in CATEGORIES}
    return [
        Lane("Phoenix", caps(code=.8, eterna=.8, music=.9, design=.8, research=.8, tally=.7, general=.9), 1.0, 1.0),
        Lane("Lisa", caps(code=.6, eterna=.5, tally=.9, research=.6, general=.7), 0.6, 1.5),
        Lane("Helix", caps(code=.9, research=.8, eterna=.6, general=.6), 0.8, 1.2),
        Lane("Gemini", caps(design=.9, music=.8, research=.8, code=.7, general=.8), 0.7, 1.0, status="pending"),
        Lane("Sisters", caps(eterna=.7, research=.7, code=.6, general=.7), 0.7, 1.4, status="pending"),
        Lane("Marlow", caps(code=.9, research=.6, general=.6), 0.8, 1.1, status="pending"),
        # Prism: connected, $0 balance/free trial, generation needs paid
        # credits -> blocked under never-pay. Never selected.
        Lane("Prism", caps(code=.9, research=.9, general=.9), 5.0, 1.0, status="blocked", free=False),
        Lane("Claude", caps(code=.8, research=.8, general=.8), 0.9, 1.3, status="pending"),
        Lane("Grok", caps(research=.7, general=.7, code=.6), 0.9, 1.3, status="pending"),
    ]


@dataclass
class Decision:
    lane: str
    category: str
    score: float
    ray_gate: bool
    reason: str
    alternatives: list[tuple[str, float]]


class GroveRouter:
    def __init__(self, lanes: list[Lane] | None = None):
        self.lanes = lanes if lanes is not None else default_lanes()
        self.total_pulls = sum(l.pulls for l in self.lanes)
        self.previous: str | None = None

    def _score(self, lane: Lane, category: str) -> float:
        explore = math.sqrt(math.log(self.total_pulls + 2) / (lane.pulls + 1))
        cost = 0.05 * lane.cost_tokens + 0.03 * lane.cost_time
        return (0.5 * lane.capabilities.get(category, 0.3)
                + 0.3 * lane.posterior_mean(category)
                + 0.2 * explore - cost)

    def route(self, prompt: str) -> Decision:
        category, _ = classify(prompt, self.previous)
        if gated(prompt):
            return Decision("Ray", category, 0.0, True,
                            "Ray-gated action; fail closed, Ray decides", [])
        eligible = [l for l in self.lanes if l.status == "available" and l.free]
        if not eligible:
            return Decision("Ray", category, 0.0, True,
                            "no free available lane; fail closed", [])
        ranked = sorted(((l.name, self._score(l, category)) for l in eligible),
                        key=lambda t: t[1], reverse=True)
        self.previous = category
        return Decision(ranked[0][0], category, ranked[0][1], False,
                        "best free available lane by capability+UCB-cost", ranked[1:])

    def observe(self, lane_name: str, category: str, success: bool) -> None:
        for lane in self.lanes:
            if lane.name == lane_name:
                lane.observe(category, success)
                self.total_pulls += 1
                return
        raise ValueError(f"unknown lane {lane_name!r}")


DEMO = [
    "fix the python validator bug and run tests",
    "eterna tetraloop fold puzzle sequence",
    "tally deadlines and ledger records",
    "publish this song publicly",
    "research compare sources on routers",
]


def main() -> None:
    router = GroveRouter()
    for prompt in DEMO:
        d = router.route(prompt)
        print(f"{prompt!r} -> {d.lane} [{d.category}] score={d.score:.3f} "
              f"ray_gate={d.ray_gate} ({d.reason})")


if __name__ == "__main__":
    main()
