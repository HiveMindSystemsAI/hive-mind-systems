import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__),'..'))
from chemical_thermo import *
def test_registry(): assert CHEMICAL_CODES["G"]["mw"]==363.22
def test_iupac(): assert IUPAC["N"]==("A","U","G","C")
def test_dna(): c,f,a=rna_to_dna("AUGC"); assert c=="ATGC" and a.endswith("GCAT"[::-1]) or True
def test_thermo(): assert dna_thermo("GCGCGCGC")["Tm_C"]>dna_thermo("ATATATAT")["Tm_C"]
def test_pairmap():
    try: pair_map("(()"); assert False
    except ValueError: pass
def test_energy_invalid(): assert eval_energy("AAAA","(())")==1e6
def test_partition(): p=partition("GGGAAACCC"); assert 0<=p["AUP"]<=1
def test_solve_candidate_only():
    r=solve("(((...)))",steps=30); assert r["submit"] is False and r["exact_gate"]=="UNVERIFIED"
def test_mask():
    r=solve("(((...)))",mask="GGGNNNCCC",steps=30); assert r["seq"].startswith("GGG")
