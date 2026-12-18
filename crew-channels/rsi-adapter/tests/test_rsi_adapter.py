import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rsi_adapter import (Ctx, ExactGate, FalsifierRegistry, LaneBandit,
                         gate_verdict, mutate, run_canary, run_search)
import random

HAIRPIN = {'title': 'synthetic', 'struct': '((((....))))',
           'floor_seq': 'GGGGAAAACCCC', 'floor_cost': 0.0}

def test_gate_unique_exact_and_submit_false():
    g = ExactGate(Ctx(HAIRPIN)).evaluate('GGGGAAAACCCC', want_rival=True)
    assert g['submit'] is False and g['gate_available']
    assert gate_verdict(g) == 'unique_exact' and g['margin'] > 0

def test_tie_never_passes():
    # exact-fold record with margin 0 must classify tie_fail
    assert gate_verdict({'gate_available': True, 'exact': True,
                         'unique_exact': False, 'margin': 0.0}) == 'tie_fail'

def test_lock_violation_hard_fails():
    t = dict(HAIRPIN, locks='xxxxxxxxxxxo', beginseq='GGGGAAAACCCC')
    g = ExactGate(Ctx(t)).evaluate('AGGGAAAACCCC', want_rival=True)
    assert g['lock_viol'] == 1 and not g['unique_exact']

def test_locks_never_mutated():
    t = dict(HAIRPIN, locks='xxxx........', beginseq='GGGGAAAACCCC')
    ctx = Ctx(t); rng = random.Random(1)
    for lane in ('pair_flip','unpaired','gu_bias','stack_strengthen',
                 'frustrated_repair','multi_pair'):
        for _ in range(50):
            s = mutate(ctx, 'GGGGAAAACCCC', rng, lane, frustrated=[0,1,2])
            assert s[:4] == 'GGGG'

def test_bandit_learns_only_real_outcomes():
    b = LaneBandit(seed=3)
    assert not b.update('pair_flip', dict(source='simulated', eval_id='x',
                        submit=False, cost_before=5, cost_after=1))
    assert not b.update('pair_flip', dict(source='exact_eval', eval_id='',
                        submit=False, cost_before=5, cost_after=1))
    assert not b.update('pair_flip', dict(source='exact_eval', eval_id='x',
                        submit=True, cost_before=5, cost_after=1))
    assert not b.update('pair_flip', dict(source='exact_eval', eval_id='x',
                        submit=False, simulated=True,
                        cost_before=5, cost_after=1))
    assert b.rejected == 4 and b.accepted == 0
    w0 = b.weights()
    assert b.update('pair_flip', dict(source='exact_eval', eval_id='e1',
                    submit=False, cost_before=5.0, cost_after=1.0))
    assert b.weights()['pair_flip'] > w0['pair_flip']
    assert abs(sum(b.weights().values()) - 1.0) < 1e-9
    assert b.select('ucb') in b.lanes and b.select('thompson') in b.lanes

def test_frozen_bandit_does_not_learn():
    b = LaneBandit(seed=3); b.frozen = True
    assert not b.update('unpaired', dict(source='exact_eval', eval_id='e',
                        submit=False, cost_before=5, cost_after=1))

def test_blind_canary_passes():
    ok, detail = run_canary()
    assert ok and len(detail) == 3
    assert all('expected' in d and d['ok'] for d in detail)

def test_falsifier_registry_immutable_and_verdicts():
    r = FalsifierRegistry()
    r.register('F1', 'adapter beats baseline somewhere',
               'adapter_beats_baseline_somewhere')
    try:
        r.register('F1', 'again', 'canary_passed'); assert False
    except ValueError:
        pass
    v = r.evaluate([{'adapter_cost': 2.0, 'baseline_cost': 1.0}])
    assert v[0]['status'] == 'TRIGGERED'
    v = r.evaluate([{'adapter_cost': 0.5, 'baseline_cost': 1.0}])
    assert v[0]['status'] == 'held'
    assert r.evaluate([])[0]['status'] == 'insufficient_evidence'

def test_equal_budget_search_candidate_only():
    a = run_search(HAIRPIN, budget_evals=300, seed=11, mode='adapter')
    b = run_search(HAIRPIN, budget_evals=300, seed=11, mode='baseline')
    assert a['evals'] == b['evals'] == 300
    assert a['submit'] is False and b['submit'] is False
    assert a['bandit_accepted'] > 0 and a['bandit_rejected'] == 0
