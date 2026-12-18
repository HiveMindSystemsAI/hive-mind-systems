import json, os, random, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import generators as gen
import combined_v2 as cv

T = json.load(open(os.path.join(HERE, 'targets.json')))


def test_construct_locks_pairs_gc():
    for t in T:
        ctx = cv.RealCtx(t); rng = random.Random(1)
        for _ in range(20):
            s = gen.construct(ctx, rng)
            assert ctx.lock_viol(s) == 0
            assert all((s[i], s[j]) in cv.PAIR for i, j in ctx.pairs)
            if 'GC' in ctx.cons:
                gc = sum(1 for i, j in ctx.pairs
                         if (s[i], s[j]) in (('G', 'C'), ('C', 'G')))
                assert gc <= ctx.cons['GC'] + 2  # enforce may flip


def test_generators_short_budget():
    for name in gen.GENERATORS:
        r = gen.run_generator(T[2], name, budget_s=2.0)  # Tesla 39nt
        assert r['submit'] is False and r['lock_viol'] == 0
        assert r['cost'] >= 0 and len(r['seq']) == T[2]['len']


def test_floor_direction_and_tie():
    # floors are costs, lower better; Tesla floor is tie-class
    tesla = [t for t in T if 'Tesla' in t['title']][0]
    assert tesla['floor_cost'] == 3.0 and tesla['margin'] == 0.0


if __name__ == '__main__':
    test_construct_locks_pairs_gc()
    test_generators_short_budget()
    test_floor_direction_and_tie()
    print('3/3 pass')
