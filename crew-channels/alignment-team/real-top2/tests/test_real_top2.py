import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from real_top2 import RealCtx, RealTop2, load_targets, run_variant

def test_targets_real():
    ts = load_targets()
    assert len(ts) == 4
    assert all(len(t['struct']) == len(t['floor_seq']) == t['len']
               for t in ts)

def test_floor_reproduces():
    for t in load_targets():
        ev = RealTop2(RealCtx(t))
        g = ev.evaluate(t['floor_seq'], want_rival=True)
        assert abs(g['cost'] - t['floor_cost']) < 0.51, (t['title'], g)
        assert g['lock_viol'] == 0 and g['submit'] is False

def test_tie_fails():
    t = [x for x in load_targets() if x['id'] == 7080667][0]
    g = RealTop2(RealCtx(t)).evaluate(t['floor_seq'], want_rival=True)
    assert not g.get('unique_exact')  # Tesla tie-class never passes

def test_locks_never_move():
    t = dict(load_targets()[0])
    t['locks'] = 'x' + 'o' * (t['len'] - 1)
    t['beginseq'] = t['floor_seq']
    ctx = RealCtx(t)
    assert ctx.enforce('A' * t['len'])[0] == t['floor_seq'][0]
    r = run_variant(t, 'combined', budget_s=1.0, seed=7)
    assert r['seq'][0] == t['floor_seq'][0] and r['lock_viol'] == 0

def test_variants_run_real():
    t = load_targets()[2]  # Tesla 39nt
    for v in ('baseline', 'chaos', 'woven', 'higgs', 'combined'):
        r = run_variant(t, v, budget_s=1.0, seed=11)
        assert r['evals'] > 0 and r['lock_viol'] == 0
        assert r['submit'] is False
