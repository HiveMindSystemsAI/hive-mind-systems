import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.expanduser('~/workspace/sandbox/rfam-motif-20261218'))
import db_compare as dc, rfam_motif as rm

def test_contexts():
    ctx, p = dc.contexts('((....))..')
    assert ctx[2] == 'hairpin_loop' and ctx[8] == 'external'
    assert ctx[0].endswith('_pair')

def test_profile_normalized():
    _, seeds = rm.load_bank()
    prof = dc.build_profile(seeds)
    import math
    for c, dist in prof.items():
        assert abs(sum(math.exp(v) for v in dist.values()) - 1) < 1e-6

def test_shuffled_differs():
    _, seeds = rm.load_bank()
    prof = dc.build_profile(seeds)
    assert dc.shuffled(prof) != prof

def test_bonus_finite_and_locks():
    t = dc.load_targets()[0]
    r = dc.run_profile(t, 'db_profile', budget_s=2.0)
    assert r['submit'] is False and r['lock_viol'] == 0
    assert r['cost'] <= t['floor_cost'] + 1e-9 or r['evals'] > 0

def test_gate_tie_never_unique():
    t = [x for x in dc.load_targets() if x['floor_cost'] == 3.0][0]
    r = dc.run_profile(t, 'shuffled_profile', budget_s=2.0)
    if r['margin'] is not None and r['margin'] <= 0:
        assert not r['unique_exact']
