#!/usr/bin/env python3
"""Equal-budget closest-Hard experiment: baseline vs combined_v2
vs combined_v2_noed (ED ablation). BUDGET_S per variant/target."""
import json, os
from multiprocessing import Pool
from combined_v2 import VARIANTS, load_targets, run_variant

BUDGET = float(os.environ.get('BUDGET_S', '20'))


def job(args):
    t, v = args
    r = run_variant(t, v, budget_s=BUDGET)
    print(r['title'], v, 'cost', r['cost'], 'floor', r['floor_cost'],
          'delta', r['delta'], 'margin', r['margin'], 'ed', r['ed'],
          'exact', r['unique_exact'], 'evals', r['evals'], flush=True)
    return r


if __name__ == '__main__':
    targets = load_targets()
    jobs = [(t, v) for t in targets for v in VARIANTS]
    with Pool(4) as pool:
        results = pool.map(job, jobs)
    json.dump(results, open('results.json', 'w'), indent=1)
    beats = [r for r in results if r['cost'] < r['floor_cost']]
    exact = [r for r in results if r['unique_exact']]
    print('runs', len(results), 'floor beats', len(beats),
          'unique exact', len(exact))
