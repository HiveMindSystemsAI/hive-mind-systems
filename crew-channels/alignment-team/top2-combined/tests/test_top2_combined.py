import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from top2_combined import (top2_structures_dp, eval_dotbracket_energy,
    evaluate_toy, gate_audit, run_toy_suite, TOY_BENCHMARKS, VARIANTS)

def brute_top2(seq):
    n = len(seq); out = []
    def rec(i, db, stack):
        if i == n:
            if not stack:
                s = "".join(db)
                out.append((eval_dotbracket_energy(seq, s), s))
            return
        db.append("."); rec(i + 1, db, stack); db.pop()
        if stack and i - stack[-1] >= 4:
            o = stack.pop(); db.append(")"); rec(i + 1, db, stack)
            db.pop(); stack.append(o)
        db.append("("); stack.append(i); rec(i + 1, db, stack)
        stack.pop(); db.pop()
    rec(0, [], [])
    out.sort(key=lambda t: (round(t[0], 9), t[1]))
    seen, res = set(), []
    for e, s in out:
        if s not in seen:
            seen.add(s); res.append((e, s))
        if len(res) == 2: break
    return res

class T(unittest.TestCase):
    def test_top2_matches_brute_force(self):
        for seq in ["GGGAAACCC", "GCGCGCGCAA", "GGCCAAAAGGCC", "AUGCAUGCAA"]:
            dp = top2_structures_dp(seq)
            bf = brute_top2(seq)
            self.assertEqual(len(dp), len(bf), seq)
            for (e1, s1), (e2, s2) in zip(dp, bf):
                self.assertAlmostEqual(e1, e2, places=6, msg=seq)
                self.assertAlmostEqual(eval_dotbracket_energy(seq, s1), e1,
                                       places=6, msg=seq)
    def test_top2_distinct_and_sorted(self):
        dp = top2_structures_dp("GGCCAAAAGGCCAAAAGGCC")
        self.assertEqual(len(dp), 2)
        self.assertNotEqual(dp[0][1], dp[1][1])
        self.assertLessEqual(dp[0][0], dp[1][0] + 1e-9)
    def test_surrogate_never_full_pass(self):
        m = dict(delta=0.0, bp=0, viol=0, margin=1.0, max_run=1,
                 locks_first_ok=True, is_tie=False)
        a = gate_audit(m)
        self.assertTrue(a["numeric_all_pass"])
        self.assertFalse(a["full_exact_gate_pass"])  # Turner2004 != 1999
        self.assertFalse(a["checks"]["Turner1999"])
        self.assertFalse(a["submit"])
    def test_tie_rejected(self):
        r = evaluate_toy("GGCCAAAAGGCCAAAAGGCC", "((((....))))........",
                         "GGCCWWWNGGCCWWWNGGCC")
        if r["is_tie"]:
            self.assertFalse(r["gate_audit"]["checks"]["ties_fail"])
            self.assertFalse(r["gate_audit"]["numeric_all_pass"])
        self.assertFalse(r["gate_audit"]["full_exact_gate_pass"])
        self.assertFalse(r["submit"])
    def test_validation_fail_closed(self):
        for bad in [lambda: top2_structures_dp("GGXAA"),
                    lambda: top2_structures_dp(""),
                    lambda: evaluate_toy("GGGAAACCC", "(((...))", "NNNNNNNNN"),
                    lambda: evaluate_toy("GGGAAACCC", "(((...)))", "NNN"),
                    lambda: evaluate_toy("GGGAAACCC", "(((...)))", "NNNNNNNNZ")]:
            with self.assertRaises(ValueError):
                bad()
    def test_ablation_locks_and_no_full_pass(self):
        s = run_toy_suite(budget=30)
        self.assertEqual(set(s), set(VARIANTS))
        for v, d in s.items():
            self.assertEqual(d["n_runs"], 15, v)
            self.assertEqual(d["full_pass"], 0, v)
            self.assertFalse(d["any_lock_viol"], v)
            self.assertFalse(d["submit"], v)
    def test_benchmark_shapes(self):
        for db, mask in TOY_BENCHMARKS.values():
            self.assertEqual(len(db), len(mask))

if __name__ == "__main__":
    unittest.main()
