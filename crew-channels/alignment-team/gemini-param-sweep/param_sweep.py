#!/usr/bin/env python3
"""Gemini parameter-sweep + Hard triage, corrected home implementation.

Source artifact: AI Studio download 20261218T143334 ai_studio_code.py
(Gemini Hydrogen parameter-sweep/triage planner). Reviewed, NOT copied:
its gate omitted dangles/locks/violations and treated Beg to Differ
0.5 as a valid tie floor. Corrections here, explicit:
- Beg to Differ floor 0.5 is INVALID (37 lock violations, verified
  home 2026-12-18). Excluded from closest anchors; triage flags it
  stale/invalid, never submit.
- Floors are COSTS, lower better. Beat iff cost < floor_cost strict.
- Exact unique green only: Turner1999 dangles=1, delta0 bp0 extra0
  viol0 lock_viol0, rival margin>0, run<N. Ties FAIL. Candidate-only
  submit=False, ray_gate=False. Planner never submits anything.
- Malcolm 3.16 is a floor cost, not "exact"; Tesla 3.0 margin-0 tie.
Falsifier: if no swept config beats any closest floor at equal budget
vs baseline config, sweep retired as Hard lane; triage/planner kept.
"""
import csv, itertools, math

CLOSEST = {"Depth":2.2,"Basic Boosting":2.7,"Tesla":3.0,"Malcolm":3.16}
INVALID_FLOORS = {"Beg to Differ": {"recorded_cost":0.5,"lock_violations":37,
  "reason":"floor ignored locks; invalid, do not submit"}}

def exact_gate(g, n):
    """Fail-closed exact unique-green check on an evaluator dict."""
    return bool(g.get("delta")==0 and g.get("bp")==0 and g.get("extra")==0
        and g.get("viol")==0 and g.get("lock_viol")==0
        and (g.get("margin") or 0)>0 and g.get("max_run",n)<n
        and g.get("energy_model","Turner1999")=="Turner1999"
        and g.get("dangles",1)==1)

def beats_floor(cost, floor_cost):
    return cost < floor_cost - 1e-9

def build_grid():
    """Parameter configs swept at equal budget (variant/beam/expand)."""
    grid=[]
    for variant,bw,exp in [("baseline",0,1),("beam",16,14),
                           ("beam",8,24),("beam_counterexample",32,8),
                           ("counterexample",0,24),("beam_counterexample",16,14)]:
        grid.append(dict(config_id=len(grid),variant=variant,
                         beam_width=bw,expand=exp,submit=False,ray_gate=False))
    return grid

def triage(rows):
    """All-Hard triage from home CSV rows; Beg corrected invalid."""
    out={"solved":[],"closest":[],"near":[],"far":[],"no_floor":[],"invalid":[]}
    for r in rows:
        title=r["title"]
        if "SOLVED" in r.get("status",""):
            out["solved"].append(title); continue
        if title in INVALID_FLOORS:
            out["invalid"].append(title); continue
        fc=r.get("floor_cost")
        if fc in ("",None):
            out["no_floor"].append(title); continue
        fc=float(fc)
        out["closest" if fc<=3.6 else "near" if fc<=9 else "far"].append(title)
    out["counts"]={k:len(v) for k,v in out.items()}
    out["need_solving"]=sum(len(out[k]) for k in
        ("closest","near","far","no_floor","invalid"))
    return out

def load_triage(path):
    with open(path,newline="") as f:
        return triage(list(csv.DictReader(f)))

if __name__=="__main__":
    import json,sys
    print(json.dumps({"grid":build_grid(),"closest":CLOSEST,
        "invalid":INVALID_FLOORS,
        "triage":load_triage(sys.argv[1]) if len(sys.argv)>1 else None},
        indent=1))
