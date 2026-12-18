#!/usr/bin/env python3
"""Closest-Hard equal-budget experiment: rsi_weaver (weights learned
from real historical rows) vs fixed combined_v2 vs baseline.
History rows are read from sibling sandbox results (observed only);
learned weights saved to learned_weights.json before the run."""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'combined-v2-20261218'))
from rsi_weaver import LaneWeights, run_weaver, load_targets
import combined_v2

BUDGET = float(os.environ.get('BUDGET_S', '15'))
HISTORY_FILES = [
    '../alignment-diversity-20261218/results.json',
    '../real-top2-combined-20261218/results.json',
    '../combined-v2-20261218/results.json',
    '../chaos-rsi-20261218/results.json',
    '../woven-solver-20261218/results.json',
]

def learned_weights():
    w = LaneWeights(); total = 0
    for rel in HISTORY_FILES:
        path = os.path.join(HERE, rel)
        if not os.path.exists(path):
            continue
        data = json.load(open(path))
        rows = data['results'] if isinstance(data, dict) else data
        total += w.learn_from_rows(rows)
    # Higgs ablation rows (on/off/shuffled all tied): higgs tied x4.
    abl = os.path.join(HERE, '..', 'higgs-rsi-20261218', 'ablation.json')
    if os.path.exists(abl):
        rows = []
        for tid, spec in json.load(open(abl)).items():
            m = spec['modes']['on']
            rows.append({'variant': 'higgs', 'cost': m['cost'],
                         'floor_cost': spec['floor_cost'],
                         'evals': m['evals']})
        total += w.learn_from_rows(rows)
    json.dump({'history_rows_learned': total,
               'analogy_weight': w.analogy_weight,
               'weights': w.snapshot()},
              open(os.path.join(HERE, 'learned_weights.json'), 'w'),
              indent=1)
    print(f'history rows learned={total} analogy_weight='
          f'{w.analogy_weight}', flush=True)
    for lane, s in w.snapshot().items():
        print(f"  {lane:12s} mean={s['mean']} imp={s['improved']} "
              f"tied={s['tied']} worse={s['worse']}", flush=True)
    return w

def job(args):
    target, variant, weights = args
    if variant == 'rsi_weaver':
        r = run_weaver(target, budget_s=BUDGET, seed=20261218,
                       weights=weights)
    else:
        r = combined_v2.run_variant(target, variant, budget_s=BUDGET,
                                    seed=20261218)
    print(r['variant'], r['title'], 'cost', r['cost'], 'floor',
          r['floor_cost'], 'delta', r['delta'], 'bp', r['bp'],
          'extra', r['extra'], 'margin', r['margin'],
          'unique_exact', r['unique_exact'], 'evals', r['evals'],
          'kicks', r.get('kicks'), flush=True)
    return r

if __name__ == '__main__':
    w = learned_weights()
    targets = load_targets()
    jobs = [(t, v, w) for t in targets
            for v in ('baseline', 'combined_v2', 'rsi_weaver')]
    print(f'jobs={len(jobs)} budget_s={BUDGET} equal per variant/target')
    with Pool(4) as pool:
        results = pool.map(job, jobs)
    json.dump(results, open(os.path.join(HERE, 'results.json'), 'w'),
              indent=1)
    exact = [r for r in results if r['unique_exact']]
    beat = [r for r in results if r['cost'] < r['floor_cost'] - 1e-9]
    print('UNIQUE-EXACT', [(r['title'], r['variant'], r['margin'])
                           for r in exact])
    print('BEAT-FLOOR', [(r['title'], r['variant'], r['cost'],
                          r['floor_cost']) for r in beat])
    print('TOTAL-EVALS', sum(r['evals'] for r in results))
