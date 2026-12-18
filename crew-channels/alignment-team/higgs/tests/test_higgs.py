import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gemini_higgs_rsi import *
from higgs_woven_chaos import exact_gate, guidance_loss
def test_vev(): assert abs(higgs_vev(-1.2,0.6)-math.sqrt(2))<1e-12
def test_mass(): assert abs(higgs_mass_sq(-1.2,0.6)-2.4)<1e-12
def test_flow():
 r=0.2
 for _ in range(120): r=higgs_flow_step(r,-1.2,0.6,0.1)
 assert abs(r-higgs_vev(-1.2,0.6))<1e-6
def test_gate_tie_fails():
 g=dict(unique_exact=False,delta=0,bp_mismatch=0,extra_pairs=0,violations=0,lock_violations=0,margin=0)
 assert not exact_gate(g,"ACGU")
def test_gate_pass():
 g=dict(unique_exact=True,delta=0,bp_mismatch=0,extra_pairs=0,violations=0,lock_violations=0,margin=0.1)
 assert exact_gate(g,"ACGUACGU")
def test_off_no_higgs():
 import random
 g=dict(cost=3.0,delta=1.0,margin=-1.0)
 assert guidance_loss(g,"ACGU","....","off",random.Random(1))==3.0-guidance_loss.__globals__['woven_bonus']("ACGU","....")
