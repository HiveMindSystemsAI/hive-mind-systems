#!/usr/bin/env python3
"""Equal-budget closest-Hard test: baseline vs solved-prior vs shuffled.
Results file contains NO sequences/structures."""
import json, os, random
from multiprocessing import Pool
from solved_prior import (Ctx, ExactEval, SolvedPrior, anneal,
                          load_solved_home)

BUDGET = 15.0
WEIGHT = 0.03
ROOT = os.path.dirname(os.path.abspath(__file__))


def load_targets():
    targets = json.load(open(os.path.expanduser(
        '~/workspace/sandbox/counterexample-beam-20261218/targets.json')))
    audit = {a['id']: a for a in json.load(open(os.path.expanduser(
        '~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json')))}
    beg = dict(audit[4761116])
    # FINDING: audit prior seq (cost 0.5 tie) violates 37 locks --
    # invalid floor. Use lock-valid anneal best (cost 63.4) as floor.
    anneal_rows = json.load(open(os.path.expanduser(
        '~/workspace/sandbox/beg-to-differ-20261218/anneal.json')))
    best_beg = min(anneal_rows, key=lambda r: r['cost'])
    beg['floor_cost'] = best_beg['cost']
    beg['floor_seq'] = best_beg['seq']
    beg['invalid_prior_lock_viol'] = 37
    return [beg] + targets


def run_one(args):
    target, variant = args
    solved = load_solved_home()
    prior = SolvedPrior()
    for x in solved:
        prior.add(x['seq'], x['struct'])
    if variant == 'shuffled':
        prior = prior.shuffled()
    weight = 0.0 if variant == 'baseline' else WEIGHT
    ctx = Ctx(target)
    ev = ExactEval(ctx)
    floor_g = ev.evaluate(ctx.enforce(target['floor_seq']))
    rng = random.Random(hash((target['id'], variant)) & 0xffffffff)
    best_seq, best, evals = anneal(ctx, ev, target['floor_seq'],
                                   prior, weight, BUDGET, rng)
    with open(os.path.join(ROOT, 'candidates_home.json'), 'a') as fh:
        fh.write(json.dumps({'title': target['title'],
                             'variant': variant, 'seq': best_seq,
                             'cost': best['cost']}) + '\n')
    return {
        'title': target['title'], 'id': target['id'],
        'variant': variant, 'budget_s': BUDGET, 'weight': weight,
        'floor_cost': target['floor_cost'],
        'floor_recomputed_cost': floor_g['cost'],
        'best_cost': best['cost'], 'delta': best['delta'],
        'bp': best['bp'], 'extra': best['extra'], 'viol': best['viol'],
        'lock_viol': best['lock_viol'], 'margin': best['margin'],
        'unique_exact': best['unique_exact'], 'evals': evals,
        'prior_gain_best': round(prior.gain(best_seq, ctx.struct), 2),
        'prior_gain_floor': round(
            prior.gain(ctx.enforce(target['floor_seq']), ctx.struct), 2),
        'beats_floor': best['cost'] < target['floor_cost'] - 1e-9,
        'submit': False,
    }


if __name__ == '__main__':
    solved = load_solved_home()
    train = [x for x in solved if int(x['id']) % 5 != 0]
    test = [x for x in solved if int(x['id']) % 5 == 0]
    pr = SolvedPrior()
    for x in train:
        pr.add(x['seq'], x['struct'])
    sh = pr.shuffled()
    nt = sum(len(x['seq']) for x in test)
    holdout = {
        'n_train': len(train), 'n_test': len(test),
        'prior_gain_per_nt': round(
            sum(pr.gain(x['seq'], x['struct']) for x in test) / nt, 4),
        'shuffled_gain_per_nt': round(
            sum(sh.gain(x['seq'], x['struct']) for x in test) / nt, 4),
        'uniform_gain_per_nt': 0.0,
    }
    targets = load_targets()
    jobs = [(t, v) for t in targets
            for v in ('baseline', 'prior', 'shuffled')]
    with Pool(5) as pool:
        rows = pool.map(run_one, jobs)
    out = {'holdout': holdout, 'rows': rows,
           'any_beat': any(r['beats_floor'] for r in rows),
           'any_unique_exact': any(r['unique_exact'] for r in rows)}
    json.dump(out, open(os.path.join(ROOT, 'results.json'), 'w'), indent=1)
    print(json.dumps(holdout))
    for r in rows:
        print(r['title'][:28], r['variant'], 'floor', r['floor_cost'],
              'best', r['best_cost'], 'exact', r['unique_exact'],
              'evals', r['evals'], 'gain', r['prior_gain_floor'],
              '->', r['prior_gain_best'])
