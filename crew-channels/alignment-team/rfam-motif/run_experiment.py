#!/usr/bin/env python3
"""Equal-budget closest-Hard experiment: baseline vs rfam_graft vs
shuffled_motif control. BUDGET_S per variant/target."""
import json, os
from multiprocessing import Pool
from rfam_motif import VARIANTS, load_bank, load_targets, run_variant

BUDGET = float(os.environ.get('BUDGET_S', '20'))


def job(args):
    t, v = args
    r = run_variant(t, v, budget_s=BUDGET)
    print(r['title'], v, 'cost', r['cost'], 'floor', r['floor_cost'],
          'delta', r['delta'], 'margin', r['margin'],
          'exact', r['unique_exact'], 'evals', r['evals'], flush=True)
    return r


if __name__ == '__main__':
    bank, seeds = load_bank()
    print('families', [(s['family_accession'], s['family_id'])
                       for s in seeds])
    print('motif bank', {ln: len(v) for ln, v in sorted(bank.items())})
    targets = load_targets()
    jobs = [(t, v) for t in targets for v in VARIANTS]
    with Pool(4) as pool:
        results = pool.map(job, jobs)
    json.dump(results, open('results.json', 'w'), indent=1)
    beats = [r for r in results if r['cost'] < r['floor_cost']]
    exact = [r for r in results if r['unique_exact']]
    print('runs', len(results), 'floor beats', len(beats),
          'unique exact', len(exact))
