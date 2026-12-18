import json,os,random,sys,time
from multiprocessing import Pool
sys.path.insert(0,os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC"))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from solve_laneC import LockCtx, Evaluator, mutate
from solve_phase2 import targeted_mutate
from woven_solver import PLAYGROUND,LANE_WEIGHT,graft_motif,woven_bonus,exact_gate
OUT=os.path.dirname(os.path.abspath(__file__))
audit={a['id']:a for a in json.load(open(os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json")))}
floors=json.load(open(os.path.expanduser("~/workspace/sandbox/eterna-cycle-20261218-0414/results.json")))
def job(f):
    cand=dict(audit.get(f['id'],f)); ctx=LockCtx(cand); ev=Evaluator(ctx); rng=random.Random(418000+f['id']%10000)
    budget=25 if f['len']<100 else 12; t0=time.time(); evals=0
    starts=[f['seq']]
    for lane,motif in PLAYGROUND.items():
        for _ in range(3): starts.append(graft_motif(f['seq'],f['struct'],motif,rng))
    def score(s):
        nonlocal evals; evals+=1
        return ev.gate(s)['cost']-woven_bonus(s,f['struct'])
    pool=sorted(starts,key=score)[:6]; best=min(pool,key=lambda s:ev.gate(s)['cost'])
    while time.time()-t0<budget:
        cur=rng.choice(pool); curJ=score(cur)
        for _ in range(30):
            if time.time()-t0>=budget: break
            cand_s=targeted_mutate(rng,cur,ctx,ev) if rng.random()<0.6 else mutate(rng,cur,ctx,rng.choices([1,2,3],weights=[65,20,10])[0])
            j=score(cand_s)
            if j<=curJ or rng.random()<2.718**(-(j-curJ)/0.3):
                cur,curJ=cand_s,j
                if ev.gate(cur)['cost']<ev.gate(best)['cost']: best=cur
        pool=sorted(set(pool+[cur,best]),key=score)[:6]
    g=ev.gate(best,want_margin=True)
    return dict(id=f['id'],title=f['title'],len=f['len'],floor_cost=f['cost'],floor_delta=f['delta'],
      seq=best,cost=g['cost'],delta=g['delta'],bp=g['bp_mismatch'],extra=g['extra_pairs'],
      viol=g['violations'],lock_viol=g['lock_violations'],margin=g.get('margin'),
      unique_exact=exact_gate(g),evals=evals,beat_floor=g['cost']<f['cost'])
if __name__=="__main__":
    with Pool(4) as p: res=p.map(job,floors)
    json.dump(res,open(f"{OUT}/results.json","w"),indent=1)
    for r in res: print(r['title'],r['len'],"floor",r['floor_cost'],"woven",r['cost'],"delta",r['delta'],"margin",r['margin'],"exact",r['unique_exact'],"evals",r['evals'])
