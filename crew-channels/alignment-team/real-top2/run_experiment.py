#!/usr/bin/env python3
"""Equal-budget closest-Hard experiment: 5 variants x 4 targets."""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from real_top2 import load_targets, run_variant, VARIANTS

BUDGET = float(os.environ.get('BUDGET_S', '20'))

def job(args):
    target, variant = args
    r = run_variant(target, variant, budget_s=BUDGET, seed=20261218)
    print(r['variant'], r['title'], 'cost', r['cost'], 'floor',
          r['floor_cost'], 'delta', r['delta'], 'bp', r['bp'],
          'extra', r['extra'], 'margin', r['margin'],
          'unique_exact', r['unique_exact'], 'evals', r['evals'],
          flush=True)
    return r

if __name__ == '__main__':
    targets = load_targets()
    jobs = [(t, v) for t in targets for v in VARIANTS]
    print(f'jobs={len(jobs)} budget_s={BUDGET} equal per variant/target')
    with Pool(4) as pool:
        results = pool.map(job, jobs)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       'results.json')
    json.dump(results, open(out, 'w'), indent=1)
    exact = [r for r in results if r['unique_exact']]
    beat = [r for r in results if r['cost'] < r['floor_cost'] - 1e-9]
    print('UNIQUE-EXACT', [(r['title'], r['variant'], r['margin'])
                           for r in exact])
    print('BEAT-FLOOR', [(r['title'], r['variant'], r['cost'],
                          r['floor_cost']) for r in beat])
    print('TOTAL-EVALS', sum(r['evals'] for r in results))
