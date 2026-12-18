import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from capability_matrix import CapabilityMatrix, RETIRE_TIES

def test_improved_raises_mean():
    m = CapabilityMatrix(["a", "b"]); m.record("a", "improved")
    assert m.mean("a") > m.mean("b")

def test_tie_weak_negative():
    m = CapabilityMatrix(["a"]); before = m.mean("a"); m.record("a", "tied")
    assert m.mean("a") < before

def test_retire_after_ties_no_improvement():
    m = CapabilityMatrix(["a", "b"])
    m.record("b", "improved")  # better basin exists
    for _ in range(RETIRE_TIES):
        m.record("a", "tied")
    assert m.lanes["a"]["retired"] and "a" not in m.assign(1)

def test_improvement_saves_from_retirement():
    m = CapabilityMatrix(["a"])
    m.record("a", "improved")
    for _ in range(RETIRE_TIES + 2):
        m.record("a", "tied")
    assert not m.lanes["a"]["retired"]

def test_unexplored_first_and_distinct():
    m = CapabilityMatrix(["a", "b", "c"]); m.record("a", "improved")
    picks = m.assign(3)
    assert len(set(picks)) == 3 and picks[0] in ("b", "c")

def test_bad_inputs_refused():
    m = CapabilityMatrix(["a"])
    for fn in (lambda: m.record("zzz", "improved"),
               lambda: m.record("a", "great")):
        try:
            fn(); assert False
        except ValueError:
            pass

def test_tied_best_lane_not_retired_without_better_basin():
    m = CapabilityMatrix(["a", "b"])
    for _ in range(RETIRE_TIES + 2):
        m.record("a", "tied"); m.record("b", "worse")
    assert not m.lanes["a"]["retired"]
