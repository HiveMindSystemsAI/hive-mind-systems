"""Eterna exact-candidate bridge into Crew Open Channels (v3).
Fail-closed: no ViennaRNA -> no exact claim. Locks checked BEFORE proposal
(lesson Dec16: Hard candidate exact in solver, red in-game, locked bases).
Gate: Turner1999 dangles=1 37C, delta0, bp0, extra0, viol0, margin>0,
CONSECUTIVE_X,N run<N strict. Proposal-only; ray_gate_approved=False.
Nothing submits here. Paste lane verifies uncleared/green in-game."""
from __future__ import annotations
import re
try:
    import ViennaRNA as vr
except Exception:
    vr = None

def pairs_of(s):
    st=[]; p={}
    for i,c in enumerate(s):
        if c=='(': st.append(i)
        elif c==')':
            if not st: raise ValueError("unbalanced target")
            j=st.pop(); p[i]=j; p[j]=i
    if st: raise ValueError("unbalanced target")
    return p

def parse_cons(cons):
    return {k:int(v) for k,v in re.findall(r'([A-Z_]+),(\d+)', cons or '')}

def locks_ok(seq, locks):
    """locks: string same len, 'x'/'.'/'o' = open, ACGU = locked base."""
    if not locks: return True, []
    bad=[i for i,(s,l) in enumerate(zip(seq,locks)) if l in 'ACGU' and s!=l]
    return (not bad), bad

def exact_gate(seq, target, constraints=None, locks=None):
    ok,bad = locks_ok(seq, locks)
    base = dict(seq=seq, locks_ok=ok, lock_conflicts=bad,
                viennarna_available=vr is not None, unique_exact=False)
    if not ok or vr is None or len(seq)!=len(target):
        base['reason'] = 'lock_conflict' if not ok else ('no_viennarna' if vr is None else 'len_mismatch')
        return base
    vr.params_load_RNA_Turner1999()
    md=vr.md(); md.dangles=1; md.temperature=37.0
    fc=vr.fold_compound(seq,md); te=fc.eval_structure(target); ns,ne=fc.mfe()
    p=pairs_of(target); np_=pairs_of(ns)
    bp=sum(1 for i,j in p.items() if i<j and np_.get(i)!=j)
    extra=sum(1 for i,j in np_.items() if i<j and p.get(i)!=j)
    c=parse_cons(constraints); viol=0
    gc=sum(1 for i,j in p.items() if i<j and {seq[i],seq[j]}=={'G','C'})
    gu=sum(1 for i,j in p.items() if i<j and {seq[i],seq[j]}=={'G','U'})
    au=sum(1 for i,j in p.items() if i<j and {seq[i],seq[j]}=={'A','U'})
    if 'GC' in c and gc>c['GC']: viol+=gc-c['GC']
    if 'GU' in c and gu<c['GU']: viol+=c['GU']-gu
    if 'AU' in c and au<c['AU']: viol+=c['AU']-au
    for b in 'ACGU':
        k='CONSECUTIVE_'+b
        if k in c:
            run=max((len(x) for x in re.findall(b+'+',seq)),default=0)
            if run>=c[k]: viol+=run-c[k]+1
    exact = (ns==target and abs(te-ne)<=0.05 and bp==0 and extra==0 and viol==0)
    margin=None
    if exact:
        rival=None
        for x in fc.subopt(150):
            if x.structure!=target: rival=x.energy; break
        margin=round((rival-te) if rival is not None else 1.5,2)
    base.update(delta=round(te-ne,2), bp_mismatch=bp, extra_pairs=extra,
                violations=viol, margin=margin, exact=exact,
                unique_exact=bool(exact and margin is not None and margin>0))
    return base

def candidate_envelope(bus, author, cand):
    """Post proposal only if unique_exact; else intel flag_unverified. Returns env."""
    g = exact_gate(cand['seq'], cand['struct'], cand.get('constraints'), cand.get('locks'))
    payload = dict(puzzle_id=cand.get('id'), title=cand.get('title'),
                   reward=cand.get('reward'), gate=g,
                   submit=False, paste_lane_verify_uncleared_green=True)
    if g['unique_exact']:
        return bus.post('proposal', author, payload)
    return bus.post('intel', author, {**payload, 'tier':'T1_in_silico_proxy'})
