#!/usr/bin/env python3
"""Riemann lane vs uniform control, equal time budget, Hard floors seeded.
Sandbox only, NOTHING submitted. Gate absolute Turner1999 dangles=1.
Run: ~/workspace/sandbox/venv-rna/bin/python run_eterna_ab.py [budget_s]"""
import json, math, os, random, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rsi_global.riemann import position_weights, temperature, prime_stride_positions, RepulsionArchive, critical_balance
LANEC = os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC")
sys.path.insert(0, LANEC)
from solve_laneC import LockCtx, Evaluator

audit = {a['id']: a for a in json.load(open(f"{LANEC}/audit_raw.json"))}
floors = {f['id']: f for f in json.load(open(os.path.expanduser(
    "~/workspace/sandbox/eterna-cycle-20261217-2021/candidates.json")))['floors']}
TARGETS = [6256231, 6262199, 7223722, 6503087, 7080667, 7995534, 6338461]

def cand(pid):
    a = audit[pid]
    return {k: a[k] for k in ('id','title','len','iso','constraints','locks','beginseq','lock_x','lock_frac')} | {'struct': a['struct']}

def J(g):
    base = max(0.0, g['delta']) + 3*g['bp_mismatch'] + g['extra_pairs'] + 8*g['violations'] + 100*g['lock_violations']
    if g['exact']:
        base -= 2.0 * max(0.0, g.get('margin') or 0.0)
    return base

def anneal(args):
    pid, lane, budget, seed = args[:4]
    perturb = args[4] if len(args)>4 else 0.0
    rng = random.Random(seed)
    ctx = LockCtx(cand(pid)); ev = Evaluator(ctx)
    pairs = [(i,j) for i,j in ctx.p.items() if i < j]
    unpaired = [i for i in range(len(ctx.target)) if i not in ctx.p and i not in ctx.locked]
    weights = position_weights(len(ctx.target), rng) if lane == 'riemann' else [1.0]*len(ctx.target)
    pair_w = [weights[i] + weights[j] for i,j in pairs]
    archive = RepulsionArchive(capacity=32)
    def set_pair(s, i, j):
        opts = [o for o in ctx.allowed(i,j) if o != (s[i], s[j])]
        if opts:
            a,b = rng.choice(opts); s[i], s[j] = a, b; return True
        return False
    start = list(floors[pid]['seq'])
    if perturb:
        prng = random.Random(424242 + pid)  # same perturbed start both lanes
        for i,j in pairs:
            if prng.random() < perturb:
                opts = ctx.allowed(i,j)
                if opts: start[i], start[j] = prng.choice(opts)
    cur = ctx.enforce(''.join(start)); cg = ev.gate(cur, True); cJ = J(cg)
    best, bestg, bestJ = cur, cg, cJ
    archive.offer(cur, cJ)
    t0 = time.time(); evals = 0; step = 0
    while time.time() - t0 < budget:
        step += 1
        frac = (time.time() - t0) / budget
        temp = temperature(step) if lane == 'riemann' else 0.6*(1-frac)+0.02
        s = list(cur); u = rng.random()
        if lane == 'riemann' and u < 0.30:
            # prime-stride correlated: mutate pairs touching stride positions
            pos = set(prime_stride_positions(rng.randrange(len(ctx.target)), len(ctx.target), rng))
            hit = [(i,j) for i,j in pairs if i in pos or j in pos]
            for i,j in rng.sample(hit, min(len(hit), rng.choice([2,3,4]))) if hit else []:
                set_pair(s, i, j)
        else:
            for _ in range(rng.choice([1,1,1,2,2,3])):
                if rng.random() < 0.75 and pairs:
                    i,j = rng.choices(pairs, weights=pair_w)[0]; set_pair(s,i,j)
                elif unpaired:
                    i = rng.choice(unpaired); s[i] = rng.choice('ACGU')
        s = ctx.enforce(''.join(s))
        if s == cur: continue
        g = ev.gate(s, True); evals += 1; j = J(g)
        if lane == 'riemann':
            bal = critical_balance({'GC': g['gc_pairs'], 'GU': g['gu_pairs'], 'AU': g['au_pairs']})
            j -= 0.05 * bal  # small regularizer; gate/violations still dominate
        if g.get('unique_exact'):
            best, bestg, bestJ = s, g, j; break
        if j <= cJ or rng.random() < math.exp(-(j-cJ)/max(temp,1e-6)):
            cur, cg, cJ = s, g, j
        if j < bestJ:
            best, bestg, bestJ = s, g, j; archive.offer(s, j)
        if evals % 200 == 0 and not cg['exact'] and rng.random() < 0.5:
            cur, cg, cJ = best, bestg, bestJ
    return dict(id=pid, title=audit[pid]['title'], lane=lane, budget_s=budget,
                evals=evals, seq=best, delta=bestg['delta'], bp=bestg['bp_mismatch'],
                extra=bestg['extra_pairs'], viol=bestg['violations'],
                lockviol=bestg['lock_violations'], margin=bestg.get('margin'),
                cost=bestg['cost'], unique_exact=bool(bestg.get('unique_exact')),
                archive_diversity=round(archive.diversity(),4),
                prior_delta=floors[pid]['delta'], prior_cost=floors[pid]['cost'])

if __name__ == '__main__':
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 15
    perturb = float(sys.argv[2]) if len(sys.argv)>2 else 0.0
    jobs = [(pid, lane, budget, 20261217 + pid % 100000 + (0 if lane=='riemann' else 777), perturb)
            for pid in TARGETS for lane in ('riemann','uniform')]
    with Pool(4) as pool:
        results = pool.map(anneal, jobs)
    for r in sorted(results, key=lambda z:(z['id'], z['lane'])):
        print(r['id'], r['title'][:28], r['lane'], 'delta', r['delta'], 'bp', r['bp'],
              'extra', r['extra'], 'cost', r['cost'], 'prior_cost', r['prior_cost'],
              'margin', r['margin'], 'unique_exact', r['unique_exact'], 'evals', r['evals'], flush=True)
    wins = {'riemann':0,'uniform':0,'tie':0}
    for pid in TARGETS:
        a = next(r for r in results if r['id']==pid and r['lane']=='riemann')
        b = next(r for r in results if r['id']==pid and r['lane']=='uniform')
        wins['riemann' if a['cost']<b['cost'] else 'uniform' if b['cost']<a['cost'] else 'tie'] += 1
    print('AB_WINS_BY_COST', wins)
    print('UNIQUE_EXACT', [(r['id'],r['lane'],r['margin']) for r in results if r['unique_exact']])
    json.dump({'budget_s_per_lane_target': budget, 'perturb': perturb, 'wins_by_cost': wins,
               'results': results, 'submitted': False,
               'gate': 'Turner1999 dangles=1 delta0 bp0 extra0 viol0 lockviol0 unique margin>0 run<N strict locks first'},
              open(f"{HERE}/out/eterna_ab.json" if not perturb else f"{HERE}/out/eterna_ab_perturbed.json","w"), indent=1)
