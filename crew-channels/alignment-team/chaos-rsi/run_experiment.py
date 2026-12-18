import json, os, random, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from solve_laneC import LockCtx, Evaluator, mutate
from solve_phase2 import targeted_mutate
from chaos_rsi import LogisticMap, AntiStuck, chaos_kick, basin_hop_accept, exact_gate, lyapunov_estimate
OUT = os.path.dirname(os.path.abspath(__file__))
audit = {a['id']: a for a in json.load(open(os.path.expanduser(
    "~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json")))}
floors = json.load(open(os.path.expanduser(
    "~/workspace/sandbox/eterna-cycle-20261218-0414/results.json")))
CLOSEST = ["Tesla's Bag o' Tricks-", "Depth", "Basic Boosting", "Malcolm's 925th mod"]
BUDGET = 25.0  # seconds per lane per target, equal

def job(args):
    f, lane = args
    cand = dict(audit.get(f['id'], f)); ctx = LockCtx(cand); ev = Evaluator(ctx)
    rng = random.Random(518000 + f['id'] % 10000)
    chaos = LogisticMap(seed=518000 + f['id'] % 10000)
    stuck = AntiStuck(k=3)
    cur = f['seq']; curJ = ev.gate(cur)['cost']; best, bestJ = cur, curJ
    evals = 1; kicks = 0; t0 = time.time(); since_check = 0
    while time.time() - t0 < BUDGET:
        cand_s = targeted_mutate(rng, cur, ctx, ev) if rng.random() < 0.6 \
            else mutate(rng, cur, ctx, rng.choices([1,2,3], weights=[65,20,10])[0])
        j = ev.gate(cand_s)['cost']; evals += 1; since_check += 1
        if j <= curJ or rng.random() < 2.718 ** (-(j - curJ) / 0.3):
            cur, curJ = cand_s, j
            if j < bestJ: best, bestJ = cand_s, j
        if lane == 'chaos' and since_check >= 150:
            since_check = 0
            if stuck.observe(bestJ):
                kicked = chaos_kick(best, ctx, chaos, stuck.amplitude)
                kj = ev.gate(kicked)['cost']; evals += 1; kicks += 1
                if basin_hop_accept(kj - curJ, chaos):
                    cur, curJ = kicked, kj
                    if kj < bestJ: best, bestJ = kicked, kj
                stuck.stuck = 0  # re-arm after kick
    g = ev.gate(best, want_margin=True)
    return dict(id=f['id'], title=f['title'], lane=lane, len=f['len'],
                floor_cost=f['cost'], seq=best, cost=g['cost'], delta=g['delta'],
                bp=g['bp_mismatch'], extra=g['extra_pairs'], viol=g['violations'],
                lock_viol=g['lock_violations'], margin=g.get('margin'),
                unique_exact=exact_gate(g), evals=evals, kicks=kicks,
                beat_floor=g['cost'] < f['cost'], submit=False)

if __name__ == "__main__":
    targets = [f for f in floors if f['title'] in CLOSEST]
    jobs = [(f, lane) for f in targets for lane in ('baseline', 'chaos')]
    with Pool(8) as p: res = p.map(job, jobs)
    out = dict(lyapunov=lyapunov_estimate(), budget_s_per_lane=BUDGET, results=res)
    json.dump(out, open(f"{OUT}/results.json", "w"), indent=1)
    for r in res:
        print(r['title'][:22], r['lane'], "floor", r['floor_cost'], "cost", r['cost'],
              "delta", r['delta'], "margin", r['margin'], "exact", r['unique_exact'],
              "evals", r['evals'], "kicks", r['kicks'], "beat", r['beat_floor'])
