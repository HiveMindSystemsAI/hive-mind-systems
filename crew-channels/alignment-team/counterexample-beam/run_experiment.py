#!/usr/bin/env python3
"""Equal-budget closest-Hard ablation: baseline / counterexample /
beam / beam+counterexample x 4 closest targets. Floors are costs,
lower better; beat iff cost < floor_cost."""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from counterexample_beam import load_targets, run_variant, VARIANTS

BUDGET = float(os.environ.get('BUDGET_S', '15'))


def job(args):
    target, variant = args
    r = run_variant(target, variant, budget_s=BUDGET, seed=20261218)
    print(r['variant'], r['title'], 'cost', r['cost'], 'floor',
          r['floor_cost'], 'beats_floor', r['beats_floor'],
          'delta', r['delta'], 'bp', r['bp'], 'extra', r['extra'],
          'margin', r['margin'], 'unique_exact', r['unique_exact'],
          'evals', r['evals'], 'gens', r['generations'], flush=True)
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
    print('UNIQUE-EXACT', [(r['title'], r['variant'], r['margin'])
                            for r in results if r['unique_exact']])
    print('BEAT-FLOOR', [(r['title'], r['variant'], r['cost'],
                           r['floor_cost']) for r in results
                          if r['beats_floor']])
    print('TOTAL-EVALS', sum(r['evals'] for r in results))
