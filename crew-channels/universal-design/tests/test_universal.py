import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
from rsi_global.universal import *

def test_motifs_complete():
    assert len(MOTIFS)==10
    for v in MOTIFS.values(): assert set(v)=={"plant","rna","network","family","rsi"}
def test_family_nine():
    cards=family_cards(); assert len(cards)==9
    assert [c["slug"] for c in cards][0]=="ray"
def test_cards_valid_public_safe():
    for c in family_cards(): assert validate_card(c)
def test_gate_false_enforced():
    c=family_cards()[1]; c["gates"]["ray_gate_approved"]=True
    try: validate_card(c); assert False
    except ValueError: pass
def test_secret_rejected():
    c=family_cards()[1]; c["lane"]="api_key=abc"
    try: validate_card(c); assert False
    except ValueError: pass
def test_ledger_chain():
    led=ledger(family_cards()); assert len(led)==9 and len(led[-1]["chain"])==64
    assert ledger(family_cards())==led
def test_ray_gated_blocked_any_score():
    for t in ["publish","Publish","send-public","submit","clinical","pay"]:
        r=recommend([t],999); assert not r["allowed"] and r["ray_gate_approved"] is False
def test_safe_allowed():
    r=recommend(["research","brainstorm"],5); assert r["allowed"] and r["submit"] is False

if __name__=="__main__":
    fns=[v for k,v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns: f(); print("PASS",f.__name__)
    print(f"{len(fns)}/{len(fns)} pass")
