import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from rsi_weaver import (LaneWeights, AntiStuck, RealCtx, ExactEval,
                        load_targets, LANES, ANALOGY_CAP)

def test_improved_raises_mean_worse_lowers():
    w = LaneWeights(); m0 = w.mean('chaos')
    w.record('chaos', 'improved', gain=0.5)
    assert w.mean('chaos') > m0
    w2 = LaneWeights(); w2.record('chaos', 'worse')
    assert w2.mean('chaos') < m0
    w3 = LaneWeights(); w3.record('chaos', 'tied')
    assert w2.mean('chaos') < w3.mean('chaos') < m0

def test_learn_from_real_rows_only():
    w = LaneWeights()
    rows = [
        {'variant': 'combined_v2', 'cost': 2.2, 'floor_cost': 2.2, 'evals': 335},
        {'variant': 'chaos', 'cost': 3.0, 'floor_cost': 3.0, 'evals': 100},
        {'variant': 'higgs', 'cost': 2.7, 'floor_cost': 2.7, 'evals': 100},
        {'variant': 'baseline', 'cost': 2.2, 'floor_cost': 2.2, 'evals': 100},
        {'variant': 'unknown-lane', 'cost': 1.0, 'floor_cost': 2.0},
        {'variant': 'woven'},  # missing cost/floor: refused
    ]
    assert w.learn_from_rows(rows) == 4
    assert w.stats['combined_v2']['tied'] == 1
    assert w.stats['pair']['tied'] == 1
    # F3: analogy weight stays 0 without real higgs improvement
    assert w.analogy_weight == 0.0

def test_higgs_weight_earns_up_capped_and_decays():
    w = LaneWeights()
    for _ in range(20):
        w.record('higgs', 'improved', gain=0.1)
    assert w.analogy_weight == ANALOGY_CAP
    w.record('higgs', 'worse')
    assert w.analogy_weight < ANALOGY_CAP

def test_thompson_exploration_floor_no_collapse():
    w = LaneWeights()
    for _ in range(50):
        w.record('pair', 'improved', gain=1.0)
    rng = random.Random(42)
    picks = [w.sample_lane(rng) for _ in range(2000)]
    assert set(picks) == set(LANES)          # nobody starves
    assert picks.count('pair') / len(picks) < 0.95  # F2 guard

def test_decay_loosens_certainty():
    w = LaneWeights()
    for _ in range(10):
        w.record('chaos', 'worse')
    a, b = w.stats['chaos']['alpha'], w.stats['chaos']['beta']
    w.decay_to_prior()
    assert w.stats['chaos']['beta'] < b
    assert abs(w.mean('chaos') - 0.25) < abs(a / (a + b) - 0.25)

def test_anti_stuck_kicks_grow_and_reset():
    a = AntiStuck(threshold=10, seed=7)
    kicks = [a.step(False) for _ in range(35)]
    fired = [k for k in kicks if k]
    assert len(fired) == 3 and a.kicks == 3
    assert fired[-1]['temp'] > fired[0]['temp'] or \
        fired[-1]['burst'] >= fired[0]['burst']
    a.step(True)
    assert a.since_best == 0

def test_exact_gate_tie_never_passes_and_locks_hold():
    t = [x for x in load_targets() if x['title'].startswith('Tesla')][0]
    ctx = RealCtx(t); ev = ExactEval(ctx)
    g = ev.evaluate(ctx.enforce(t['floor_seq']), want_rival=True)
    assert g['margin'] == 0.0 and not g['unique_exact']  # tie fails
    assert g['submit'] is False and g['lock_viol'] == 0

def test_unknown_lane_and_outcome_refused():
    w = LaneWeights()
    for bad in (('nope', 'tied'), ('chaos', 'great')):
        try:
            w.record(*bad); assert False
        except ValueError:
            pass
