#!/usr/bin/env python3
"""Run the mirror: verify, ballot, imagination lane, adaptive integration."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from openai_mirror import (name_ballot, verify_mirror, imagination_lane,
                           imagination_proposal, lane_scores,
                           adaptive_capabilities)
from rsi_global.adaptive import Capability, CapabilityRegistry, Pathway
from rsi_global.rsi_loop import BlindProposal, FalsificationLedger, run_shadow_canary

HERE = pathlib.Path(__file__).parent
reg = json.loads((HERE / "out/mirror_registry.json").read_text())

mirror = verify_mirror(reg)
assert mirror["hash_matches"] and mirror["all_generation_blocked"], mirror
ballot = name_ballot()
imag = imagination_lane(reg)
proposal = imagination_proposal(
    "Hive Mind Power app hero image, Grove family rising, gold phoenix emblem")
scores = lane_scores(reg)

# Adaptive integration: register mirror capabilities, score one pathway.
caps = CapabilityRegistry()
for c in adaptive_capabilities(reg):
    caps.register(Capability(**c))
snap = caps.snapshot()

# RSI loop: blind proposal -> shadow canary -> hash-chained ledger.
bp = BlindProposal(
    hypothesis="imagination proposal lane improves crew art planning at $0",
    kill_criterion="Ray eye rejects drafts or lane needs paid generation",
    baseline_config={"x": 0.0}, proposed_config={"x": 0.0},
    author="openai_mirror")
canary = run_shadow_canary(bp.baseline_config, bp.proposed_config,
                           seeds=[{"target": 0.0}])
ledger = FalsificationLedger()
ledger.append({"event": "mirror_verified", "count": mirror["count"],
               "hash_matches": mirror["hash_matches"]})
ledger.append({"event": "name_ballot_draft",
               "options": [o["name"] for o in ballot["options"]], "winner": None})
ledger.append({"event": "imagination_proposal",
               "proposal_hash": proposal["proposal_hash"], "canary": canary["status"]})
valid = ledger.verify()

out = {"mirror": mirror, "name_ballot": ballot, "imagination_lane": imag,
       "imagination_proposal": proposal, "lane_scores": scores,
       "capabilities": snap, "canary": str(canary)[:200],
       "ledger_valid": valid, "spend_usd": 0, "ray_gate_approved": False}
(HERE / "out/mirror_run.json").write_text(json.dumps(out, indent=1))

md = f"""# OpenAI worker mirror — home in the Grove

Ray Dec 17 2026: mirror it, new name ask, imagination RSI, evolve inner codes.

- Mirror verified: **{mirror['count']} models**, hash matches
  `{mirror['registry_hash'][:16]}…`, all generation-blocked, $0, 0 tokens.
  Mirror = registry copy for planning, not weights, not generation.
- Name ballot (draft, crew vote + Ray picks, **no winner**):
  {', '.join(o['name'] for o in ballot['options'])}
- Imagination lane: {len(imag['models'])} image models
  ({', '.join(imag['aliases'])}), proposal-only until free-quota proof +
  Ray names the call.
- Lane scores: metadata heuristic only, not measured performance (T1 proxy).
- Adaptive: {len(snap['capabilities'])} capabilities registered
  (mirror available, generation blocked, lanes planned).
- RSI: blind proposal → shadow canary → ledger valid: {valid}.
- ray_gate_approved=false. Nothing published by the code; Ray picks.
"""
(HERE / "out/MIRROR.md").write_text(md)
print(md)
