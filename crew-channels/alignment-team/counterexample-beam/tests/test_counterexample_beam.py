import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from counterexample_beam import (Ctx, ExactEval, beats_floor,
                                 counterexample_positions, hamming,
                                 load_targets, repair_candidates,
                                 run_variant, select_beam)


def test_floors_are_costs_lower_better():
    # corrected gate interpretation: beat = strictly lower cost
    assert beats_floor({'cost': 2.1}, 2.2)
    assert not beats_floor({'cost': 2.2}, 2.2)   # tie with floor: no
    assert not beats_floor({'cost': 3.0}, 2.2)   # higher cost: worse


def test_floor_reproduces_and_tie_fails():
    for t in load_targets():
        g = ExactEval(Ctx(t)).evaluate(t['floor_seq'], want_rival=True)
        assert abs(g['cost'] - t['floor_cost']) < 0.51, (t['title'], g)
        assert g['lock_viol'] == 0 and g['submit'] is False
        assert not g.get('unique_exact')
    tesla = [t for t in load_targets() if t['id'] == 7080667][0]
    g = ExactEval(Ctx(tesla)).evaluate(tesla['floor_seq'],
                                       want_rival=True)
    assert g['margin'] == 0.0 and not g['unique_exact']  # tie fails


def test_counterexample_positions_and_repairs():
    t = load_targets()[0]  # Depth
    ctx, ev = Ctx(t), ExactEval(Ctx(t))
    rivals = ev.counterexamples(t['floor_seq'])
    assert rivals and all(r != t['struct'] for r in rivals)
    missed, rival_only, frust = counterexample_positions(ctx, rivals)
    assert frust  # floor does not fold to target: disagreement exists
    cands = repair_candidates(ctx, t['floor_seq'], rivals,
                              random.Random(1), limit=24)
    assert cands and all(len(c) == t['len'] for c in cands)
    assert all(ctx.lock_viol(c) == 0 for c in cands)


def test_beam_diversity_beats_topk():
    # pool: many near-identical low-cost + some diverse slightly worse
    base = 'ACGUACGUACGUACGUACGU'
    pool = [dict(seq=base, cost=2.0, viol=0, delta=1.0)]
    for i in range(10):
        s = list(base); s[i] = 'A' if s[i] != 'A' else 'C'
        pool.append(dict(seq=''.join(s), cost=2.1, viol=0, delta=1.0))
    for k in range(5):
        pool.append(dict(seq=''.join('UGCA'[(i + k) % 4]
                                     for i in range(20)),
                         cost=2.6, viol=0, delta=1.0))
    beam = select_beam(pool, 6)
    assert len(beam) == 6 and beam[0]['cost'] == 2.0  # elite kept
    assert len({g['seq'] for g in beam}) == 6
    topk = sorted(pool, key=lambda g: g['cost'])[:6]
    def mean_ham(gs):
        ds = [hamming(a['seq'], b['seq'])
              for i, a in enumerate(gs) for b in gs[i + 1:]]
        return sum(ds) / len(ds)
    assert mean_ham(beam) > mean_ham(topk)


def test_locks_never_move_and_variants_run():
    t = dict(load_targets()[2])  # Tesla 39nt
    t['locks'] = 'x' + 'o' * (t['len'] - 1)
    t['beginseq'] = t['floor_seq']
    for v in ('baseline', 'counterexample', 'beam',
              'beam_counterexample'):
        r = run_variant(t, v, budget_s=1.5, seed=11)
        assert r['seq'][0] == t['floor_seq'][0]
        assert r['lock_viol'] == 0 and r['submit'] is False
        assert r['evals'] > 0
