#!/usr/bin/env python3
"""Equal longer budget (60s default, 4x outside-box 15s):
hybrid_ga vs plain_ga vs baseline anneal on the 4 closest
Hard targets (Depth 2.2, Basic 2.7, Tesla 3.0 tie, Malcolm
3.16 GC-cap-3). Exact Turner1999 dangles=1 gate, ties fail,
candidate-only submit=False."""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hybrid_ga as hg
import combined_v2 as cv

BUDGET = float(os.environ.get('BUDGET_S', '60'))


def job(args):
    target, variant = args
    if variant == 'hybrid_ga':
        r = hg.run_hybrid(target, BUDGET)
    elif variant == 'plain_ga':
        r = hg.run_plain_ga(target, BUDGET)
    else:
        r = cv.run_variant(target, 'baseline', budget_s=BUDGET)
        r['len'] = target['len']
        r.setdefault('reverified', None)
    print(variant, r['title'], 'cost', r['cost'],
          'floor', r['floor_cost'], 'delta', r['delta'],
          'margin', r['margin'], 'exact', r['unique_exact'],
          'reverified', r.get('reverified'),
          'evals', r['evals'], flush=True)
    return r


if __name__ == '__main__':
    targets = hg.load_targets()
    print('targets:', [(t['title'], t['floor_cost'])
                        for t in targets])
    jobs = [(t, v) for t in targets
            for v in ('hybrid_ga', 'plain_ga', 'baseline')]
    print(f'jobs={len(jobs)} budget_s={BUDGET} equal')
    with Pool(4) as p:
        results = p.map(job, jobs)
    json.dump({'budget_s': BUDGET, 'results': results},
              open(os.path.join(HERE, 'results.json'), 'w'),
              indent=1)
    beats = [(r['title'], r['variant'], r['cost'],
              r['floor_cost']) for r in results
             if r['floor_cost'] is not None
             and r['cost'] < r['floor_cost']]
    print('FLOOR-BEATS', beats)
    print('UNIQUE-EXACT', [(r['title'], r['variant'],
                             r['margin'], r.get('reverified'))
                            for r in results
                            if r['unique_exact']])
    print('TOTAL-EVALS', sum(r['evals'] for r in results))
