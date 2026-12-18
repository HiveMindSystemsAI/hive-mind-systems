import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solved_prior import SolvedPrior, contexts, pairs_of


def test_contexts():
    p, pair_ctx, unp_ctx, _ = contexts('((....))..')
    assert pair_ctx[0] == 'stacked' or pair_ctx[0] == 'external'
    assert pair_ctx[1] == 'closing_hairpin'
    assert unp_ctx[2] == 'hairpin_loop'
    assert unp_ctx[8] == 'external_unpaired'


def test_prior_learns_a_rich_loops():
    pr = SolvedPrior()
    for _ in range(20):
        pr.add('GCAAAAGC', '((....))')
    assert pr.gain('GCAAAAGC', '((....))') > \
        pr.gain('GCCCCCGC', '((....))')


def test_shuffled_same_marginals():
    pr = SolvedPrior()
    for _ in range(10):
        pr.add('GCAAAAGC', '((....))')
        pr.add('AUGCAUAA', '((....))')
    sh = pr.shuffled()
    assert sh.n_solved == pr.n_solved
    tot = lambda d: sum(sum(c.values()) for c in d.values())
    assert tot(sh.pair_counts) == tot(pr.pair_counts)
    assert tot(sh.base_counts) == tot(pr.base_counts)


def test_export_counts_no_sequences():
    pr = SolvedPrior()
    pr.add('GCAAAAGC', '((....))')
    out = pr.export_counts()
    assert out['n_solved'] == 1
    assert 'GCAAAAGC' not in str(out)


def test_gate_tie_fails():
    # cost direction: lower better; tie penalty logic in ExactEval
    # requires margin>0 for unique_exact (checked in experiment rows)
    import json
    rows = json.load(open(os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'results.json')))['rows']
    assert all(r['submit'] is False for r in rows)
    assert all(not r['unique_exact'] or r['margin'] > 0 for r in rows)
