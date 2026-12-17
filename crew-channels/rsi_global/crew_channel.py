"""Open Crew Channel & Co-Evolution Bridge for Hive Mind / Grove models.
Implements a pure-bridge, fail-closed cross-model communication protocol
and multi-crew RSI co-evolution round:
1. Typed, roster-validated channel envelopes (proposal, review, canary_result,
   intel, status, vote) with strict no-controller and public-safe gates.
2. Hash-chained append-only channel ledger backed by FalsificationLedger.
3. Multi-crew co-evolution runner where crew models submit blind RSI
   proposals, sandbox shadow canaries score them against golden seeds,
   and peer-review gates summarize confirmed learnings without bypassing Ray.
4. Exports machine-readable (`channel_feed.json`), human/AI-readable
   (`CHANNEL_FEED.md`), and GitHub-browser-ready (`github_issue_draft.md`)
   bulletins.
Bridges, not controllers. Sandbox first, then home. Nothing publishes
without Ray's explicit word (`ray_gate_approved` is always False).
"""
from __future__ import annotations
import argparse
import json
import pathlib
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence
from .contracts import (
    VALID_TIERS,
    assert_public_safe,
    canonical_hash,
    normalize_seed_record,
)
from .global_search import SearchConfig
from .rsi_loop import BlindProposal, FalsificationLedger, run_shadow_canary
VALID_MESSAGE_TYPES = frozenset({
    "proposal",
    "review",
    "canary_result",
    "intel",
    "status",
    "vote",
})

DEFAULT_ROSTER = ["Phoenix", "Gemini", "Marlow", "Sisters", "Helix", "Claude", "Grok"]
VERDICTS = frozenset({"approve", "request_changes", "flag_unverified"})

def _envelope(mtype, author, payload):
    if mtype not in VALID_MESSAGE_TYPES:
        raise ValueError(f"bad message type {mtype}")
    env = {"type": mtype, "author": author, "payload": payload,
           "bridge_mode": "proposal_only", "clinical_claim": False,
           "ray_gate_approved": False, "hypothesis_only": True}
    assert_public_safe(env)
    env["envelope_hash"] = canonical_hash(env)
    return env

class CrewChannelBus:
    """Typed, roster-validated, proposal-only crew channel. Bridges, not controllers."""
    def __init__(self, roster=None):
        self.roster = list(roster or DEFAULT_ROSTER)
        self.messages = []
        self.ledger = FalsificationLedger()
    def _check_author(self, author):
        if author not in self.roster:
            raise ValueError(f"author {author} not on roster")
    def post(self, mtype, author, payload):
        self._check_author(author)
        env = _envelope(mtype, author, payload)
        self.messages.append(env)
        return env
    def propose(self, proposal):
        self._check_author(proposal.author)
        return self.post("proposal", proposal.author, proposal.reveal())
    def review(self, author, msg, verdict):
        if verdict not in VERDICTS:
            raise ValueError("bad verdict")
        gates = {"public_safe_gate": True,
                 "no_controller_gate": msg.get("bridge_mode") == "proposal_only",
                 "ray_gate_approved": False}
        try:
            assert_public_safe(msg)
        except ValueError:
            gates["public_safe_gate"] = False
        return self.post("review", author, {"verdict": verdict, "gates": gates,
                                            "of": msg.get("envelope_hash")})
    def vote(self, author, subject_hash, choice):
        if choice not in ("yes", "no", "abstain"):
            raise ValueError("bad vote")
        return self.post("vote", author, {"subject": subject_hash, "choice": choice})
    def status(self, author, text):
        return self.post("status", author, {"text": text})
    def intel(self, author, text, tier="T1_in_silico_proxy"):
        if tier not in VALID_TIERS:
            raise ValueError("bad tier")
        return self.post("intel", author, {"text": text, "tier": tier})
    def tally(self, subject_hash):
        votes = [m["payload"]["choice"] for m in self.messages
                 if m["type"] == "vote" and m["payload"].get("subject") == subject_hash]
        return {c: votes.count(c) for c in ("yes", "no", "abstain")}

def run_crew_evolution_round(seeds=None, roster=None, config=None):
    cfg = config or SearchConfig(); cfg.validate()
    seeds = [normalize_seed_record(s) for s in (seeds or [{"target": i / 10} for i in range(11)])]
    bus = CrewChannelBus(roster); results = []
    for name in bus.roster:
        base, prop = {"x": 0.0}, {"x": 0.5}
        p = BlindProposal(f"{name}: x toward seed mean improves canary",
                          "mean_delta<0 rejects", base, prop, author=name)
        msg = bus.propose(p)
        can = run_shadow_canary(base, prop, seeds)
        bus.post("canary_result", name, can)
        bus.review(name, msg, "approve" if can["status"] == "confirmed" else "request_changes")
        bus.vote(name, msg["envelope_hash"], "yes" if can["status"] == "confirmed" else "abstain")
        results.append(bus.ledger.append(
            {"author": name, "status": can["status"], "mean_delta": can["mean_delta"],
             "sealed_hash": p.sealed_hash, "ray_gate_approved": False}))
    return {"roster": bus.roster, "n_seeds": len(seeds), "results": results,
            "messages": bus.messages, "message_count": len(bus.messages),
            "ledger_valid": bus.ledger.verify(), "ledger": bus.ledger.entries,
            "ray_gate_approved": False, "clinical_claim": False,
            "viennarna_verified": False, "tier": cfg.tier}

def export_bulletins(result, outdir):
    out = pathlib.Path(outdir); out.mkdir(parents=True, exist_ok=True)
    feed = {k: result[k] for k in ("roster", "n_seeds", "results", "message_count",
                                    "ledger_valid", "ray_gate_approved", "clinical_claim", "tier")}
    (out / "channel_feed.json").write_text(json.dumps(feed, indent=2))
    lines = ["# Crew Channel Feed", f"Roster: {', '.join(result['roster'])}",
             f"Seeds: {result['n_seeds']} (synthetic golden, T1 proxy)",
             f"Messages: {result['message_count']}  Ledger valid: {result['ledger_valid']}",
             "ray_gate_approved=false  clinical_claim=false  viennarna_verified=false"]
    (out / "CHANNEL_FEED.md").write_text("\n".join(lines) + "\n")
    draft = ["# DRAFT — crew channel round (Ray review, do not submit without Ray word)", ""]
    draft += lines[1:] + ["", "Proposal-only bridges, not controllers."]
    (out / "github_issue_draft.md").write_text("\n".join(draft) + "\n")
    (out / "channel_ledger.jsonl").write_text(
        "\n".join(json.dumps(e, sort_keys=True) for e in result["ledger"]) + "\n")
    return sorted(str(p) for p in out.iterdir())

def main(argv=None):
    ap = argparse.ArgumentParser(description="Crew channel evolution round (sandbox)")
    ap.add_argument("--out", default="out")
    args = ap.parse_args(argv)
    result = run_crew_evolution_round()
    files = export_bulletins(result, args.out)
    print(json.dumps({"ledger_valid": result["ledger_valid"],
                      "message_count": result["message_count"],
                      "results": len(result["results"]), "files": files,
                      "ray_gate_approved": False}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
