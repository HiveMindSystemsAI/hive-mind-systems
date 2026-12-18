import json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_laneC import LockCtx, Evaluator
from higgs_woven_chaos import solve
audit={a['id']:a for a in json.load(open(os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json")))}
floors=json.load(open(os.path.expanduser("~/workspace/sandbox/eterna-cycle-20261218-0444/prior_floors.json")))
targets=[6503087,6262199,7080667,6338461]; budget=3000; out={}
for pid in targets:
    a=audit[pid]; cand={k:a[k] for k in ('id','title','len','iso','constraints','locks','beginseq','lock_x','lock_frac')}; cand['struct']=a['struct']
    out[str(pid)]={"title":a['title'],"floor_cost":floors[str(pid)]['cost'],"modes":{}}
    for mode in ("on","off","shuffled"):
        ctx=LockCtx(cand); ev=Evaluator(ctx)
        r=solve(ctx,ev,floors[str(pid)]['seq'],mode=mode,eval_budget=budget,seed=1800+pid%1000)
        g=r['gate']; out[str(pid)]['modes'][mode]={"cost":g['cost'],"delta":g['delta'],"bp":g['bp_mismatch'],"extra":g['extra_pairs'],"viol":g['violations'],"margin":g.get('margin'),"exact":r['exact'],"evals":r['evals'],"seq":r['best_seq']}
        print(pid,a['title'][:24],mode,g['cost'],'exact',r['exact'],flush=True)
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"ablation.json"),"w"),indent=1)
