import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rsi_global.orchestrator import LaneAllocator, pair_aware_graft, exact_gate, plan, partner_map

def test_alloc_funds_all_lanes():
    a, s = LaneAllocator().allocate(900)
    assert len(a) == 5 and all(v >= 70 for v in a.values()) and abs(sum(a.values()) - 900) <= 5
def test_sa_gets_most():
    a, _ = LaneAllocator().allocate(900); assert a["sa_locks_ned"] == max(a.values())
def test_update_shifts():
    al = LaneAllocator(); before = al.score("quantum_tunnel")
    for _ in range(5): al.update("quantum_tunnel", True)
    assert al.score("quantum_tunnel") > before
def test_pair_graft_keeps_pairs_and_locks():
    struct = "(((...)))"; seq = "GGGAAACCC"; locks = "xoooooooo"
    for seed in range(50):
        out = pair_aware_graft(seq, struct, random.Random(seed), locks)
        assert out[0] == "G" and len(out) == 9
def test_gate_rejects_tie():
    assert exact_gate(0, 0, 0, 0, 0.1) and not exact_gate(0, 0, 0, 0, 0.0)
    assert not exact_gate(0, 1, 0, 0, 0.5) and not exact_gate(0.8, 0, 0, 0, 0.5)
def test_plan_gates():
    p = plan(); assert p["ray_gate_approved"] is False and p["submit"] is False
    assert all(c["status"] == "draft-pending" for c in p["crew_brainstorm"])

def test_entropy_threshold_fail_closed():
    import math
    from rsi_global.balance import Proposal, entropy_reinjection
    props = [Proposal("phoenix", "a", ["x"]), Proposal("helix", "b", ["y"])]
    for v in [math.nan, math.inf, -math.inf, True, False, "0.35", None, -0.1, 1.1]:
        try:
            entropy_reinjection(props, threshold=v); assert False, v
        except ValueError:
            pass
    assert entropy_reinjection(props, threshold=0)["reinject"] is False
    assert entropy_reinjection(props, threshold=1)["diversity"] == 1.0
