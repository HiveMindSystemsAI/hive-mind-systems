import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from gate_ledger import first_fail

def g(**kw):
    base = dict(lock_viol=0, viol=0, bp=0, extra=0, delta=0.0,
                unique_exact=True)
    base.update(kw); return base

def test_first_fail_order():
    assert first_fail(g(lock_viol=3, viol=2)) == 'locks'
    assert first_fail(g(viol=1, bp=2)) == 'constraints'
    assert first_fail(g(bp=1)) == 'structure'
    assert first_fail(g(extra=1)) == 'structure'
    assert first_fail(g(delta=1.2)) == 'delta'
    assert first_fail(g(unique_exact=False)) == 'margin_tie'
    assert first_fail(g()) == 'PASS'
