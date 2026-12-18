#!/usr/bin/env python3
"""Equal-budget: baseline vs crossover_ga vs rival_target on
6 short never-attacked Hard targets + Tesla + Depth (closest).
Plus Tesla longer(4x) vs 4 restarts(1x) with GA."""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import outside_box as ob

BUDGET = float(os.environ.get('BUDGET_S', '15'))


def job(args):
    target, variant = args
    if variant == 'baseline':
        r = ob.run_baseline_fresh(target, BUDGET)
    elif variant == 'crossover_ga':
        r = ob.run_ga(target, BUDGET)
    else:
        r = ob.run_rival(target, BUDGET)
    print(variant, r['title'], r['len'], 'cost', r['cost'],
          'floor', r['floor_cost'], 'delta', r['delta'],
          'margin', r['margin'], 'exact', r['unique_exact'],
          'evals', r['evals'], flush=True)
    return r


def long_job(args):
    target, mode, seed = args
    if mode == 'longer4x':
        r = ob.run_ga(target, BUDGET * 4, seed=seed)
        r['variant'] = 'ga_longer4x'
    else:
        r = ob.run_ga(target, BUDGET, seed=seed)
        r['variant'] = 'ga_restart1x'
    print(r['variant'], seed, r['title'], 'cost', r['cost'],
          'delta', r['delta'], 'margin', r['margin'],
          'exact', r['unique_exact'], flush=True)
    return r


if __name__ == '__main__':
    closest = json.load(open(os.path.join(
        HERE, '..', 'combined-v2-20261218', 'targets.json')))
    tesla = [t for t in closest if t['title'].startswith('Tesla')][0]
    depth = [t for t in closest if t['title'] == 'Depth'][0]
    shorts = ob.short_targets()
    print('short targets:', [(t['title'], t['len']) for t in shorts])
    targets = shorts + [tesla, depth]
    jobs = [(t, v) for t in targets
            for v in ('baseline', 'crossover_ga', 'rival_target')]
    print(f'jobs={len(jobs)} budget_s={BUDGET} equal')
    with Pool(4) as p:
        results = p.map(job, jobs)
    long_jobs = [(tesla, 'longer4x', 20261218)] + \
        [(tesla, 'restart', 20261218 + i) for i in range(4)]
    with Pool(4) as p:
        long_results = p.map(long_job, long_jobs)
    json.dump({'main': results, 'longer_vs_restart': long_results},
              open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    allr = results + long_results
    print('UNIQUE-EXACT', [(r['title'], r['variant'], r['margin'])
                           for r in allr if r['unique_exact']])
    print('TOTAL-EVALS', sum(r['evals'] for r in allr))
