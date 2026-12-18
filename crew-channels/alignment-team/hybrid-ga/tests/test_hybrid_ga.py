import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import hybrid_ga as hg
import combined_v2 as cv

TARGETS = hg.load_targets()
TESLA = [t for t in TARGETS if t['title'].startswith('Tesla')][0]
MALCOLM = [t for t in TARGETS if 'Malcolm' in t['title']][0]


def test_operators_preserve_pairs_and_locks():
    for t in TARGETS:
        ctx = cv.RealCtx(t)
        rng = random.Random(1)
        a = hg.seed_seq(ctx, rng)
        b = hg.seed_seq(ctx, rng, gc_bias=0.3)
        for s in (a, b, hg.crossover(ctx, rng, a, b),
                  hg.mutate(ctx, rng, a, k=5)):
            assert ctx.lock_viol(s) == 0
            for i, j in ctx.pairs:
                assert (s[i], s[j]) in cv.PAIR


def test_gc_cap_respected_by_construction():
    ctx = cv.RealCtx(MALCOLM)
    rng = random.Random(2)
    for _ in range(30):
        s = hg.seed_seq(ctx, rng, gc_bias=0.9)
        gc = sum(1 for i, j in ctx.pairs
                 if {s[i], s[j]} == {'G', 'C'})
        assert gc <= 3


def test_neutral_variants_near_floor():
    t = TARGETS[0]
    ctx = cv.RealCtx(t); ev = cv.ExactEval(ctx)
    rng = random.Random(3)
    seqs, evals = hg.neutral_variants(
        ctx, ev, t['floor_seq'], t['floor_cost'], rng, want=5,
        deadline=time.time() + 20)
    assert evals > 0
    for s in seqs:
        g = ev.evaluate(s)
        assert g['viol'] == 0
        assert g['cost'] <= t['floor_cost'] + 0.5
        assert s != t['floor_seq']


def test_tesla_floor_tie_never_passes_gate():
    ctx = cv.RealCtx(TESLA); ev = cv.ExactEval(ctx)
    g = ev.evaluate(TESLA['floor_seq'], want_rival=True)
    assert g['margin'] == 0.0
    assert not g['unique_exact']


def test_polish_never_worsens():
    t = TARGETS[1]
    ctx = cv.RealCtx(t); ev = cv.ExactEval(ctx)
    rng = random.Random(4)
    start = hg.mutate(ctx, rng, t['floor_seq'], k=3)
    sg = ev.evaluate(start)
    best, bg, evals = hg.polish(ctx, ev, rng, start, steps=40,
                                deadline=time.time() + 20)
    assert evals > 1
    assert cv.rank_key(bg) <= cv.rank_key(sg)


def test_hybrid_smoke_candidate_only():
    r = hg.run_hybrid(TESLA, budget_s=3.0, pop_n=24)
    assert r['submit'] is False
    assert r['variant'] == 'hybrid_ga'
    assert r['cost'] <= TESLA['floor_cost'] + 0.001
    if r['unique_exact']:
        assert r['reverified'] is True
        assert r['margin'] > 0


def test_plain_ga_smoke_candidate_only():
    r = hg.run_plain_ga(TESLA, budget_s=2.0, pop_n=24)
    assert r['submit'] is False
    assert r['cost'] <= TESLA['floor_cost'] + 0.001
