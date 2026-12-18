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


class TestBlindRoundStatusGate1314(unittest.TestCase):
    """Status spelling/container variants must not unblock a member."""

    def test_status_spelling_variants_still_gate(self):
        for status in ("Blocked", " blocked ", "BLOCKED", "Pending",
                       " pending\t"):
            r = BlindRound(["prism"], {"prism": status})
            with self.assertRaises(ValueError, msg=status):
                r.submit("prism", "draft")

    def test_active_and_bounded_variants_can_submit(self):
        for status in ("active", " Active ", "BOUNDED", "bounded"):
            r = BlindRound(["helix"], {"helix": status})
            self.assertEqual(r.submit("helix", "lane")["submitted"], 1)

    def test_unknown_or_nonstring_status_refused_at_construction(self):
        for status in ("yes", "block-ed", "", None, True, 1):
            with self.assertRaises(ValueError, msg=repr(status)):
                BlindRound(["prism"], {"prism": status})

    def test_duplicate_normalized_status_key_refused(self):
        with self.assertRaises(ValueError):
            BlindRound(["prism"], {"prism": "blocked", "Prism": "active"})
        with self.assertRaises(ValueError):
            BlindRound(["prism"], {"prism": "blocked", " prism ": "blocked"})

    def test_statuses_container_and_expected_shape_fail_closed(self):
        with self.assertRaises(ValueError):
            BlindRound(["prism"], [("prism", "blocked")])
        with self.assertRaises(ValueError):
            BlindRound("phoenix")
        with self.assertRaises(ValueError):
            BlindRound({"phoenix": "active"})
        with self.assertRaises(ValueError):
            BlindRound(None)
        with self.assertRaises(ValueError):
            BlindRound([])

    def test_roster_superset_statuses_still_allowed(self):
        statuses = {"phoenix": "active", "helix": "bounded",
                    "gemini": "pending", "prism": "blocked"}
        r = BlindRound(["phoenix", "helix"], statuses)
        r.submit("phoenix", "lane A")
        r.submit("helix", "lane B")
        self.assertEqual(r.reveal()["missing"], [])


class TestUnicodeCanonicalization1344(unittest.TestCase):
    """Invisible/fullwidth/dash-variant spellings are one identity."""

    def test_duplicate_basin_unicode_spellings_refused(self):
        for seed in ("seed\u200b-a", "seed\u2011a", "ｓｅｅｄ-a",
                     "seed＿a", "seed\u00ad-a"):
            b = BasinRegistry()
            b.claim("lane-a", "seed-a", "stem-12")
            with self.assertRaises(ValueError, msg=repr(seed)):
                b.claim("lane-b", seed, "stem-12")

    def test_lane_cannot_claim_twice_via_variant(self):
        b = BasinRegistry()
        b.claim("anti-tie", "s1", "st1")
        with self.assertRaises(ValueError):
            b.claim("anti\u200b-tie", "s2", "st2")
        with self.assertRaises(ValueError):
            b.claim("ａｎｔｉ-tie", "s2", "st2")

    def test_blocked_member_variant_status_key_still_gates(self):
        for key in ("ｐｒｉｓｍ", "prism\u200b", "PRISM"):
            r = BlindRound(["prism"], {key: "blocked"})
            with self.assertRaises(ValueError, msg=repr(key)):
                r.submit("prism", "draft")
        for status in ("block\u200bed", "pend\xading"):
            r = BlindRound(["prism"], {"prism": status})
            with self.assertRaises(ValueError, msg=repr(status)):
                r.submit("prism", "draft")

    def test_invisible_only_name_falsifier_proposal_refused(self):
        with self.assertRaises(ValueError):
            HypothesisRegistry().register("\u200b\ufeff", "f")
        with self.assertRaises(ValueError):
            HypothesisRegistry().register("x", "\u200b\u2060")
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        with self.assertRaises(ValueError):
            r.submit("phoenix", "\u200b\ufeff")
        # A refused blank proposal does not burn the member's one submit.
        self.assertEqual(r.submit("phoenix", "lane A")["submitted"], 1)

    def test_casefold_identity(self):
        h = HypothesisRegistry()
        h.register("straße", "f")
        self.assertIsNotNone(h.status("STRASSE"))
        with self.assertRaises(ValueError):
            h.register("strasse", "again")

    def test_retune_with_same_falsifier_refused(self):
        # Falsified and retired-ties alike: retirement is not a
        # revolving door back to active with the identical falsifier.
        h = HypothesisRegistry()
        h.register("chaos", "margin never exceeds 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", "margin never exceeds 0")
        self.assertFalse(h.is_active("chaos"))
        h = HypothesisRegistry(retire_after=1)
        h.register("weaver", "ties without margin gain")
        h.record("weaver", "tie")
        with self.assertRaises(ValueError):
            h.register("weaver", "ties without margin gain")

    def test_retune_cosmetic_falsifier_variant_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin never exceeds 0")
        h.record("chaos", "falsified")
        for variant in ("  Margin  never\u200b exceeds 0. ",
                        "margin-never_exceeds 0",
                        "ＭＡＲＧＩＮ never exceeds 0"):
            with self.assertRaises(ValueError):
                h.register("chaos", variant)

    def test_retune_cannot_cycle_back_to_earlier_falsifier(self):
        h = HypothesisRegistry()
        h.register("chaos", "falsifier A")
        h.record("chaos", "falsified")
        h.register("chaos", "falsifier B")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", "falsifier A")
        self.assertEqual(h.register("chaos", "falsifier C")["version"], 3)

    def test_retune_new_falsifier_allowed_symbols_stay_distinct(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0 never happens")
        h.record("chaos", "falsified")
        # Opposite symbol is a different claim, not a respelling.
        out = h.register("chaos", "margin < 0 never happens")
        self.assertEqual(out["version"], 2)
        self.assertTrue(h.is_active("chaos"))
        # A different hypothesis may use a falsifier another one used.
        h.register("other", "margin > 0 never happens")

    def test_visible_content_with_format_chars_preserved(self):
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        r.submit("phoenix", " lane\u200b A ")
        self.assertEqual(r.reveal()["proposals"]["phoenix"], "lane\u200b A")
        b = BasinRegistry()
        claim = b.claim("Lane A", "Seed_A", "Stem 12")
        self.assertEqual(claim, {"lane": "lane-a", "seed_family": "seed-a",
                                 "structure": "stem-12", "hypothesis": None})


if __name__ == "__main__":
    unittest.main()
