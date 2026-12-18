import sys,os,random
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from woven_solver import *
def test_graft_length_pairs_untouched():
    floor="ACGUACGUAC"; target="((......))"
    out=graft_motif(floor,target,PLAYGROUND["P6_ReplicaExchange"],random.Random(1))
    assert len(out)==len(floor) and out[:2]==floor[:2] and out[-2:]==floor[-2:]
def test_analogy_off():
    assert ANALOGY_ON is False
def test_higgs_minimum():
    assert higgs_potential(1.4142) < higgs_potential(0)
def test_gate_tie_fails():
    g=dict(unique_exact=False,delta=0,bp_mismatch=0,extra_pairs=0,violations=0,lock_violations=0,margin=0)
    assert not exact_gate(g)
def test_gate_green():
    g=dict(unique_exact=True,delta=0,bp_mismatch=0,extra_pairs=0,violations=0,lock_violations=0,margin=0.5)
    assert exact_gate(g)
def test_lane_weights_winner_top():
    assert max(LANE_WEIGHT,key=LANE_WEIGHT.get) in ("P6_ReplicaExchange","P5_QDSplicer")
