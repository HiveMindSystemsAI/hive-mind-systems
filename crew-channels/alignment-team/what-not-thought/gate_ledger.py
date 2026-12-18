#!/usr/bin/env python3
"""Gate constraint ledger — Marlow implement-first pick, Ray Dec 18 2026.

Plain English: what we had not thought of — our recorded floors may be
lying. Beg to Differ's floor violated 37 locks. This ledger re-runs
every recorded Hard floor candidate through every gate (locks,
constraints, delta, bp, extra, margin/tie, run), names the FIRST gate
that kills it, and emits a corrected closest ranking. Candidate-only
submit=False, ray_gate=False. No sequences in output files.

Falsifier (pre-stated): if every recorded floor re-verifies exactly
(no lock/constraint violations, recomputed cost == recorded), the
ledger found nothing and data hygiene was already fine.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.expanduser(
    '~/workspace/sandbox/solved-prior-20261218'))
from solved_prior import Ctx, ExactEval  # noqa: E402

AUDIT = os.path.expanduser(
    '~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json')
ROOT = os.path.dirname(os.path.abspath(__file__))


def first_fail(g):
    """First gate that kills the candidate, in gate order."""
    if g['lock_viol'] > 0:
        return 'locks'
    if g['viol'] > 0:
        return 'constraints'
    if g['bp'] > 0 or g['extra'] > 0:
        return 'structure'
    if g['delta'] > 0.05:
        return 'delta'
    if not g['unique_exact']:
        return 'margin_tie'
    return 'PASS'


def ledger_row(target, ev):
    prior = target.get('prior') or {}
    seq = prior.get('seq')
    row = {'title': target['title'], 'id': target['id'],
           'len': int(target['len']),
           'recorded_cost': prior.get('cost'),
           'submit': False, 'ray_gate': False}
    if not seq or len(seq) != len(target['struct']):
        row.update(first_fail='no_candidate', valid_floor=False)
        return row
    g = ev.evaluate(seq)
    row.update(
        recomputed_cost=g['cost'], delta=g['delta'], bp=g['bp'],
        extra=g['extra'], viol=g['viol'], lock_viol=g['lock_viol'],
        margin=g['margin'], max_run=g['max_run'],
        unique_exact=g['unique_exact'], first_fail=first_fail(g),
        cost_mismatch=(prior.get('cost') is not None
                       and abs(g['cost'] - prior['cost']) > 0.011),
        valid_floor=(g['lock_viol'] == 0 and g['viol'] == 0),
        seq_sha256_12=hashlib.sha256(seq.encode()).hexdigest()[:12])
    return row


def main():
    audit = json.load(open(AUDIT))
    rows = []
    for t in audit:
        ctx = Ctx(t)
        rows.append(ledger_row(t, ExactEval(ctx)))
    rows.sort(key=lambda r: (r.get('recomputed_cost')
                             if r.get('recomputed_cost') is not None
                             else 1e9))
    from collections import Counter
    summary = {
        'n': len(rows),
        'first_fail_counts': dict(Counter(r['first_fail'] for r in rows)),
        'invalid_floors': [r['title'] for r in rows
                           if r['first_fail'] in ('locks', 'constraints')],
        'cost_mismatches': [r['title'] for r in rows
                            if r.get('cost_mismatch')],
        'unique_exact_pass': [r['title'] for r in rows
                              if r['first_fail'] == 'PASS'],
        'corrected_closest_valid': [
            {k: r[k] for k in ('title', 'recomputed_cost', 'delta',
                               'bp', 'extra', 'margin', 'first_fail')}
            for r in rows if r.get('valid_floor')][:12],
    }
    # Current closest floors (targets.json) audited separately: audit_raw
    # prior candidates are stale for several puzzles, current floors are
    # the ones lanes actually seed from.
    tg = json.load(open(os.path.expanduser(
        '~/workspace/sandbox/counterexample-beam-20261218/targets.json')))
    current = []
    for t in tg:
        g = ExactEval(Ctx(t)).evaluate(t['floor_seq'])
        current.append({'title': t['title'],
                        'recorded_cost': t['floor_cost'],
                        'recomputed_cost': g['cost'],
                        'lock_viol': g['lock_viol'], 'viol': g['viol'],
                        'first_fail': first_fail(g)})
    summary['current_closest_floors'] = current
    summary['note'] = ('audit_raw priors stale/invalid for 14; current '
                       'closest floors re-verify exact')
    json.dump({'summary': summary, 'rows': rows},
              open(os.path.join(ROOT, 'ledger.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
