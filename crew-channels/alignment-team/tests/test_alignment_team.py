import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from alignment_team import tally, assign_lanes, exact_gate, Falsifiers
import pytest

def test_pending_never_agreement():
    t = tally({"phoenix": "yes", "lisa": "yes"})
    assert t == {"yes": 2, "no": 0, "pending": 5, "blocked": 1}

def test_blocked_cannot_vote():
    with pytest.raises(ValueError):
        tally({"prism": "yes"})

def test_duplicate_basin_refused():
    with pytest.raises(ValueError):
        assign_lanes(["a", "a"], ["s1", "s1"])

def test_diverse_lanes_ok():
    plan = assign_lanes(["a", "b"], ["s1", "s2"])
    assert len(plan) == 2 and plan[0]["lane"] != plan[1]["lane"]

def test_exact_gate_pass():
    assert exact_gate(0, 0, 0, 0.5, 10, 20, True)

def test_tie_never_passes():
    assert not exact_gate(0, 0, 0, 0, 10, 20, True)

def test_locks_required():
    assert not exact_gate(0, 0, 0, 0.5, 10, 20, False)

def test_falsifier_required():
    f = Falsifiers()
    with pytest.raises(ValueError):
        f.register("weaver", "  ")
    f.register("weaver", "ties floors 4 cycles")
    assert f.open_items() == ["weaver"]
