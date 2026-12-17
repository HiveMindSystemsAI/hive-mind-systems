#!/usr/bin/env python3
"""Merged run: allocator plan + pair-aware botany lane (ViennaRNA exact eval)
on Hard floors, seeded from 12:21 cycle. Nothing submitted."""
import json, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ViennaRNA
from rsi_global.orchestrator import LaneAllocator, pair_aware_graft, exact_gate, plan

ViennaRNA.params_load_RNA_Turner1999()
md = ViennaRNA.md(); md.temperature = 37.0; md.dangles = 1
LANEC = os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC")
audit = {a['id']: a for a in json.load(open(f"{LANEC}/audit_raw.json"))}
cycle = {r['id']: r for r in json.load(open(os.path.expanduser(
    "~/workspace/sandbox/eterna-cycle-20261217-1221/results.json")))}
TARGETS = [6256231, 6262199, 7223722, 6503087, 7080667, 7995534, 4761309]

def evaluate(seq, struct):
    fc = ViennaRNA.fold_compound(seq, md)
    te = fc.eval_structure(struct); s, ne = fc.mfe()
    bp = sum(1 for a, b in zip(s, struct) if (a == '(') != (b == '(') or (a == ')') != (b == ')')) // 2
    return dict(delta=round(te - ne, 2), bp_mismatch=bp, mfe_struct=s)

def run_target(pid, seconds, seed):
    a = audit[pid]; struct, locks = a['struct'], a['locks']
    rng = random.Random(seed)
    cur = cycle[pid]['seq'] if pid in cycle else a['beginseq']
    best = cur; br = evaluate(cur, struct)
    best_cost = br['delta'] + 3 * br['bp_mismatch']; best_r = br
    evals = 1; t0 = time.time()
    while time.time() - t0 < seconds:
        cand = pair_aware_graft(best if rng.random() < 0.7 else cur, struct, rng, locks)
        r = evaluate(cand, struct); evals += 1
        cost = r['delta'] + 3 * r['bp_mismatch']
        if cost < best_cost: best, best_cost, best_r = cand, cost, r
        if rng.random() < 0.05: cur = cand  # chaos wildcard hop
    return dict(id=pid, title=a['title'], seq=best, cost=round(best_cost, 2),
                delta=best_r['delta'], bp=best_r['bp_mismatch'], evals=evals,
                prior_cost=cycle[pid]['cost'] if pid in cycle else None,
                improved=bool(pid in cycle and best_cost < cycle[pid]['cost']))

if __name__ == "__main__":
    p = plan(900); print("ALLOC", p['alloc'], "scores", p['scores'], flush=True)
    budget = 25  # seconds/target pair-aware lane this cycle
    results = []
    for pid in TARGETS:
        r = run_target(pid, budget, 1417000 + pid % 100000)
        print(r['id'], r['title'][:28], 'delta', r['delta'], 'bp', r['bp'],
              'cost', r['cost'], 'prior', r['prior_cost'], 'improved', r['improved'],
              'evals', r['evals'], flush=True)
        results.append(r)
    out = dict(plan=p, lane="botany_pair_aware", budget_s_per_target=budget,
               results=results, exact_candidates=[],
               note="ranking eval only; any delta0/bp0 must re-verify via laneC Turner1999 gate before paste",
               ray_gate_approved=False, submit=False)
    json.dump(out, open("out/merge_round.json", "w"), indent=1)
    print("DONE improved:", [r['id'] for r in results if r['improved']])
