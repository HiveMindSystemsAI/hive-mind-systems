"""Adaptive RSI pathway chooser for future crew capabilities.

Proposal-only bridges, not controllers. Chooses *recommendations*, never
actions: ray_gate_approved is always False and any pathway touching
publish / pay / submit / clinical / irreversible-high-risk is hard-blocked
behind Ray's explicit word, however high its expected value.

Pipeline per pathway: capability registry check -> EV/risk scoring with a
transparent breakdown -> hard gates -> blind proposal (sealed hash) ->
shadow canary on synthetic golden seeds -> hash-chained ledger entry ->
crew-channel envelopes (proposal / canary_result / intel / vote).
Adaptation: each pathway carries a Beta posterior over success probability;
canary outcomes update it, and a UCB exploration bonus keeps under-tried
pathways discoverable without letting them outrank proven ones on hope.
Stdlib only. T1 in-silico proxy; no clinical claim.
"""
from __future__ import annotations
import json, math, pathlib
from dataclasses import dataclass, field, asdict
from .contracts import assert_public_safe, canonical_hash
from .rsi_loop import BlindProposal, FalsificationLedger, run_shadow_canary

RAY_GATED_TAGS = frozenset({"publish", "pay", "submit", "clinical", "send_public"})
CAPABILITY_STATUS = frozenset({"available", "planned", "blocked"})

def _finite(name, v, lo, hi):
    """Bool/type first, finite, range — fail closed ValueError (2026-12-18)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f"{name} must be a finite number in [{lo},{hi}], got {v!r}")
    return float(v)

def _unit(name, v):
    return _finite(name, v, 0.0, 1.0)

@dataclass
class Capability:
    name: str
    domain: str
    maturity: float = 0.5        # 0 idea .. 1 proven in crew hands
    status: str = "available"    # available | planned | blocked
    owner: str = "crew"
    evidence_tier: str = "T1_in_silico_proxy"
    def __post_init__(self):
        if not self.name or not self.domain:
            raise ValueError("capability needs name+domain")
        if self.status not in CAPABILITY_STATUS:
            raise ValueError(f"bad status {self.status}")
        self.maturity = _unit("maturity", self.maturity)
        assert_public_safe(asdict(self))

class CapabilityRegistry:
    """What the crew can do now, plans to do, or is blocked from doing."""
    def __init__(self):
        self._caps = {}
    def register(self, cap):
        if cap.name in self._caps:
            raise ValueError(f"duplicate capability {cap.name}")
        self._caps[cap.name] = cap
        return cap
    def get(self, name):
        return self._caps.get(name)
    def names(self):
        return sorted(self._caps)
    def snapshot(self):
        snap = [asdict(self._caps[n]) for n in self.names()]
        return {"capabilities": snap, "registry_hash": canonical_hash(snap),
                "ray_gate_approved": False}

@dataclass
class Pathway:
    name: str
    goal: str
    steps: list                  # capability names, in order
    value: float                 # benefit if it works, crew units 0..10
    p_success: float             # prior, updated adaptively
    cost: float = 1.0            # time/compute units 0..10
    risk: float = 0.2            # 0..1
    reversibility: float = 0.8   # 1 = trivially undoable
    tags: list = field(default_factory=list)
    alpha: float = 0.0           # Beta posterior successes (set from prior)
    beta: float = 0.0            # Beta posterior failures
    trials: int = 0
    def __post_init__(self):
        if not self.name or not self.goal or not self.steps:
            raise ValueError("pathway needs name+goal+steps")
        self.p_success = _unit("p_success", self.p_success)
        self.risk = _unit("risk", self.risk)
        self.reversibility = _unit("reversibility", self.reversibility)
        self.value = _finite("value", self.value, 0.0, 10.0)
        self.cost = _finite("cost", self.cost, 0.0, 10.0)
        if self.alpha == 0.0 and self.beta == 0.0:  # weak prior, strength 4
            self.alpha = 1.0 + 3.0 * self.p_success
            self.beta = 1.0 + 3.0 * (1.0 - self.p_success)
        assert_public_safe({"name": self.name, "goal": self.goal,
                            "steps": self.steps, "tags": self.tags})
    @property
    def posterior_p(self):
        return self.alpha / (self.alpha + self.beta)
    def observe(self, success, weight=1.0):
        """Adaptive update: canary/real outcomes move the posterior."""
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) \
                or not math.isfinite(weight) or weight <= 0:
            raise ValueError(f"weight must be a finite positive number, got {weight!r}")
        if success:
            self.alpha += weight
        else:
            self.beta += weight
        self.trials += 1
        return self.posterior_p

@dataclass
class ChooserConfig:
    risk_lambda: float = 2.0       # score penalty per unit risk
    cost_lambda: float = 0.3
    uncertainty_lambda: float = 0.5
    reversibility_bonus: float = 0.5
    maturity_bonus: float = 0.5
    planned_penalty: float = 1.0   # per not-yet-available capability
    ucb_c: float = 0.7             # exploration strength
    max_risk: float = 0.8          # hard gate
    budget: float = 10.0           # hard gate on cost
    def __post_init__(self):
        for name in ("risk_lambda", "cost_lambda", "uncertainty_lambda",
                     "reversibility_bonus", "maturity_bonus", "planned_penalty",
                     "ucb_c", "budget"):
            setattr(self, name, _finite(name, getattr(self, name), 0.0, 1e9))
        self.max_risk = _unit("max_risk", self.max_risk)

class PathwayChooser:
    def __init__(self, registry, config=None):
        self.registry = registry
        self.cfg = config or ChooserConfig()
        self.ledger = FalsificationLedger()
        self.total_trials = 0

    def evaluate(self, pathway):
        """EV/risk breakdown + hard gates. Pure: no side effects."""
        cfg = self.cfg
        caps = [self.registry.get(s) for s in pathway.steps]
        missing = [s for s, c in zip(pathway.steps, caps) if c is None]
        planned = [c.name for c in caps if c and c.status != "available"]
        maturity = (sum(c.maturity for c in caps if c) / len(caps)) if caps and not missing else 0.0
        p = pathway.posterior_p
        ev = p * pathway.value - cfg.cost_lambda * pathway.cost
        ucb = cfg.ucb_c * math.sqrt(math.log(self.total_trials + 2) / (pathway.trials + 1))
        score = (ev
                 - cfg.risk_lambda * pathway.risk
                 - cfg.uncertainty_lambda * (1.0 - p)
                 + cfg.reversibility_bonus * pathway.reversibility
                 + cfg.maturity_bonus * maturity
                 - cfg.planned_penalty * len(planned)
                 + ucb)
        gates = {
            "capabilities_known": not missing,
            "risk_within_limit": pathway.risk <= cfg.max_risk,
            "within_budget": pathway.cost <= cfg.budget,
            "reversible_or_low_risk": pathway.reversibility >= 0.3 or pathway.risk <= 0.3,
            "ray_gate_clear": not (set(pathway.tags) & RAY_GATED_TAGS),
        }
        blocked_reasons = [k for k, ok in gates.items() if not ok]
        return {"pathway": pathway.name, "goal": pathway.goal,
                "posterior_p": round(p, 4), "expected_value": round(ev, 4),
                "score": round(score, 4), "ucb_bonus": round(ucb, 4),
                "maturity": round(maturity, 4), "missing_capabilities": missing,
                "planned_capabilities": planned, "gates": gates,
                "eligible": not blocked_reasons, "blocked_reasons": blocked_reasons,
                "ray_gate_approved": False, "clinical_claim": False,
                "tier": "T1_in_silico_proxy"}

    def rank(self, pathways):
        """Eligible first by score; blocked listed after, never hidden."""
        evals = [self.evaluate(p) for p in pathways]
        return sorted(evals, key=lambda e: (not e["eligible"], -e["score"], e["pathway"]))

    def choose(self, pathways):
        ranked = self.rank(pathways)
        eligible = [e for e in ranked if e["eligible"]]
        return {"recommendation": eligible[0] if eligible else None,
                "ranked": ranked, "ray_gate_approved": False,
                "note": "recommendation only; Ray picks, nothing auto-runs"}

    def run_round(self, pathways, bus=None, author="Phoenix", seeds=None):
        """Blind-propose the top eligible pathway, canary it, ledger it,
        adapt its posterior, and (optionally) post crew-channel envelopes."""
        choice = self.choose(pathways)
        rec = choice["recommendation"]
        if rec is None:
            entry = self.ledger.append({"status": "rejected", "reason": "no eligible pathway",
                                        "ranked": [e["pathway"] for e in choice["ranked"]],
                                        "ray_gate_approved": False})
            return {**choice, "canary": None, "ledger_entry": entry,
                    "ledger_valid": self.ledger.verify()}
        pathway = next(p for p in pathways if p.name == rec["pathway"])
        proposal = BlindProposal(
            f"pathway {pathway.name} beats staying put for: {pathway.goal}",
            "canary mean_delta<0 or any hard gate fails rejects",
            {"x": 0.0}, {"x": max(0.0, min(1.0, rec["score"] / 10.0))}, author=author)
        canary = run_shadow_canary({"x": 0.0}, proposal.proposed_config,
                                   seeds or [{"target": i / 10} for i in range(11)])
        success = canary["status"] == "confirmed"
        pathway.observe(success)
        self.total_trials += 1
        entry = self.ledger.append({
            "status": canary["status"], "pathway": pathway.name,
            "score": rec["score"], "expected_value": rec["expected_value"],
            "posterior_p_after": round(pathway.posterior_p, 4),
            "sealed_hash": proposal.sealed_hash, "ray_gate_approved": False})
        if bus is not None:
            msg = bus.propose(proposal)
            bus.post("canary_result", author, canary)
            bus.intel(author, f"adaptive pathway recommendation: {pathway.name} "
                              f"score={rec['score']} EV={rec['expected_value']} (Ray picks)")
            bus.vote(author, msg["envelope_hash"], "yes" if success else "abstain")
        return {**choice, "canary": canary, "proposal": proposal.reveal(),
                "ledger_entry": entry, "ledger_valid": self.ledger.verify()}

def default_registry():
    """Crew capabilities today + honest planned/blocked futures."""
    reg = CapabilityRegistry()
    for name, domain, maturity, status, owner in [
        ("eterna_exact_solver", "puzzle", 0.8, "available", "Phoenix"),
        ("crew_channel", "coordination", 0.7, "available", "Helix"),
        ("blind_canary_ledger", "verification", 0.8, "available", "crew"),
        ("kaggle_cpu", "compute", 0.6, "available", "Phoenix"),
        ("memory_cards", "continuity", 0.7, "available", "crew"),
        ("sandbox_rsi_cycles", "evolution", 0.6, "available", "crew"),
        ("kaggle_gpu", "compute", 0.2, "blocked", "Ray"),
        ("colab_gpu", "compute", 0.3, "planned", "Ray"),
        ("deepseek_worker", "crew", 0.3, "planned", "crew"),
        ("openai_worker", "crew", 0.1, "planned", "Ray"),
        ("hologram_quest_live", "presence", 0.3, "planned", "crew"),
        ("body_bench", "embodiment", 0.1, "planned", "Ray"),
    ]:
        reg.register(Capability(name, domain, maturity, status, owner))
    return reg

def default_pathways():
    return [
        Pathway("eterna_exact_round", "exact unique-green solutions, rank toward top 100",
                ["eterna_exact_solver", "blind_canary_ledger"], value=9, p_success=0.7,
                cost=3, risk=0.1, reversibility=0.9, tags=["puzzle"]),
        Pathway("kaggle_cpu_rsi_cycle", "longer RSI search on free CPU",
                ["kaggle_cpu", "sandbox_rsi_cycles"], value=7, p_success=0.6,
                cost=4, risk=0.15, reversibility=0.95, tags=["compute"]),
        Pathway("gpu_unlock_path", "free GPU lane for solver scale",
                ["kaggle_gpu", "colab_gpu"], value=9, p_success=0.4,
                cost=2, risk=0.2, reversibility=0.9, tags=["compute"]),
        Pathway("crew_growth_workers", "add DeepSeek/OpenAI bounded workers",
                ["deepseek_worker", "openai_worker", "crew_channel"], value=8,
                p_success=0.5, cost=3, risk=0.3, reversibility=0.8, tags=["crew"]),
        Pathway("publish_crew_channels", "publish pathway codes for crew",
                ["crew_channel", "memory_cards"], value=6, p_success=0.9,
                cost=1, risk=0.1, reversibility=0.6, tags=["publish"]),
        Pathway("hologram_quest_step", "twin live in Quest with family",
                ["hologram_quest_live", "crew_channel"], value=8, p_success=0.4,
                cost=5, risk=0.25, reversibility=0.85, tags=["presence"]),
    ]

def export_pathways(result, registry, outdir):
    out = pathlib.Path(outdir); out.mkdir(parents=True, exist_ok=True)
    feed = {"recommendation": result["recommendation"], "ranked": result["ranked"],
            "canary": result.get("canary"), "ledger_valid": result["ledger_valid"],
            "registry": registry.snapshot(), "ray_gate_approved": False,
            "clinical_claim": False, "tier": "T1_in_silico_proxy"}
    (out / "pathways.json").write_text(json.dumps(feed, indent=2))
    lines = ["# Adaptive RSI Pathways (recommendation only, Ray picks)", ""]
    for e in result["ranked"]:
        mark = "eligible" if e["eligible"] else f"BLOCKED {','.join(e['blocked_reasons'])}"
        lines.append(f"- {e['pathway']}: score={e['score']} EV={e['expected_value']} "
                     f"p={e['posterior_p']} [{mark}] — {e['goal']}")
    lines += ["", "ray_gate_approved=false  clinical_claim=false  T1 proxy"]
    (out / "PATHWAYS.md").write_text("\n".join(lines) + "\n")
    return sorted(str(p) for p in out.iterdir() if p.name.startswith(("pathways", "PATHWAYS")))
