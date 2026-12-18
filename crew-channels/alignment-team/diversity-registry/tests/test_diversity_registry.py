import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from diversity_registry import BasinRegistry, BlindRound, HypothesisRegistry


class TestHypotheses(unittest.TestCase):
    def test_falsifier_required(self):
        h = HypothesisRegistry()
        with self.assertRaises(ValueError):
            h.register("riemann", "  ")

    def test_retire_after_four_ties(self):
        h = HypothesisRegistry()
        h.register("weaver", "ties 4 cycles without margin gain")
        for _ in range(3):
            self.assertEqual(h.record("weaver", "tie")["status"], "active")
        self.assertEqual(h.record("weaver", "held")["status"], "retired-ties")
        self.assertFalse(h.is_active("weaver"))

    def test_improvement_resets_streak(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("dream", "no exact gain in 2 cycles")
        h.record("dream", "tie")
        h.record("dream", "improved")
        self.assertEqual(h.record("dream", "tie")["status"], "active")

    def test_falsified_retires_immediately_and_retune_versions(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin never exceeds 0")
        self.assertEqual(h.record("chaos", "falsified")["status"],
                         "retired-falsified")
        with self.assertRaises(ValueError):
            h.record("chaos", "tie")
        self.assertEqual(h.register("chaos", "new falsifier")["version"], 2)

    def test_bad_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            HypothesisRegistry(retire_after=True)
        with self.assertRaises(ValueError):
            HypothesisRegistry(retire_after=0)
        h = HypothesisRegistry()
        h.register("x", "f")
        with self.assertRaises(ValueError):
            h.record("x", "won")
        with self.assertRaises(ValueError):
            h.record("unknown", "tie")
        with self.assertRaises(ValueError):
            h.register("x", "again")


class TestBasins(unittest.TestCase):
    def test_duplicate_basin_refused_across_spellings(self):
        b = BasinRegistry()
        b.claim("seeds-structures", "Seed_A", "Stem 12")
        with self.assertRaises(ValueError):
            b.claim("anti-tie", "seed-a", "stem_12")

    def test_same_seed_different_structure_allowed(self):
        b = BasinRegistry()
        b.claim("seeds-structures", "seed-a", "stem-12")
        b.claim("basin-escape", "seed-a", "stem-14")
        self.assertEqual(len(b.claims()), 2)

    def test_lane_cannot_claim_twice(self):
        b = BasinRegistry()
        b.claim("anti-tie", "s1", "st1")
        with self.assertRaises(ValueError):
            b.claim("anti_tie", "s2", "st2")

    def test_retired_hypothesis_cannot_claim(self):
        h = HypothesisRegistry(retire_after=1)
        h.register("weaver", "f")
        h.record("weaver", "tie")
        b = BasinRegistry(hypotheses=h)
        with self.assertRaises(ValueError):
            b.claim("hypothesis", "s1", "st1", hypothesis="weaver")
        with self.assertRaises(ValueError):
            b.claim("hypothesis", "s1", "st1", hypothesis="never-registered")

    def test_active_hypothesis_claims(self):
        h = HypothesisRegistry()
        h.register("riemann", "f")
        b = BasinRegistry(hypotheses=h)
        claim = b.claim("hypothesis", "s1", "st1", hypothesis="Riemann")
        self.assertEqual(claim["hypothesis"], "riemann")

    def test_empty_fields_refused(self):
        b = BasinRegistry()
        with self.assertRaises(ValueError):
            b.claim("anti-tie", " ", "st1")
        with self.assertRaises(ValueError):
            b.claim("anti-tie", "s1", None)


class TestBlindRound(unittest.TestCase):
    STATUSES = {"phoenix": "active", "helix": "bounded",
                "gemini": "pending", "prism": "blocked"}

    def test_hidden_until_all_submit(self):
        r = BlindRound(["phoenix", "helix"], self.STATUSES)
        r.submit("phoenix", "lane A")
        with self.assertRaises(ValueError):
            r.reveal()
        r.submit("helix", "lane B")
        out = r.reveal()
        self.assertEqual(out["missing"], [])
        self.assertEqual(out["proposals"]["helix"], "lane B")

    def test_pending_and_blocked_cannot_submit(self):
        r = BlindRound(["phoenix", "gemini", "prism"], self.STATUSES)
        with self.assertRaises(ValueError):
            r.submit("gemini", "draft")
        with self.assertRaises(ValueError):
            r.submit("prism", "draft")

    def test_no_edits_and_close_reports_missing_not_yes(self):
        r = BlindRound(["phoenix", "helix"], self.STATUSES)
        r.submit("phoenix", "lane A")
        with self.assertRaises(ValueError):
            r.submit("phoenix", "changed my mind")
        r.close()
        out = r.reveal()
        self.assertEqual(out["missing"], ["helix"])
        with self.assertRaises(ValueError):
            r.submit("helix", "late")


if __name__ == "__main__":
    unittest.main()
