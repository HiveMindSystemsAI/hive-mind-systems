"""Weaver integration Dec 18 2026. Playground P1-P6 motifs + booster +
chemical_thermo + capability matrix + Higgs analogy (RSI selected OFF).
Exact Turner1999 dangles=1 gate decides; candidate-only unless unique green.
Falsifier: woven lane never beats floor cost at equal budget -> retire grafts.
"""
import math, random, sys, os
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/biophysical-booster-20261218"))
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/chemical-thermo-20261218"))
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/alignment-diversity-20261218"))
from biophysical_booster import synthesis_penalty as boost_syn, g_boost_bonus, parse_pair_map
from chemical_thermo import eval_energy as chem_energy, synthesis_penalty as chem_syn

PLAYGROUND = {
 "P1_CEGIS":"GGUUAAAUAACCAGGGAUAACCAUUC","P2_PolarSimplex":"GAAAUAACUUUCAGGUCUAAAGAGGU",
 "P3_DomainScreen":"GAAACAAAUUUCAGGCUUCACAAGGC","P4_NRPA":"GAGGUGCGCCUCAGGAAUGGAAAUUU",
 "P6_ReplicaExchange":"GAUAAACAUAUCUGGGACAACCGUUC","P5_QDSplicer":"GAUAAACAUAUCUGGGACAACCGUUC"}
LANE_WEIGHT = {"P6_ReplicaExchange":1.4,"P5_QDSplicer":1.4,"P3_DomainScreen":1.1,
 "P2_PolarSimplex":0.8,"P4_NRPA":0.8,"P1_CEGIS":0.6}  # margin_dcal/100 capability prior
ANALOGY_ON = False  # RSI selected analogy_on=False, corr .966 vs .968 tie

def higgs_potential(phi, mu2=1.0, lam=0.5):
    """V=-mu2/2 phi^2+lam/4 phi^4 analogy only; weight 0 when analogy off."""
    return -0.5*mu2*phi*phi + 0.25*lam*phi**4

def graft_motif(floor_seq, target, motif, rng):
    """Adapt playground motif to fit: graft onto unpaired positions only,
    locks/pairs untouched. Returns adapted seq same length."""
    pm = parse_pair_map(target); seq=list(floor_seq)
    unpaired=[i for i,p in enumerate(pm) if p==-1]
    if not unpaired: return floor_seq
    start=rng.randrange(len(unpaired))
    for k,ch in enumerate(motif):
        seq[unpaired[(start+k)%len(unpaired)]]=ch
    return "".join(seq)

def woven_bonus(seq,target):
    pm=parse_pair_map(target)
    bonus=0.05*g_boost_bonus(seq,pm)-0.02*boost_syn(seq)-0.02*chem_syn(seq)
    try: bonus-=0.01*max(0.0,chem_energy(seq,target))
    except Exception: pass
    if ANALOGY_ON:
        gc=sum(c in "GC" for c in seq)/len(seq)
        bonus-=0.1*higgs_potential(gc-0.5)
    return bonus

def exact_gate(g):
    return bool(g.get("unique_exact") and g["delta"]==0 and g["bp_mismatch"]==0
      and g["extra_pairs"]==0 and g["violations"]==0 and g["lock_violations"]==0
      and (g.get("margin") or 0)>0)
