import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..',
                                'combined-v2-20261218'))
import outside_box as ob
import combined_v2 as cv


def test_short_targets_exclude_closest():
    ts = ob.short_targets()
    assert ts and all(t['len'] <= 61 for t in ts)
    assert all(t['id'] not in ob.CLOSEST_IDS for t in ts)


def test_seed_pair_valid_and_locks():
    t = ob.short_targets()[0]
    ctx = cv.RealCtx(t)
    s = ob.seed_seq(ctx, random.Random(1))
    assert len(s) == t['len'] and ctx.lock_viol(s) == 0
    for i, j in ctx.pairs:
        assert (s[i], s[j]) in cv.PAIR


def test_crossover_preserves_pairs():
    t = ob.short_targets()[0]
    ctx = cv.RealCtx(t); rng = random.Random(2)
    a, b = ob.seed_seq(ctx, rng), ob.seed_seq(ctx, rng)
    c = ob.crossover(ctx, rng, a, b)
    for i, j in ctx.pairs:
        assert (c[i], c[j]) in ((a[i], a[j]), (b[i], b[j]))


def test_gate_tie_never_passes():
    # Tesla floor is margin-0 tie class: must not be unique_exact.
    import json
    closest = json.load(open(os.path.join(
        os.path.dirname(__file__), '..', '..', 'combined-v2-20261218',
        'targets.json')))
    tesla = [t for t in closest if t['title'].startswith('Tesla')][0]
    ctx = cv.RealCtx(tesla); ev = cv.ExactEval(ctx)
    g = ev.evaluate(tesla['floor_seq'], want_rival=True)
    assert not g.get('unique_exact') and g['submit'] is False


def test_ga_short_budget_runs_candidate_only():
    t = ob.short_targets()[0]
    r = ob.run_ga(t, budget_s=2.0)
    assert r['submit'] is False and r['lock_viol'] == 0
    assert r['evals'] > 0
