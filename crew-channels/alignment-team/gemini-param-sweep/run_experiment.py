#!/usr/bin/env python3
"""Equal-budget parameter sweep on closest 4 Hard, exact Turner1999
dangles=1 via home counterexample-beam infra. Candidate-only."""
import json,os,sys
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.expanduser("~/workspace/sandbox/counterexample-beam-20261218"))
from param_sweep import build_grid,beats_floor,load_triage
from counterexample_beam import load_targets,run_variant
BUDGET=float(os.environ.get("BUDGET_S","12"))
def job(a):
    t,c=a
    r=run_variant(t,c["variant"],budget_s=BUDGET,seed=20261218+c["config_id"],
                  beam_width=max(2,c["beam_width"]),expand=c["expand"])
    r["config"]=c; r.pop("seq",None)
    print(c["config_id"],c["variant"],c["beam_width"],c["expand"],r["title"],
          "cost",r["cost"],"floor",r["floor_cost"],"beats",r["beats_floor"],
          "margin",r["margin"],"unique_exact",r["unique_exact"],
          "evals",r["evals"],flush=True)
    return r
if __name__=="__main__":
    targets=load_targets(); grid=build_grid()
    jobs=[(t,c) for c in grid for t in targets]
    print(f"jobs={len(jobs)} budget_s={BUDGET} equal per config/target")
    with Pool(4) as p: results=p.map(job,jobs)
    tri=load_triage(os.path.expanduser(
        "~/workspace/sandbox/hard-puzzles-all-20261218/hard-puzzles-all.csv"))
    out=dict(results=results,triage_counts=tri["counts"],
             need_solving=tri["need_solving"],submit=False)
    json.dump(out,open(os.path.join(os.path.dirname(
        os.path.abspath(__file__)),"results.json"),"w"),indent=1)
    print("TRIAGE",tri["counts"],"need",tri["need_solving"])
    print("BEAT",[(r["config"]["config_id"],r["title"],r["cost"]) for r in results if r["beats_floor"]])
    print("UNIQUE-EXACT",[(r["config"]["config_id"],r["title"]) for r in results if r["unique_exact"]])
    print("TOTAL-EVALS",sum(r["evals"] for r in results))
