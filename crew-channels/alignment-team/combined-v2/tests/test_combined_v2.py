import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from combined_v2 import (ExactEval, RealCtx, load_targets, pairs_of,
                         run_variant, synthesis_penalties)

T = load_targets()


def test_targets_and_blocks():
    assert len(T) == 4
    for t in T:
        ctx = RealCtx(t)
        assert len(ctx.struct) == t['len'] == len(t['floor_seq'])
        for i, j in ctx.tetraloop_blocks():
            assert j - i - 1 == 4
        for i, j in ctx.internal_blocks():
            assert ctx.p[i + 3] == j - 3


def test_floor_costs_reproduce():
    for t in T:
        ctx = RealCtx(t); ev = ExactEval(ctx)
        g = ev.evaluate(ctx.enforce(t['floor_seq']), want_rival=True)
        assert abs(g['cost'] - t['floor_cost']) < 0.011, (t['title'], g)
        assert g['lock_viol'] == 0 and g['submit'] is False


def test_ed_finite_and_ordered():
    t = T[2]  # Tesla tie-class
    ctx = RealCtx(t); ev = ExactEval(ctx)
    ed = ev.ensemble_defect(ctx.enforce(t['floor_seq']))
    assert 0.0 <= ed <= len(ctx.struct)


def test_locks_never_mutated():
    t = dict(T[2])
    t['locks'] = 'x' + 'o' * (len(t['struct']) - 1)
    t['beginseq'] = t['floor_seq'][0] + 'A' * (len(t['struct']) - 1)
    r = run_variant(t, 'combined_v2', budget_s=2.0)
    assert r['seq'][0] == t['floor_seq'][0]
    assert r['lock_viol'] == 0 and r['submit'] is False


def test_tie_never_unique_exact():
    t = T[2]
    ctx = RealCtx(t); ev = ExactEval(ctx)
    g = ev.evaluate(ctx.enforce(t['floor_seq']), want_rival=True)
    if g['margin'] is not None and g['margin'] <= 0:
        assert not g.get('unique_exact')


def test_synthesis_penalty_runs():
    assert synthesis_penalties('GGGGAAAA') > synthesis_penalties('GCAUGCAU')


def test_short_run_all_variants():
    for v in ('baseline', 'combined_v2', 'combined_v2_noed'):
        r = run_variant(T[2], v, budget_s=2.0)
        assert r['cost'] <= r['floor_cost'] + 0.011
        assert r['viol'] == 0 and r['evals'] > 0
