import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..',
                                'counterexample-beam-20261218'))
from lesson_solver import loop_map, soft_score, boost_candidates, switch_balance_candidates
from counterexample_beam import Ctx
import random

targets = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'targets.json')))

def test_loop_map_classifies():
    ctx = Ctx(targets[0])
    kinds = loop_map(ctx)
    assert kinds
    assert all(isinstance(v[0], str) for v in kinds.values())

def test_soft_score_penalizes_homopolymer():
    g = {'cost': 2.0}
    assert soft_score(g, 'AAAAAAAAAA') > soft_score(g, 'ACGUACGUAC')

def test_boost_respects_locks_and_pairs():
    for t in targets:
        ctx = Ctx(t)
        for c in boost_candidates(ctx, t['floor_seq'], loop_map(ctx),
                                  random.Random(1)):
            assert ctx.lock_viol(c) == 0
            assert len(c) == len(t['floor_seq'])

def test_switch_balance_shared_untouched_shape():
    t = targets[2]  # Tesla tie: rival exists
    ctx = Ctx(t)
    cands = switch_balance_candidates(ctx, t['floor_seq'],
                                      [t['struct']], random.Random(1))
    # rival == target: no exclusive pairs, no candidates
    assert cands == []

def test_candidate_only():
    import lesson_solver
    assert 'submit=False' in open(lesson_solver.__file__).read()
