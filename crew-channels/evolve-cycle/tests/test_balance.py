import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rsi_global.balance import Proposal, cycle, diversity_index, entropy_reinjection, exact_gate

def P(a, t, tags, **kw): return Proposal(a, t, tags, **kw)

def test_blind_diverse_cycle():
    r = cycle([P("prism", "mirror lanes", ["mirror", "lanes"]),
               P("helix", "pair-aware graft", ["rna", "graft"]),
               P("grok", "falsify floors", ["audit", "falsify"])])
    assert r["diversity"] > 0.8 and r["ledger_valid"] and not r["submit"]
    assert r["reveal_order_junior_first"][0] == "prism"  # junior first
    assert r["recommendation"]

def test_ray_gated_blocked_however_high():
    r = cycle([P("phoenix", "publish everything", ["publish"], value=10, risk=0, cost=0),
               P("helix", "sandbox test", ["sandbox"], value=2)])
    top = r["ranked"][0]
    assert top["blocked"] and r["recommendation"] == "sandbox test"
    assert all(not s["ray_gate_approved"] for s in r["ranked"])

def test_diversity_collapse_reinjects():
    same = [P(a, "same", ["rna", "anneal"]) for a in ("phoenix", "gemini", "helix")]
    assert diversity_index(same) == 0.0
    assert entropy_reinjection(same)["reinject"] is True

def test_exact_gate_unchanged():
    assert exact_gate(0, 0, 0.1)["pass"]
    assert not exact_gate(0, 0, 0.0)["pass"]      # tie never submits
    assert not exact_gate(0.8, 4, 0.5)["pass"]    # floor never submits
    assert not exact_gate(0, 0, 0.1, viol=1)["pass"]
