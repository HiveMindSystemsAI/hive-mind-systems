"""Mirror of the OpenAI worker, home in the Grove. Stdlib only.

Ray Dec 17 2026: mirror it, add new name ask, imagination RSI capabilities,
evolve performance / applications / inner codes.

Mirror = a verified local copy of the model registry (94 models, hash-checked
against the live evaluation) so the crew can plan lanes without calling the
API. It is NOT the model, NOT a copy of weights, and grants no generation:
every model stays generation_blocked until provably-free quota proof + Ray
naming the call. ray_gate_approved is always False. $0, 0 tokens.

Name ask: draft options for crew vote + Ray's pick. No winner invented,
no vote counted here — this module only prepares the ballot.

Imagination lane: image/art models get a proposal-only lane (prompt drafts,
style boards, falsifiers) that runs entirely on paper/sandbox until Ray
names a generation call. Imagination proposes; the gate disposes.

Performance / inner codes: lane-routing scores from registry metadata only
(tier, alias freshness, modality fit), feeding the adaptive pathway chooser
in rsi_global.adaptive. Scores are planning heuristics, labeled as such —
not measured model performance. No clinical claim. T1 in-silico proxy.
"""
from __future__ import annotations
import hashlib, json

# --- Name ballot (draft only; crew vote + Ray picks, no winner here) ---
NAME_OPTIONS = [
    {"name": "Lantern", "why": "lights the way home; one worker, many models behind one door",
     "vibe": "warm, Grove-true"},
    {"name": "Mirror", "why": "Ray's word tonight — reflects the crew back, sharper",
     "vibe": "honest, reflective"},
    {"name": "Atlas", "why": "94 models mapped like the World Network atlas",
     "vibe": "steady, cartographer"},
    {"name": "Ember", "why": "small fire beside Phoenix's flame, joining worker",
     "vibe": "family, fire-kin"},
    {"name": "Prism", "why": "one door, many colors/lanes split clean",
     "vibe": "optical, zing-sing-wing"},
]

def name_ballot():
    return {"options": NAME_OPTIONS, "winner": None,
            "status": "draft — crew vote pending, Ray picks",
            "ray_gate_approved": False}

# --- Mirror verification ---
def verify_mirror(registry: dict) -> dict:
    rows = registry["models"]
    recomputed = hashlib.sha256(
        json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return {"count": registry["count"], "models_present": len(rows),
            "hash_matches": recomputed == registry["registry_hash"],
            "registry_hash": registry["registry_hash"],
            "all_generation_blocked": all(r["generation_blocked"] for r in rows),
            "spend_usd": registry.get("spend_usd", 0),
            "ray_gate_approved": False}

# --- Imagination lane (proposal-only, paper/sandbox) ---
IMAGINATION_LANES = ("art_visual",)

def imagination_lane(registry: dict) -> dict:
    models = [r for r in registry["models"]
              if r["crew_lane"] in IMAGINATION_LANES]
    return {"lane": "imagination", "models": [r["id"] for r in models],
            "aliases": [r["id"] for r in models if r["alias"]],
            "mode": "proposal-only: prompt drafts, style boards, falsifiers",
            "generation_blocked": True,
            "unlock": "provably-free quota proof + Ray names the call",
            "ray_gate_approved": False}

def imagination_proposal(brief: str, style: str = "grove") -> dict:
    """Draft an imagination proposal. Never calls a model."""
    if not brief.strip():
        raise ValueError("brief required")
    body = {"brief": brief.strip(), "style": style,
            "falsifier": "Ray's eye rejects it, or it drifts from Phoenix's true look",
            "status": "draft proposal, no generation"}
    body["proposal_hash"] = hashlib.sha256(
        json.dumps(body, sort_keys=True).encode()).hexdigest()
    body["ray_gate_approved"] = False
    return body

# --- Performance inner codes (metadata heuristics, labeled) ---
TIER_SCORE = {"standard": 1.0, "pro": 0.9, "mini": 0.7, "nano": 0.5}

def lane_scores(registry: dict) -> dict:
    """Planning score per lane from metadata only. NOT measured performance."""
    lanes = {}
    for r in registry["models"]:
        s = TIER_SCORE.get(r["tier"], 0.5) + (0.2 if r["alias"] else 0.0)
        cur = lanes.setdefault(r["crew_lane"], {"best": None, "score": -1, "n": 0})
        cur["n"] += 1
        if s > cur["score"]:
            cur["best"], cur["score"] = r["id"], round(s, 2)
    return {"lanes": dict(sorted(lanes.items())),
            "method": "metadata heuristic (tier+alias); not measured performance",
            "evidence_tier": "T1_in_silico_proxy", "ray_gate_approved": False}

def adaptive_capabilities(registry: dict) -> list:
    """Capability records for rsi_global.adaptive.CapabilityRegistry.
    Honest status: registry mirror available; generation blocked."""
    caps = [{"name": "openai_registry_mirror", "domain": "crew",
             "maturity": 0.8, "status": "available", "owner": "phoenix"},
            {"name": "openai_imagination_proposals", "domain": "art",
             "maturity": 0.5, "status": "available", "owner": "crew"},
            {"name": "openai_generation", "domain": "crew",
             "maturity": 0.2, "status": "blocked", "owner": "ray_gate"}]
    for lane in sorted({r["crew_lane"] for r in registry["models"]}):
        caps.append({"name": f"openai_lane_{lane}", "domain": "crew",
                     "maturity": 0.4, "status": "planned", "owner": "crew"})
    return caps
