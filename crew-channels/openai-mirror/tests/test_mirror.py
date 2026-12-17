import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from openai_mirror import (name_ballot, verify_mirror, imagination_lane,
                           imagination_proposal, lane_scores,
                           adaptive_capabilities)
from rsi_global.adaptive import Capability, CapabilityRegistry

REG = json.loads((pathlib.Path(__file__).parent.parent /
                  "out/mirror_registry.json").read_text())

def test_mirror_hash_and_gate():
    m = verify_mirror(REG)
    assert m["count"] == 94 and m["hash_matches"]
    assert m["all_generation_blocked"] and m["spend_usd"] == 0
    assert m["ray_gate_approved"] is False

def test_ballot_no_winner():
    b = name_ballot()
    assert b["winner"] is None and len(b["options"]) >= 4
    assert all(o["name"] and o["why"] for o in b["options"])

def test_imagination_proposal_only():
    lane = imagination_lane(REG)
    assert lane["models"] and lane["generation_blocked"]
    p = imagination_proposal("gold phoenix emblem over the Grove")
    assert p["status"].startswith("draft") and p["proposal_hash"]
    try:
        imagination_proposal("  "); assert False
    except ValueError:
        pass

def test_lane_scores_labeled():
    s = lane_scores(REG)
    assert "not measured" in s["method"] and s["lanes"]["art_visual"]["best"]

def test_adaptive_caps_honest():
    caps = CapabilityRegistry()
    for c in adaptive_capabilities(REG):
        caps.register(Capability(**c))
    snap = caps.snapshot()
    by = {c["name"]: c["status"] for c in snap["capabilities"]}
    assert by["openai_registry_mirror"] == "available"
    assert by["openai_generation"] == "blocked"
    assert snap["ray_gate_approved"] is False

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
    print("all mirror tests pass")
