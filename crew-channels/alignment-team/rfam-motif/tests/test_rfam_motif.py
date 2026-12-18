import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from rfam_motif import (RealCtx, ExactEval, extract_motifs, graft,
                        load_bank, load_targets, unpaired_runs)

SAFE_FAMILIES = {'RF00001', 'RF00008', 'RF00005', 'RF00167'}


def test_bank_only_safe_families():
    bank, seeds = load_bank()
    assert {s['family_accession'] for s in seeds} == SAFE_FAMILIES
    assert bank and all(1 <= ln <= 8 for ln in bank)
    for motifs in bank.values():
        for m, fam in motifs:
            assert fam in SAFE_FAMILIES and set(m) <= set('AUGC')


def test_unpaired_runs():
    assert unpaired_runs('((..))...') == [(2, 2), (6, 3)]


def test_graft_touches_unpaired_only():
    bank, _ = load_bank()
    rng = random.Random(1)
    for t in load_targets():
        ctx = RealCtx(t)
        seq = ctx.enforce(t['floor_seq'])
        for _ in range(200):
            cand, fam = graft(seq, ctx, bank, rng)
            for i in ctx.p:
                assert cand[i] == seq[i]          # pairs untouched
            for i, b in ctx.locked.items():
                assert cand[i] == b               # locks untouched
            assert len(cand) == len(seq)


def test_shuffled_control_same_composition():
    bank, _ = load_bank()
    rng = random.Random(2)
    t = load_targets()[0]
    ctx = RealCtx(t)
    seq = ctx.enforce(t['floor_seq'])
    changed = 0
    for _ in range(200):
        cand, fam = graft(seq, ctx, bank, rng, shuffle=True)
        if cand != seq:
            changed += 1
            diff = [i for i in range(len(seq)) if cand[i] != seq[i]]
            assert all(i not in ctx.p for i in diff)
    assert changed > 0


def test_exact_gate_tie_never_unique():
    # Tesla floor is tie-class (margin 0): must not be unique_exact.
    t = [x for x in load_targets() if x['title'].startswith('Tesla')][0]
    ctx = RealCtx(t)
    g = ExactEval(ctx).evaluate(ctx.enforce(t['floor_seq']),
                                 want_rival=True)
    assert g['submit'] is False
    assert not g.get('unique_exact')


def test_floor_costs_reproduce():
    for t in load_targets():
        ctx = RealCtx(t)
        g = ExactEval(ctx).evaluate(ctx.enforce(t['floor_seq']),
                                     want_rival=True)
        assert abs(g['cost'] - t['floor_cost']) < 0.51, (t['title'], g)
