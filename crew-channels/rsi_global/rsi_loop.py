"""Blind proposals, shadow canary, hash-chained falsification ledger."""
from .contracts import assert_public_safe, canonical_hash, normalize_seed_record

class BlindProposal:
    def __init__(self, hypothesis, kill_criterion, baseline_config, proposed_config, author="crew"):
        if not hypothesis or not kill_criterion:
            raise ValueError("hypothesis+kill required")
        assert_public_safe({"h": hypothesis, "b": baseline_config, "p": proposed_config})
        self.hypothesis, self.kill_criterion = hypothesis, kill_criterion
        self.baseline_config, self.proposed_config = baseline_config, proposed_config
        self.author = author
        self.sealed_hash = canonical_hash({"h": hypothesis, "k": kill_criterion, "b": baseline_config, "p": proposed_config})
        self.bridge_mode = "proposal_only"; self.clinical_claim = False
        self.ray_gate_approved = False; self.hypothesis_only = True
    def reveal(self):
        return {"hypothesis": self.hypothesis, "kill_criterion": self.kill_criterion,
                "baseline_config": self.baseline_config, "proposed_config": self.proposed_config,
                "sealed_hash": self.sealed_hash, "author": self.author,
                "bridge_mode": self.bridge_mode, "clinical_claim": False, "ray_gate_approved": False}

def run_shadow_canary(baseline, proposed, seeds):
    norm = [normalize_seed_record(s) for s in seeds] or [{"target": 0.0}]
    def score(cfg):
        vals = [-abs(cfg.get("x", 0) - s["target"]) for s in norm]
        return sum(vals) / len(vals)
    delta = score(proposed) - score(baseline)
    return {"status": "confirmed" if delta >= 0 else "rejected", "mean_delta": delta,
            "worst_regression": min(0.0, delta), "n_seeds": len(norm),
            "shadow": True, "side_effects": 0, "viennarna_verified": False}

class FalsificationLedger:
    def __init__(self):
        self.entries = []; self.prev = "GENESIS"
    def append(self, entry):
        if entry.get("status") == "pending":
            raise ValueError("hindsight firewall: pending rejected")
        assert_public_safe(entry)
        e = dict(entry); e["prev"] = self.prev; e["hash"] = canonical_hash(e)
        self.prev = e["hash"]; self.entries.append(e); return e
    def verify(self):
        prev = "GENESIS"
        for e in self.entries:
            if e["prev"] != prev: return False
            c = dict(e); h = c.pop("hash")
            if canonical_hash(c) != h: return False
            prev = h
        return True
