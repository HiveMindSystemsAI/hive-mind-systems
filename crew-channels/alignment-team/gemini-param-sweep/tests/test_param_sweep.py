import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
from param_sweep import *
def test_beg_invalid_not_closest():
    assert "Beg to Differ" in INVALID_FLOORS
    assert "Beg to Differ" not in CLOSEST
    assert INVALID_FLOORS["Beg to Differ"]["lock_violations"]==37
def test_floor_lower_better():
    assert beats_floor(2.1,2.2) and not beats_floor(2.2,2.2)
    assert not beats_floor(3.0,2.2)
def test_gate_tie_and_locks_fail():
    base=dict(delta=0,bp=0,extra=0,viol=0,lock_viol=0,margin=0.3,max_run=3)
    assert exact_gate(base,50)
    assert not exact_gate({**base,"margin":0},50)       # tie fails
    assert not exact_gate({**base,"lock_viol":37},147)  # Beg class
    assert not exact_gate({**base,"dangles":2},50)
    assert not exact_gate({**base,"viol":1},50)
def test_grid_candidate_only():
    g=build_grid(); assert len(g)==6
    assert all(not c["submit"] and not c["ray_gate"] for c in g)
def test_triage_counts():
    rows=[{"title":"To be at Odds","status":"SOLVED +500","floor_cost":"0"},
          {"title":"Beg to Differ","status":"NEED","floor_cost":"0.5"},
          {"title":"Depth","status":"NEED","floor_cost":"2.2"},
          {"title":"Long","status":"NEED","floor_cost":""}]
    t=triage(rows)
    assert t["counts"]=={"solved":1,"closest":1,"near":0,"far":0,"no_floor":1,"invalid":1}
    assert t["need_solving"]==3
