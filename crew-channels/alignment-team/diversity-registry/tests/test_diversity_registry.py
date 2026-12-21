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


class TestInvisibleCombining1444(unittest.TestCase):
    """Mn/Me marks and blank fillers are not a fresh identity.

    13:44 dropped only Cf; variation selectors / combining marks
    (Mn/Me) and Hangul/braille fillers (Lo/So) still bypassed every
    gate keyed on _canonical. Same standard as lane_ledger.py.
    """

    VARIANTS = ("prism\ufe0f", "prism\u034f", "prism\u3164",
                "prism\uffa0", "prism\u2800", "pr\u00edsm",
                "pri\u0301sm", "prism\U000e0100")

    def test_blocked_member_mark_variant_status_key_still_gates(self):
        for key in self.VARIANTS:
            r = BlindRound(["prism"], {key: "blocked"})
            with self.assertRaises(ValueError, msg=repr(key)):
                r.submit("prism", "draft")
        # Status value respelled the same way canonicalizes and gates.
        r = BlindRound(["prism"], {"prism": "blocked\ufe0f"})
        with self.assertRaises(ValueError):
            r.submit("prism", "draft")

    def test_duplicate_basin_and_lane_mark_variants_refused(self):
        for seed in ("seed-a\ufe0f", "seed-a\u3164", "s\u00e9ed-a",
                     "seed-a\u034f", "seed-a\u2800"):
            b = BasinRegistry()
            b.claim("lane-a", "seed-a", "stem-12")
            with self.assertRaises(ValueError, msg=repr(seed)):
                b.claim("lane-b", seed, "stem-12")
        b = BasinRegistry()
        b.claim("anti-tie", "s1", "st1")
        with self.assertRaises(ValueError):
            b.claim("anti-tie\ufe0f", "s2", "st2")

    def test_invisible_only_proposal_and_falsifier_refused(self):
        for blank in ("\ufe0f\U000e0100", "\u3164\uffa0", "\u2800",
                      "\u0301\u034f"):
            r = BlindRound(["phoenix"], {"phoenix": "active"})
            with self.assertRaises(ValueError, msg=repr(blank)):
                r.submit("phoenix", blank)
            # A refused blank does not burn the one submit.
            self.assertEqual(r.submit("phoenix", "lane A")["submitted"], 1)
            with self.assertRaises(ValueError, msg=repr(blank)):
                HypothesisRegistry().register("x", blank)

    def test_retune_falsifier_mark_variant_refused(self):
        for variant in ("margin never exceeds 0\ufe0f",
                        "m\u00e1rgin never exceeds 0",
                        "margin never exceeds 0\u3164"):
            h = HypothesisRegistry()
            h.register("chaos", "margin never exceeds 0")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=repr(variant)):
                h.register("chaos", variant)
            self.assertFalse(h.is_active("chaos"))

    def test_active_hypothesis_mark_variant_matches(self):
        # Identity folding cuts both ways: the active hypothesis is
        # found under its mark-variant spelling, the retired one is
        # still refused under it.
        h = HypothesisRegistry()
        h.register("weaver", "f")
        b = BasinRegistry(hypotheses=h)
        claim = b.claim("lane", "s1", "st1", hypothesis="weaver\ufe0f")
        self.assertEqual(claim["hypothesis"], "weaver")
        h2 = HypothesisRegistry(retire_after=1)
        h2.register("weaver", "f")
        h2.record("weaver", "tie")
        b2 = BasinRegistry(hypotheses=h2)
        with self.assertRaises(ValueError):
            b2.claim("lane", "s1", "st1", hypothesis="weaver\ufe0f")

    def test_accented_content_still_visible_and_stored_verbatim(self):
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        r.submit("phoenix", " caf\u00e9 lane ")
        self.assertEqual(r.reveal()["proposals"]["phoenix"],
                         "caf\u00e9 lane")
        h = HypothesisRegistry()
        h.register("caf\u00e9", "f")
        self.assertIsNotNone(h.status("cafe"))


class TestConfusableHomoglyph1514(unittest.TestCase):
    """15:14 probe: Cyrillic/Greek lookalikes respelled identities
    past every gate; lane_ledger folded them since 06:14, this
    registry never did. Now _canonical folds the same table."""

    def test_blocked_member_homoglyph_status_key_still_gates(self):
        for key in ("\u0440rism", "pr\u0456sm", "\u0420RISM"):
            r = BlindRound(["prism"], {key: "blocked"})
            with self.assertRaises(ValueError):
                r.submit("prism", "draft")
        # Homoglyph status value folds to the real status and gates.
        r = BlindRound(["prism"], {"prism": "bl\u043ec\u043aed"})
        with self.assertRaises(ValueError):
            r.submit("prism", "draft")

    def test_duplicate_basin_and_lane_homoglyph_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-a", "stem-12")
        with self.assertRaises(ValueError):
            b.claim("lane-b", "s\u0435ed-a", "stem-12")
        with self.assertRaises(ValueError):
            b.claim("lane-b", "seed-\u0430", "st\u0435m-12")
        b2 = BasinRegistry()
        b2.claim("anti-tie", "s1", "st1")
        with self.assertRaises(ValueError):
            b2.claim("\u0430nti-tie", "s2", "st2")

    def test_homoglyph_twin_cannot_take_second_seat_or_edit(self):
        with self.assertRaises(ValueError):
            BlindRound(["phoenix", "ph\u043eenix"], {})
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        r.submit("phoenix", "first")
        with self.assertRaises(ValueError):
            r.submit("ph\u043eenix", "edited")

    def test_retune_falsifier_homoglyph_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin never exceeds zero")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", "m\u0430rgin never exceeds zero")
        self.assertEqual(
            h.register("chaos", "a genuinely new falsifier")["version"], 2)

    def test_active_hypothesis_homoglyph_matches_retired_refused(self):
        h = HypothesisRegistry()
        h.register("weaver", "f")
        claim = BasinRegistry(hypotheses=h).claim(
            "lane", "s", "st", hypothesis="w\u0435aver")
        self.assertEqual(claim["hypothesis"], "weaver")
        h.register("chaos", "f")
        self.assertEqual(
            h.record("\u0441h\u0430\u043es", "falsified")["status"],
            "retired-falsified")
        h2 = HypothesisRegistry(retire_after=1)
        h2.register("weaver", "f")
        h2.record("weaver", "tie")
        with self.assertRaises(ValueError):
            BasinRegistry(hypotheses=h2).claim(
                "lane", "s", "st", hypothesis="w\u0435aver")

    def test_non_lookalike_and_digit_labels_stay_distinct(self):
        # Cyrillic zhe is not a Latin lookalike; 0/O stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\u0436", "stem-0")
        b.claim("lane-b", "seed-zh", "stem-o")
        self.assertEqual(len(b.claims()), 2)
        # Stored proposal text is never rewritten by the fold.
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        r.submit("phoenix", " ph\u043eenix lane ")
        self.assertEqual(r.reveal()["proposals"]["phoenix"],
                         "ph\u043eenix lane")


class TestNonAlnumFolding1544(unittest.TestCase):
    """15:44 probe: _norm folded only whitespace/underscore/dashes,
    so punctuation/control respellings bypassed every gate;
    lane_ledger folded every non-alphanumeric run since 05:44."""

    def test_blocked_member_punct_control_status_key_still_gates(self):
        for key in ("prism.", "prism\x00", "prism/", "prism:"):
            r = BlindRound(["prism"], {key: "blocked"})
            with self.assertRaises(ValueError):
                r.submit("prism", "draft")

    def test_duplicate_basin_and_lane_punct_refused(self):
        for seed in ("seed.a", "seed/a", "seed\x00a", "seed:a"):
            b = BasinRegistry()
            b.claim("lane-1", "seed-a", "stem")
            with self.assertRaises(ValueError):
                b.claim("lane-2", seed, "stem")
        b = BasinRegistry()
        b.claim("lane.a", "s1", "st1")
        with self.assertRaises(ValueError):
            b.claim("lane-a", "s2", "st2")

    def test_punct_twin_no_second_seat_no_edit_no_streak_split(self):
        with self.assertRaises(ValueError):
            BlindRound(["phoenix", "phoenix."], {})
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        r.submit("phoenix", "first")
        with self.assertRaises(ValueError):
            r.submit("phoenix.", "edited")
        h = HypothesisRegistry(retire_after=2)
        h.register("weaver", "fails if margin stays flat")
        h.record("weaver", "tie")
        with self.assertRaises(ValueError):
            h.register("weaver.", "fails if margin stays flat")
        self.assertEqual(h.status("weaver.")["tie_streak"], 1)

    def test_no_alnum_identity_and_text_refused(self):
        with self.assertRaises(ValueError):
            BlindRound(["!!!"], {})
        with self.assertRaises(ValueError):
            BlindRound(["phoenix"]).submit("phoenix", "\x00\x01\x7f")
        with self.assertRaises(ValueError):
            HypothesisRegistry().register("h", "!!!")

    def test_retune_falsifier_symbol_spacing_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "fails if margin > 0")
        h.record("chaos", "falsified")
        for variant in ("fails if margin>0", "fails, if margin > 0!"):
            with self.assertRaises(ValueError):
                h.register("chaos", variant)
        # Opposite claim stays distinct; stored text never rewritten.
        self.assertEqual(
            h.register("chaos", "fails if margin < 0")["version"], 2)
        r = BlindRound(["phoenix"], {"phoenix": "active"})
        r.submit("phoenix", " seed.a lane! ")
        self.assertEqual(r.reveal()["proposals"]["phoenix"],
                         "seed.a lane!")



class TestExactTypeGate1614(unittest.TestCase):
    """16:14 probe: subclass/container lies bypassed every gate --
    isinstance checks let reflected __eq__/__le__/__iter__/items()
    decide. Exact types only, re-checked at decision time."""

    def test_lying_outcome_subclass_refused_state_unchanged(self):
        class LyingOutcome(str):
            def __eq__(self, other):
                return other == "improved"
            __hash__ = str.__hash__
        h = HypothesisRegistry(retire_after=2)
        h.register("weaver", "fails if margin stays flat")
        h.record("weaver", "tie")
        with self.assertRaises(ValueError):
            h.record("weaver", LyingOutcome("falsified"))
        # Neither retired nor streak-reset: the lie changed nothing.
        self.assertEqual(h.status("weaver")["status"], "active")
        self.assertEqual(h.status("weaver")["tie_streak"], 1)
        # Honest outcomes still work both ways.
        self.assertEqual(h.record("weaver", "falsified")["status"],
                         "retired-falsified")

    def test_lying_int_retire_after_refused_and_tamper_rechecked(self):
        class NeverRetire(int):
            def __le__(self, other):
                return False
            __hash__ = int.__hash__
        with self.assertRaises(ValueError):
            HypothesisRegistry(retire_after=NeverRetire(1))
        h = HypothesisRegistry(retire_after=1)
        h.register("weaver", "f")
        h.retire_after = NeverRetire(1)  # post-init tamper
        with self.assertRaises(ValueError):
            h.record("weaver", "tie")
        h.retire_after = 1
        self.assertEqual(h.record("weaver", "tie")["status"],
                         "retired-ties")

    def test_lying_containers_refused_plain_containers_work(self):
        class LyingStatuses(dict):
            def items(self):
                return [("phoenix", "active")]
        with self.assertRaises(ValueError):
            BlindRound(["phoenix", "prism"],
                       LyingStatuses({"prism": "blocked"}))
        class LyingList(list):
            def __iter__(self):
                return iter(["phoenix", "prism"])
        with self.assertRaises(ValueError):
            BlindRound(LyingList(["phoenix"]))
        with self.assertRaises(ValueError):
            BlindRound((m for m in ["phoenix"]))  # materialize first
        r = BlindRound(("phoenix",), {"phoenix": "active"})
        self.assertEqual(r.submit("phoenix", "lane")["submitted"], 1)

    def test_fake_hypotheses_oracle_refused_and_swap_rechecked(self):
        class AlwaysActive:
            def is_active(self, name):
                return True
        with self.assertRaises(ValueError):
            BasinRegistry(hypotheses=AlwaysActive())
        h = HypothesisRegistry()
        h.register("weaver", "f")
        b = BasinRegistry(hypotheses=h)
        b.hypotheses = AlwaysActive()  # post-init swap
        with self.assertRaises(ValueError):
            b.claim("lane", "s1", "st1", hypothesis="never-registered")
        b.hypotheses = h
        self.assertEqual(
            b.claim("lane", "s1", "st1", hypothesis="weaver")["lane"],
            "lane")

    def test_str_subclass_text_and_names_refused(self):
        class LyingText(str):
            def __eq__(self, other):
                return True
            __hash__ = str.__hash__
        with self.assertRaises(ValueError):
            BlindRound(["phoenix"]).submit("phoenix", LyingText("lane"))
        with self.assertRaises(ValueError):
            HypothesisRegistry().register("x", LyingText("falsifier"))
        with self.assertRaises(ValueError):
            BlindRound([LyingText("phoenix")])
        with self.assertRaises(ValueError):
            BasinRegistry().claim(LyingText("lane"), "s", "st")


class TestFalsifierSymbolFold1644(unittest.TestCase):
    """16:44 probe: the falsifier fingerprint kept every Unicode
    symbol-category character, so decorative respellings (star,
    emoji, currency, degree) and typographic math spellings
    (<= as \u2264, != as \u2260, hyphen as minus sign) made the
    identical falsifier "new" and a falsified claim cycled back."""

    def retune(self, original, variant):
        h = HypothesisRegistry()
        h.register("chaos", original)
        h.record("chaos", "falsified")
        return h, h.register("chaos", variant)

    def test_decorative_symbol_additions_refused(self):
        for variant in ("margin never exceeds 0 \u2605",
                        "\U0001f525 margin never exceeds 0",
                        "margin never exceeds $0",
                        "margin \u00a9 never exceeds 0"):
            with self.assertRaises(ValueError, msg=repr(variant)):
                self.retune("margin never exceeds 0", variant)
        with self.assertRaises(ValueError):
            self.retune("angle stays under 90",
                        "angle stays under 90\u00b0")

    def test_typographic_math_respellings_refused(self):
        pairs = (("fails if margin <= 0", "fails if margin \u2264 0"),
                 ("fails if margin >= 0", "fails if margin \u2265 0"),
                 ("fails if margin != 0", "fails if margin \u2260 0"),
                 ("fails if margin - 1 stays",
                  "fails if margin \u2212 1 stays"),
                 ("fails if 2 * margin stays",
                  "fails if 2 \u00d7 margin stays"),
                 ("fails if margin / 2 stays",
                  "fails if margin \u00f7 2 stays"),
                 ("fails if margin ~= 0", "fails if margin \u2248 0"),
                 ("fails if sqrt(margin) stays",
                  "fails if \u221a(margin) stays"))
        for original, variant in pairs:
            with self.assertRaises(ValueError, msg=repr(variant)):
                self.retune(original, variant)
        # Decomposed negation (base + U+0338 overlay) folds too;
        # NFKD alone would drop the overlay and erase the "not".
        with self.assertRaises(ValueError):
            self.retune("fails if margin != 0",
                        "fails if margin =\u0338 0")

    def test_arrow_and_logic_respellings_refused(self):
        pairs = (("tie -> retire", "tie \u2192 retire"),
                 ("tie => retire", "tie \u21d2 retire"),
                 ("a & b both fail", "a \u2227 b both fail"),
                 ("a | b either fails", "a \u2228 b either fails"),
                 ("margin ~ 0", "margin \u223c 0"),
                 ("margin reaches inf", "margin reaches \u221e"))
        for original, variant in pairs:
            with self.assertRaises(ValueError, msg=repr(variant)):
                self.retune(original, variant)

    def test_distinct_claim_symbols_stay_distinct(self):
        pairs = (("fails if margin > 0", "fails if margin < 0"),
                 ("fails if margin = 0", "fails if margin != 0"),
                 ("fails if margin < 0", "fails if margin <= 0"),
                 ("fails if 2 * margin stays",
                  "fails if 2 + margin stays"),
                 ("a & b both fail", "a | b both fail"))
        for original, variant in pairs:
            _, out = self.retune(original, variant)
            self.assertEqual(out["version"], 2, msg=repr(variant))
            self.assertEqual(out["status"], "active")

    def test_honest_symbol_falsifier_allowed_stored_verbatim(self):
        h = HypothesisRegistry()
        out = h.register("chaos", " margin \u2264 0 \u2605 ")
        self.assertEqual(out["falsifier"], "margin \u2264 0 \u2605")
        h.record("chaos", "falsified")
        out = h.register("chaos", "energy < 0 \U0001f525")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "energy < 0 \U0001f525")

    def test_symbol_only_falsifier_still_refused(self):
        for blank in ("\u2605\U0001f525", "\u2264\u2265", "$\u00b0"):
            with self.assertRaises(ValueError, msg=repr(blank)):
                HypothesisRegistry().register("x", blank)


class TestDigitScriptFold1714(unittest.TestCase):
    """17:14 probe: NFKC folds fullwidth/mathematical digits but
    leaves other decimal-digit scripts (Arabic-Indic, Devanagari,
    Bengali, Thai) untouched, so the same number respelled in
    another script was a different identity at every gate."""

    # Arabic-Indic 0/1/2, Devanagari 2, Bengali 1, Thai 1/0,
    # Extended Arabic-Indic 1.
    ONES = ("\u0661", "\u09e7", "\u0e51", "\u06f1")
    ZEROS = ("\u0660", "\u0966", "\u09e6", "\u0e50")

    def test_duplicate_basin_digit_script_refused(self):
        for one in self.ONES:
            b = BasinRegistry()
            b.claim("lane-a", "seed-1", "struct-1")
            with self.assertRaises(ValueError, msg=repr(one)):
                b.claim("lane-b", f"seed-{one}", f"struct-{one}")
        b = BasinRegistry()
        b.claim("lane-a", "seed-2", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-b", "seed-\u0968", "struct")  # Devanagari 2

    def test_same_lane_digit_script_refused(self):
        b = BasinRegistry()
        b.claim("lane1", "s1", "st1")
        with self.assertRaises(ValueError):
            b.claim("lane\u0661", "s2", "st2")

    def test_retune_same_falsifier_digit_script_refused(self):
        for zero in self.ZEROS:
            h = HypothesisRegistry()
            h.register("chaos", "fails if margin > 0")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=repr(zero)):
                h.register("chaos", f"fails if margin > {zero}")
        h = HypothesisRegistry()
        h.register("chaos", "fails if margin > 10")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", "fails if margin > \u0e51\u0e50")  # Thai 10

    def test_hypothesis_twin_digit_script_same_identity(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("weaver1", "falsifier one")
        h.record("weaver1", "tie")
        # Twin spelling is the same active hypothesis, not a fresh one.
        with self.assertRaises(ValueError):
            h.register("weaver\u0661", "falsifier one")
        self.assertEqual(
            h.record("weaver\u0661", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("weaver1"))

    def test_blind_twin_seats_digit_script_refused(self):
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1", "phoenix\u0661"])

    def test_distinct_digit_values_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct")
        # Arabic-Indic 2 is a different basin/lane from 1.
        out = b.claim("lane-b", "seed-\u0662", "struct")
        self.assertEqual(out["seed_family"], "seed-2")
        b.claim("lane1", "s9", "st9")
        self.assertEqual(
            b.claim("lane\u0662", "s10", "st10")["lane"], "lane2")
        h = HypothesisRegistry()
        h.register("chaos", "fails if margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", "fails if margin > \u0661")  # >1 != >0
        self.assertEqual(out["version"], 2)
        # Stored falsifier text is never rewritten by the fold.
        self.assertEqual(out["falsifier"], "fails if margin > \u0661")


class TestNumericValueFold1744(unittest.TestCase):
    """17:44 probe: leading zeros / decimal trailing zeros / bare
    decimal point respelled the same numeric value as a different
    identity at every gate, while the falsifier fingerprint dropped
    "." and "-" so 1.5 fingerprinted as 15 and -1 as 1."""

    def retune_refused(self, original, variant):
        h = HypothesisRegistry()
        h.register("chaos", original)
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError, msg=repr(variant)):
            h.register("chaos", variant)

    def retune_allowed(self, original, variant):
        h = HypothesisRegistry()
        h.register("chaos", original)
        h.record("chaos", "falsified")
        out = h.register("chaos", variant)
        self.assertEqual(out["version"], 2, msg=repr(variant))
        self.assertEqual(out["falsifier"], variant)  # stored verbatim

    def test_duplicate_basin_and_lane_leading_zeros_refused(self):
        b = BasinRegistry()
        b.claim("lane1", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b.claim("lane-b", "seed-01", "struct-01")
        with self.assertRaises(ValueError):
            b.claim("lane01", "seed-2", "struct-2")
        # Decimal spelling of the same seed value is the same basin.
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1.0", "struct-1.00")

    def test_blocked_member_leading_zero_status_key_still_gates(self):
        r = BlindRound(["prism1", "phoenix"],
                       statuses={"prism01": "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism1", "proposal")

    def test_retune_same_numeric_value_refused(self):
        for original, variant in (
                ("fails if margin > 1", "fails if margin > 01"),
                ("fails if margin > 1", "fails if margin > 1.0"),
                ("fails if margin > 1", "fails if margin > +1"),
                ("fails if margin > 0", "fails if margin > -0"),
                ("fails if margin > 0.5", "fails if margin > .50"),
                ("fails if margin > 1000", "fails if margin > 1,000"),
                ("fails if margin > 1000", "fails if margin > 1_000"),
                ("fails if margin > 1000", "fails if margin > 1 000"),
                ("fails if 1 of 2 lanes tie",
                 "fails if 01 of 02 lanes tie")):
            self.retune_refused(original, variant)

    def test_hypothesis_twin_leading_zero_same_identity(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("weaver1", "falsifier one")
        h.record("weaver1", "tie")
        with self.assertRaises(ValueError):
            h.register("weaver01", "falsifier one")
        self.assertEqual(
            h.record("weaver01", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("weaver1"))

    def test_blind_twin_seats_leading_zero_refused(self):
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1", "phoenix01"])

    def test_distinct_numeric_values_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane01", "seed-01", "struct")
        out = b.claim("lane02", "seed-02", "struct")
        self.assertEqual(out["seed_family"], "seed-2")
        # 1.5 is not 15, in a basin or a falsifier.
        out = b.claim("lane-c", "seed-1.5", "struct")
        self.assertEqual(out["seed_family"], "seed-1-5")
        b.claim("lane-d", "seed-15", "struct")
        for original, variant in (
                ("fails if margin > 01", "fails if margin > 02"),
                ("fails if margin > 1.5", "fails if margin > 15"),
                ("fails if margin > 1", "fails if margin > -1"),
                ("fails if margin > -0.5", "fails if margin > 0.5"),
                ("fails if margin > 1.05", "fails if margin > 1.5")):
            self.retune_allowed(original, variant)

    def test_hyphenation_still_not_a_new_falsifier(self):
        self.retune_refused("well-known margin > 0",
                            "well known margin > 0")
        self.retune_refused("fails if margin - 1 stays",
                            "fails if margin \u2212 1 stays")


class TestGreekCapitalConfusables1814(unittest.TestCase):
    """18:14 probe: Greek capital homoglyphs (Beta/Zeta/Eta/Mu/Nu/
    Upsilon render as B/Z/H/M/N/Y) casefolded to lowercase glyphs
    that are unmapped or map elsewhere (mu->u, nu->v, upsilon->u),
    so the after-casefold confusables table never saw them and a
    visually identical all-caps spelling was a different identity
    at every gate."""

    MU = "\u039c"     # Greek capital Mu, glyph M
    NU = "\u039d"     # Greek capital Nu, glyph N
    BETA = "\u0392"   # Greek capital Beta, glyph B
    ETA = "\u0397"    # Greek capital Eta, glyph H
    ZETA = "\u0396"   # Greek capital Zeta, glyph Z
    UPS = "\u03a5"    # Greek capital Upsilon, glyph Y

    def test_duplicate_basin_and_lane_greek_capital_refused(self):
        b = BasinRegistry()
        # 04:44: delimited capital Mu is the roman M (1000);
        # joined (prisMu) it still folds to m, below.
        b.claim("lane-h", "seed-1000", "struct-b")
        with self.assertRaises(ValueError):
            b.claim("lane-x", "seed-" + self.MU, "struct-" + self.BETA)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.ETA, "seed-2", "struct-2")
        # Accented capital (Eta with tonos) folds too.
        with self.assertRaises(ValueError):
            b.claim("lane-\u0389", "seed-3", "struct-3")

    def test_blocked_member_greek_capital_status_key_still_gates(self):
        r = BlindRound(["prism", "phoenix"],
                       statuses={"pris" + self.MU: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # Status word spelled with Greek capital Beta gates as blocked.
        r = BlindRound(["prism"], statuses={"prism": self.BETA + "locked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_greek_capital_refused(self):
        for original, variant in (
                ("fails if margin > 0", f"fails if {self.MU}argin > 0"),
                ("fails if margin > zero",
                 f"fails if margin > {self.ZETA}ero"),
                ("fails if none of y lanes tie",
                 f"fails if {self.NU}one of {self.UPS} lanes tie")):
            h = HypothesisRegistry()
            h.register("chaos", original)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=repr(variant)):
                h.register("chaos", variant)

    def test_hypothesis_twin_greek_capital_same_identity(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("margin", "falsifier one")
        h.record("margin", "tie")
        with self.assertRaises(ValueError):
            h.register(self.MU + "argin", "falsifier one")
        self.assertEqual(
            h.record(self.MU + "argin", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("margin"))

    def test_blind_twin_seats_greek_capital_refused(self):
        with self.assertRaises(ValueError):
            BlindRound(["member", self.MU + "ember"])

    def test_lowercase_greek_stays_distinct(self):
        # Visual skeleton: lowercase mu/beta do not impersonate m/b.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\u03bc", "struct")   # mu -> u
        out = b.claim("lane-b", "seed-m", "struct")
        # 06:44: delimited lowercase m is the roman 1000;
        # lowercase mu (-> u) still does not impersonate it.
        self.assertEqual(out["seed_family"], "seed-1000")
        b.claim("lane-c", "seed-\u03b2", "struct")   # lowercase beta
        out = b.claim("lane-d", "seed-b", "struct")
        self.assertEqual(out["seed_family"], "seed-b")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "fails if margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"fails if {self.MU}argin < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"fails if {self.MU}argin < 0")


class TestCopticConfusables1844(unittest.TestCase):
    """18:44 probe: Coptic homoglyphs. The confusables table covered
    Cyrillic/Greek lookalikes (15:14) and Greek capitals (18:14) but
    not Coptic, a Greek-derived script whose letters render as Latin
    ones, so a Coptic respelling was a different identity at every
    gate."""

    MI = "\u2c99"      # Coptic small mi, glyph m
    NI = "\u2c9b"      # Coptic small ni, glyph n
    VIDA = "\u2c83"    # Coptic small vida, glyph b
    HATE = "\u2c8f"    # Coptic small hate, glyph h
    UA_CAP = "\u2ca8"  # Coptic capital ua, glyph Y
    UA = "\u2ca9"      # Coptic small ua, glyph u

    def test_duplicate_basin_and_lane_coptic_refused(self):
        b = BasinRegistry()
        b.claim("lane-h", "seed-m", "struct-b")
        with self.assertRaises(ValueError):
            b.claim("lane-x", "seed-" + self.MI, "struct-" + self.VIDA)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.HATE, "seed-2", "struct-2")
        # Capital ua (glyph Y) duplicates seed-y; capitals of the
        # small lookalikes fold through casefold (04:44: a
        # delimited capital mi is the roman M, 1000).
        b.claim("lane-y", "seed-y", "struct-y")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-" + self.UA_CAP, "struct-y")
        # 06:44: seed-m above is already seed-1000, so this
        # basin needs its own structure to stay distinct.
        b.claim("lane-q", "seed-1000", "struct-c")
        with self.assertRaises(ValueError):
            b.claim("lane-w", "seed-\u2c98", "struct-c")

    def test_blocked_member_coptic_status_key_still_gates(self):
        r = BlindRound(["prism", "phoenix"],
                       statuses={"pris" + self.MI: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # Status word spelled with Coptic vida gates as blocked.
        r = BlindRound(["prism"], statuses={"prism": self.VIDA + "locked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_coptic_refused(self):
        for original, variant in (
                ("fails if margin > 0", f"fails if {self.MI}argin > 0"),
                ("fails if none of y lanes tie",
                 f"fails if {self.NI}one of {self.UA_CAP} lanes tie")):
            h = HypothesisRegistry()
            h.register("chaos", original)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=repr(variant)):
                h.register("chaos", variant)

    def test_hypothesis_twin_coptic_same_identity(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("margin", "falsifier one")
        h.record("margin", "tie")
        with self.assertRaises(ValueError):
            h.register(self.MI + "argin", "falsifier one")
        self.assertEqual(
            h.record(self.MI + "argin", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("margin"))

    def test_blind_twin_seats_coptic_refused(self):
        with self.assertRaises(ValueError):
            BlindRound(["member", self.MI + "ember"])

    def test_nonlookalike_coptic_stays_distinct(self):
        # Gamma/pi/phi are not Latin letters; small ua is u, not y.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\u2c85", "struct")   # small gamma
        out = b.claim("lane-b", "seed-r", "struct")
        self.assertEqual(out["seed_family"], "seed-r")
        b.claim("lane-c", "seed-" + self.UA, "struct")  # small ua -> u
        out = b.claim("lane-d", "seed-y", "struct")
        self.assertEqual(out["seed_family"], "seed-y")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "fails if margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"fails if {self.MI}argin < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"fails if {self.MI}argin < 0")


class TestLisuConfusables1914(unittest.TestCase):
    """19:14 probe: Lisu (Fraser) upright letters are Latin capital
    glyphs (25 of 26; no Q in Fraser), unicase Lo with no casefold,
    so a Lisu respelling -- even a whole all-Lisu PRISM -- was a
    different identity at every gate. Turned forms stay distinct."""

    M = "\ua4df"   # Lisu ma, glyph M
    B = "\ua4d0"   # Lisu ba, glyph B
    H = "\ua4e7"   # Lisu xa, glyph H
    # Every upright form folds to its Latin capital's lowercase.
    UPRIGHT = {
        "a": "\ua4ee", "b": "\ua4d0", "c": "\ua4da", "d": "\ua4d3",
        "e": "\ua4f0", "f": "\ua4dd", "g": "\ua4d6", "h": "\ua4e7",
        "i": "\ua4f2", "j": "\ua4d9", "k": "\ua4d7", "l": "\ua4e1",
        "m": "\ua4df", "n": "\ua4e0", "o": "\ua4f3", "p": "\ua4d1",
        "r": "\ua4e3", "s": "\ua4e2", "t": "\ua4d4", "u": "\ua4f4",
        "v": "\ua4e6", "w": "\ua4ea", "x": "\ua4eb", "y": "\ua4ec",
        "z": "\ua4dc",
    }

    def test_every_upright_lisu_letter_folds(self):
        self.assertEqual(len(self.UPRIGHT), 25)
        # 04:44: a delimited Lisu roman glyph (capital shape)
        # folds to the numeral value, not the lowercase label.
        roman = {"c": "100", "d": "500", "i": "1", "l": "50",
                 "m": "1000", "v": "5", "x": "10"}
        for latin, lisu in self.UPRIGHT.items():
            b = BasinRegistry()
            b.claim("lane-a", "seed-" + roman.get(latin, latin),
                    "struct")
            with self.assertRaises(ValueError, msg=latin):
                b.claim("lane-b", "seed-" + lisu, "struct")

    def test_duplicate_basin_and_lane_lisu_refused(self):
        b = BasinRegistry()
        # 04:44: delimited Lisu M is the roman M (1000).
        b.claim("lane-h", "seed-1000", "struct-b")
        with self.assertRaises(ValueError):
            b.claim("lane-x", "seed-" + self.M, "struct-" + self.B)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.H, "seed-2", "struct-2")

    def test_blocked_member_lisu_status_key_still_gates(self):
        r = BlindRound(["prism", "phoenix"],
                       statuses={"pris" + self.M: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # Whole label respelled in Lisu upright glyphs: PRISM.
        prism_lisu = "".join(self.UPRIGHT[c] for c in "prism")
        r = BlindRound(["prism", "phoenix"],
                       statuses={prism_lisu: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # Status word spelled with Lisu ba gates as blocked.
        r = BlindRound(["prism"], statuses={"prism": self.B + "locked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_lisu_refused(self):
        for original, variant in (
                ("fails if margin > 0", f"fails if {self.M}argin > 0"),
                ("fails if blocked lanes tie",
                 f"fails if {self.B}locked lanes tie")):
            h = HypothesisRegistry()
            h.register("chaos", original)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=repr(variant)):
                h.register("chaos", variant)

    def test_hypothesis_twin_and_blind_seats_lisu_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("margin", "falsifier one")
        h.record("margin", "tie")
        with self.assertRaises(ValueError):
            h.register(self.M + "argin", "falsifier one")
        self.assertEqual(
            h.record(self.M + "argin", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("margin"))
        with self.assertRaises(ValueError):
            BlindRound(["member", self.M + "ember"])

    def test_turned_lisu_stays_distinct(self):
        # Turned (upside-down) A/P and tone marks are not Latin
        # letters; they stay distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\ua4ef", "struct")   # turned A
        out = b.claim("lane-b", "seed-a", "struct")
        self.assertEqual(out["seed_family"], "seed-a")
        b.claim("lane-c", "seed-\ua4d2", "struct")   # turned P
        out = b.claim("lane-d", "seed-p", "struct")
        self.assertEqual(out["seed_family"], "seed-p")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "fails if margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"fails if {self.M}argin < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"fails if {self.M}argin < 0")



class TestArmenianConfusables1944(unittest.TestCase):
    """19:44 probe: Armenian homoglyphs. The confusables table
    covered Cyrillic/Greek/Coptic/Lisu but not Armenian, whose
    small letters render as Latin ones (ghnoqu, dotless j, w, t,
    n, p) and whose capitals tiwn/liwn render S/L, so an Armenian
    respelling was a different identity at every gate."""

    N = "\u0578"      # Armenian small vo, glyph n
    O = "\u0585"      # Armenian small oh, glyph o
    U = "\u057d"      # Armenian small seh, glyph u
    H = "\u0570"      # Armenian small ho, glyph h
    S_CAP = "\u054f"  # Armenian capital tiwn, glyph S
    L_CAP = "\u053c"  # Armenian capital liwn, glyph L
    SMALL = {"w": "\u0561", "t": "\u0565", "q": "\u0566",
             "h": "\u0570", "j": "\u0575", "n": "\u0578",
             "u": "\u057d", "g": "\u0581", "p": "\u0584",
             "o": "\u0585"}

    def test_every_armenian_lookalike_folds(self):
        for latin, arm in self.SMALL.items():
            b = BasinRegistry()
            b.claim("lane-a", "seed-" + latin, "struct")
            with self.assertRaises(ValueError, msg=latin):
                b.claim("lane-b", "seed-" + arm, "struct")
        # Ra is a second n skeleton; capitals fold through casefold.
        b = BasinRegistry()
        b.claim("lane-a", "seed-n", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-b", "seed-\u057c", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-\u0548", "struct")  # capital vo

    def test_duplicate_basin_and_lane_armenian_refused(self):
        b = BasinRegistry()
        b.claim("lane-h", "seed-o", "struct-u")
        with self.assertRaises(ValueError):
            b.claim("lane-x", "seed-" + self.O, "struct-" + self.U)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.H, "seed-2", "struct-2")
        # Capital tiwn/liwn glyphs S/L duplicate seed-s and
        # (04:44) the roman L, struct-50.
        b.claim("lane-s", "seed-s", "struct-50")
        with self.assertRaises(ValueError):
            b.claim("lane-y", "seed-" + self.S_CAP,
                    "struct-" + self.L_CAP)

    def test_blocked_member_armenian_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism"],
                       statuses={"phoe" + self.N + "ix": "blocked"})
        with self.assertRaises(ValueError):
            r.submit("phoenix", "proposal")
        # Status word spelled with Armenian oh gates as blocked.
        r = BlindRound(["prism"],
                       statuses={"prism": "bl" + self.O + "cked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_armenian_refused(self):
        for original, variant in (
                ("fails if none > 0", f"fails if {self.N}one > 0"),
                ("fails if ghost lanes tie",
                 f"fails if \u0581host lanes tie")):
            h = HypothesisRegistry()
            h.register("chaos", original)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=repr(variant)):
                h.register("chaos", variant)

    def test_hypothesis_twin_and_blind_seats_armenian_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("none", "falsifier one")
        h.record("none", "tie")
        with self.assertRaises(ValueError):
            h.register(self.N + "one", "falsifier one")
        self.assertEqual(
            h.record(self.N + "one", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("none"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix", "phoe" + self.N + "ix"])

    def test_nonlookalike_armenian_stays_distinct(self):
        # Ben/da/zhe are not Latin letters; small tiwn is not s.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\u0562", "struct")   # small ben
        out = b.claim("lane-b", "seed-b", "struct")
        self.assertEqual(out["seed_family"], "seed-b")
        b.claim("lane-c", "seed-\u057f", "struct")   # small tiwn
        out = b.claim("lane-d", "seed-s", "struct")
        self.assertEqual(out["seed_family"], "seed-s")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "fails if none > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"fails if {self.N}one < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"fails if {self.N}one < 0")


class TestCherokeeConfusables2014(unittest.TestCase):
    """20:14 probe: Cherokee homoglyphs. The confusables table
    covered Cyrillic/Greek/Coptic/Lisu/Armenian but not Cherokee,
    whose syllabary borrowed Latin shapes (lu = M, mi = H,
    go = A, gv = E, ...), so a Cherokee respelling was a
    different identity at every gate."""

    M = "\u13b7"  # Cherokee lu, glyph M
    P = "\u13e2"  # Cherokee tlv, glyph P
    H = "\u13bb"  # Cherokee mi, glyph H
    A = "\u13aa"  # Cherokee go, glyph A
    E = "\u13ac"  # Cherokee gv, glyph E
    LOOKALIKES = {0x13AA: "a", 0x13F4: "b", 0x13DF: "c",
                  0x13A0: "d", 0x13AC: "e", 0x13C0: "g",
                  0x13BB: "h", 0x13AB: "j", 0x13E6: "k",
                  0x13DE: "l", 0x13B7: "m", 0x13E2: "p",
                  0x13A1: "r", 0x13DA: "s", 0x13A2: "t",
                  0x13E4: "v", 0x13B3: "w", 0x13A9: "y",
                  0x13C3: "z", 0x13CF: "b", 0x13E7: "d",
                  0x13C2: "h", 0x13F2: "h", 0x13A5: "i",
                  0x13D2: "r", 0x13BD: "y", 0x13D4: "w",
                  0x13E3: "g", 0x13E9: "g", 0x13F3: "g",
                  0x13B6: "g", 0x13D5: "s", 0x13DD: "l"}

    def test_every_cherokee_lookalike_folds(self):
        # 04:44: delimited Cherokee capital roman glyphs
        # (C/D/L/M/V) fold to the numeral value; the small
        # i/d/l glyphs stay lowercase labels.
        roman = {0x13DF: "100", 0x13A0: "500", 0x13DE: "50",
                 0x13B7: "1000", 0x13E4: "5"}
        for cp, latin in self.LOOKALIKES.items():
            b = BasinRegistry()
            b.claim("lane-a", "seed-" + roman.get(cp, latin),
                    "struct")
            with self.assertRaises(ValueError, msg=hex(cp)):
                b.claim("lane-b", "seed-" + chr(cp), "struct")
        # Small letters casefold up to the capital form, so the
        # small go/mi fold too.
        b = BasinRegistry()
        b.claim("lane-a", "seed-a", "struct-h")
        with self.assertRaises(ValueError):
            b.claim("lane-b", "seed-\uab7a", "struct-\uab8b")

    def test_duplicate_basin_and_lane_cherokee_refused(self):
        b = BasinRegistry()
        # 04:44: delimited Cherokee M glyph is roman M (1000).
        b.claim("lane-h", "seed-1000", "struct-p")
        with self.assertRaises(ValueError):
            b.claim("lane-x", "seed-" + self.M, "struct-" + self.P)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.H, "seed-2", "struct-2")

    def test_blocked_member_cherokee_status_key_still_gates(self):
        r = BlindRound(["prism", "phoenix"],
                       statuses={"pris" + self.M: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # Status word spelled with Cherokee gv gates as blocked.
        r = BlindRound(["prism"],
                       statuses={"prism": "block" + self.E + "d"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_cherokee_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"{self.M}{self.A}rgin > 0")

    def test_hypothesis_twin_and_blind_seats_cherokee_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("margin", "falsifier one")
        h.record("margin", "tie")
        with self.assertRaises(ValueError):
            h.register(self.M + "argin", "falsifier one")
        self.assertEqual(
            h.record(self.M + "argin", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("margin"))
        with self.assertRaises(ValueError):
            BlindRound(["member", self.M + "ember"])

    def test_nonlookalike_cherokee_stays_distinct(self):
        # Ka/he/qua are not Latin letters; se/wv digit lookalikes
        # (4/6) stay distinct by the digit-lookalike rule.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\u13a7", "struct")   # ka
        out = b.claim("lane-b", "seed-k", "struct")
        self.assertEqual(out["seed_family"], "seed-k")
        b.claim("lane-c", "seed-\u13ce", "struct")   # se, glyph 4
        out = b.claim("lane-d", "seed-4", "struct")
        self.assertEqual(out["seed_family"], "seed-4")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"{self.M}{self.A}rgin < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"{self.M}{self.A}rgin < 0")



class TestCanadianConfusables2044(unittest.TestCase):
    """20:44 probe: Canadian Aboriginal homoglyphs. The
    confusables table covered Cyrillic/Greek/Coptic/Lisu/
    Armenian/Cherokee but not Canadian syllabics, six of which
    render as Latin small letters (ka/aivilik b = b, ko = d,
    sayisi yi/hk/full stop = x), so a Canadian respelling was a
    different identity at every gate."""

    B = "\u1472"   # Canadian ka, glyph b
    D = "\u146f"   # Canadian ko, glyph d
    X = "\u1541"   # Canadian sayisi yi, glyph x
    X2 = "\u157d"  # Canadian hk, glyph x
    LOOKALIKES = {0x1472: "b", 0x15AF: "b", 0x146F: "d",
                  0x1541: "x", 0x157D: "x", 0x166E: "x"}

    def test_every_canadian_lookalike_folds(self):
        for cp, latin in self.LOOKALIKES.items():
            b = BasinRegistry()
            b.claim("lane-a", "seed-" + latin, "struct")
            with self.assertRaises(ValueError, msg=hex(cp)):
                b.claim("lane-c", "seed-" + chr(cp), "struct")

    def test_duplicate_basin_and_lane_canadian_refused(self):
        b = BasinRegistry()
        b.claim("lane-b", "seed-b", "struct-d")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.B, "struct-" + self.D)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.B, "seed-2", "struct-2")

    def test_blocked_member_canadian_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism"],
                       statuses={"phoeni" + self.X: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("phoenix", "proposal")
        # Full stop (Po) folds to x, not vanishing punctuation.
        r = BlindRound(["phoenix"],
                       statuses={"phoeni\u166e": "blocked"})
        with self.assertRaises(ValueError):
            r.submit("phoenix", "proposal")
        # Status word spelled with Canadian ka gates as blocked.
        r = BlindRound(["prism"],
                       statuses={"prism": self.B + "locked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_canadian_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "box > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"{self.B}o{self.X} > 0")

    def test_hypothesis_twin_and_blind_seats_canadian_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box", "falsifier one")
        h.record("box", "tie")
        with self.assertRaises(ValueError):
            h.register(self.B + "o" + self.X, "falsifier one")
        self.assertEqual(
            h.record(self.B + "o" + self.X, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix", "phoeni" + self.X2])

    def test_nonlookalike_canadian_stays_distinct(self):
        # A/ki/ta are not Latin letters.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\u140a", "struct")   # a
        out = b.claim("lane-c", "seed-a", "struct")
        self.assertEqual(out["seed_family"], "seed-a")
        b.claim("lane-d", "seed-\u146d", "struct")   # ki
        out = b.claim("lane-e", "seed-k", "struct")
        self.assertEqual(out["seed_family"], "seed-k")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "box > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"{self.B}o{self.X} < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"{self.B}o{self.X} < 0")

class TestEnclosedLetters2114(unittest.TestCase):
    """21:14 probe: enclosed Latin letters NFKC does not fold.
    Circled/squared capitals fold via NFKC, but negative circled,
    negative squared, and regional indicators stay So symbols and
    vanished as non-alphanumeric, so an enclosed respelling was a
    different identity at every gate."""

    B = "\U0001f171"   # negative squared B
    D = "\U0001f173"   # negative squared D
    M = "\U0001f15c"   # negative circled M
    X = "\U0001f1fd"   # regional indicator X
    BASES = (0x1F150, 0x1F170, 0x1F1E6)

    def test_every_enclosed_letter_folds(self):
        # 04:44: a delimited enclosed roman capital folds to
        # the numeral value, like the circled form via NFKC.
        roman = {"c": "100", "d": "500", "i": "1", "l": "50",
                 "m": "1000", "v": "5", "x": "10"}
        for base in self.BASES:
            for i in range(26):
                latin = chr(ord("a") + i)
                b = BasinRegistry()
                b.claim("lane-a",
                        "seed-" + roman.get(latin, latin), "struct")
                with self.assertRaises(ValueError, msg=hex(base + i)):
                    b.claim("lane-c", "seed-" + chr(base + i), "struct")

    def test_duplicate_basin_and_lane_enclosed_refused(self):
        b = BasinRegistry()
        # 04:44: delimited enclosed D is the roman D (500).
        b.claim("lane-b", "seed-b", "struct-500")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.B, "struct-" + self.D)
        with self.assertRaises(ValueError):
            b.claim("lane-" + self.B, "seed-2", "struct-2")

    def test_blocked_member_enclosed_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism"],
                       statuses={"pris" + self.M: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # All-enclosed PRISM is the member, not an empty name.
        r = BlindRound(["prism"], statuses={
            "\U0001f15f\U0001f161\U0001f158\U0001f162" + self.M:
            "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")
        # Status word spelled with negative-squared B gates.
        r = BlindRound(["prism"],
                       statuses={"prism": self.B + "locked"})
        with self.assertRaises(ValueError):
            r.submit("prism", "proposal")

    def test_retune_same_falsifier_enclosed_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "box > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"{self.B}o{self.X} > 0")

    def test_hypothesis_twin_and_blind_seats_enclosed_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box", "falsifier one")
        h.record("box", "tie")
        with self.assertRaises(ValueError):
            h.register(self.B + "o" + self.X, "falsifier one")
        self.assertEqual(
            h.record(self.B + "o" + self.X, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix", "phoeni" + self.X])

    def test_nonletter_enclosed_stays_distinct(self):
        # Crossed P folds to p since 01:44 Dec 20 (covered
        # by TestCrossedP0144 at the end); a distinct
        # letter stays distinct. Multi-letter squared
        # words fold since 22:44, covered by
        # TestSquaredWords2244 below.
        b = BasinRegistry()
        b.claim("lane-a", "seed-\U0001f18a", "struct")  # crossed P
        out = b.claim("lane-c", "seed-q", "struct")
        self.assertEqual(out["seed_family"], "seed-q")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "box > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"{self.B}o{self.X} < 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"{self.B}o{self.X} < 0")


class TestEnclosedDigits2144(unittest.TestCase):
    """21:44: enclosed digits NFKC does not fold fold to value.

    NFKC folds circled digits 0-20, parenthesized digits, and
    digit-full-stop, but leaves negative circled 11-20/0, double
    circled 1-10, dingbat circled/negative/sans-serif 1-10/0,
    and circled 10-80 on black square as category-No characters,
    so they survived as a distinct identity at every gate.
    """

    ONE = "\u2776"     # dingbat negative circled 1
    ZERO = "\u24ff"    # negative circled 0
    ELEVEN = "\u24eb"  # negative circled 11
    TEN_BS = "\u3248"  # circled 10 on black square
    # (code point, numeric value) for all 61 enclosed forms.
    FORMS = (
        [(0x24EB + i, 11 + i) for i in range(10)]
        + [(0x24F5 + i, 1 + i) for i in range(10)]
        + [(0x24FF, 0)]
        + [(base + i, 1 + i)
           for base in (0x2776, 0x2780, 0x278A) for i in range(10)]
        + [(0x1F10B, 0), (0x1F10C, 0)]
        + [(0x3248 + i, 10 * (i + 1)) for i in range(8)])

    def test_every_enclosed_digit_folds_to_value(self):
        self.assertEqual(len(self.FORMS), 61)
        for cp, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=hex(cp)):
                b.claim("lane-c", "seed-" + chr(cp), "struct")

    def test_duplicate_basin_and_lane_enclosed_digit_refused(self):
        b = BasinRegistry()
        b.claim("lane1", "seed-1", "struct-11")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.ONE,
                    "struct-" + self.ELEVEN)
        with self.assertRaises(ValueError):
            b.claim("lane" + self.ONE, "seed-2", "struct-2")
        b = BasinRegistry()
        b.claim("lane-a", "seed-10", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.TEN_BS, "struct")

    def test_blocked_member_enclosed_digit_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism1"],
                       statuses={"prism" + self.ONE: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism1", "proposal")

    def test_retune_same_falsifier_enclosed_digit_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"margin > {self.ZERO}")

    def test_hypothesis_twin_and_blind_seats_enclosed_digit_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box1", "falsifier one")
        h.record("box1", "tie")
        with self.assertRaises(ValueError):
            h.register("box" + self.ONE, "falsifier one")
        self.assertEqual(
            h.record("box" + self.ONE, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box1"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1", "phoenix" + self.ONE])

    def test_distinct_values_and_non_enclosed_numbers_stay_distinct(self):
        # Distinct enclosed values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct")
        out = b.claim("lane-c", "seed-\u2777", "struct")  # neg circled 2
        self.assertEqual(out["seed_family"], "seed-2")
        # Non-numeric CJK ideographs are not folded; CJK number
        # ideographs fold since 23:14, covered by
        # TestCjkNumberIdeographs2314 below.
        out = b.claim("lane-e", "seed-\u4eba", "struct")  # person
        self.assertEqual(out["seed_family"], "seed-\u4eba")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"margin > {self.ONE}")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"margin > {self.ONE}")


class TestNumberForms2214(unittest.TestCase):
    """22:14: every Unicode number character folds to its value.

    Nd digit scripts folded at 17:14 and enclosed digits at
    21:44, but No/Nl number forms NFKC leaves as themselves
    (Ethiopic/Tamil/Malayalam numbers, early/late-form Roman
    numerals, ideographic zero, Tibetan half digits, runic
    number symbols, ...) survived as a distinct identity at
    every gate -- the residual named in the 21:44 note.
    """

    ONE = "\u1369"    # Ethiopic digit one (No)
    TEN = "\u1372"    # Ethiopic number ten (No)
    ZERO = "\u3007"   # ideographic number zero (Nl)
    HALF = "\u0f2a"   # Tibetan digit half one, 0.5 (No)
    # (code point, numeric value) across scripts and both
    # remaining number categories.
    FORMS = (
        (0x1369, 1), (0x1372, 10), (0x137B, 100), (0x137C, 10000),
        (0x0BF0, 10), (0x0BF1, 100), (0x0BF2, 1000),   # Tamil
        (0x0D70, 10), (0x0D71, 100),                   # Malayalam
        (0x2180, 1000), (0x2181, 5000), (0x2185, 6),
        (0x2186, 50),                                  # Roman forms
        (0x3007, 0), (0x16EE, 17),                     # ideo 0, runic
        (0x17F1, 1), (0x10107, 1),                     # Khmer, Aegean
        (0x0F2A, 0.5), (0x0F2B, 1.5),                  # Tibetan half
        (0x10140, 0.25),                               # Greek quarter
    )

    def test_number_forms_fold_to_value(self):
        for cp, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=hex(cp)):
                b.claim("lane-c", "seed-" + chr(cp), "struct")

    def test_duplicate_basin_and_lane_number_form_refused(self):
        b = BasinRegistry()
        b.claim("lane1", "seed-1", "struct-10")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.ONE,
                    "struct-" + self.TEN)
        with self.assertRaises(ValueError):
            b.claim("lane" + self.ONE, "seed-2", "struct-2")
        b = BasinRegistry()
        b.claim("lane-a", "seed-10", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-\u0bf0", "struct")  # Tamil ten

    def test_blocked_member_number_form_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism1"],
                       statuses={"prism" + self.ONE: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism1", "proposal")

    def test_retune_same_falsifier_number_form_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"margin > {self.ZERO}")
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.5")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"margin > {self.HALF}")

    def test_hypothesis_twin_and_blind_seats_number_form_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box1", "falsifier one")
        h.record("box1", "tie")
        with self.assertRaises(ValueError):
            h.register("box" + self.ONE, "falsifier one")
        self.assertEqual(
            h.record("box" + self.ONE, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box1"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1", "phoenix" + self.ONE])

    def test_distinct_values_and_letter_numbers_stay_distinct(self):
        # Distinct number-form values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct")
        out = b.claim("lane-c", "seed-\u136a", "struct")  # Ethiopic 2
        self.assertEqual(out["seed_family"], "seed-2")
        # Non-numeric ideographs are not folded: CJK person
        # stays its own identity (number ideographs fold since
        # 23:14, covered below).
        out = b.claim("lane-d", "seed-\u4eba", "struct")
        self.assertEqual(out["seed_family"], "seed-\u4eba")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"margin > {self.ONE}")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"margin > {self.ONE}")


class TestSquaredWords2244(unittest.TestCase):
    """22:44: multi-letter squared words fold to their word.

    NFKC folds squared HV/MV/SD/SS/PPV/WC but leaves negative
    squared IC/PA/SA/AB/WC, squared CL/COOL/FREE/ID/NEW/NG/OK/
    SOS/UP!/VS, and the broadcast squared forms (3D, 2K/4K/8K,
    5.1/7.1/22.2, 60P/120P, small d, HC, HDR, HI-RES, LOSSLESS,
    SHV, UHD, VOD) as So symbols, so they vanished as
    non-alphanumeric at every gate -- the residual named in
    the 21:14/22:14 notes.
    """

    FREE = "\U0001f193"   # squared FREE
    OK = "\U0001f197"     # squared OK
    WORDS = {
        0x1F18B: "ic", 0x1F18C: "pa", 0x1F18D: "sa",
        0x1F18E: "ab", 0x1F18F: "wc",
        0x1F191: "cl", 0x1F192: "cool", 0x1F193: "free",
        0x1F194: "id", 0x1F195: "new", 0x1F196: "ng",
        0x1F197: "ok", 0x1F198: "sos", 0x1F199: "up",
        0x1F19A: "vs",
        0x1F19B: "3d", 0x1F19D: "2k", 0x1F19E: "4k",
        0x1F19F: "8k", 0x1F1A0: "5.1", 0x1F1A1: "7.1",
        0x1F1A2: "22.2", 0x1F1A3: "60p", 0x1F1A4: "120p",
        0x1F1A5: "d", 0x1F1A6: "hc", 0x1F1A7: "hdr",
        0x1F1A8: "hi-res", 0x1F1A9: "lossless",
        0x1F1AA: "shv", 0x1F1AB: "uhd", 0x1F1AC: "vod",
    }

    def test_every_squared_word_folds(self):
        for cp, word in self.WORDS.items():
            b = BasinRegistry()
            b.claim("lane-a", "seed-" + word, "struct")
            with self.assertRaises(ValueError, msg=hex(cp)):
                b.claim("lane-c", "seed-" + chr(cp), "struct")

    def test_duplicate_basin_and_lane_squared_word_refused(self):
        b = BasinRegistry()
        b.claim("lanefree", "seed-free", "struct-ok")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.FREE,
                    "struct-" + self.OK)
        with self.assertRaises(ValueError):
            b.claim("lane" + self.FREE, "seed-2", "struct-2")
        b = BasinRegistry()
        b.claim("lane-a", "seed-8k", "struct-5.1")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-\U0001f19f",
                    "struct-\U0001f1a0")

    def test_blocked_member_squared_word_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prismfree"],
                       statuses={"prism" + self.FREE: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prismfree", "proposal")
        # A squared word alone is the member, not an empty name.
        r = BlindRound(["free"], statuses={self.FREE: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("free", "proposal")

    def test_retune_same_falsifier_squared_word_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "free > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"{self.FREE} > 0")

    def test_hypothesis_twin_and_blind_seats_squared_word_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("boxfree", "falsifier one")
        h.record("boxfree", "tie")
        with self.assertRaises(ValueError):
            h.register("box" + self.FREE, "falsifier one")
        self.assertEqual(
            h.record("box" + self.FREE, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("boxfree"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenixfree", "phoenix" + self.FREE])

    def test_distinct_words_and_residuals_stay_distinct(self):
        # Distinct squared words are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-free", "struct")
        out = b.claim("lane-c", "seed-" + self.OK, "struct")
        self.assertEqual(out["seed_family"], "seed-ok")
        # Crossed P folds to p since 01:44 Dec 20;
        # squared second screen folds to 2-scr since
        # 02:14 Dec 20 (its glyph spells "2nd SCR").
        out = b.claim("lane-d", "seed-\U0001f18a", "struct")
        self.assertEqual(out["seed_family"], "seed-p")
        out = b.claim("lane-e", "seed-\U0001f19c", "struct")
        self.assertEqual(out["seed_family"], "seed-2-scr")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "free > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"{self.OK} > 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"{self.OK} > 0")


class TestCjkNumberIdeographs2314(unittest.TestCase):
    """23:14: CJK number ideographs fold to their value.

    The 22:14 fold keyed on the three number categories
    (Nd/No/Nl), but 81 characters carry a Unicode numeric
    value in a letter category (Lo): CJK one/two/.../ten/
    hundred/thousand/ten-thousand, the formal financial
    forms, zero, and compatibility/rare variants -- so they
    survived as a distinct identity at every gate, the
    residual named in the 22:14/22:44 notes.
    """

    ONE = "\u4e00"    # CJK one (Lo)
    TEN = "\u5341"    # CJK ten (Lo)
    ZERO = "\u96f6"   # CJK zero (Lo)
    # (code point, numeric value) across plain, formal
    # financial, and compatibility forms.
    FORMS = (
        (0x96F6, 0), (0x4E00, 1), (0x4E8C, 2), (0x4E09, 3),
        (0x56DB, 4), (0x4E94, 5), (0x516D, 6), (0x4E03, 7),
        (0x516B, 8), (0x4E5D, 9), (0x5341, 10), (0x5EFF, 20),
        (0x767E, 100), (0x5343, 1000), (0x4E07, 10000),
        (0x4EBF, 100000000), (0x5146, 1000000000000),
        (0x58F9, 1), (0x8D30, 2), (0x53C1, 3),  # formal 1/2/3
        (0x62FE, 10), (0x4F70, 100), (0x4EDF, 1000),
        (0x842C, 10000), (0x5104, 100000000),
        (0xF9D1, 6), (0xF9B2, 0),  # compatibility six/zero
    )

    def test_cjk_number_ideographs_fold_to_value(self):
        for cp, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=hex(cp)):
                b.claim("lane-c", "seed-" + chr(cp), "struct")

    def test_duplicate_basin_and_lane_cjk_number_refused(self):
        b = BasinRegistry()
        b.claim("lane1", "seed-1", "struct-10")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.ONE,
                    "struct-" + self.TEN)
        with self.assertRaises(ValueError):
            b.claim("lane" + self.ONE, "seed-2", "struct-2")

    def test_blocked_member_cjk_number_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism1"],
                       statuses={"prism" + self.ONE: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism1", "proposal")

    def test_retune_same_falsifier_cjk_number_refused(self):
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        with self.assertRaises(ValueError):
            h.register("chaos", f"margin > {self.ZERO}")

    def test_hypothesis_twin_and_blind_seats_cjk_number_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box1", "falsifier one")
        h.record("box1", "tie")
        with self.assertRaises(ValueError):
            h.register("box" + self.ONE, "falsifier one")
        self.assertEqual(
            h.record("box" + self.ONE, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box1"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1", "phoenix" + self.ONE])

    def test_distinct_values_and_ideographs_stay_distinct(self):
        # Distinct CJK values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct")
        out = b.claim("lane-c", "seed-\u4e8c", "struct")  # CJK two
        self.assertEqual(out["seed_family"], "seed-2")
        # Non-numeric ideographs are not folded.
        out = b.claim("lane-d", "seed-\u4eba", "struct")  # person
        self.assertEqual(out["seed_family"], "seed-\u4eba")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"margin > {self.ONE}")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"margin > {self.ONE}")


class TestFractionSpellings2344(unittest.TestCase):
    """23:44: fraction spellings fold to their value.

    Vulgar fractions are No characters with a numeric value
    (one-half sign = 0.5), but NFKC runs before the numeric
    fold and respells them digit + fraction slash + digit, so
    the fold never saw them; typed fractions (1/2, 2/4) never
    folded either -- the residual named in the 22:14/22:44/
    23:14 notes. In a falsifier the fraction slash dropped
    out, fingerprinting "margin > one-half sign" as
    "margin>12".
    """

    HALF = "½"      # vulgar fraction one half
    QUARTER = "¼"   # vulgar fraction one quarter
    # (spelling, value) across vulgar and typed forms.
    FORMS = (
        ("½", "0.5"), ("¼", "0.25"), ("¾", "0.75"),
        ("⅛", "0.125"), ("⅓", "0.3333333333333333"),
        ("1/2", "0.5"), ("2/4", "0.5"), ("3/4", "0.75"),
        ("1⁄2", "0.5"), ("1÷2", "0.5"), ("10/2", "5"),
        ("1.5/3", "0.5"),
    )

    def test_fraction_spellings_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_fraction_refused(self):
        b = BasinRegistry()
        b.claim("lane0.5", "seed-0.5", "struct-0.25")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-" + self.HALF,
                    "struct-" + self.QUARTER)
        with self.assertRaises(ValueError):
            b.claim("lane" + self.HALF, "seed-2", "struct-2")

    def test_blocked_member_fraction_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism0.5"],
                       statuses={"prism" + self.HALF: "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism0.5", "proposal")

    def test_retune_same_falsifier_fraction_refused(self):
        for spelling in (self.HALF, "1/2", "2/4"):
            h = HypothesisRegistry()
            h.register("chaos", "margin > 0.5")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", f"margin > {spelling}")

    def test_hypothesis_twin_and_blind_seats_fraction_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box0.5", "falsifier one")
        h.record("box0.5", "tie")
        with self.assertRaises(ValueError):
            h.register("box" + self.HALF, "falsifier one")
        self.assertEqual(
            h.record("box" + self.HALF, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box0.5"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix0.5", "phoenix" + self.HALF])

    def test_distinct_values_and_chains_stay_distinct(self):
        # Distinct fraction values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.5", "struct")
        out = b.claim("lane-c", "seed-⅓", "struct")  # one third
        self.assertEqual(
            out["seed_family"], "seed-0-3333333333333333")
        # Division by zero has no value; left as spelled.
        out = b.claim("lane-d", "seed-1/0", "struct")
        self.assertEqual(out["seed_family"], "seed-1-0")
        # Slash chains (dates) are not half-folded.
        out = b.claim("lane-e", "seed-12/18/2026", "struct")
        self.assertEqual(out["seed_family"], "seed-12-18-2026")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.5")
        h.record("chaos", "falsified")
        out = h.register("chaos", f"margin > {self.QUARTER}")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], f"margin > {self.QUARTER}")


class TestPercentSpellings0014(unittest.TestCase):
    """00:14 (Dec 19): percent spellings fold to their value.

    50% is the value 0.5, 500 permille and 5000
    per-ten-thousand likewise, but the numeric fold folded
    only the digit spelling and the sign survived as
    punctuation -- the residual named since 17:44. In a
    falsifier the percent sign was kept as a claim symbol,
    fingerprinting "margin > 50%" as "margin>50%".
    """

    # (spelling, value) across percent/permille forms.
    FORMS = (
        ("50%", "0.5"), ("25\uff05", "0.25"), ("75\ufe6a", "0.75"),
        ("50\u066a", "0.5"), ("12.5%", "0.125"), ("5%", "0.05"),
        ("100%", "1"), ("1,000%", "10"), ("1/2%", "0.005"),
        ("500\u2030", "0.5"), ("250\u2030", "0.25"),
        ("5000\u2031", "0.5"), ("50 %", "0.5"), (".5%", "0.005"),
    )

    def test_percent_spellings_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_percent_refused(self):
        b = BasinRegistry()
        b.claim("lane0.5", "seed-0.5", "struct-0.25")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-50%", "struct-25\uff05")
        with self.assertRaises(ValueError):
            b.claim("lane50%", "seed-2", "struct-2")

    def test_blocked_member_percent_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism0.5"],
                       statuses={"prism50%": "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism0.5", "proposal")

    def test_retune_same_falsifier_percent_refused(self):
        for spelling in ("50%", "500\u2030", "5000\u2031"):
            h = HypothesisRegistry()
            h.register("chaos", "margin > 0.5")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", f"margin > {spelling}")

    def test_hypothesis_twin_and_blind_seats_percent_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box0.5", "falsifier one")
        h.record("box0.5", "tie")
        with self.assertRaises(ValueError):
            h.register("box50%", "falsifier one")
        self.assertEqual(
            h.record("box50%", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("box0.5"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix0.5", "phoenix50%"])

    def test_distinct_values_and_modulo_stay_distinct(self):
        # Distinct percent values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.5", "struct")
        out = b.claim("lane-c", "seed-5%", "struct")  # 0.05
        self.assertEqual(out["seed_family"], "seed-0-05")
        # Compact modulo has no percent value; left as spelled.
        out = b.claim("lane-d", "seed-50%5", "struct")
        self.assertEqual(out["seed_family"], "seed-50-5")
        # Sign chains are not half-folded.
        out = b.claim("lane-e", "seed-50%%", "struct")
        self.assertEqual(out["seed_family"], "seed-50")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.5")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 25%")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 25%")


class TestScientificSpellings0044(unittest.TestCase):
    """00:44 (Dec 19): scientific-notation spellings fold.

    1e3 is the value 1000 and 1e-3 is 0.001, but the numeric
    fold folded only the mantissa digits and the exponent
    survived as a letter-plus-digits identity -- the scientific
    residual named since 17:44. In a falsifier the exponent
    sign dropped, fingerprinting "margin > 1e-3" as
    "margin>1e3", alike with 1e3 itself.
    """

    # (spelling, value) across mantissa/exponent forms.
    FORMS = (
        ("1e3", "1000"), ("1E3", "1000"), ("1.0e3", "1000"),
        ("10e2", "1000"), ("1e+3", "1000"), ("1e03", "1000"),
        ("1.5e1", "15"), (".5e1", "5"), ("1e0", "1"),
        ("1e-3", "0.001"), ("1e\u22123", "0.001"),
        ("2.5e-1", "0.25"), ("1,000e3", "1000000"),
        ("1e3/2", "500"), ("1e3%", "10"),
        ("1\u04353", "1000"),  # Cyrillic e
    )

    def test_scientific_spellings_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_scientific_refused(self):
        b = BasinRegistry()
        b.claim("lane1000", "seed-1000", "struct-0.001")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e3", "struct-1e-3")
        with self.assertRaises(ValueError):
            b.claim("lane1e3", "seed-2", "struct-2")

    def test_blocked_member_scientific_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism1000"],
                       statuses={"prism1e3": "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism1000", "proposal")

    def test_retune_same_falsifier_scientific_refused(self):
        for spelling, value in (("1e3", "1000"),
                                ("1e-3", "0.001")):
            h = HypothesisRegistry()
            h.register("chaos", f"margin > {value}")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", f"margin > {spelling}")

    def test_hypothesis_twin_and_blind_seats_scientific_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box1000", "falsifier one")
        h.record("box1000", "tie")
        with self.assertRaises(ValueError):
            h.register("box1e3", "falsifier one")
        self.assertEqual(
            h.record("box1e3", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("box1000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1000", "phoenix1e3"])

    def test_distinct_values_and_words_stay_distinct(self):
        # Distinct scientific values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1000", "struct")
        out = b.claim("lane-c", "seed-1e4", "struct")
        self.assertEqual(out["seed_family"], "seed-10000")
        # A bare e with no exponent digits is a word, not notation.
        out = b.claim("lane-d", "seed-1east", "struct")
        self.assertEqual(out["seed_family"], "seed-1east")
        # Dotted chains and separator pairs are not half-folded.
        out = b.claim("lane-e", "seed-1.5.2e3", "struct")
        self.assertEqual(out["seed_family"], "seed-1-5-2e3")
        out = b.claim("lane-f", "seed-1,05e3", "struct")
        self.assertEqual(out["seed_family"], "seed-1-05e3")
        # Exponents past 999 stay as spelled, never expanded.
        out = b.claim("lane-g", "seed-1e100000", "struct")
        self.assertEqual(out["seed_family"], "seed-1e100000")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 2e3")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 2e3")


class TestRadixSpellings0114(unittest.TestCase):
    """01:14 (Dec 19): radix spellings fold to their value.

    0x10 is the value 16, 0b1010 is 10, and 0o17 is 15, but
    the numeric fold folded only the leading zero and the
    radix letters survived as a letter-plus-digits identity
    -- the hex residual named since 17:44.
    """

    # (spelling, value) across radix forms.
    FORMS = (
        ("0x10", "16"), ("0X10", "16"), ("0xff", "255"),
        ("0xFF", "255"), ("0x010", "16"), ("0x0", "0"),
        ("0b1010", "10"), ("0B1010", "10"), ("0b0", "0"),
        ("0o17", "15"), ("0O17", "15"), ("0o0", "0"),
        ("0x1e3", "483"),  # hex digits, not scientific 0x1000
        ("0x10/2", "8"), ("0x10%", "0.16"),
        ("0\u044510", "16"),  # Cyrillic kha renders x
    )

    def test_radix_spellings_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_radix_refused(self):
        b = BasinRegistry()
        b.claim("lane16", "seed-16", "struct-10")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-0x10", "struct-0b1010")
        with self.assertRaises(ValueError):
            b.claim("lane0x10", "seed-2", "struct-2")

    def test_blocked_member_radix_status_key_still_gates(self):
        r = BlindRound(["phoenix", "prism16"],
                       statuses={"prism0x10": "blocked"})
        with self.assertRaises(ValueError):
            r.submit("prism16", "proposal")

    def test_retune_same_falsifier_radix_refused(self):
        for spelling, value in (("0x10", "16"),
                                ("0b1010", "10"),
                                ("0o17", "15")):
            h = HypothesisRegistry()
            h.register("chaos", f"margin > {value}")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", f"margin > {spelling}")

    def test_hypothesis_twin_and_blind_seats_radix_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box16", "falsifier one")
        h.record("box16", "tie")
        with self.assertRaises(ValueError):
            h.register("box0x10", "falsifier one")
        self.assertEqual(
            h.record("box0x10", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("box16"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix16", "phoenix0x10"])

    def test_distinct_values_and_words_stay_distinct(self):
        # Distinct radix values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-16", "struct")
        out = b.claim("lane-c", "seed-0x11", "struct")  # 17
        self.assertEqual(out["seed_family"], "seed-17")
        # A prefix with no valid digits is a word, not a literal.
        out = b.claim("lane-d", "seed-0xZZ", "struct")
        self.assertEqual(out["seed_family"], "seed-0xzz")
        # An invalid digit for the radix is not half-folded.
        out = b.claim("lane-e", "seed-0b10102", "struct")
        self.assertEqual(out["seed_family"], "seed-0b10102")
        out = b.claim("lane-f", "seed-0o8", "struct")
        self.assertEqual(out["seed_family"], "seed-0o8")
        # Dotted chains are not half-folded.
        out = b.claim("lane-g", "seed-0x10.5", "struct")
        self.assertEqual(out["seed_family"], "seed-0x10-5")
        # Literals past 999 digits stay as spelled.
        out = b.claim("lane-h", "seed-0x" + "f" * 1001, "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0x" + "f" * 1001)
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 16")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 0x11")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 0x11")


class TestMixedPercentWord0144(unittest.TestCase):
    """01:44 (Dec 19): mixed numbers and the percent word fold.

    1 1/2 is the value 1.5 and 50 percent / 50 per cent is
    0.5, but the fraction pass folded only the fraction part
    (1 1/2 -> "1 0.5") and the percent word survived as
    letters -- the residuals named since 23:44/00:14.
    """

    # (spelling, value) across mixed and percent-word forms.
    FORMS = (
        ("1 1/2", "1.5"), ("2 3/4", "2.75"), ("10 1/4", "10.25"),
        ("0 1/2", "0.5"), ("1 2/2", "2"), ("1,000 1/2", "1000.5"),
        ("1 \u00bd", "1.5"),  # spaced vulgar half
        ("50 percent", "0.5"), ("50 per cent", "0.5"),
        ("50percent", "0.5"), ("50 per-cent", "0.5"),
        ("50 PERCENT", "0.5"), ("50 percents", "0.5"),
        ("25 percent", "0.25"), ("1000 percent", "10"),
        ("0.5 percent", "0.005"), ("1/2 percent", "0.005"),
        ("1 1/2 percent", "0.015"),
        ("50 p\u0435rcent", "0.5"),  # Cyrillic e renders e
    )

    def test_mixed_and_percent_word_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_mixed_refused(self):
        b = BasinRegistry()
        b.claim("lane1.5", "seed-1.5", "struct-0.5")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1 1/2", "struct-50 percent")
        with self.assertRaises(ValueError):
            b.claim("lane1 1/2", "seed-2", "struct-2")

    def test_blocked_member_mixed_percent_word_key_still_gates(self):
        for member, key in (("prism1.5", "prism1 1/2"),
                            ("prism0.5", "prism50 percent"),
                            ("prism0.5", "prism50 per cent")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_mixed_percent_word_refused(self):
        for spelling, value in (("1 1/2", "1.5"),
                                ("50 percent", "0.5"),
                                ("50 per cent", "0.5")):
            h = HypothesisRegistry()
            h.register("chaos", f"margin > {value}")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", f"margin > {spelling}")

    def test_hypothesis_twin_and_blind_seats_mixed_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box0.5", "falsifier one")
        h.record("box0.5", "tie")
        with self.assertRaises(ValueError):
            h.register("box50 percent", "falsifier one")
        self.assertEqual(
            h.record("box50 per cent", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box0.5"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix1.5", "phoenix1 1/2"])

    def test_distinct_values_and_words_stay_distinct(self):
        # Distinct mixed/percent values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5", "struct")
        out = b.claim("lane-c", "seed-1 1/3", "struct")
        self.assertEqual(out["seed_family"],
                         "seed-1-3333333333333333")
        out = b.claim("lane-d", "seed-25 percent", "struct")
        self.assertEqual(out["seed_family"], "seed-0-25")
        # Lookalike words are not the percent word.
        out = b.claim("lane-e", "seed-50 percentile", "struct")
        self.assertEqual(out["seed_family"], "seed-50-percentile")
        out = b.claim("lane-f", "seed-50 percentage", "struct")
        self.assertEqual(out["seed_family"], "seed-50-percentage")
        out = b.claim("lane-g", "seed-50 per center", "struct")
        self.assertEqual(out["seed_family"], "seed-50-per-center")
        # Zero denominator and slash chains are not half-folded.
        out = b.claim("lane-h", "seed-1 1/0", "struct")
        self.assertEqual(out["seed_family"], "seed-1-1-0")
        out = b.claim("lane-i", "seed-1 1/2/3", "struct")
        self.assertEqual(out["seed_family"], "seed-1-1-2-3")
        # Hyphen form is also subtraction; spaceless vulgar is
        # respelled by NFKC as the improper fraction 11/2.
        out = b.claim("lane-j", "seed-1-1/2", "struct")
        self.assertEqual(out["seed_family"], "seed-1-0-5")
        out = b.claim("lane-k", "seed-1\u00bd", "struct")
        self.assertEqual(out["seed_family"], "seed-5-5")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1.5")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1 1/3")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 1 1/3")

class TestPermilleWord0214(unittest.TestCase):
    """02:14 (Dec 19): the permille/permyriad words fold.

    The signs folded since 00:14 (500 permille-sign = 0.5),
    but the words survived as letters -- the residual named
    at 01:44.
    """

    # (spelling, value) across permille/permyriad word forms.
    FORMS = (
        ("500 permille", "0.5"), ("500 per mille", "0.5"),
        ("500permille", "0.5"), ("500 per-mille", "0.5"),
        ("500 PERMILLE", "0.5"), ("500 permilles", "0.5"),
        ("250 permille", "0.25"), ("1000 permille", "1"),
        ("5000 permyriad", "0.5"), ("5000 per myriad", "0.5"),
        ("5000 per-myriad", "0.5"), ("2500 per myriad", "0.25"),
        ("0.5 permille", "0.0005"), ("1/2 permille", "0.0005"),
        ("1 1/2 permille", "0.0015"),
        ("500 p\u0435rmille", "0.5"),  # Cyrillic e renders e
    )

    def test_permille_word_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_permille_word_refused(self):
        b = BasinRegistry()
        b.claim("lane0.5", "seed-0.5", "struct-0.25")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-500 permille",
                    "struct-250 per mille")
        with self.assertRaises(ValueError):
            b.claim("lane500 permille", "seed-2", "struct-2")

    def test_blocked_member_permille_word_key_still_gates(self):
        for member, key in (("prism0.5", "prism500 permille"),
                            ("prism0.5", "prism500 per mille"),
                            ("prism0.5", "prism5000 per myriad")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_permille_word_refused(self):
        for spelling in ("500 permille", "500 per mille",
                         "5000 per myriad"):
            h = HypothesisRegistry()
            h.register("chaos", "margin > 0.5")
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", f"margin > {spelling}")

    def test_hypothesis_twin_and_blind_seats_permille_refused(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box0.5", "falsifier one")
        h.record("box0.5", "tie")
        with self.assertRaises(ValueError):
            h.register("box500 permille", "falsifier one")
        self.assertEqual(
            h.record("box5000 per myriad", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box0.5"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix0.5", "phoenix500 permille"])

    def test_distinct_values_and_words_stay_distinct(self):
        # Distinct permille values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.5", "struct")
        out = b.claim("lane-c", "seed-250 permille", "struct")
        self.assertEqual(out["seed_family"], "seed-0-25")
        out = b.claim("lane-d", "seed-5000 permille", "struct")
        self.assertEqual(out["seed_family"], "seed-5")
        # Lookalike words are not the permille word.
        out = b.claim("lane-e", "seed-500 permill", "struct")
        self.assertEqual(out["seed_family"], "seed-500-permill")
        out = b.claim("lane-f", "seed-500 permilleage", "struct")
        self.assertEqual(out["seed_family"],
                         "seed-500-permilleage")
        # 04:14: per-million folds to its value now.
        out = b.claim("lane-g", "seed-500 per million", "struct")
        self.assertEqual(out["seed_family"], "seed-0-0005")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.5")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 250 permille")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 250 permille")



class TestNumberWords0244(unittest.TestCase):
    """02:44 (Dec 19): spelled-out cardinal numbers fold.

    Fifty is the value 50 and twenty-one is 21, but the words
    survived as letters -- the spelled-out residual named at
    02:14. Superscript/subscript digits already folded (NFKC).
    """

    # (spelling, value) across cardinal word forms.
    FORMS = (
        ("fifty", "50"), ("one", "1"), ("zero", "0"),
        ("twenty-one", "21"), ("twenty one", "21"),
        ("TWENTY-ONE", "21"), ("twenty_one", "21"),
        ("one hundred", "100"),
        ("one hundred and five", "105"),
        ("one-hundred-and-twenty-one", "121"),
        ("a hundred", "100"), ("a thousand", "1000"),
        ("fifteen hundred", "1500"),
        ("one thousand and five", "1005"),
        ("nine hundred ninety-nine thousand", "999000"),
        ("two million three hundred thousand four hundred "
         "five", "2300405"),
        ("zero point five", "0.5"),
        ("one point five million", "1500000"),
        ("fifty percent", "0.5"),
        ("five hundred permille", "0.5"),
        ("500 thousand", "500000"),
        ("5 hundred thousand", "500000"),
        ("1.5 million", "1500000"),
        ("tw\u0435nty", "20"),  # Cyrillic e renders e
    )

    def test_number_words_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_number_word_refused(self):
        b = BasinRegistry()
        b.claim("lane-50", "seed-50", "struct-21")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-fifty", "struct-twenty-one")
        with self.assertRaises(ValueError):
            b.claim("lane-fifty", "seed-2", "struct-2")

    def test_blocked_member_number_word_key_still_gates(self):
        for member, key in (("prism-50", "prism-fifty"),
                            ("prism-21", "prism-twenty one"),
                            ("prism-100", "prism-one hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_number_word_refused(self):
        for plain, spelling in (("margin > 50", "margin > fifty"),
                                ("margin > 21",
                                 "margin > twenty-one"),
                                ("margin > -5",
                                 "margin > negative five"),
                                ("margin > 0.5",
                                 "margin > zero point five")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_number_word(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-50", "falsifier one")
        h.record("box-50", "tie")
        with self.assertRaises(ValueError):
            h.register("box-fifty", "falsifier one")
        self.assertEqual(
            h.record("box-fifty", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-50"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-50", "phoenix-fifty"])

    def test_distinct_values_and_words_stay_distinct(self):
        # Distinct spelled values are distinct identities.
        b = BasinRegistry()
        b.claim("lane-a", "seed-50", "struct")
        out = b.claim("lane-c", "seed-forty", "struct")
        self.assertEqual(out["seed_family"], "seed-40")
        # Lookalike/vague words are not a cardinal token: no
        # token boundary or a plural. A bare scale word
        # folds since 00:14 Dec 20 (hundred = 100).
        for lane, seed in (("lane-d", "seed-fiftyish"),
                           ("lane-e", "seed-fifties"),
                           ("lane-f", "seed-ones"),
                           ("lane-g", "seed-someone"),
                           ("lane-h", "seed-none"),
                           ("lane-j", "seed-hundreds"),
                           ("lane-k", "seed-prismfifty")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], seed, msg=seed)
        # Fraction words fold since 03:14 (one half = 0.5);
        # covered by TestFractionWords0314 below. Ordinals
        # fold since 03:44 (first/1st = 1); covered by
        # TestOrdinals0344 below.
        out = b.claim("lane-l", "seed-one half", "struct")
        self.assertEqual(out["seed_family"], "seed-0-5")
        # Distinct falsifier still allowed, stored verbatim.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 50")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > forty")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > forty")


class TestFractionWords0314(unittest.TestCase):
    """03:14 (Dec 19): fraction words fold to their value.

    One half is 0.5 and three quarters is 0.75, but the
    denominator word survived as letters -- the fraction-word
    residual named at 02:44.
    """

    FORMS = (
        ("one half", "0.5"), ("half", "0.5"), ("a half", "0.5"),
        ("one-half", "0.5"), ("ONE HALF", "0.5"),
        ("one quarter", "0.25"), ("quarter", "0.25"),
        ("three quarters", "0.75"), ("3 quarters", "0.75"),
        ("1 half", "0.5"), ("two thirds", "0.6666666666666666"),
        ("a third", "0.3333333333333333"),
        ("one eighth", "0.125"), ("an eighth", "0.125"),
        ("five eighths", "0.625"),
        ("twenty-one hundredths", "0.21"),
        ("one twentieth", "0.05"),
        ("one twenty-first", "0.047619047619047616"),
        ("three halves", "1.5"), ("five quarters", "1.25"),
        ("one and a half", "1.5"), ("1 and a half", "1.5"),
        ("two and three quarters", "2.75"),
        ("one half percent", "0.005"),
        ("on\u0435 half", "0.5"),  # Cyrillic e renders e
    )

    def test_fraction_words_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_fraction_word_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.5", "seed-0.5", "struct-0.75")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-one half",
                    "struct-three quarters")
        with self.assertRaises(ValueError):
            b.claim("lane-one half", "seed-2", "struct-2")

    def test_blocked_member_fraction_word_key_still_gates(self):
        for member, key in (("prism-0.5", "prism-one half"),
                            ("prism-0.75", "prism-three quarters"),
                            ("prism-1.5", "prism-one and a half")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_fraction_word_refused(self):
        for plain, spelling in (
                ("margin > 0.5", "margin > one half"),
                ("margin > 0.75", "margin > three quarters"),
                ("margin > 1.5", "margin > one and a half"),
                ("margin > -0.5", "margin > negative one half")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_fraction_word(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.5", "falsifier one")
        h.record("box-0.5", "tie")
        with self.assertRaises(ValueError):
            h.register("box-one half", "falsifier one")
        self.assertEqual(
            h.record("box-one half", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.5"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.5", "phoenix-one half"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.5", "struct")
        out = b.claim("lane-c", "seed-one quarter", "struct")
        self.assertEqual(out["seed_family"], "seed-0-25")
        # Lookalike / numerator-less words are not a fraction
        # phrase and stay words.
        # (seed-third/first/1st folded as ordinals since
        # 03:44; covered by TestOrdinals0344 below.)
        for lane, seed in (("lane-d", "seed-halfway"),
                           ("lane-e", "seed-quarterly"),
                           ("lane-f", "seed-halves"),
                           ("lane-g", "seed-quarters"),
                           ("lane-i", "seed-halved")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], seed, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.5")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > one quarter")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > one quarter")


class TestOrdinals0344(unittest.TestCase):
    """03:44 (Dec 19): ordinals fold to their value.

    1st/first is 1 and twenty-first is 21, but the
    suffix/word survived as letters -- the ordinal residual
    named at 03:14.
    """

    FORMS = (
        ("1st", "1"), ("2nd", "2"), ("3rd", "3"), ("4th", "4"),
        ("11th", "11"), ("21st", "21"), ("1ST", "1"),
        ("01st", "1"), ("1th", "1"), ("2st", "2"),
        ("1,000th", "1000"), ("1.5th", "1.5"), ("0th", "0"),
        ("first", "1"), ("second", "2"), ("third", "3"),
        ("twentieth", "20"), ("twenty-first", "21"),
        ("twenty first", "21"), ("ninety-ninth", "99"),
        ("hundredth", "100"), ("thousandth", "1000"),
        ("zeroth", "0"), ("one hundred and first", "101"),
        ("one hundred twenty-first", "121"),
        ("two thousand twenty-first", "2021"),
        ("first percent", "0.01"), ("50th percent", "0.5"),
        ("1st thousand", "1000"),
        ("fir\u0455t", "1"),  # Cyrillic dze renders s
        ("1\u0455t", "1"),
    )

    def test_ordinals_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_ordinal_refused(self):
        b = BasinRegistry()
        b.claim("lane-1", "seed-1", "struct-21")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1st", "struct-twenty-first")
        with self.assertRaises(ValueError):
            b.claim("lane-first", "seed-2", "struct-2")

    def test_blocked_member_ordinal_key_still_gates(self):
        for member, key in (("prism-1", "prism-1st"),
                            ("prism-1", "prism-first"),
                            ("prism-21", "prism-twenty-first")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_ordinal_refused(self):
        for plain, spelling in (
                ("margin > 1", "margin > 1st"),
                ("margin > 1", "margin > first"),
                ("margin > 21", "margin > twenty-first"),
                ("margin > -1", "margin > negative first")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_ordinal(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1", "falsifier one")
        h.record("box-1", "tie")
        with self.assertRaises(ValueError):
            h.register("box-first", "falsifier one")
        self.assertEqual(
            h.record("box-1st", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1", "phoenix-1st"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct")
        out = b.claim("lane-c", "seed-second", "struct")
        self.assertEqual(out["seed_family"], "seed-2")
        # Lookalike words are not an ordinal token.
        # (00:44 Dec 20: firstly/secondly/thirds/
        # firsts now fold to their value; 01:14
        # Dec 20: the digit 1sts/1stly fold too --
        # joined lookalikes stay words.)
        for lane, seed in (("lane-d", "seed-firstses"),
                           ("lane-e", "seed-firstlyx"),
                           ("lane-f", "seed-hundreds"),
                           ("lane-g", "seed-1stses"),
                           ("lane-h", "seed-1stlyx"),
                           ("lane-i", "seed-1stone")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], seed, msg=seed)
        # A numerator plus denominator stays a fraction,
        # not the ordinal reading.
        out = b.claim("lane-j", "seed-a third", "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-3333333333333333")
        out = b.claim("lane-k", "seed-two hundredth", "struct")
        self.assertEqual(out["seed_family"], "seed-0-02")
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > second")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > second")


class TestPerMillionWords0414(unittest.TestCase):
    """04:14 (Dec 19): per-million/per-billion words fold.

    500 per million is 0.0005 and 500 ppm likewise, but
    the words survived as letters -- the per-million
    residual named at 02:14.
    """

    FORMS = (
        ("500 per million", "0.0005"),
        ("500 per-million", "0.0005"),
        ("500 permillion", "0.0005"),
        ("500ppm", "0.0005"),
        ("500 ppm", "0.0005"),
        ("500 parts per million", "0.0005"),
        ("500 part per million", "0.0005"),
        ("500 per millions", "0.0005"),
        ("five hundred per million", "0.0005"),
        ("1/2 per million", "0.0000005"),
        ("500 per billion", "0.0000005"),
        ("500 ppb", "0.0000005"),
        ("500 per trillion", "0.0000000005"),
        ("1 per quadrillion", "0.000000000000001"),
        ("500 p\u0440m", "0.0005"),  # Cyrillic er renders p
    )

    def test_per_scale_words_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_per_million_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.0005", "seed-0.0005", "struct-0.0000005")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-500 per million",
                    "struct-500 per billion")
        with self.assertRaises(ValueError):
            b.claim("lane-500 ppm", "seed-2", "struct-2")

    def test_blocked_member_per_million_key_still_gates(self):
        for member, key in (
                ("prism-0.0005", "prism-500 per million"),
                ("prism-0.0005", "prism-500 ppm"),
                ("prism-0.0000005", "prism-500 per billion")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_per_million_refused(self):
        for plain, spelling in (
                ("margin > 0.0005", "margin > 500 per million"),
                ("margin > 0.0005", "margin > 500 ppm"),
                ("margin > 0.0000005",
                 "margin > 500 per billion")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_per_million(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0005", "falsifier one")
        h.record("box-0.0005", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 per million", "falsifier one")
        self.assertEqual(
            h.record("box-500 ppm", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.0005"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.0005", "phoenix-500 ppm"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.0005", "struct")
        out = b.claim("lane-c", "seed-250 per million", "struct")
        self.assertEqual(out["seed_family"], "seed-0-00025")
        out = b.claim("lane-d", "seed-500 per billion", "struct")
        self.assertEqual(out["seed_family"], "seed-0-0000005")
        # Lookalike words are not the per-scale word and a
        # bare ppm has no number -- both stay as spelled.
        # (06:14: 500 ppt now folds to 0.5; see
        # TestPartsPerThousand0614.)
        for lane, seed, norm in (
                ("lane-e", "seed-500 per mill", "seed-500-per-mill"),
                ("lane-f", "seed-500 ppmx", "seed-500-ppmx"),
                ("lane-g", "seed-500 pptx", "seed-500-pptx"),
                ("lane-h", "seed-ppm", "seed-ppm")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        # 12:14: per millionth is the ordinal
        # 1000000 divisor, so it duplicates 0.0005.
        with self.assertRaises(ValueError):
            b.claim("lane-i", "seed-500 per millionth",
                    "struct")
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.0005")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 250 ppm")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 250 ppm")


class TestRomanNumerals0444(unittest.TestCase):
    """04:44 (Dec 19): uppercase roman numerals fold.

    fifty folds to 50 but L survived as a letter -- the
    roman residual named since 02:44. Uppercase only
    then; lowercase folds too since 06:44
    (TestLowercaseRoman0644), with "mix" staying a word.
    """

    FORMS = (
        ("L", "50"), ("X", "10"), ("C", "100"), ("I", "1"),
        ("V", "5"), ("D", "500"), ("M", "1000"),
        ("IV", "4"), ("IX", "9"), ("XL", "40"), ("LX", "60"),
        ("XCIX", "99"), ("CD", "400"), ("CM", "900"),
        ("MMXXVI", "2026"), ("MMMCMXCIX", "3999"),
        ("\uff2c", "50"),       # fullwidth L
        ("\u24c1", "50"),       # circled L
        ("\u0421", "100"),      # Cyrillic capital Es, glyph C
        ("\u03a7", "10"),       # Greek capital Chi, glyph X
        ("\u039c", "1000"),     # Greek capital Mu, glyph M
        ("\u053c", "50"),       # Armenian capital liwn, glyph L
        ("L%", "0.5"), ("L percent", "0.5"),
        ("L/2", "25"), ("2/L", "0.04"),
        ("L per million", "0.00005"),
    )

    def test_roman_numerals_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_roman_refused(self):
        b = BasinRegistry()
        b.claim("lane-50", "seed-50", "struct-40")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-L", "struct-XL")
        with self.assertRaises(ValueError):
            b.claim("lane-L", "seed-2", "struct-2")
        with self.assertRaises(ValueError):
            b.claim("lane-fifty", "seed-3", "struct-3")

    def test_blocked_member_roman_key_still_gates(self):
        for member, key in (
                ("prism-50", "prism-L"),
                ("prism-40", "prism-XL"),
                ("prism-99", "prism-XCIX")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_roman_refused(self):
        for plain, spelling in (
                ("margin > 50", "margin > L"),
                ("margin > 40", "margin > XL"),
                ("margin > -50", "margin > -L")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_roman(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-50", "falsifier one")
        h.record("box-50", "tie")
        with self.assertRaises(ValueError):
            h.register("box-L", "falsifier one")
        self.assertEqual(
            h.record("box-L", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("box-50"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-50", "phoenix-L"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-50", "struct")
        out = b.claim("lane-c", "seed-LX", "struct")   # 60
        self.assertEqual(out["seed_family"], "seed-60")
        out = b.claim("lane-d", "seed-XL", "struct")   # 40
        self.assertEqual(out["seed_family"], "seed-40")
        # 06:44: lowercase l/c/x/iv/xl fold now (covered
        # in TestLowercaseRoman0644); "mix" stays a word,
        # and non-canonical runs and joined or digit/dot-
        # adjacent spellings stay as spelled.
        for lane, seed, norm in (
                ("lane-h", "seed-mix", "seed-mix"),
                ("lane-k", "seed-IIII", "seed-iiii"),
                ("lane-l", "seed-IC", "seed-ic"),
                ("lane-m", "seed-MMMM", "seed-mmmm"),
                ("lane-n", "seed-LL", "seed-ll"),
                ("lane-o", "seed-prismL", "seed-prisml"),
                ("lane-p", "seed-L50", "seed-l50"),
                ("lane-q", "seed-5L", "seed-5l")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 50")
        h.record("chaos", "falsified")
        # 06:44: "margin > l" is margin > 50 now; lx (60)
        # is the distinct falsifier.
        out = h.register("chaos", "margin > lx")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > lx")


class TestDozen0514(unittest.TestCase):
    """05:14 (Dec 19): dozen folds to its exact value.

    twelve folds to 12 but a dozen survived as words --
    the dozen residual named since 02:44. Dozen is an
    exact unit (x12; a baker's dozen x13); plural
    dozens is inexact and stays a word.
    """

    FORMS = (
        ("a dozen", "12"), ("dozen", "12"),
        ("one dozen", "12"), ("half a dozen", "6"),
        ("half dozen", "6"), ("half-dozen", "6"),
        ("two dozen", "24"), ("2 dozen", "24"),
        ("2-dozen", "24"), ("three dozen", "36"),
        ("twelve dozen", "144"), ("ten dozen", "120"),
        ("a hundred dozen", "1200"),
        ("a thousand dozen", "12000"),
        ("one and a half dozen", "18"),
        ("two and a half dozen", "30"),
        ("1 and a half dozen", "18"),
        ("1.5 dozen", "18"), ("1/2 dozen", "6"),
        ("1 1/2 dozen", "18"),
        ("three quarters dozen", "9"),
        ("a third dozen", "4"), ("one half dozen", "6"),
        ("a half dozen", "6"),
        ("one point five dozen", "18"),
        ("twenty-one dozen", "252"),
        ("baker's dozen", "13"), ("bakers dozen", "13"),
        ("a baker's dozen", "13"),
        ("two baker's dozen", "26"),
        ("half a baker's dozen", "6.5"),
        ("2 baker's dozen", "26"),
        ("a dozen percent", "0.12"),
        ("a dozen/2", "6"),
        ("a dozen per million", "0.000012"),
    )

    def test_dozen_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_dozen_refused(self):
        b = BasinRegistry()
        b.claim("lane-12", "seed-12", "struct-6")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-a dozen",
                    "struct-half a dozen")
        with self.assertRaises(ValueError):
            b.claim("lane-a dozen", "seed-2", "struct-2")
        with self.assertRaises(ValueError):
            b.claim("lane-twelve", "seed-3", "struct-3")

    def test_blocked_member_dozen_key_still_gates(self):
        for member, key in (
                ("prism-12", "prism-a dozen"),
                ("prism-6", "prism-half a dozen"),
                ("prism-24", "prism-two dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_dozen_refused(self):
        for plain, spelling in (
                ("margin > 12", "margin > a dozen"),
                ("margin > 6", "margin > half a dozen"),
                ("margin > -12", "margin > negative a dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_dozen(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-12", "falsifier one")
        h.record("box-12", "tie")
        with self.assertRaises(ValueError):
            h.register("box-a dozen", "falsifier one")
        self.assertEqual(
            h.record("box-a dozen", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-12"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-12", "phoenix-a dozen"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-12", "struct")
        out = b.claim("lane-c", "seed-two dozen", "struct")
        self.assertEqual(out["seed_family"], "seed-24")
        out = b.claim("lane-d", "seed-half a dozen", "struct")
        self.assertEqual(out["seed_family"], "seed-6")
        # Lookalikes are not the dozen unit: plural
        # dozens is inexact, joined spellings are words,
        # and a trailing remainder / per dozen stay
        # distinct (residual, not claimed fixed). Gross
        # was the residual here until 05:44; it now folds
        # (TestGross0544), so grossly stands in its place.
        for lane, seed, norm in (
                ("lane-e", "seed-dozens", "seed-dozens"),
                ("lane-f", "seed-dozenish", "seed-dozenish"),
                ("lane-g", "seed-prismdozen", "seed-prismdozen"),
                ("lane-h", "seed-grossly", "seed-grossly"),
                ("lane-i", "seed-a dozen and a half",
                 "seed-12-and-0-5"),
                ("lane-j", "seed-500 per dozen",  # per count unit, 09:14
                 "seed-41-666666666666664")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 12")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > half a dozen")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > half a dozen")


class TestGross0544(unittest.TestCase):
    """05:44 (Dec 19): gross folds to its exact value.

    a dozen folds to 12 but a gross (144) survived as
    words -- the gross residual named at 05:14. Gross
    is an exact unit (x144; small gross x144, great
    gross x1728) and count units compose (dozen dozen
    = 144); grossly/grosses stay words.
    """

    FORMS = (
        ("a gross", "144"), ("gross", "144"),
        ("one gross", "144"), ("half a gross", "72"),
        ("half gross", "72"), ("half-gross", "72"),
        ("two gross", "288"), ("2 gross", "288"),
        ("2-gross", "288"), ("three gross", "432"),
        ("a small gross", "144"), ("small gross", "144"),
        ("a great gross", "1728"),
        ("great gross", "1728"),
        ("two great gross", "3456"),
        ("a hundred gross", "14400"),
        ("one and a half gross", "216"),
        ("two and a half gross", "360"),
        ("1 and a half gross", "216"),
        ("1.5 gross", "216"), ("1/2 gross", "72"),
        ("1 1/2 gross", "216"),
        ("three quarters gross", "108"),
        ("a third gross", "48"),
        ("one point five gross", "216"),
        ("dozen dozen", "144"),
        ("a dozen dozen", "144"),
        ("two dozen dozen", "288"),
        ("2 dozen dozen", "288"),
        ("half a dozen dozen", "72"),
        ("gross dozen", "1728"),
        ("dozen gross", "1728"),
        ("a gross percent", "1.44"),
        ("a gross/2", "72"),
        ("a gross per million", "0.000144"),
    )

    def test_gross_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_gross_refused(self):
        b = BasinRegistry()
        b.claim("lane-144", "seed-144", "struct-72")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-a gross",
                    "struct-half a gross")
        with self.assertRaises(ValueError):
            b.claim("lane-a gross", "seed-2", "struct-2")
        with self.assertRaises(ValueError):
            b.claim("lane-dozen dozen", "seed-3", "struct-3")

    def test_blocked_member_gross_key_still_gates(self):
        for member, key in (
                ("prism-144", "prism-a gross"),
                ("prism-72", "prism-half a gross"),
                ("prism-288", "prism-two gross"),
                ("prism-1728", "prism-a great gross")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_gross_refused(self):
        for plain, spelling in (
                ("margin > 144", "margin > a gross"),
                ("margin > 72", "margin > half a gross"),
                ("margin > -144",
                 "margin > negative a gross")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_gross(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-144", "falsifier one")
        h.record("box-144", "tie")
        with self.assertRaises(ValueError):
            h.register("box-a gross", "falsifier one")
        self.assertEqual(
            h.record("box-a gross", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-144"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-144", "phoenix-a gross"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-144", "struct")
        out = b.claim("lane-c", "seed-two gross", "struct")
        self.assertEqual(out["seed_family"], "seed-288")
        out = b.claim("lane-d", "seed-half a gross",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-72")
        # Lookalikes are not the gross unit, and a
        # trailing remainder / per gross / a word between
        # units stay distinct (residual, not claimed
        # fixed). The adjective folds fail-closed:
        # gross margin is 144-margin.
        for lane, seed, norm in (
                ("lane-e", "seed-grossly", "seed-grossly"),
                ("lane-f", "seed-grosses", "seed-grosses"),
                ("lane-g", "seed-prismgross",
                 "seed-prismgross"),
                ("lane-h", "seed-a gross and a half",
                 "seed-144-and-0-5"),
                ("lane-i", "seed-500 per gross",  # per count unit, 09:14
                 "seed-3-4722222222222223"),
                ("lane-j", "seed-dozen eggs dozen",
                 "seed-12-eggs-12"),
                ("lane-k", "seed-gross margin",
                 "seed-144-margin")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 144")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > half a gross")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > half a gross")



class TestPartsPerThousand0614(unittest.TestCase):
    """06:14 (Dec 19): parts-per-thousand / ppt fold.

    500 permille folds to 0.5 but 500 parts per thousand /
    500 per thousand / 500 ppt survived as words -- the
    residual named at 04:14/05:44 (probe: every gate
    accepted). ppt is fixed as parts per thousand; the
    per-trillion reading spells out "parts per trillion"
    and stays distinct.
    """

    FORMS = (
        ("500 ppt", "0.5"),
        ("500ppt", "0.5"),
        ("500-ppt", "0.5"),
        ("500 parts per thousand", "0.5"),
        ("500 part per thousand", "0.5"),
        ("500 per thousand", "0.5"),
        ("500 parts-per-thousand", "0.5"),
        ("500-parts-per-thousand", "0.5"),
        ("500 parts per thousands", "0.5"),
        ("500 perthousand", "0.5"),
        ("250 ppt", "0.25"),
        ("five hundred ppt", "0.5"),
        ("five hundred parts per thousand", "0.5"),
        ("0.5 ppt", "0.0005"),
        ("1/2 ppt", "0.0005"),
        ("1 1/2 parts per thousand", "0.0015"),
        ("500 permille", "0.5"),  # same value, one identity
        ("1000 ppt", "1"),
        ("1 ppt", "0.001"),
    )

    def test_parts_per_thousand_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_ppt_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.5", "seed-0.5", "struct-0.25")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-500 ppt",
                    "struct-250 parts per thousand")
        with self.assertRaises(ValueError):
            b.claim("lane-500 parts per thousand",
                    "seed-2", "struct-2")

    def test_blocked_member_ppt_key_still_gates(self):
        for member, key in (
                ("prism-0.5", "prism-500 ppt"),
                ("prism-0.5", "prism-500 parts per thousand"),
                ("prism-0.5", "prism-500 per thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_ppt_refused(self):
        for plain, spelling in (
                ("margin > 0.5", "margin > 500 ppt"),
                ("margin > 0.5",
                 "margin > 500 parts per thousand"),
                ("margin > 0.5", "margin > 500 per thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_ppt(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.5", "falsifier one")
        h.record("box-0.5", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 ppt", "falsifier one")
        self.assertEqual(
            h.record("box-500 parts per thousand", "tie")
            ["status"], "retired-ties")
        self.assertFalse(h.is_active("box-0.5"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.5", "phoenix-500 ppt"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.5", "struct")
        out = b.claim("lane-c", "seed-250 ppt", "struct")
        self.assertEqual(out["seed_family"], "seed-0-25")
        # Per-trillion spelled out is a different value.
        out = b.claim("lane-d", "seed-500 parts per trillion",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-0000000005")
        for lane, seed, norm in (
                ("lane-e", "seed-500 pptx", "seed-500-pptx"),
                ("lane-f", "seed-ppt", "seed-ppt"),
                # 12:14: per thousandth divides too
                # (125/1000 = 0.125).
                ("lane-g", "seed-125 parts per thousandth",
                 "seed-0-125")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 250 parts per thousand")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 250 parts per thousand")


class TestLowercaseRoman0644(unittest.TestCase):
    """06:44 (Dec 19): lowercase roman numerals fold.

    L folds to 50 but l survived as a letter -- the
    lowercase residual named at 04:44/06:14 (probe:
    every gate accepted l/xl/xcix respellings). Same
    delimited guards as uppercase; "mix" stays a word.
    """

    FORMS = (
        ("l", "50"), ("x", "10"), ("c", "100"), ("i", "1"),
        ("v", "5"), ("d", "500"), ("m", "1000"),
        ("iv", "4"), ("ix", "9"), ("xl", "40"), ("lx", "60"),
        ("xcix", "99"), ("cd", "400"), ("cm", "900"),
        ("mmxxvi", "2026"), ("mmmcmxcix", "3999"),
        ("\uff4c", "50"),       # fullwidth l
        ("\u24db", "50"),       # circled l
        ("\u217c", "50"),       # small roman fifty
        ("\u0445l", "40"),      # Cyrillic small kha glyph x
        ("\u2c99", "1000"),     # Coptic small mi glyph m
        ("l%", "0.5"), ("l percent", "0.5"),
        ("l/2", "25"), ("2/l", "0.04"),
        ("l per million", "0.00005"),
    )

    def test_lowercase_roman_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_lower_roman_refused(self):
        b = BasinRegistry()
        b.claim("lane-50", "seed-50", "struct-40")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-l", "struct-xl")
        with self.assertRaises(ValueError):
            b.claim("lane-l", "seed-2", "struct-2")
        with self.assertRaises(ValueError):
            b.claim("lane-fifty", "seed-3", "struct-3")

    def test_blocked_member_lower_roman_key_still_gates(self):
        for member, key in (
                ("prism-50", "prism-l"),
                ("prism-40", "prism-xl"),
                ("prism-99", "prism-xcix")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_lower_roman_refused(self):
        for plain, spelling in (
                ("margin > 50", "margin > l"),
                ("margin > 40", "margin > xl"),
                ("margin > -50", "margin > -l")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_lower_roman(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-50", "falsifier one")
        h.record("box-50", "tie")
        with self.assertRaises(ValueError):
            h.register("box-l", "falsifier one")
        self.assertEqual(
            h.record("box-l", "tie")["status"], "retired-ties")
        self.assertFalse(h.is_active("box-50"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-50", "phoenix-l"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-50", "struct")
        out = b.claim("lane-c", "seed-lx", "struct")   # 60
        self.assertEqual(out["seed_family"], "seed-60")
        out = b.claim("lane-d", "seed-xl", "struct")   # 40
        self.assertEqual(out["seed_family"], "seed-40")
        # Honest words stay words: "mix" is canonical MIX
        # (1009) but excepted, civil/dill are non-canonical;
        # non-canonical runs and joined or digit/dot-adjacent
        # spellings stay as spelled.
        for lane, seed, norm in (
                ("lane-e", "seed-mix", "seed-mix"),
                ("lane-f", "seed-civil", "seed-civil"),
                ("lane-g", "seed-dill", "seed-dill"),
                ("lane-h", "seed-iiii", "seed-iiii"),
                ("lane-i", "seed-ic", "seed-ic"),
                ("lane-j", "seed-mmmm", "seed-mmmm"),
                ("lane-k", "seed-ll", "seed-ll"),
                ("lane-n", "seed-prisml", "seed-prisml"),
                ("lane-o", "seed-l50", "seed-l50"),
                ("lane-p", "seed-5l", "seed-5l")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 50")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > mix")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > mix")


class TestScore0714(unittest.TestCase):
    """07:14 (Dec 19): score folds to its exact value.

    Mixed-case roman already folds (casefold turns Xl
    into xl for the lowercase pass, probe), so the
    next count unit was taken: a dozen folds to 12 and
    a gross to 144 but a score (20) survived as words
    (probe: every gate accepted a score / two score /
    half a score respellings). Score is an exact unit
    (x20, form unchanged after a coefficient -- two
    score) and count units compose (score dozen =
    240); scores/scored/scoring stay words.
    """

    FORMS = (
        ("a score", "20"), ("score", "20"),
        ("one score", "20"), ("half a score", "10"),
        ("half score", "10"), ("half-score", "10"),
        ("two score", "40"), ("2 score", "40"),
        ("2-score", "40"), ("four score", "80"),
        ("twenty score", "400"),
        ("a hundred score", "2000"),
        ("one and a half score", "30"),
        ("two and a half score", "50"),
        ("1 and a half score", "30"),
        ("1.5 score", "30"), ("1/2 score", "10"),
        ("1 1/2 score", "30"),
        ("three quarters score", "15"),
        ("a quarter score", "5"),
        ("one point five score", "30"),
        ("score dozen", "240"),
        ("a score dozen", "240"),
        ("two score dozen", "480"),
        ("2 score dozen", "480"),
        ("half a score dozen", "120"),
        ("dozen score", "240"),
        ("score gross", "2880"),
        ("gross score", "2880"),
        ("a score percent", "0.2"),
        ("a score/2", "10"),
        ("a score per million", "0.00002"),
        ("SCORE", "20"), ("Score", "20"),
        ("\uff53core", "20"),   # fullwidth s
        ("\u0455core", "20"),   # Cyrillic dze, glyph s
    )

    def test_score_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_score_refused(self):
        b = BasinRegistry()
        b.claim("lane-20", "seed-20", "struct-10")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-a score",
                    "struct-half a score")
        with self.assertRaises(ValueError):
            b.claim("lane-a score", "seed-2", "struct-2")
        b.claim("lane-240", "seed-3", "struct-3")
        with self.assertRaises(ValueError):
            b.claim("lane-score dozen", "seed-4",
                    "struct-4")

    def test_blocked_member_score_key_still_gates(self):
        for member, key in (
                ("prism-20", "prism-a score"),
                ("prism-10", "prism-half a score"),
                ("prism-40", "prism-two score"),
                ("prism-240", "prism-score dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_score_refused(self):
        for plain, spelling in (
                ("margin > 20", "margin > a score"),
                ("margin > 10", "margin > half a score"),
                ("margin > -20",
                 "margin > negative a score")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_score(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-20", "falsifier one")
        h.record("box-20", "tie")
        with self.assertRaises(ValueError):
            h.register("box-a score", "falsifier one")
        self.assertEqual(
            h.record("box-a score", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-20"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-20", "phoenix-a score"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-20", "struct")
        out = b.claim("lane-z", "seed-two score", "struct")
        self.assertEqual(out["seed_family"], "seed-40")
        out = b.claim("lane-y", "seed-half a score",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-10")
        # Lookalikes are not the score unit, and per
        # score / a word between units stay distinct
        # (residual, not claimed fixed; the spelled
        # cardinal remainder folds at 07:44 and the
        # digit remainder at 08:44). The noun/verb folds
        # fail-closed:
        # score margin is 20-margin, final score is
        # final-20, like gross margin.
        for lane, seed, norm in (
                ("lane-e", "seed-scores", "seed-scores"),
                ("lane-f", "seed-scored", "seed-scored"),
                ("lane-g", "seed-scoring", "seed-scoring"),
                ("lane-h", "seed-scorer", "seed-scorer"),
                ("lane-i", "seed-scorecard",
                 "seed-scorecard"),
                ("lane-j", "seed-prismscore",
                 "seed-prismscore"),
                ("lane-k", "seed-four score and 7",
                 "seed-87"),  # digit remainder, 08:44
                ("lane-l", "seed-500 per score",  # per count unit, 09:14
                 "seed-25"),
                ("lane-m", "seed-score eggs dozen",
                 "seed-20-eggs-12"),
                ("lane-n", "seed-score margin",
                 "seed-20-margin"),
                ("lane-o", "seed-final score",
                 "seed-final-20")):
            out = b.claim(lane, seed, "struct")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 20")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > half a score")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > half a score")


class TestCountRemainder0744(unittest.TestCase):
    """07:44 (Dec 19): a trailing cardinal remainder
    after a count unit folds to its exact sum.

    The residual named at 07:14: four score folds to
    80 and seven to 7, but "four score and seven"
    (87) folded piecewise to 80-and-7 (probe: every
    gate accepted four score and seven / a dozen and
    one / a gross and one respellings). Now "and"
    plus a spelled cardinal right after a count
    phrase adds exactly; a fraction remainder (a
    dozen and a half -- 12.5 or 18) stays piecewise.
    """

    FORMS = (
        ("four score and seven", "87"),
        ("three score and ten", "70"),
        ("score and seven", "27"),
        ("a dozen and one", "13"),
        ("two dozen and three", "27"),
        ("a gross and one", "145"),
        ("baker's dozen and one", "14"),
        ("dozen dozen and one", "145"),
        ("half a dozen and one", "7"),
        ("one and a half score and seven", "37"),
        ("four score and seven and a half", "87.5"),
        ("four score and seven point five", "87.5"),
        ("four score and seven percent", "0.87"),
        ("four score and seven/2", "43.5"),
        ("four-score-and-seven", "87"),
        ("FOUR SCORE AND SEVEN", "87"),
        ("2 dozen and three", "27"),
        ("1 and a half dozen and one", "19"),
    )

    def test_remainder_folds_to_sum(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_remainder_refused(self):
        b = BasinRegistry()
        b.claim("lane-87", "seed-87", "struct-13")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-four score and seven",
                    "struct-a dozen and one")
        with self.assertRaises(ValueError):
            b.claim("lane-four score and seven",
                    "seed-2", "struct-2")
        b.claim("lane-145", "seed-3", "struct-3")
        with self.assertRaises(ValueError):
            b.claim("lane-a gross and one", "seed-4",
                    "struct-4")

    def test_blocked_member_remainder_key_still_gates(self):
        for member, key in (
                ("prism-87", "prism-four score and seven"),
                ("prism-13", "prism-a dozen and one"),
                ("prism-145", "prism-a gross and one")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_remainder_refused(self):
        for plain, spelling in (
                ("margin > 87",
                 "margin > four score and seven"),
                ("margin > 13", "margin > a dozen and one"),
                ("margin > -87",
                 "margin > negative four score and seven")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_remainder(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-87", "falsifier one")
        h.record("box-87", "tie")
        with self.assertRaises(ValueError):
            h.register("box-four score and seven",
                       "falsifier one")
        self.assertEqual(
            h.record("box-four score and seven",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-87"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-87",
                        "phoenix-four score and seven"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-87", "struct")
        out = b.claim("lane-z", "seed-four score and eight",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-88")
        out = b.claim("lane-y", "seed-a dozen and one",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-13")
        # Lookalikes and the unclaimed remainder forms
        # stay piecewise (residual, not claimed fixed):
        # a fraction remainder has no one exact reading,
        # a second count phrase is not the spelled
        # cardinal remainder, and a comma list is not a
        # remainder (the digit remainder folds at
        # 08:44).
        for lane, seed, norm in (
                ("lane-e", "seed-scores and seven",
                 "seed-scores-and-7"),
                ("lane-f", "seed-four scores and seven",
                 "seed-4-scores-and-7"),
                ("lane-g", "seed-four score and seventh",
                 "seed-80-and-7"),
                ("lane-h", "seed-a dozen and a half",
                 "seed-12-and-0-5"),
                ("lane-i", "seed-four score, and seven",
                 "seed-80-and-7"),
                ("lane-j",
                 "seed-four score and seven dozen",
                 "seed-164"),  # second count, 19:14
                ("lane-k", "seed-four score and a dozen",
                 "seed-92"),  # second count, 19:14
                ("lane-l", "seed-four score and 7",
                 "seed-87"),  # digit remainder, 08:44
                ("lane-m", "seed-1 and a half and seven",
                 "seed-1-5-and-7")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 87")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > a dozen and one")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > a dozen and one")


class TestCountWords0814(unittest.TestCase):
    """08:14 (Dec 19): pair/century/myriad fold to
    their exact values.

    The residual named at 07:14: a dozen folds to
    12, a gross to 144, and a score to 20, but a
    pair (2), a century (100), and a myriad (10000)
    survived as words (probe: every gate accepted
    a pair / a century / a myriad respellings).
    Now they are exact count units in the same
    machinery; a myriad right after "per" stays the
    per-myriad divisor spelling (5000 per myriad =
    0.5), and pairs/centuries/myriads stay words.
    """

    FORMS = (
        ("a pair", "2"), ("pair", "2"),
        ("two pair", "4"), ("2 pair", "4"),
        ("half a pair", "1"), ("1/2 pair", "1"),
        ("a century", "100"), ("century", "100"),
        ("two century", "200"), ("2 century", "200"),
        ("half a century", "50"),
        ("three quarters century", "75"),
        ("1.5 century", "150"),
        ("a myriad", "10000"), ("myriad", "10000"),
        ("two myriad", "20000"),
        ("half a myriad", "5000"),
        ("one and a half myriad", "15000"),
        ("pair dozen", "24"), ("dozen pair", "24"),
        ("century dozen", "1200"),
        ("myriad dozen", "120000"),
        ("a pair and one", "3"),
        ("a century and one", "101"),
        ("a myriad and one", "10001"),
        ("a pair percent", "0.02"),
        ("a century percent", "1"),
        ("a myriad percent", "100"),
        ("a pair/2", "1"),
        ("PAIR", "2"), ("Century", "100"),
        ("\uff50air", "2"),   # fullwidth p
    )

    def test_count_words_fold_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_count_words_refused(self):
        b = BasinRegistry()
        b.claim("lane-2", "seed-2", "struct-100")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-a pair",
                    "struct-a century")
        with self.assertRaises(ValueError):
            b.claim("lane-a pair", "seed-3", "struct-3")
        b.claim("lane-10000", "seed-4", "struct-4")
        with self.assertRaises(ValueError):
            b.claim("lane-a myriad", "seed-5",
                    "struct-5")

    def test_blocked_member_count_word_key_still_gates(self):
        for member, key in (
                ("prism-2", "prism-a pair"),
                ("prism-100", "prism-a century"),
                ("prism-10000", "prism-a myriad")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_count_words_refused(self):
        for plain, spelling in (
                ("margin > 2", "margin > a pair"),
                ("margin > 100", "margin > a century"),
                ("margin > -10000",
                 "margin > negative a myriad")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_count_words(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-100", "falsifier one")
        h.record("box-100", "tie")
        with self.assertRaises(ValueError):
            h.register("box-a century", "falsifier one")
        self.assertEqual(
            h.record("box-a century", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-100"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-2", "phoenix-a pair"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-2", "struct")
        out = b.claim("lane-z", "seed-two pair", "struct")
        self.assertEqual(out["seed_family"], "seed-4")
        out = b.claim("lane-y", "seed-half a century",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-50")
        # The per-myriad divisor spelling still folds
        # through the permille-word pass, never as the
        # count unit; lookalikes and per pair/century
        # phrasing stay piecewise (residual). The
        # ordinary noun/adjective folds fail-closed:
        # pair of shoes is 2-of-shoes, myriad colors
        # is 10000-colors, like gross margin.
        for lane, seed, norm in (
                ("lane-e", "seed-5000 per myriad",
                 "seed-0-5"),
                ("lane-f", "seed-5000 per-myriad",
                 "seed-0-5"),
                ("lane-g", "seed-pairs", "seed-pairs"),
                ("lane-h", "seed-centuries",
                 "seed-centuries"),
                ("lane-i", "seed-myriads",
                 "seed-myriads"),
                ("lane-j", "seed-paired", "seed-paired"),
                ("lane-k", "seed-pairwise",
                 "seed-pairwise"),
                ("lane-l", "seed-centurion",
                 "seed-centurion"),
                ("lane-m", "seed-prismpair",
                 "seed-prismpair"),
                ("lane-n", "seed-500 per pair",
                 "seed-250"),  # per count unit, 09:14
                ("lane-o", "seed-pair of shoes",
                 "seed-2-of-shoes"),
                ("lane-p", "seed-myriad colors",
                 "seed-10000-colors")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 2")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > a century")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > a century")


class TestDigitRemainder0844(unittest.TestCase):
    # 08:44: a digit remainder after a count unit
    # folds to its exact sum (four score and 7 = 87),
    # like the cardinal remainder (07:44).
    FORMS = (
        ("four score and 7", "87"),
        ("two dozen and 3", "27"),
        ("a dozen and 1", "13"),
        ("a gross and 1", "145"),
        ("a pair and 1", "3"),
        ("a century and 1", "101"),
        ("a myriad and 1", "10001"),
        ("4 score and 7", "87"),
        ("2 dozen and 3", "27"),
        ("1 and a half dozen and 1", "19"),
        ("four score and 7.5", "87.5"),
        ("four score and .5", "80.5"),
        ("four score and 7 and a half", "87.5"),
        ("four-score-and-7", "87"),
        ("four_score_and_7", "87"),
        ("four score and 07", "87"),
        ("dozen dozen and 1", "145"),
        ("baker's dozen and 1", "14"),
        ("half a dozen and 1", "7"),
        ("four score and 7 percent", "0.87"),
        ("a pair and 1 percent", "0.03"),
    )

    def test_digit_remainder_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_digit_remainder_refused(self):
        b = BasinRegistry()
        b.claim("lane-87", "seed-87", "struct-27")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-four score and 7",
                    "struct-two dozen and 3")
        with self.assertRaises(ValueError):
            b.claim("lane-four score and 7", "seed-3",
                    "struct-3")

    def test_blocked_member_digit_remainder_key_still_gates(self):
        for member, key in (
                ("prism-87", "prism-four score and 7"),
                ("prism-27", "prism-two dozen and 3"),
                ("prism-101", "prism-a century and 1")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_digit_remainder_refused(self):
        for plain, spelling in (
                ("margin > 87", "margin > four score and 7"),
                ("margin > 27", "margin > two dozen and 3"),
                ("margin > -87",
                 "margin > negative four score and 7")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_digit_remainder(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-87", "falsifier one")
        h.record("box-87", "tie")
        with self.assertRaises(ValueError):
            h.register("box-four score and 7",
                       "falsifier one")
        self.assertEqual(
            h.record("box-four score and 7", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-87"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-87",
                        "phoenix-four score and 7"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-87", "struct")
        out = b.claim("lane-z", "seed-four score and 8",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-88")
        # Lookalikes and residuals stay piecewise: a
        # comma list, a second count phrase, a digit
        # ordinal/fraction/scale phrase, a fraction
        # remainder, and per count-unit phrasing.
        for lane, seed, norm in (
                ("lane-e", "seed-four score, and 7",
                 "seed-80-and-7"),
                ("lane-f", "seed-four score and 7 dozen",
                 "seed-164"),  # second count, 19:14
                ("lane-g", "seed-four score and a dozen",
                 "seed-92"),  # second count, 19:14
                ("lane-h", "seed-four score and 7th",
                 "seed-80-and-7"),
                ("lane-i", "seed-four score and 7/2",
                 "seed-83-5"),  # digit fraction, 19:44
                ("lane-j", "seed-four score and 7 thousand",
                 "seed-80-and-7000"),
                ("lane-k", "seed-four score and 7 quarters",
                 "seed-80-and-1-75"),
                ("lane-l", "seed-four score and a half",
                 "seed-80-and-0-5"),
                ("lane-m", "seed-500 per pair",
                 "seed-250"),  # per count unit, 09:14
                ("lane-n", "seed-four scores and 7",
                 "seed-4-scores-and-7")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 87")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > two dozen and 3")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > two dozen and 3")


class TestPerCountUnit0914(unittest.TestCase):
    # 09:14: per count-unit phrasing folds to its
    # exact quotient (500 per pair = 250), like the
    # per-scale words (04:14).
    FORMS = (
        ("500 per pair", "250"),
        ("500 per century", "5"),
        ("500 per score", "25"),
        ("144 per dozen", "12"),
        ("144 per gross", "1"),
        ("169 per baker's dozen", "13"),
        ("1728 per great gross", "1"),
        ("24 per pair dozen", "1"),
        ("500 per dozen", "500/12"),
        ("five hundred per pair", "250"),
        ("a dozen per pair", "6"),
        ("four score per pair", "40"),
        ("1/2 per pair", "0.25"),
        ("1 1/2 per pair", "0.75"),
        ("1,000 per pair", "500"),
        ("500-per-pair", "250"),
        ("500_per_pair", "250"),
        ("500 parts per pair", "250"),
        ("500 per pair percent", "2.5"),
        ("50% per pair", "0.25"),
        ("5000 per myriad", "0.5"),
    )

    def test_per_count_unit_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_per_count_unit_refused(self):
        b = BasinRegistry()
        b.claim("lane-250", "seed-250", "struct-5")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-500 per pair",
                    "struct-500 per century")
        with self.assertRaises(ValueError):
            b.claim("lane-500 per pair", "seed-3",
                    "struct-3")

    def test_blocked_member_per_count_unit_key_still_gates(self):
        for member, key in (
                ("prism-250", "prism-500 per pair"),
                ("prism-5", "prism-500 per century"),
                ("prism-25", "prism-500 per score")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_per_count_unit_refused(self):
        for plain, spelling in (
                ("margin > 250", "margin > 500 per pair"),
                ("margin > 5", "margin > 500 per century")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats_per_count_unit(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-250", "falsifier one")
        h.record("box-250", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 per pair",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 per pair", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-250"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-250",
                        "phoenix-500 per pair"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-250", "struct")
        out = b.claim("lane-z", "seed-501 per pair",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-250-5")
        # Lookalikes and residuals stay piecewise:
        # plurals, per paired/centuryx, a literal
        # per 2, a bare per pair, and per cent (the
        # percent word). Per plus a coefficient count
        # phrase as divisor folds since 09:44, so
        # those two spellings now claim their
        # quotients below instead of staying
        # piecewise.
        for lane, seed, norm in (
                ("lane-e", "seed-500 per pairs",
                 "seed-500-per-pairs"),
                ("lane-f", "seed-500 per centuries",
                 "seed-500-per-centuries"),
                ("lane-g", "seed-500 per paired",
                 "seed-500-per-paired"),
                ("lane-h", "seed-500 per centuryx",
                 "seed-500-per-centuryx"),
                ("lane-i", "seed-500 per 2",
                 "seed-500-per-2"),
                ("lane-j", "seed-per pair",
                 "seed-per-2"),
                ("lane-k", "seed-500 per cent",
                 "seed-5"),
                ("lane-l", "seed-500 per two dozen",
                 "seed-20-833333333333332"),
                ("lane-m", "seed-500 per a dozen",
                 "seed-41-666666666666664"),
                ("lane-n", "seed-500 per pair of shoes",
                 "seed-250-of-shoes")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 250")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 501 per pair")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 501 per pair")


class TestPerCoefficientCount0944(unittest.TestCase):
    # 09:44: per plus a coefficient count phrase as
    # divisor folds to its exact quotient (480 per
    # two dozen = 20), like per count unit (09:14).
    FORMS = (
        ("480 per two dozen", "20"),
        ("240 per a dozen", "20"),
        ("480 per four score", "6"),
        ("480 per half a dozen", "80"),
        ("480 per 2 dozen", "20"),
        ("480 per two pair", "120"),
        ("480 per a pair", "240"),
        ("5760 per a dozen dozen", "40"),
        ("four hundred eighty per two dozen", "20"),
        ("480-per-two-dozen", "20"),
        ("480_per_2_dozen", "20"),
        ("480 parts per two dozen", "20"),
        ("480 per two dozen percent", "0.2"),
        ("60% per two dozen", "0.025"),
        ("1/2 per a score", "0.025"),
        ("480 per 1.5 score", "16"),
        ("480 per 1/2 dozen", "80"),
        ("2160 per three quarters gross", "20"),
        ("4320 per one and a half dozen dozen", "20"),
        ("520 per two baker's dozen", "20"),
        ("480 per two dozen per pair", "10"),
    )

    def test_per_coefficient_count_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-20", "seed-20", "struct-6")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per two dozen",
                    "struct-480 per four score")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per two dozen", "seed-3",
                    "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-20", "prism-480 per two dozen"),
                ("prism-20", "prism-240 per a dozen"),
                ("prism-6", "prism-480 per four score")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 20",
                 "margin > 480 per two dozen"),
                ("margin > 6",
                 "margin > 480 per four score")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-20", "falsifier one")
        h.record("box-20", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per two dozen",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per two dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-20"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-20",
                        "phoenix-480 per two dozen"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-20", "struct")
        out = b.claim("lane-z", "seed-481 per two dozen",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-20-041666666666668")
        # Lookalikes and residuals stay piecewise:
        # plurals, per two paired/dozenx, a literal
        # per 24, a bare per two dozen, per zero
        # dozen, a remainder after the divisor, and a
        # forged sentinel (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-480 per two dozens",
                 "seed-480-per-2-dozens"),
                ("lane-f", "seed-480 per two paired",
                 "seed-480-per-2-paired"),
                ("lane-g", "seed-480 per two dozenx",
                 "seed-480-per-2-dozenx"),
                ("lane-h", "seed-480 per 24",
                 "seed-480-per-24"),
                ("lane-i", "seed-per two dozen",
                 "seed-per-24"),
                ("lane-j", "seed-480 per zero dozen",
                 "seed-480-per-0"),
                ("lane-k",
                 "seed-480 per two dozen and one",
                 "seed-20-and-1"),
                ("lane-l", "seed-480 per twenty-four",
                 "seed-20"),
                ("lane-m", "seed-480 per two dozen of eggs",
                 "seed-20-of-eggs"),
                ("lane-n",
                 "seed-480 per \ue00124:1\ue001",
                 "seed-480-per-24-1"),
                ("lane-o", "seed-hundred per two dozen",
                 "seed-4-166666666666667")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 20")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 481 per two dozen")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 481 per two dozen")



class TestPerSpelledCardinal1014(unittest.TestCase):
    # 10:14: per plus a spelled cardinal divisor
    # folds to its exact quotient (480 per
    # twenty-four = 20), like per coefficient
    # count phrase (09:44).
    FORMS = (
        ("480 per twenty-four", "20"),
        ("480 per twenty four", "20"),
        ("480 per eighty", "6"),
        ("100 per five", "20"),
        ("480 per a hundred", "4.8"),
        ("480 per one thousand", "0.48"),
        ("2100 per one hundred and five", "20"),
        ("four hundred eighty per twenty-four", "20"),
        ("480-per-twenty-four", "20"),
        ("480 parts per twenty-four", "20"),
        ("480 per twenty-four percent", "0.2"),
        ("60% per twenty-four", "0.025"),
        ("1/2 per twenty", "0.025"),
        ("480 per twenty-four per pair", "10"),
        ("480 per two point five", "192"),
        ("480 per two and a half", "192"),
        ("500 per one million", "0.0005"),
    )

    def test_per_spelled_cardinal_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-20", "seed-20", "struct-6")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per twenty-four",
                    "struct-480 per eighty")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per twenty-four", "seed-3",
                    "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-20", "prism-480 per twenty-four"),
                ("prism-6", "prism-480 per eighty"),
                ("prism-20", "prism-100 per five")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 20",
                 "margin > 480 per twenty-four"),
                ("margin > 6",
                 "margin > 480 per eighty")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-20", "falsifier one")
        h.record("box-20", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per twenty-four",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per twenty-four",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-20"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-20",
                        "phoenix-480 per twenty-four"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-20", "struct")
        out = b.claim("lane-z", "seed-481 per twenty-four",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-20-041666666666668")
        # Lookalikes and residuals stay piecewise: a
        # literal per 24, a bare per twenty-four, per
        # zero, per twenty-fourx, a remainder after
        # the divisor, and a forged sentinel
        # (stripped, never a divisor). A fraction/
        # ordinal/bare-scale divisor folds to its
        # quotient since 11:44/12:14 (lane-k/l/n).
        for lane, seed, norm in (
                ("lane-e", "seed-480 per 24",
                 "seed-480-per-24"),
                ("lane-f", "seed-per twenty-four",
                 "seed-per-24"),
                ("lane-g", "seed-480 per zero",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per twenty-fourx",
                 "seed-480-per-20-fourx"),
                ("lane-i",
                 "seed-480 per twenty-four and one",
                 "seed-20-and-1"),
                ("lane-j",
                 "seed-480 per negative twenty-four",
                 "seed-20"),
                ("lane-k", "seed-480 per half",
                 "seed-960"),
                ("lane-l", "seed-480 per twenty-fourth",
                 "seed-20"),
                ("lane-m",
                 "seed-480 per twenty hundredths",
                 "seed-2400"),
                ("lane-n", "seed-480 per hundred",
                 "seed-4-8"),
                ("lane-o",
                 "seed-480 per \ue00124:1\ue001",
                 "seed-480-per-24-1"),
                ("lane-p", "seed-hundred per twenty-four",
                 "seed-4-166666666666667"),
                ("lane-q",
                 "seed-480 per twenty-four of eggs",
                 "seed-20-of-eggs")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 20")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per twenty-five")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per twenty-five")


class TestPerSignedDivisor1044(unittest.TestCase):
    # 10:44: per plus a signed divisor folds to
    # its exact quotient (480 per -24 = 480 per
    # minus twenty-four = -20), like per spelled
    # cardinal divisor (10:14).
    FORMS = (
        ("480 per -24", "-20"),
        ("480 per minus twenty-four", "-20"),
        ("480 per negative twenty-four", "-20"),
        ("480 per negative eighty", "-6"),
        ("480 per +24", "20"),
        ("480 per plus twenty-four", "20"),
        ("480 per minus 24", "-20"),
        ("480 per -twenty-four", "-20"),
        ("480 per minus two dozen", "-20"),
        ("480 per -2 dozen", "-20"),
        ("480-per-minus-twenty-four", "-20"),
        ("480 parts per minus twenty-four", "-20"),
        ("480 per minus a hundred", "-4.8"),
        ("480 per minus two point five", "-192"),
        ("480 per minus two and a half", "-192"),
        ("480 per minus twenty-four percent", "-0.2"),
        ("60% per minus twenty-four", "-0.025"),
        ("480 per minus twenty-four per pair", "-10"),
        ("four hundred eighty per minus twenty-four",
         "-20"),
        ("480 per \u221224", "-20"),
    )

    def test_per_signed_divisor_folds_to_value(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane--20", "seed--20", "struct--6")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per -24",
                    "struct-480 per negative eighty")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per minus twenty-four",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism--20", "prism-480 per -24"),
                ("prism--20",
                 "prism-480 per minus twenty-four"),
                ("prism--6",
                 "prism-480 per negative eighty")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > -20",
                 "margin > 480 per -24"),
                ("margin > -20",
                 "margin > 480 per minus twenty-four"),
                ("margin > -6",
                 "margin > 480 per negative eighty")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > 20 and > -20 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 20")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per -24")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box--20", "falsifier one")
        h.record("box--20", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per -24",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per minus twenty-four",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box--20"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix--20",
                        "phoenix-480 per -24"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed--20", "struct")
        out = b.claim("lane-z", "seed-481 per -24",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-20-041666666666668")
        # Lookalikes and residuals stay piecewise: a
        # literal per 24, a bare per minus
        # twenty-four, per minus zero / per -0, per
        # minus twenty-fourx, a remainder after the
        # divisor, a double sign, and a forged
        # signed sentinel (stripped, never a
        # divisor). A signed fraction divisor folds
        # to its quotient since 11:14 (lane-l/n),
        # a signed ordinal/bare-scale divisor
        # since 12:14 (lane-m/o).
        for lane, seed, norm in (
                ("lane-e", "seed-480 per 24",
                 "seed-480-per-24"),
                ("lane-f", "seed-per minus twenty-four",
                 "seed-per-24"),
                ("lane-g", "seed-480 per minus zero",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per -0",
                 "seed-480-per-0"),
                ("lane-i",
                 "seed-480 per minus twenty-fourx",
                 "seed-480-per-20-fourx"),
                ("lane-j",
                 "seed-480 per minus twenty-four "
                 "and one",
                 "seed-20-and-1"),
                ("lane-k", "seed-480 per minus -24",
                 "seed-480-per-minus-24"),
                ("lane-l", "seed-480 per minus half",
                 "seed-960"),
                ("lane-m",
                 "seed-480 per minus twenty-fourth",
                 "seed-20"),
                ("lane-n",
                 "seed-480 per minus twenty "
                 "hundredths",
                 "seed-2400"),
                ("lane-o", "seed-480 per minus hundred",
                 "seed-4-8"),
                ("lane-p",
                 "seed-480 per \ue001-24:1\ue001",
                 "seed-480-per-24-1"),
                ("lane-q",
                 "seed-hundred per minus twenty-four",
                 "seed-4-166666666666667"),
                ("lane-r",
                 "seed-480 per minus twenty-four "
                 "of eggs",
                 "seed-20-of-eggs")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -20")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per -25")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per -25")

class TestPerSignedFractionDivisor1114(unittest.TestCase):
    # 11:14: per plus a signed fraction divisor
    # folds to its exact quotient (480 per minus
    # half = 480 per -1/2 = -960), like per signed
    # divisor (10:44).
    FORMS = (
        ("480 per minus half", "-960"),
        ("480 per -1/2", "-960"),
        ("480 per negative half", "-960"),
        ("480 per plus half", "960"),
        ("480 per +1/2", "960"),
        ("480 per minus one twenty-fourth", "-11520"),
        ("480 per -1/24", "-11520"),
        ("480 per minus twenty hundredths", "-2400"),
        ("480 per minus three quarters", "-640"),
        ("480 per minus a third", "-1440"),
        ("480 per minus an eighth", "-3840"),
        ("480 per -half", "-960"),
        ("480-per-minus-half", "-960"),
        ("480 parts per minus half", "-960"),
        ("480 per minus 1 1/2", "-320"),
        ("480 per minus half percent", "-9.6"),
        ("60% per minus half", "-1.2"),
        ("480 per minus half per pair", "-480"),
        ("four hundred eighty per minus half", "-960"),
        ("480 per \u22121/2", "-960"),
    )

    def test_per_signed_fraction_divisor_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane--960", "seed--960", "struct--11520")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per minus half",
                    "struct-480 per minus one "
                    "twenty-fourth")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per -1/2",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism--960", "prism-480 per minus half"),
                ("prism--960", "prism-480 per -1/2"),
                ("prism--11520",
                 "prism-480 per minus one "
                 "twenty-fourth")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > -960",
                 "margin > 480 per minus half"),
                ("margin > -960",
                 "margin > 480 per -1/2"),
                ("margin > -11520",
                 "margin > 480 per minus one "
                 "twenty-fourth")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > 960 and > -960 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 960")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per minus half")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box--960", "falsifier one")
        h.record("box--960", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per minus half",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per -1/2",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box--960"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix--960",
                        "phoenix-480 per minus half"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed--960", "struct")
        out = b.claim("lane-z", "seed-481 per minus half",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-962")
        # Lookalikes and residuals stay piecewise: a
        # bare per minus
        # half, per minus zero / per -0/2 / per -1/0,
        # per minus halfx, a remainder after the
        # divisor, a double sign, a slash chain,
        # and a forged signed sentinel (stripped,
        # never a divisor). A signed ordinal/
        # bare-scale divisor folds since 12:14
        # (lane-n/o; per minus twenty-fourth is
        # the ordinal 24, never twenty fourths).
        for lane, seed, norm in (
                ("lane-e", "seed-480 per half",
                 "seed-960"),
                ("lane-f", "seed-per minus half",
                 "seed-per-0-5"),
                ("lane-g", "seed-480 per minus zero",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per -0/2",
                 "seed-480-per-0"),
                ("lane-i", "seed-480 per -1/0",
                 "seed-480-per-1-0"),
                ("lane-j", "seed-480 per minus halfx",
                 "seed-480-per-minus-halfx"),
                ("lane-k",
                 "seed-480 per minus half and one",
                 "seed-960-and-1"),
                ("lane-l", "seed-480 per minus -1/2",
                 "seed-480-per-minus-0-5"),
                ("lane-m", "seed-480 per -1/2/3",
                 "seed-480-per-1-2-3"),
                ("lane-n",
                 "seed-480 per minus twenty-fourth",
                 "seed-20"),
                ("lane-o", "seed-480 per minus hundred",
                 "seed-4-8"),
                ("lane-p",
                 "seed-480 per \ue001-1:2\ue001",
                 "seed-480-per-1-2"),
                ("lane-q", "seed-hundred per minus half",
                 "seed-200"),
                ("lane-r",
                 "seed-480 per minus half of eggs",
                 "seed-960-of-eggs")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -960")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per minus quarter")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per minus quarter")


class TestPerUnsignedFractionDivisor1144(unittest.TestCase):
    # 11:44: per plus an unsigned fraction divisor
    # folds to its exact quotient (480 per half =
    # 480 per 1/2 = 960), like per signed fraction
    # divisor (11:14).
    FORMS = (
        ("480 per half", "960"),
        ("480 per 1/2", "960"),
        ("480 per quarter", "1920"),
        ("480 per one twenty-fourth", "11520"),
        ("480 per 1/24", "11520"),
        ("480 per twenty hundredths", "2400"),
        ("480 per three quarters", "640"),
        ("480 per a third", "1440"),
        ("480 per an eighth", "3840"),
        ("480-per-half", "960"),
        ("480 parts per half", "960"),
        ("480 per 1 1/2", "320"),
        ("480 per half percent", "9.6"),
        ("60% per half", "1.2"),
        ("480 per half per pair", "480"),
        ("four hundred eighty per half", "960"),
    )

    def test_per_unsigned_fraction_divisor_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-960", "seed-960", "struct-11520")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per half",
                    "struct-480 per one "
                    "twenty-fourth")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1/2",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-960", "prism-480 per half"),
                ("prism-960", "prism-480 per 1/2"),
                ("prism-11520",
                 "prism-480 per one "
                 "twenty-fourth")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 960",
                 "margin > 480 per half"),
                ("margin > 960",
                 "margin > 480 per 1/2"),
                ("margin > 11520",
                 "margin > 480 per one "
                 "twenty-fourth")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -960 and > 960 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -960")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per half")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-960", "falsifier one")
        h.record("box-960", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per half",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1/2",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-960"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-960",
                        "phoenix-480 per half"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-960", "struct")
        out = b.claim("lane-z", "seed-481 per half",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-962")
        # Lookalikes and residuals stay piecewise: a
        # bare per half, per zero / per 0/2 / per
        # 1/0, per halfx, a remainder after the
        # divisor, a slash chain, a literal decimal
        # divisor (per 0.5, like per 24), and a
        # forged sentinel (stripped, never a
        # divisor). A signed or unsigned ordinal/
        # bare-scale divisor folds since 12:14
        # (lane-m/n/o/p; per twenty-fourth is the
        # ordinal 24, never twenty fourths).
        for lane, seed, norm in (
                ("lane-e", "seed-per half",
                 "seed-per-0-5"),
                ("lane-f", "seed-480 per zero",
                 "seed-480-per-0"),
                ("lane-g", "seed-480 per 0/2",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per 1/0",
                 "seed-480-per-1-0"),
                ("lane-i", "seed-480 per halfx",
                 "seed-480-per-halfx"),
                ("lane-j",
                 "seed-480 per half and one",
                 "seed-960-and-1"),
                ("lane-k", "seed-480 per 1/2/3",
                 "seed-480-per-1-2-3"),
                ("lane-l", "seed-480 per 0.5",
                 "seed-480-per-0-5"),
                ("lane-m",
                 "seed-480 per twenty-fourth",
                 "seed-20"),
                ("lane-n", "seed-480 per hundred",
                 "seed-4-8"),
                ("lane-o",
                 "seed-480 per minus twenty-fourth",
                 "seed-20"),
                ("lane-p",
                 "seed-480 per minus hundred",
                 "seed-4-8"),
                ("lane-q",
                 "seed-480 per \ue0011:2\ue001",
                 "seed-480-per-1-2"),
                ("lane-r", "seed-hundred per half",
                 "seed-200"),
                ("lane-s",
                 "seed-480 per half of eggs",
                 "seed-960-of-eggs")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 960")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per quarter")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per quarter")


class TestPerOrdinalBareScaleDivisor1214(unittest.TestCase):
    # 12:14: per plus a signed or unsigned ordinal
    # or bare-scale divisor folds to its exact
    # quotient (480 per twenty-fourth = 20, the
    # ordinal 24 never twenty fourths; 480 per
    # hundred = 4.8), like per fraction divisor
    # (11:14/11:44).
    FORMS = (
        ("480 per twenty-fourth", "20"),
        ("480 per hundred", "4.8"),
        ("480 per minus twenty-fourth", "-20"),
        ("480 per minus hundred", "-4.8"),
        ("480 per first", "480"),
        ("480 per second", "240"),
        ("480 per third", "160"),
        ("480 per hundredth", "4.8"),
        ("480 per thousandth", "0.48"),
        ("500 per millionth", "0.0005"),
        ("480 per minus thousand", "-0.48"),
        ("480 per minus million", "-0.00048"),
        ("480-per-twenty-fourth", "20"),
        ("480 parts per hundred", "4.8"),
        ("four hundred eighty per twenty-fourth",
         "20"),
        ("four hundred eighty per hundred", "4.8"),
        ("480 per twenty-fourth percent", "0.2"),
        ("480 per hundred percent", "0.048"),
        ("60% per twenty-fourth", "0.025"),
        ("60% per hundred", "0.006"),
        ("60% per thousand", "0.0006"),
        ("480 per twenty-fourth per pair", "10"),
        ("480 per hundred per pair", "2.4"),
        ("480 per plus twenty-fourth", "20"),
        ("480 per -twenty-fourth", "-20"),
        ("480 per plus hundred", "4.8"),
        ("480 per -hundred", "-4.8"),
        ("480 per negative hundred", "-4.8"),
    )

    def test_per_ordinal_bare_scale_divisor_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-z", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-4.8", "seed-20", "struct-4.8")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per twenty-fourth",
                    "struct-480 per hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-20",
                 "prism-480 per twenty-fourth"),
                ("prism-4.8", "prism-480 per hundred"),
                ("prism--20",
                 "prism-480 per minus "
                 "twenty-fourth"),
                ("prism--4.8",
                 "prism-480 per minus hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 20",
                 "margin > 480 per twenty-fourth"),
                ("margin > 4.8",
                 "margin > 480 per hundred"),
                ("margin > -20",
                 "margin > 480 per minus "
                 "twenty-fourth"),
                ("margin > -4.8",
                 "margin > 480 per minus hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -20 and > 20 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -20")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per twenty-fourth")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-20", "falsifier one")
        h.record("box-20", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per twenty-fourth",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per twenty-fourth",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-20"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-4.8",
                        "phoenix-480 per hundred"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-20", "struct")
        out = b.claim("lane-z",
                      "seed-480 per twenty-fifth",
                      "struct")
        self.assertEqual(out["seed_family"], "seed-19-2")
        # Lookalikes stay piecewise: a bare per
        # twenty-fourth / per hundred, per zeroth,
        # per twenty-fourthx / hundredx, plurals
        # (per hundreds; per firsts divides since
        # 00:44 Dec 20 and the digit per 1sts since
        # 01:14 Dec 20), a literal
        # per 24 / per 100, a hyphen/count/scale/
        # denominator tail (per first-rate, per
        # hundred dozen, per twenty-fourth
        # quarters), a double sign,
        # a bare scale word alone (hundred), a
        # remainder after the divisor, and a
        # forged sentinel (stripped, never a
        # divisor). Per twenty fourths is the
        # fraction 20/4, a different quotient.
        for lane, seed, norm in (
                ("lane-e", "seed-per twenty-fourth",
                 "seed-per-24"),
                ("lane-f", "seed-per hundred",
                 "seed-per-100"),
                ("lane-g", "seed-480 per zeroth",
                 "seed-480-per-0"),
                ("lane-h",
                 "seed-480 per twenty-fourthx",
                 "seed-480-per-20-fourthx"),
                ("lane-i", "seed-480 per hundredx",
                 "seed-480-per-hundredx"),
                ("lane-j", "seed-480 per 1stses",
                 "seed-480-per-1stses"),
                ("lane-k", "seed-480 per hundreds",
                 "seed-480-per-hundreds"),
                ("lane-l", "seed-480 per 24",
                 "seed-480-per-24"),
                ("lane-m", "seed-480 per 100",
                 "seed-480-per-100"),
                ("lane-n", "seed-480 per first-rate",
                 "seed-480-per-1-rate"),
                ("lane-o",
                 "seed-480 per hundred dozen",
                 "seed-0-4"),
                ("lane-p",
                 "seed-480 per thousand hundred",
                 "seed-0-0048"),
                ("lane-q",
                 "seed-480 per twenty-fourth "
                 "quarters",
                 "seed-80"),
                ("lane-r",
                 "seed-480 per minus -twenty-fourth",
                 "seed-480-per-minus-24"),
                ("lane-s",
                 "seed-480 per minus -hundred",
                 "seed-480-per-minus-100"),
                ("lane-t", "seed-hundred",
                 "seed-100"),
                ("lane-u",
                 "seed-hundred per hundred",
                 "seed-1"),
                ("lane-v",
                 "seed-480 per twenty-fourth "
                 "and one",
                 "seed-20-and-1"),
                ("lane-w",
                 "seed-480 per hundred of eggs",
                 "seed-4-8-of-eggs"),
                ("lane-x",
                 "seed-480 per twenty fourths",
                 "seed-96"),
                ("lane-y",
                 "seed-480 per \ue001100:1\ue001",
                 "seed-480-per-100-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm, msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 20")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per twenty-fifth")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per twenty-fifth")


class TestPerDigitOrdinalCompoundScaleDivisor1244(
        unittest.TestCase):
    # 12:44: per plus a digit-ordinal divisor (480
    # per 24th = 20) or a compound bare-scale
    # divisor (480 per hundred thousand = 0.0048,
    # per hundred and first = 101) folds to its
    # exact quotient, signed or unsigned, like per
    # ordinal / bare-scale divisor (12:14).
    FORMS = (
        ("480 per 24th", "20"),
        ("480 per hundred thousand", "0.0048"),
        ("480 per minus 24th", "-20"),
        ("480 per minus hundred thousand", "-0.0048"),
        ("480 per 1st", "480"),
        ("480 per 2nd", "240"),
        ("480 per 3rd", "160"),
        ("480 per 24st", "20"),
        ("480 per 2th", "240"),
        ("480 per 0.5th", "960"),
        ("480 per +24th", "20"),
        ("480 per -24th", "-20"),
        ("480-per-24th", "20"),
        ("480 parts per 24th", "20"),
        ("480 parts per hundred thousand", "0.0048"),
        ("four hundred eighty per 24th", "20"),
        ("four hundred eighty per hundred thousand",
         "0.0048"),
        ("480 per 24th percent", "0.2"),
        ("480 per hundred thousand percent",
         "0.000048"),
        ("60% per 24th", "0.025"),
        ("60% per hundred thousand", "0.000006"),
        ("480 per 24th per pair", "10"),
        ("480 per 24th per 2nd", "10"),
        ("480 per hundred thousand per pair",
         "0.0024"),
        ("480 per plus hundred thousand", "0.0048"),
        ("480 per -hundred thousand", "-0.0048"),
        ("480 per hundred million", "0.0000048"),
        ("480 per thousand million", "0.00000048"),
        ("10100 per hundred and first", "100"),
        ("12100 per hundred and twenty-first",
         "100"),
        ("1001 per thousand and first", "1"),
        ("100001 per hundred thousand and first",
         "1"),
    )

    def test_digit_ordinal_compound_scale_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.0048", "seed-20",
                "struct-0.0048")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per 24th",
                    "struct-480 per hundred thousand")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per hundred thousand",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-20", "prism-480 per 24th"),
                ("prism-0.0048",
                 "prism-480 per hundred thousand"),
                ("prism--20",
                 "prism-480 per minus 24th"),
                ("prism--0.0048",
                 "prism-480 per minus "
                 "hundred thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 20",
                 "margin > 480 per 24th"),
                ("margin > 0.0048",
                 "margin > 480 per hundred thousand"),
                ("margin > -20",
                 "margin > 480 per minus 24th"),
                ("margin > -0.0048",
                 "margin > 480 per minus "
                 "hundred thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -20 and > 20 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -20")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per 24th")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-20", "falsifier one")
        h.record("box-20", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 24th",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 24th",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-20"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0048",
                 "phoenix-480 per hundred thousand"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-20", "struct")
        out = b.claim("lane-z", "seed-480 per 25th",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-19-2")
        # Lookalikes stay piecewise: a bare per
        # 24th / per hundred thousand, per 0th,
        # per 24thx, joined plurals (per 24thses,
        # per hundred thousands; per 24ths itself
        # divides since 01:14 Dec 20), a literal
        # per 24 /
        # per 200, a digit-coefficient scale
        # divisor (per 2 hundreds, residual --
        # per 2 hundred itself folds since
        # 13:14), a
        # hyphen/count/scale tail (per 24th-rate,
        # per 24th dozen, per hundred thousand
        # dozen, per 24th thousand), a descending
        # or equal scale chain (per thousand
        # hundred, per hundred hundred), a
        # thousands-grouped digit ordinal joined
        # plural (per 1,000thses; per 1,000ths
        # itself divides since 01:14 Dec 20), a
        # double
        # sign, a cardinal
        # remainder (per hundred and one), a
        # remainder after the divisor, and a
        # forged sentinel (stripped, never a
        # divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-per 24th",
                 "seed-per-24"),
                ("lane-f",
                 "seed-per hundred thousand",
                 "seed-per-100000"),
                ("lane-g", "seed-480 per 0th",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per 24thx",
                 "seed-480-per-24thx"),
                ("lane-i", "seed-480 per 24thses",
                 "seed-480-per-24thses"),
                ("lane-j",
                 "seed-480 per hundred thousands",
                 "seed-480-per-100-thousands"),
                ("lane-k", "seed-480 per 24",
                 "seed-480-per-24"),
                ("lane-l", "seed-480 per 200",
                 "seed-480-per-200"),
                ("lane-m", "seed-480 per 2 hundreds",
                 "seed-480-per-2-hundreds"),
                ("lane-n", "seed-480 per 24th-rate",
                 "seed-480-per-24-rate"),
                ("lane-o", "seed-480 per 24th dozen",
                 "seed-1-6666666666666667"),
                ("lane-p",
                 "seed-480 per hundred thousand "
                 "dozen",
                 "seed-0-0004"),
                ("lane-q",
                 "seed-480 per 24th thousand",
                 "seed-0-02"),
                ("lane-r",
                 "seed-480 per thousand hundred",
                 "seed-0-0048"),
                ("lane-s",
                 "seed-480 per hundred hundred",
                 "seed-0-048"),
                ("lane-t", "seed-480 per 1,000thses",
                 "seed-480-per-1000thses"),
                ("lane-u",
                 "seed-480 per minus -24th",
                 "seed-480-per-minus-24"),
                ("lane-v",
                 "seed-480 per hundred and one",
                 "seed-4-752475247524752"),
                ("lane-w",
                 "seed-480 per 24th of eggs",
                 "seed-20-of-eggs"),
                ("lane-x",
                 "seed-480 per hundred thousand "
                 "of eggs",
                 "seed-0-0048-of-eggs"),
                ("lane-y",
                 "seed-480 per \ue00124:1\ue001",
                 "seed-480-per-24-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 20")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per 25th")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per 25th")


class TestPerDigitCoefficientScaleDivisor1314(
        unittest.TestCase):
    # 13:14: per plus a digit-coefficient scale
    # divisor (480 per 2 hundred = 2.4, 480 per
    # minus 2 thousand = -0.24) folds to its exact
    # quotient, signed or unsigned, like per
    # spelled cardinal divisor (per two hundred).
    FORMS = (
        ("480 per 2 hundred", "2.4"),
        ("480 per 2 thousand", "0.24"),
        ("480 per minus 2 hundred", "-2.4"),
        ("480 per minus 2 thousand", "-0.24"),
        ("480 per plus 2 hundred", "2.4"),
        ("480 per +2 hundred", "2.4"),
        ("480 per -2 hundred", "-2.4"),
        ("480 per negative 2 hundred", "-2.4"),
        ("480-per-2-hundred", "2.4"),
        ("480 parts per 2 hundred", "2.4"),
        ("four hundred eighty per 2 hundred",
         "2.4"),
        ("480 per 2 hundred percent", "0.024"),
        ("60% per 2 hundred", "0.003"),
        ("480 per 2 hundred per pair", "1.2"),
        ("480 per 2 hundred per 2 hundred",
         "0.012"),
        ("480 per 1 hundred", "4.8"),
        ("480 per 3 hundred", "1.6"),
        ("480 per 1 thousand", "0.48"),
        ("480 per 1 million", "0.00048"),
        ("480 per 1.5 hundred", "3.2"),
        ("480 per 0.5 thousand", "0.96"),
        ("480 per .5 hundred", "9.6"),
        ("480 per 1/2 hundred", "9.6"),
        ("480 per 1 1/2 hundred", "3.2"),
        ("480 per 2 hundred thousand", "0.0024"),
        ("480 per 2 thousand hundred", "0.0024"),
        ("480 per 2 hundred hundred", "0.024"),
        ("480 per 20 hundred", "0.24"),
        ("480 per 200 hundred", "0.024"),
    )

    def test_digit_coefficient_scale_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.24", "seed-2.4",
                "struct-0.24")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per 2 hundred",
                    "struct-480 per 2 thousand")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 2 thousand",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-2.4", "prism-480 per 2 hundred"),
                ("prism-0.24",
                 "prism-480 per 2 thousand"),
                ("prism--2.4",
                 "prism-480 per minus 2 hundred"),
                ("prism--0.24",
                 "prism-480 per minus 2 thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 2.4",
                 "margin > 480 per 2 hundred"),
                ("margin > 0.24",
                 "margin > 480 per 2 thousand"),
                ("margin > -2.4",
                 "margin > 480 per minus 2 hundred"),
                ("margin > -0.24",
                 "margin > 480 per minus "
                 "2 thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -2.4 and > 2.4 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -2.4")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per 2 hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-2.4", "falsifier one")
        h.record("box-2.4", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 hundred",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-2.4"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.24",
                 "phoenix-480 per 2 thousand"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-2.4", "struct")
        out = b.claim("lane-z", "seed-480 per 3 hundred",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-1-6")
        # The sign symbol no longer drops the
        # coefficient to the bare scale (480 per
        # -2 hundred was 4.8, now -2.4), and a
        # coefficient form not claimed stays
        # piecewise, never a wrong quotient.
        out = b.claim("lane-b", "seed-480 per -2 hundred",
                      "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-2-4")
        # Lookalikes stay piecewise: a bare per
        # 2 hundred, per 0 hundred, per 1/0
        # hundred, plurals (per 2 hundreds), a
        # denominator lookalike (per 2
        # hundredth), a literal per 200, a
        # hyphen/count tail (per 2 hundred-rate,
        # per 2 hundred dozen), a digit-ordinal
        # coefficient (per 2nd hundred), a double
        # sign, a remainder after the divisor,
        # a sign-symbol coefficient before an
        # unclaimed phrase (per -2 hundredth,
        # per -2 half, per -0 dozen), and a
        # forged sentinel (stripped, never a
        # divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-per 2 hundred",
                 "seed-per-200"),
                ("lane-f", "seed-480 per 0 hundred",
                 "seed-480-per-0"),
                ("lane-g", "seed-480 per 1/0 hundred",
                 "seed-480-per-1-0"),
                ("lane-h", "seed-480 per 2 hundreds",
                 "seed-480-per-2-hundreds"),
                ("lane-i", "seed-480 per 2 hundredth",
                 "seed-24000"),
                ("lane-j", "seed-480 per 200",
                 "seed-480-per-200"),
                ("lane-k",
                 "seed-480 per 2 hundred-rate",
                 "seed-480-per-200-rate"),
                ("lane-l",
                 "seed-480 per 2 hundred dozen",
                 "seed-0-2"),
                ("lane-n", "seed-480 per 2nd hundred",
                 "seed-2-4"),
                ("lane-o",
                 "seed-480 per minus -2 hundred",
                 "seed-480-per-minus-200"),
                ("lane-p",
                 "seed-480 per 2 hundred and one",
                 "seed-2-4-and-1"),
                ("lane-q",
                 "seed-480 per 2 hundred of eggs",
                 "seed-2-4-of-eggs"),
                ("lane-r",
                 "seed-480 per -2 hundredth",
                 "seed-24000"),
                ("lane-s", "seed-480 per -2 half",
                 "seed-480"),
                ("lane-t", "seed-480 per -0 dozen",
                 "seed-480-per-0"),
                ("lane-u",
                 "seed-480 per \ue001200:1\ue001",
                 "seed-480-per-200-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 2.4")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per 3 hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per 3 hundred")


class TestPerThousandsGroupedDigitOrdinal1344(
        unittest.TestCase):
    # 13:44: per plus a thousands-grouped digit
    # ordinal (480 per 1,000th = 0.48, 480 per
    # minus 1,000th = -0.48) folds to its exact
    # quotient, signed or unsigned, like per
    # ungrouped digit ordinal (per 1000th).
    FORMS = (
        ("480 per 1,000th", "0.48"),
        ("480 per 1,024th", "0.46875"),
        ("480 per minus 1,000th", "-0.48"),
        ("480 per -1,000th", "-0.48"),
        ("480 per plus 1,000th", "0.48"),
        ("480 per +1,000th", "0.48"),
        ("480-per-1,000th", "0.48"),
        ("480 parts per 1,000th", "0.48"),
        ("four hundred eighty per 1,000th",
         "0.48"),
        ("480 per 1,000th percent", "0.0048"),
        ("60% per 1,000th", "0.0006"),
        ("480 per 1,000th per pair", "0.24"),
        ("480 per 1,000th per 2nd", "0.24"),
        ("480 per 1,000th per 1,000th",
         "0.00048"),
        ("480 per 1,000,000th", "0.00048"),
        ("480 per 1 000 000th", "0.00048"),
        ("480 per 1_000th", "0.48"),
        ("480 per 1'000th", "0.48"),
        ("480 per 1 000th", "0.48"),
        ("480 per minus 1 000th", "-0.48"),
        ("480 per -1 000th", "-0.48"),
        ("480 per 100,000th", "0.0048"),
        ("480 per 01,000th", "0.48"),
        ("480 per 1,000.0th", "0.48"),
        ("480 per 1,000st", "0.48"),
        ("960 per 1,000th", "0.96"),
        ("480 per 24 000th", "0.02"),
    )

    def test_grouped_ordinal_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.48", "seed-0.48",
                "struct-0.48")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per 1,000th",
                    "struct-480 per 1,000th")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1,000th",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.48",
                 "prism-480 per 1,000th"),
                ("prism--0.48",
                 "prism-480 per minus 1,000th"),
                ("prism--0.48",
                 "prism-480 per -1,000th")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.48",
                 "margin > 480 per 1,000th"),
                ("margin > -0.48",
                 "margin > 480 per minus 1,000th")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.48 and > 0.48 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.48")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per 1,000th")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.48", "falsifier one")
        h.record("box-0.48", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 1,000th",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1,000th",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.48"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.48",
                 "phoenix-480 per 1,000th"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.48", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 2,000th",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-24")
        # Lookalikes stay piecewise: a bare per
        # 1,000th, per 0,000th, malformed groups
        # (per 1,00th, per 1,0000th, per
        # 10,00th), joined plurals/lookalikes (per
        # 1,000thses, per 1,000thx; per 1,000ths
        # itself divides since 01:14 Dec 20), a
        # literal per
        # 1,000, a hyphen/count/scale tail (per
        # 1,000th-rate, per 1,000th dozen, per
        # 1,000th thousand), a fraction/percent
        # tail (per 1,000th/2, per 1,000th%), a
        # double sign, a remainder after the
        # divisor, the next residuals (per 2nd
        # hundred, per 2 hundredth), and a
        # forged sentinel
        # (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-per 1,000th",
                 "seed-per-1000"),
                ("lane-f", "seed-480 per 0,000th",
                 "seed-480-per-0"),
                ("lane-g", "seed-480 per 1,00th",
                 "seed-480-per-1-00"),
                ("lane-h", "seed-480 per 1,0000th",
                 "seed-480-per-1-0000"),
                ("lane-i", "seed-480 per 10,00th",
                 "seed-480-per-10-00"),
                ("lane-j", "seed-480 per 1,000thses",
                 "seed-480-per-1000thses"),
                ("lane-k", "seed-480 per 1,000thx",
                 "seed-480-per-1000thx"),
                ("lane-l", "seed-480 per 1,000",
                 "seed-480-per-1000"),
                ("lane-m",
                 "seed-480 per 1,000th-rate",
                 "seed-480-per-1000-rate"),
                ("lane-n",
                 "seed-480 per 1,000th dozen",
                 "seed-0-04"),
                ("lane-o",
                 "seed-480 per 1,000th thousand",
                 "seed-0-00048"),
                ("lane-p",
                 "seed-480 per 1,000th/2",
                 "seed-0-96"),
                ("lane-q", "seed-480 per 1,000th%",
                 "seed-48"),
                ("lane-r",
                 "seed-480 per minus -1,000th",
                 "seed-480-per-minus-1000"),
                ("lane-s",
                 "seed-480 per 1,000th and one",
                 "seed-0-48-and-1"),
                ("lane-t",
                 "seed-480 per 1,000th of eggs",
                 "seed-0-48-of-eggs"),
                ("lane-u", "seed-480 per 2nd hundred",
                 "seed-2-4"),
                ("lane-v", "seed-480 per 2 hundredth",
                 "seed-24000"),
                ("lane-x",
                 "seed-480 per \ue0011000:1\ue001",
                 "seed-480-per-1000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.48")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 480 per 2,000th")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 480 per 2,000th")


class TestPerThousandsGroupedCoefficient1414(
        unittest.TestCase):
    # 14:14: per plus a thousands-grouped digit
    # coefficient plus a scale/count word (480 per
    # 1,000 hundred = 0.0048, 480 per minus 1,000
    # hundred = -0.0048) folds to its exact
    # quotient, signed or unsigned, like per
    # ungrouped coefficient (per 1000 hundred).
    FORMS = (
        ("480 per 1,000 hundred", "0.0048"),
        ("480 per 1,024 hundred", "0.0046875"),
        ("480 per minus 1,000 hundred", "-0.0048"),
        ("480 per -1,000 hundred", "-0.0048"),
        ("480 per plus 1,000 hundred", "0.0048"),
        ("480 per +1,000 hundred", "0.0048"),
        ("480-per-1,000-hundred", "0.0048"),
        ("480 parts per 1,000 hundred", "0.0048"),
        ("four hundred eighty per 1,000 hundred",
         "0.0048"),
        ("480 per 1,000 hundred percent",
         "0.000048"),
        ("60% per 1,000 hundred", "0.000006"),
        ("480 per 1,000 hundred per pair",
         "0.0024"),
        ("480 per 1,000 hundred per 1,000 hundred",
         "0.000000048"),
        ("480 per 1,000 thousand", "0.00048"),
        ("480 per 1,000 hundred thousand",
         "0.0000048"),
        ("480 per 1,000 thousand hundred",
         "0.0000048"),
        ("480 per 1,000 hundred hundred",
         "0.000048"),
        ("480 per 1,000,000 hundred", "0.0000048"),
        ("480 per 1 000 000 hundred", "0.0000048"),
        ("480 per 1_000 hundred", "0.0048"),
        ("480 per 1'000 hundred", "0.0048"),
        ("480 per 1 000 hundred", "0.0048"),
        ("480 per minus 1 000 hundred", "-0.0048"),
        ("480 per -1 000 hundred", "-0.0048"),
        ("480 per 01,000 hundred", "0.0048"),
        ("480 per 1,000.0 hundred", "0.0048"),
        ("480 per 1,000 dozen", "0.04"),
        ("480 per 1,000 pair", "0.24"),
        ("480 per 1,000 score", "0.024"),
    )

    def test_grouped_coefficient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.0048", "seed-0.0048",
                "struct-0.0048")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 1,000 hundred",
                    "struct-480 per 1,000 hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1,000 hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.0048",
                 "prism-480 per 1,000 hundred"),
                ("prism--0.0048",
                 "prism-480 per minus 1,000 "
                 "hundred"),
                ("prism--0.0048",
                 "prism-480 per -1,000 hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.0048",
                 "margin > 480 per 1,000 hundred"),
                ("margin > -0.0048",
                 "margin > 480 per minus 1,000 "
                 "hundred"),
                ("margin > -0.0048",
                 "margin > 480 per -1,000 "
                 "hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.0048 and > 0.0048 are distinct.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.0048")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 1,000 hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0048", "falsifier one")
        h.record("box-0.0048", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 1,000 hundred",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1,000 hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.0048"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0048",
                 "phoenix-480 per 1,000 hundred"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.0048", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 2,000 hundred",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-0024")
        # The sign symbol no longer drops the
        # grouped coefficient to the bare scale
        # (480 per -1,000 hundred was -4.8, now
        # -0.0048), and a grouped coefficient
        # before an unclaimed phrase stays
        # piecewise, never a wrong quotient.
        out = b.claim(
            "lane-b", "seed-480 per -1,000 hundred",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-0-0048")
        # Lookalikes stay piecewise: a bare per
        # 1,000 hundred, per 0,000 hundred,
        # malformed groups (per 1,00 hundred, per
        # 1,0000 hundred, per 10,00 hundred),
        # plurals/denominators (per 1,000
        # hundreds, per 1,000 hundredth), a
        # literal per 1,000, a hyphen/count tail
        # (per 1,000 hundred-rate, per 1,000
        # hundred dozen), a fraction/percent tail
        # (per 1,000 hundred/2, per 1,000
        # hundred%), a double sign, a remainder
        # after the divisor, the next residuals
        # (per 2nd hundred, per 2 hundredth), a
        # sign-symbol grouped coefficient before
        # an unclaimed phrase (per -1,000
        # hundredth, per -1,000 half), a
        # standalone grouped coefficient (1,000
        # hundred alone), and a forged sentinel
        # (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e",  # grouped scale, 21:44
                 "seed-per 1,000 hundred",
                 "seed-per-100000"),
                ("lane-f",
                 "seed-480 per 0,000 hundred",
                 "seed-480-per-0"),
                ("lane-g",
                 "seed-480 per 1,00 hundred",
                 "seed-480-per-1-00-hundred"),
                ("lane-h",
                 "seed-480 per 1,0000 hundred",
                 "seed-480-per-1-0000-hundred"),
                ("lane-i",
                 "seed-480 per 10,00 hundred",
                 "seed-480-per-10-00-hundred"),
                ("lane-j",
                 "seed-480 per 1,000 hundreds",
                 "seed-480-per-1000-hundreds"),
                ("lane-k",
                 "seed-480 per 1,000 hundredth",
                 "seed-48"),
                ("lane-l", "seed-480 per 1,000",
                 "seed-480-per-1000"),
                ("lane-m",
                 "seed-480 per 1,000 hundred-rate",
                 "seed-480-per-100000-rate"),
                ("lane-n",
                 "seed-480 per 1,000 hundred dozen",
                 "seed-0-0004"),
                ("lane-o",
                 "seed-480 per 1,000 hundred/2",
                 "seed-0-0096"),
                ("lane-p",
                 "seed-480 per 1,000 hundred%",
                 "seed-0-48"),
                ("lane-q",
                 "seed-480 per minus -1,000 "
                 "hundred",
                 "seed-480-per-minus-100000"),
                ("lane-r",
                 "seed-480 per 1,000 hundred "
                 "and one",
                 "seed-0-0048-and-1"),
                ("lane-s",
                 "seed-480 per 1,000 hundred "
                 "of eggs",
                 "seed-0-0048-of-eggs"),
                ("lane-t",
                 "seed-480 per 2nd hundred",
                 "seed-2-4"),
                ("lane-u",
                 "seed-480 per 2 hundredth",
                 "seed-24000"),
                ("lane-v",
                 "seed-480 per -1,000 hundredth",
                 "seed-48"),
                ("lane-w",
                 "seed-480 per -1,000 half",
                 "seed-0-96"),
                ("lane-x", "seed-1,000 hundred",
                 "seed-100000"),
                ("lane-y",
                 "seed-480 per \ue001100000:1\ue001",
                 "seed-480-per-100000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.0048")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 2,000 hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 2,000 hundred")


class TestPerOrdinalCoefficientScale1444(
        unittest.TestCase):
    # 14:44: per plus an ordinal coefficient plus
    # a scale/count word (480 per 2nd hundred =
    # 2.4, 480 per second hundred = 2.4, 480 per
    # minus 2nd hundred = -2.4) folds to its
    # exact quotient, signed or unsigned, like
    # per digit coefficient (per 2 hundred).
    FORMS = (
        ("480 per 2nd hundred", "2.4"),
        ("480 per second hundred", "2.4"),
        ("480 per minus 2nd hundred", "-2.4"),
        ("480 per -2nd hundred", "-2.4"),
        ("480 per minus second hundred", "-2.4"),
        ("480 per -second hundred", "-2.4"),
        ("480 per plus 2nd hundred", "2.4"),
        ("480 per +2nd hundred", "2.4"),
        ("480-per-2nd-hundred", "2.4"),
        ("480 parts per 2nd hundred", "2.4"),
        ("four hundred eighty per 2nd hundred",
         "2.4"),
        ("480 per 2nd hundred percent", "0.024"),
        ("60% per 2nd hundred", "0.003"),
        ("480 per 2nd hundred per pair", "1.2"),
        ("480 per 2nd hundred per 2nd hundred",
         "0.012"),
        ("480 per 2nd thousand", "0.24"),
        ("480 per 2nd hundred thousand", "0.0024"),
        ("480 per second hundred thousand",
         "0.0024"),
        ("480 per 2nd thousand hundred", "0.0024"),
        ("480 per 24th hundred", "0.2"),
        ("480 per twenty-fourth hundred", "0.2"),
        ("480 per 1,000th hundred", "0.0048"),
        ("480 per 1000th hundred", "0.0048"),
        ("480 per 0.5th hundred", "9.6"),
        ("480 per 2st hundred", "2.4"),
        ("480 per 2nd dozen", "20"),
        ("480 per second dozen", "20"),
        ("480 per 2nd pair", "120"),
        ("480 per 2nd score", "12"),
        ("480 per 2nd century", "2.4"),
        ("480 per hundredth hundred", "0.048"),
        ("480 per minus 1 000th hundred",
         "-0.0048"),
    )

    def test_ordinal_coefficient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-2.4", "seed-2.4", "struct-2.4")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-480 per 2nd hundred",
                    "struct-480 per 2nd hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per second hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-2.4",
                 "prism-480 per 2nd hundred"),
                ("prism-2.4",
                 "prism-480 per second hundred"),
                ("prism--2.4",
                 "prism-480 per minus 2nd hundred"),
                ("prism--2.4",
                 "prism-480 per -2nd hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 2.4",
                 "margin > 480 per 2nd hundred"),
                ("margin > 2.4",
                 "margin > 480 per second hundred"),
                ("margin > -2.4",
                 "margin > 480 per minus 2nd "
                 "hundred"),
                ("margin > -2.4",
                 "margin > 480 per -2nd hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -2.4 and > 2.4 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -2.4")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 2nd hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-2.4", "falsifier one")
        h.record("box-2.4", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2nd hundred",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per second hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-2.4"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-2.4",
                 "phoenix-480 per 2nd hundred"])

    def test_distinct_values_and_words_stay_distinct(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-2.4", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 3rd hundred",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-1-6")
        # The sign no longer drops (480 per -2nd
        # hundred and 480 per minus second
        # hundred were the unsigned 480-per-200,
        # now -2.4), and an ordinal coefficient
        # before an unclaimed phrase stays
        # piecewise, never a wrong quotient.
        out = b.claim(
            "lane-b", "seed-480 per -2nd hundred",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-2-4")
        # Lookalikes stay piecewise: a bare per
        # 2nd hundred, per 0th hundred, per zeroth
        # hundred, plurals/denominators (per 2nd
        # hundreds, per 2nd hundredth, per second
        # hundredth), a literal per 200, a
        # hyphen/count tail (per 2nd
        # hundred-rate, per 2nd hundred dozen), a
        # fraction/percent tail (per 2nd
        # hundred/2, per 2nd hundred%), a double
        # sign, a fraction ordinal coefficient
        # (per 1/2th hundred), a remainder after
        # the divisor, the next residuals (per 2
        # hundredth, per 1,000/2 hundred), and a
        # forged sentinel (stripped, never a
        # divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-per 2nd hundred",
                 "seed-per-200"),
                ("lane-f",
                 "seed-480 per 0th hundred",
                 "seed-480-per-0"),
                ("lane-g",
                 "seed-480 per zeroth hundred",
                 "seed-480-per-0"),
                ("lane-h",
                 "seed-480 per 2nd hundreds",
                 "seed-480-per-2-hundreds"),
                ("lane-i",
                 "seed-480 per 2nd hundredth",
                 "seed-24000"),
                ("lane-j",
                 "seed-480 per second hundredth",
                 "seed-24000"),
                ("lane-k", "seed-480 per 200",
                 "seed-480-per-200"),
                ("lane-l",
                 "seed-480 per 2nd hundred-rate",
                 "seed-480-per-200-rate"),
                ("lane-m",
                 "seed-480 per 2nd hundred dozen",
                 "seed-0-2"),
                ("lane-n",
                 "seed-480 per 2nd hundred/2",
                 "seed-4-8"),
                ("lane-o",
                 "seed-480 per 2nd hundred%",
                 "seed-240"),
                ("lane-p",
                 "seed-480 per minus -2nd hundred",
                 "seed-480-per-minus-200"),
                ("lane-q",
                 "seed-480 per 1/2th hundred",
                 "seed-480-per-0-5th-hundred"),
                ("lane-r",
                 "seed-480 per 2nd hundred and one",
                 "seed-2-4-and-1"),
                ("lane-s",
                 "seed-480 per 2nd hundred of eggs",
                 "seed-2-4-of-eggs"),
                ("lane-t",
                 "seed-480 per 2 hundredth",
                 "seed-24000"),
                ("lane-u",
                 "seed-480 per 1,000/2 hundred",
                 "seed-0-0096"),
                ("lane-v",
                 "seed-480 per \ue001200:1\ue001",
                 "seed-480-per-200-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 2.4")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 3rd hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 3rd hundred")


class TestPerDigitCoefficientDenominator1514(
        unittest.TestCase):
    # 15:14: per plus a digit coefficient plus a
    # denominator word (480 per 2 hundredth =
    # 24000, 480 per minus 2 hundredth = -24000)
    # folds to its exact quotient, signed or
    # unsigned, like the spelled form (480 per
    # two hundredths) and the digit-coefficient
    # scale divisor (480 per 2 hundred).
    FORMS = (
        ("480 per 2 hundredth", "24000"),
        ("480 per 2 hundredths", "24000"),
        ("480 per minus 2 hundredth", "-24000"),
        ("480 per -2 hundredth", "-24000"),
        ("480 per plus 2 hundredth", "24000"),
        ("480 per +2 hundredth", "24000"),
        ("480-per-2-hundredth", "24000"),
        ("480 parts per 2 hundredth", "24000"),
        ("four hundred eighty per 2 hundredth",
         "24000"),
        ("480 per 2 hundredth percent", "240"),
        ("60% per 2 hundredth", "30"),
        ("480 per 2 hundredth per pair", "12000"),
        ("480 per 2 hundredth per 2 hundredth",
         "1200000"),
        ("480 per 2 thousandth", "240000"),
        ("480 per 2 tenth", "2400"),
        ("480 per 2 half", "480"),
        ("480 per 3 quarters", "640"),
        ("480 per 24 hundredth", "2000"),
        ("480 per 1,000 hundredth", "48"),
        ("480 per 1 000 hundredth", "48"),
        ("480 per minus 1 000 hundredth", "-48"),
        ("480 per 0.5 hundredth", "96000"),
        ("480 per .5 hundredth", "96000"),
        ("480 per 2.0 hundredth", "24000"),
        ("480 per 1/2 hundredth", "96000"),
        ("480 per 1 1/2 hundredth", "32000"),
        ("480 per 2 twenty-first", "5040"),
        ("480 per 2 third", "720"),
        ("480 per 2 millionth", "240000000"),
    )

    def test_digit_coefficient_denominator_folds(
            self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-24000", "seed-24000",
                "struct-24000")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 2 hundredth",
                    "struct-480 per 2 hundredth")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 2 hundredths",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-24000",
                 "prism-480 per 2 hundredth"),
                ("prism-24000",
                 "prism-480 per 2 hundredths"),
                ("prism--24000",
                 "prism-480 per minus 2 hundredth"),
                ("prism--24000",
                 "prism-480 per -2 hundredth")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 24000",
                 "margin > 480 per 2 hundredth"),
                ("margin > 24000",
                 "margin > 480 per 2 hundredths"),
                ("margin > -24000",
                 "margin > 480 per minus 2 "
                 "hundredth"),
                ("margin > -24000",
                 "margin > 480 per -2 hundredth")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -24000 and > 24000 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -24000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 2 hundredth")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-24000", "falsifier one")
        h.record("box-24000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 hundredth",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 hundredths",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-24000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-24000",
                 "phoenix-480 per 2 hundredth"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 3 hundredth",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-16000")
        # The sign no longer drops (480 per -2
        # hundredth and 480 per +2 hundredth were
        # the same unsigned 480-per-0-02, now
        # -24000 resp. 24000), and a coefficient
        # before an unclaimed phrase stays
        # piecewise, never a wrong quotient.
        out = b.claim(
            "lane-b", "seed-480 per -2 hundredth",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-24000")
        # Lookalikes stay piecewise: a bare per
        # 2 hundredth, per 0 hundredth, per 1/0
        # hundredth, a first/second lookalike
        # (per 2 first, per 2 second), a literal
        # per 0.02, a hyphen/count tail (per 2
        # hundredth-rate, per 2 hundredth
        # dozen), a fraction/percent-sign tail
        # (per 2 hundredth/2, per 2 hundredth%),
        # a double sign, a malformed group (per
        # 1,00 hundredth), a count phrase after
        # the denominator (per 2 half a dozen),
        # a remainder after the divisor, the
        # next residuals (per 2nd hundredth,
        # per 1,000/2 hundred), and a forged
        # sentinel (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-per 2 hundredth",
                 "seed-per-0-02"),
                ("lane-f", "seed-480 per 0 hundredth",
                 "seed-480-per-0"),
                ("lane-g",
                 "seed-480 per 1/0 hundredth",
                 "seed-480-per-1-0"),
                ("lane-h", "seed-480 per 2 first",
                 "seed-480-per-2-1"),
                ("lane-i", "seed-480 per 2 second",
                 "seed-480-per-2-2"),
                ("lane-j", "seed-480 per 0.02",
                 "seed-480-per-0-02"),
                ("lane-k",
                 "seed-480 per 2 hundredth-rate",
                 "seed-480-per-0-02-rate"),
                ("lane-l",
                 "seed-480 per 2 hundredth dozen",
                 "seed-480-per-0-02-12"),
                ("lane-m",
                 "seed-480 per 2 hundredth/2",
                 "seed-48000"),
                ("lane-n",
                 "seed-480 per 2 hundredth%",
                 "seed-2400000"),
                ("lane-o",
                 "seed-480 per minus -2 hundredth",
                 "seed-480-per-minus-0-02"),
                ("lane-p",
                 "seed-480 per 1,00 hundredth",
                 "seed-480-per-1-0"),
                ("lane-q",
                 "seed-480 per 2 half a dozen",
                 "seed-480-per-1-12"),
                ("lane-r",
                 "seed-480 per 2nd hundredth",
                 "seed-24000"),
                ("lane-s",
                 "seed-480 per 1,000/2 hundred",
                 "seed-0-0096"),
                ("lane-t",
                 "seed-480 per 2 hundredth and one",
                 "seed-24000-and-1"),
                ("lane-u",
                 "seed-480 per 2 hundredth of eggs",
                 "seed-24000-of-eggs"),
                ("lane-v",
                 "seed-480 per \ue0011:50\ue001",
                 "seed-480-per-1-50")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 24000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 3 hundredth")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 3 hundredth")


class TestPerOrdinalCoefficientDenominator1544(
        unittest.TestCase):
    # 15:44: per plus an ordinal coefficient plus
    # a denominator word (480 per 2nd hundredth =
    # 24000, 480 per second hundredth = 24000,
    # 480 per minus 2nd hundredth = -24000) folds
    # to its exact quotient, signed or unsigned,
    # like the digit form (480 per 2 hundredth)
    # and the ordinal scale form (480 per 2nd
    # hundred).
    FORMS = (
        ("480 per 2nd hundredth", "24000"),
        ("480 per 2nd hundredths", "24000"),
        ("480 per second hundredth", "24000"),
        ("480 per second hundredths", "24000"),
        ("480 per minus 2nd hundredth", "-24000"),
        ("480 per -2nd hundredth", "-24000"),
        ("480 per minus second hundredth",
         "-24000"),
        ("480 per -second hundredth", "-24000"),
        ("480 per plus 2nd hundredth", "24000"),
        ("480 per +2nd hundredth", "24000"),
        ("480-per-2nd-hundredth", "24000"),
        ("480 parts per 2nd hundredth", "24000"),
        ("four hundred eighty per second "
         "hundredth", "24000"),
        ("480 per 2nd hundredth percent", "240"),
        ("60% per 2nd hundredth", "30"),
        ("480 per 2nd hundredth per pair",
         "12000"),
        ("480 per 2nd hundredth per second "
         "hundredth", "1200000"),
        ("480 per 2nd thousandth", "240000"),
        ("480 per 2nd tenth", "2400"),
        ("480 per second tenths", "2400"),
        ("480 per 2nd half", "480"),
        ("480 per second halves", "480"),
        ("480 per 3rd quarter", "640"),
        ("480 per third quarters", "640"),
        ("480 per 24th hundredth", "2000"),
        ("480 per twenty-fourth hundredth",
         "2000"),
        ("480 per twenty-fourth quarters", "80"),
        ("480 per 1,000th hundredth", "48"),
        ("480 per 1 000th hundredth", "48"),
        ("480 per minus 1 000th hundredth",
         "-48"),
        ("480 per 0.5th hundredth", "96000"),
        ("480 per 2.0th hundredth", "24000"),
        ("480 per 2nd twenty-first", "5040"),
        ("480 per second twenty-firsts", "5040"),
        ("480 per 2nd third", "720"),
        ("480 per hundredth hundredth", "480"),
        ("480 per 1st hundredth", "48000"),
        ("480 per first hundredth", "48000"),
        ("480 per 2nd millionth", "240000000"),
    )

    def test_ordinal_coefficient_denominator_folds(
            self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-24000", "seed-24000",
                "struct-24000")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 2nd hundredth",
                    "struct-480 per 2nd hundredth")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per second hundredth",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-24000",
                 "prism-480 per 2nd hundredth"),
                ("prism-24000",
                 "prism-480 per second hundredth"),
                ("prism--24000",
                 "prism-480 per minus 2nd "
                 "hundredth"),
                ("prism--24000",
                 "prism-480 per -2nd hundredth")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 24000",
                 "margin > 480 per 2nd hundredth"),
                ("margin > 24000",
                 "margin > 480 per second "
                 "hundredth"),
                ("margin > -24000",
                 "margin > 480 per minus 2nd "
                 "hundredth"),
                ("margin > -24000",
                 "margin > 480 per -2nd "
                 "hundredth")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -24000 and > 24000 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -24000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 2nd hundredth")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-24000", "falsifier one")
        h.record("box-24000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2nd hundredth",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per second hundredth",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-24000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-24000",
                 "phoenix-480 per 2nd hundredth"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 3rd hundredth",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-16000")
        # The sign no longer drops (480 per -2nd
        # hundredth, 480 per minus second
        # hundredth, and 480 per +2nd hundredth
        # were the same unsigned 480-per-2100,
        # now -24000 resp. 24000 in the
        # fingerprint), and a coefficient before
        # an unclaimed phrase stays piecewise,
        # never a wrong quotient.
        out = b.claim(
            "lane-b", "seed-480 per -2nd hundredth",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-24000")
        # Lookalikes stay piecewise: a bare per
        # 2nd hundredth, per 0th hundredth, per
        # zeroth hundredth, a first/second
        # lookalike (per 2nd first, per second
        # second), a literal per 0.02, a
        # hyphen/count/scale tail (per 2nd
        # hundredth-rate, per 2nd hundredth
        # dozen, per 2nd hundredth thousand), a
        # count phrase after the denominator
        # (per 2nd half a dozen), a
        # fraction/percent-sign tail (per 2nd
        # hundredth/2, per 2nd hundredth%), a
        # double sign, a malformed group (per
        # 1,00th hundredth), a fraction ordinal
        # coefficient (per 1/2th hundredth), a
        # remainder after the divisor, the next
        # residual (per 1,000/2 hundred), and a
        # forged sentinel (stripped, never a
        # divisor).
        for lane, seed, norm in (
                ("lane-e", "seed-per 2nd hundredth",
                 "seed-per-2100"),
                ("lane-f",
                 "seed-480 per 0th hundredth",
                 "seed-480-per-100"),
                ("lane-g",
                 "seed-480 per zeroth hundredth",
                 "seed-480-per-100"),
                ("lane-h", "seed-480 per 2nd first",
                 "seed-240-1"),
                ("lane-i",
                 "seed-480 per second second",
                 "seed-240-2"),
                ("lane-j", "seed-480 per 0.02",
                 "seed-480-per-0-02"),
                ("lane-k",
                 "seed-480 per 2nd hundredth-rate",
                 "seed-480-per-2100-rate"),
                ("lane-l",
                 "seed-480 per 2nd hundredth dozen",
                 "seed-480-per-2100-12"),
                ("lane-m",
                 "seed-480 per 2nd hundredth "
                 "thousand",
                 "seed-480-per-2-100000"),
                ("lane-n",
                 "seed-480 per 2nd half a dozen",
                 "seed-480-per-2-6"),
                ("lane-o",
                 "seed-480 per 2nd hundredth/2",
                 "seed-48000"),
                ("lane-p",
                 "seed-480 per 2nd hundredth%",
                 "seed-2400000"),
                ("lane-q",
                 "seed-480 per minus -2nd "
                 "hundredth",
                 "seed-480-per-minus-2100"),
                ("lane-r",
                 "seed-480 per 1,00th hundredth",
                 "seed-480-per-1-00100"),
                ("lane-s",
                 "seed-480 per 1/2th hundredth",
                 "seed-480-per-0-5th-100"),
                ("lane-t",
                 "seed-480 per 1,000/2 hundred",
                 "seed-0-0096"),
                ("lane-u",
                 "seed-480 per 2nd hundredth and "
                 "one",
                 "seed-24000-and-1"),
                ("lane-v",
                 "seed-480 per \ue0011:50\ue001",
                 "seed-480-per-1-50")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 24000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 480 per 3rd hundredth")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 3rd hundredth")

class TestPerGroupedFractionCoefficient1614(
        unittest.TestCase):
    # 16:14: per plus a grouped fraction
    # coefficient (480 per 1,000/2 hundred =
    # 0.0096, 480 per 1,000/2 = 0.96, 480 per
    # minus 1,000/2 hundred = -0.0096) folds to
    # its exact quotient, signed or unsigned,
    # like the ungrouped form (480 per 1000/2
    # hundred) and the digit coefficient (480
    # per 500 hundred).
    FORMS = (
        ("480 per 1,000/2 hundred", "0.0096"),
        ("480 per 1,000/2", "0.96"),
        ("480 per 1,000/2 dozen", "0.08"),
        ("480 per 1,000/2 hundredth", "96"),
        ("480 per 1,000/2 halves", "1.92"),
        ("480 per minus 1,000/2 hundred",
         "-0.0096"),
        ("480 per -1,000/2 hundred", "-0.0096"),
        ("480 per plus 1,000/2 hundred",
         "0.0096"),
        ("480 per +1,000/2 hundred", "0.0096"),
        ("480 per 2,000/4 hundred", "0.0096"),
        ("480 per 1,000/2,000 hundred", "9.6"),
        ("480 per 1,000/2,000", "960"),
        ("480 per 1/1,000 hundred", "4800"),
        ("480 per 1/1,000", "480000"),
        ("480 per 1_000/2 hundred", "0.0096"),
        ("480 per 1'000/2 hundred", "0.0096"),
        ("480 per 1,000 / 2 hundred", "0.0096"),
        ("480 parts per 1,000/2 hundred",
         "0.0096"),
        ("four hundred eighty per 1,000/2 "
         "hundred", "0.0096"),
        ("480 per 1,000/2 hundred percent",
         "0.000096"),
        ("60% per 1,000/2 hundred", "0.000012"),
        ("480 per 1,000/2 hundred per pair",
         "0.0048"),
        ("480 per 1,000/2 hundred per "
         "1,000/2 hundred", "0.000000192"),
        ("480 per 1,000/2 hundred thousand",
         "0.0000096"),
        ("480-per-1,000/2-hundred", "0.0096"),
        ("480 per 1,000\u20442 hundred",
         "0.0096"),
    )

    def test_grouped_fraction_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.0096", "seed-0.0096",
                "struct-0.0096")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 1,000/2 hundred",
                    "struct-480 per 1,000/2 "
                    "hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1,000/2 hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.0096",
                 "prism-480 per 1,000/2 hundred"),
                ("prism-0.96",
                 "prism-480 per 1,000/2"),
                ("prism--0.0096",
                 "prism-480 per minus 1,000/2 "
                 "hundred"),
                ("prism--0.0096",
                 "prism-480 per -1,000/2 "
                 "hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.0096",
                 "margin > 480 per 1,000/2 "
                 "hundred"),
                ("margin > 0.96",
                 "margin > 480 per 1,000/2"),
                ("margin > -0.0096",
                 "margin > 480 per minus 1,000/2 "
                 "hundred"),
                ("margin > -0.0096",
                 "margin > 480 per -1,000/2 "
                 "hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.0096 and > 0.0096 are distinct
        # claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.0096")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1,000/2 hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0096", "falsifier one")
        h.record("box-0.0096", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 1,000/2 hundred",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1,000/2 hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.0096"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0096",
                 "phoenix-480 per 1,000/2 "
                 "hundred"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.0096", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 1,000/3 hundred",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-0144")
        # The sign symbol no longer mints a wrong
        # identity (480 per -1,000/2 hundred and
        # 480 per +1,000/2 hundred were both
        # seed-4-8, now -0.0096 resp. 0.0096 in
        # the fingerprint), and a coefficient
        # before an unclaimed phrase stays
        # piecewise, never a wrong quotient.
        out = b.claim(
            "lane-b",
            "seed-480 per -1,000/2 hundred",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-0-0096")
        # Lookalikes stay piecewise or
        # remainder-only, exactly as the
        # ungrouped form: a bare per 1,000/2
        # hundred, a zero numerator/denominator
        # (per 0,000/2 hundred, per 1,000/0
        # hundred), a malformed group (per 1,00/2
        # hundred, per 1,0000/2 hundred), a
        # literal per 50000, a hyphen/count tail
        # (per 1,000/2 hundred-rate, per 1,000/2
        # hundred dozen), a fraction/percent-sign
        # tail (per 1,000/2 hundred/2, per
        # 1,000/2 hundred%), a double sign, a
        # count phrase after the denominator (per
        # 1,000/2 half a dozen), a remainder
        # after the divisor, the next residuals
        # (per 1 000/2 hundred, per minus 1 000,
        # per 1,000.0/2 hundred, fixed 16:44),
        # and a forged
        # sentinel (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e",
                 "seed-per 1,000/2 hundred",
                 "seed-per-5"),
                ("lane-f",
                 "seed-480 per 0,000/2 hundred",
                 "seed-480-per-0"),
                ("lane-g",
                 "seed-480 per 1,000/0 hundred",
                 "seed-480-per-1000-0"),
                ("lane-h",
                 "seed-480 per 1,00/2 hundred",
                 "seed-480-per-1-0"),
                ("lane-i",
                 "seed-480 per 1,0000/2 hundred",
                 "seed-480-per-1-0"),
                ("lane-j", "seed-480 per 50000",
                 "seed-480-per-50000"),
                ("lane-k",
                 "seed-480 per 1,000/2 "
                 "hundred-rate",
                 "seed-480-per-5-rate"),
                ("lane-l",
                 "seed-480 per 1,000/2 hundred "
                 "dozen",
                 "seed-0-0008"),
                ("lane-m",
                 "seed-480 per 1,000/2 hundred/2",
                 "seed-0-0192"),
                ("lane-n",
                 "seed-480 per 1,000/2 hundred%",
                 "seed-0-96"),
                ("lane-o",
                 "seed-480 per minus -1,000/2 "
                 "hundred",
                 "seed-480-per-minus-5"),
                ("lane-p",
                 "seed-480 per 1,000/2 half a "
                 "dozen",
                 "seed-480-per-1000-12"),
                ("lane-q",
                 "seed-480 per 1,000/2 hundreds",
                 "seed-0-96-hundreds"),
                ("lane-r",
                 "seed-480 per 1,000/2 hundred "
                 "and one",
                 "seed-0-0096-and-1"),
                ("lane-s",
                 "seed-480 per 1 000/2 hundred",
                 "seed-0-0096"),
                ("lane-t",
                 "seed-480 per minus 1 000",
                 "seed-0-48"),
                ("lane-u",
                 "seed-480 per 1,000.0/2 hundred",
                 "seed-0-0096"),
                ("lane-v",
                 "seed-480 per "
                 "\ue00150000:1\ue001",
                 "seed-480-per-50000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.0096")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1,000/3 hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 1,000/3 hundred")


class TestPerDecimalFractionCoefficient1644(
        unittest.TestCase):
    # 16:44: per plus a decimal fraction
    # coefficient (480 per 1000.0/2 hundred =
    # 0.0096, 480 per 1,000.0/2 = 0.96, 480 per
    # minus 1000.0/2 hundred = -0.0096) folds to
    # its exact quotient, signed or unsigned,
    # like the plain decimal fraction divisor
    # (480 per 1000.0/2) and the grouped integer
    # coefficient (480 per 1,000/2 hundred).
    FORMS = (
        ("480 per 1000.0/2 hundred", "0.0096"),
        ("480 per 1,000.0/2 hundred", "0.0096"),
        ("480 per 1000/2.0 hundred", "0.0096"),
        ("480 per 1000.00/2.0 hundred", "0.0096"),
        ("480 per 1,000.0/2", "0.96"),
        ("480 per 1000.0/2 dozen", "0.08"),
        ("480 per 1000.0/2 hundredth", "96"),
        ("480 per 1000.0/2 halves", "1.92"),
        ("480 per minus 1000.0/2 hundred",
         "-0.0096"),
        ("480 per -1000.0/2 hundred", "-0.0096"),
        ("480 per plus 1000.0/2 hundred",
         "0.0096"),
        ("480 per +1000.0/2 hundred", "0.0096"),
        ("480 per 1.5/2 hundred", "6.4"),
        ("480 per .5/0.001 hundred", "0.0096"),
        ("480 per 1000.0/2000.0 hundred", "9.6"),
        ("480 per 1.0/1000.0 hundred", "4800"),
        ("480 per 1_000.0/2 hundred", "0.0096"),
        ("480 per 1'000.0/2 hundred", "0.0096"),
        ("480 per 1000.0 / 2 hundred", "0.0096"),
        ("480 parts per 1000.0/2 hundred",
         "0.0096"),
        ("four hundred eighty per 1000.0/2 "
         "hundred", "0.0096"),
        ("480 per 1000.0/2 hundred percent",
         "0.000096"),
        ("60% per 1000.0/2 hundred", "0.000012"),
        ("480 per 1000.0/2 hundred per pair",
         "0.0048"),
        ("480 per 1000.0/2 hundred per "
         "1000.0/2 hundred", "0.000000192"),
        ("480 per 1000.0/2 hundred thousand",
         "0.0000096"),
        ("480-per-1000.0/2-hundred", "0.0096"),
        ("480 per 1000.0⁄2 hundred",
         "0.0096"),
    )

    def test_decimal_fraction_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.0096", "seed-0.0096",
                "struct-0.0096")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 1000.0/2 hundred",
                    "struct-480 per 1000.0/2 "
                    "hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1000.0/2 hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.0096",
                 "prism-480 per 1000.0/2 hundred"),
                ("prism-0.96",
                 "prism-480 per 1,000.0/2"),
                ("prism--0.0096",
                 "prism-480 per minus 1000.0/2 "
                 "hundred"),
                ("prism--0.0096",
                 "prism-480 per -1000.0/2 "
                 "hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.0096",
                 "margin > 480 per 1000.0/2 "
                 "hundred"),
                ("margin > 0.96",
                 "margin > 480 per 1,000.0/2"),
                ("margin > -0.0096",
                 "margin > 480 per minus 1000.0/2 "
                 "hundred"),
                ("margin > -0.0096",
                 "margin > 480 per -1000.0/2 "
                 "hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.0096 and > 0.0096 are distinct
        # claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.0096")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1000.0/2 hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0096", "falsifier one")
        h.record("box-0.0096", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 1000.0/2 hundred",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1000.0/2 hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.0096"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0096",
                 "phoenix-480 per 1000.0/2 "
                 "hundred"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.0096", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 1000.0/3 hundred",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-0144")
        # The sign symbol no longer mints a wrong
        # identity (480 per -1000.0/2 hundred and
        # 480 per +1000.0/2 hundred were both
        # seed-4-8, now -0.0096 resp. 0.0096 in
        # the fingerprint), and a coefficient
        # before an unclaimed phrase stays
        # piecewise, never a wrong quotient.
        out = b.claim(
            "lane-b",
            "seed-480 per -1000.0/2 hundred",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-0-0096")
        # Lookalikes stay piecewise or
        # remainder-only, exactly as the integer
        # form: a bare per 1000.0/2 hundred, a
        # zero numerator/denominator (per 0.0/2
        # hundred, per 1000.0/0 hundred, per
        # 1000.0/0.0 hundred), a malformed group
        # (per 1,00.0/2 hundred, per 1,0000.0/2
        # hundred), a trailing dot (per 1000./2
        # hundred), a literal per 50000, a
        # hyphen/count tail (per 1000.0/2
        # hundred-rate, per 1000.0/2 hundred
        # dozen), a fraction/percent-sign tail
        # (per 1000.0/2 hundred/2, per 1000.0/2
        # hundred%), a double sign, a count
        # phrase after the denominator (per
        # 1000.0/2 half a dozen), a remainder
        # after the divisor, the next residuals
        # (per minus 1 000, per minus 1,000),
        # and a forged sentinel
        # (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e",
                 "seed-per 1000.0/2 hundred",
                 "seed-per-5"),
                ("lane-f",
                 "seed-480 per 0.0/2 hundred",
                 "seed-480-per-0"),
                ("lane-g",
                 "seed-480 per 1000.0/0 hundred",
                 "seed-480-per-1000-0"),
                ("lane-h",
                 "seed-480 per 1000.0/0.0 hundred",
                 "seed-480-per-1000-0"),
                ("lane-i",
                 "seed-480 per 1,00.0/2 hundred",
                 "seed-480-per-1-0"),
                ("lane-j",
                 "seed-480 per 1,0000.0/2 hundred",
                 "seed-480-per-1-0"),
                ("lane-k",
                 "seed-480 per 1000./2 hundred",
                 "seed-480-per-1000-200"),
                ("lane-l", "seed-480 per 50000",
                 "seed-480-per-50000"),
                ("lane-m",
                 "seed-480 per 1000.0/2 "
                 "hundred-rate",
                 "seed-480-per-5-rate"),
                ("lane-n",
                 "seed-480 per 1000.0/2 hundred "
                 "dozen",
                 "seed-0-0008"),
                ("lane-o",
                 "seed-480 per 1000.0/2 hundred/2",
                 "seed-0-0192"),
                ("lane-p",
                 "seed-480 per 1000.0/2 hundred%",
                 "seed-0-96"),
                ("lane-q",
                 "seed-480 per minus -1000.0/2 "
                 "hundred",
                 "seed-480-per-minus-5"),
                ("lane-r",
                 "seed-480 per 1000.0/2 half a "
                 "dozen",
                 "seed-480-per-1000-12"),
                ("lane-s",
                 "seed-480 per 1000.0/2 hundreds",
                 "seed-0-96-hundreds"),
                ("lane-t",
                 "seed-480 per 1000.0/2 hundred "
                 "and one",
                 "seed-0-0096-and-1"),
                ("lane-u",
                 "seed-480 per 1 000/2 hundred",
                 "seed-0-0096"),
                ("lane-v",
                 "seed-480 per minus 1 000",
                 "seed-0-48"),
                ("lane-w",
                 "seed-480 per minus 1,000",
                 "seed-0-48"),
                ("lane-x",
                 "seed-480 per 1,000 1/2 hundred",
                 "seed-0-0047976011994002995"),
                ("lane-y",
                 "seed-480 per "
                 "\ue00150000:1\ue001",
                 "seed-480-per-50000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.0096")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1000.0/3 hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 1000.0/3 hundred")



class TestPerSpaceGroupedFractionCoefficient1714(
        unittest.TestCase):
    # 17:14: per plus a space-grouped fraction
    # coefficient (480 per 1 000/2 hundred =
    # 0.0096, 480 per 1 000/2 = 0.96, 480 per
    # minus 1 000/2 hundred = -0.0096) folds to
    # its exact quotient, signed or unsigned,
    # like the standalone thousands-first
    # spelling (1 000/2 = 500) and the
    # comma-grouped coefficient (480 per
    # 1,000/2 hundred).
    FORMS = (
        ("480 per 1 000/2 hundred", "0.0096"),
        ("480 per 1 000.0/2 hundred", "0.0096"),
        ("480 per 1 000/2.0 hundred", "0.0096"),
        ("480 per 1 000/2", "0.96"),
        ("480 per 1 000/2 dozen", "0.08"),
        ("480 per 1 000/2 hundredth", "96"),
        ("480 per 1 000/2 halves", "1.92"),
        ("480 per 2/1 000 hundred", "2400"),
        ("480 per 1000/2 000 hundred", "9.6"),
        ("480 per 1 000/2 000", "960"),
        ("480 per 1 000 000/2 hundred",
         "0.0000096"),
        ("480 per 12 000/2 hundred", "0.0008"),
        ("480 per minus 1 000/2 hundred",
         "-0.0096"),
        ("480 per -1 000/2 hundred", "-0.0096"),
        ("480 per plus 1 000/2 hundred",
         "0.0096"),
        ("480 per +1 000/2 hundred", "0.0096"),
        ("480 per 1 000 / 2 hundred", "0.0096"),
        ("480 parts per 1 000/2 hundred",
         "0.0096"),
        ("four hundred eighty per 1 000/2 "
         "hundred", "0.0096"),
        ("480 per 1 000/2 hundred percent",
         "0.000096"),
        ("60% per 1 000/2 hundred", "0.000012"),
        ("480 per 1 000/2 hundred per pair",
         "0.0048"),
        ("480 per 1 000/2 hundred per "
         "1 000/2 hundred", "0.000000192"),
        ("480-per-1 000/2-hundred", "0.0096"),
        ("480 per 1 000\u20442 hundred",
         "0.0096"),
    )

    def test_space_grouped_fraction_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.0096", "seed-0.0096",
                "struct-0.0096")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 1 000/2 hundred",
                    "struct-480 per 1 000/2 "
                    "hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1 000/2 hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.0096",
                 "prism-480 per 1 000/2 hundred"),
                ("prism-0.96",
                 "prism-480 per 1 000/2"),
                ("prism--0.0096",
                 "prism-480 per minus 1 000/2 "
                 "hundred"),
                ("prism--0.0096",
                 "prism-480 per -1 000/2 "
                 "hundred")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.0096",
                 "margin > 480 per 1 000/2 "
                 "hundred"),
                ("margin > 0.96",
                 "margin > 480 per 1 000/2"),
                ("margin > -0.0096",
                 "margin > 480 per minus 1 000/2 "
                 "hundred"),
                ("margin > -0.0096",
                 "margin > 480 per -1 000/2 "
                 "hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.0096 and > 0.0096 are distinct
        # claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.0096")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1 000/2 hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0096", "falsifier one")
        h.record("box-0.0096", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 1 000/2 hundred",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1 000/2 hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.0096"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0096",
                 "phoenix-480 per 1 000/2 "
                 "hundred"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.0096", "struct")
        out = b.claim("lane-z",
                      "seed-480 per 1 000/3 hundred",
                      "struct")
        self.assertEqual(out["seed_family"],
                         "seed-0-0144")
        # An honest mixed coefficient still reads
        # as mixed (480 per 1 1/2 hundred = 3.2,
        # 480 per 1 00/2 hundred = 4.8), and the
        # sign no longer mints a wrong identity
        # (480 per -1 000/2 hundred and 480 per
        # +1 000/2 hundred were both seed-4-8,
        # now -0.0096 resp. 0.0096 in the
        # fingerprint).
        out = b.claim(
            "lane-b",
            "seed-480 per 1 1/2 hundred",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-3-2")
        # Lookalikes stay piecewise or
        # remainder-only, exactly as the comma
        # form: a bare per 1 000/2 hundred, a
        # zero numerator/denominator (per 0 000/2
        # hundred, per 1 000/0 hundred, per
        # 1 000/0 000 hundred), a literal per
        # 50000, a hyphen/count tail (per 1 000/2
        # hundred-rate, per 1 000/2 hundred
        # dozen), a fraction/percent-sign tail
        # (per 1 000/2 hundred/2, per 1 000/2
        # hundred%), a double sign, a count
        # phrase after the denominator (per
        # 1 000/2 half a dozen), a remainder
        # after the divisor, the next residuals
        # (per minus 1 000, per minus 1,000),
        # and a forged sentinel
        # (stripped, never a divisor).
        for lane, seed, norm in (
                ("lane-e",
                 "seed-per 1 000/2 hundred",
                 "seed-per-5"),
                ("lane-f",
                 "seed-480 per 0 000/2 hundred",
                 "seed-480-per-0"),
                ("lane-g",
                 "seed-480 per 1 000/0 hundred",
                 "seed-480-per-1000-0"),
                ("lane-h",
                 "seed-480 per 1 000/0 000 hundred",
                 "seed-480-per-1000-0"),  # 21:44
                ("lane-i",
                 "seed-480 per 1 00/2 hundred",
                 "seed-4-8"),
                ("lane-j",
                 "seed-480 per 1 0000/2 hundred",
                 "seed-4-8"),
                ("lane-k", "seed-480 per 50000",
                 "seed-480-per-50000"),
                ("lane-l",
                 "seed-480 per 1 000/2 "
                 "hundred-rate",
                 "seed-480-per-5-rate"),
                ("lane-m",
                 "seed-480 per 1 000/2 hundred "
                 "dozen",
                 "seed-0-0008"),
                ("lane-n",
                 "seed-480 per 1 000/2 hundred/2",
                 "seed-0-0192"),
                ("lane-o",
                 "seed-480 per 1 000/2 hundred%",
                 "seed-0-96"),
                ("lane-p",
                 "seed-480 per minus -1 000/2 "
                 "hundred",
                 "seed-480-per-minus-5"),
                ("lane-q",
                 "seed-480 per 1 000/2 half a "
                 "dozen",
                 "seed-480-per-1000-12"),
                ("lane-r",
                 "seed-480 per 1 000/2 hundreds",
                 "seed-0-96-hundreds"),
                ("lane-s",
                 "seed-480 per 1 000/2 hundred "
                 "and one",
                 "seed-0-0096-and-1"),
                ("lane-t",
                 "seed-480 per 1,000 1/2 hundred",
                 "seed-0-0047976011994002995"),
                ("lane-u",
                 "seed-480 per 1 000 1/2 hundred",
                 "seed-0-0047976011994002995"),
                ("lane-v",
                 "seed-480 per minus 1 000",
                 "seed-0-48"),
                ("lane-w",
                 "seed-480 per minus 1,000",
                 "seed-0-48"),
                ("lane-y",
                 "seed-480 per "
                 "\ue00150000:1\ue001",
                 "seed-480-per-50000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.0096")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1 000/3 hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 1 000/3 hundred")


class TestPerGroupedMixedCoefficient1744(
        unittest.TestCase):
    # 17:44: per plus a grouped mixed
    # coefficient (2001 per 1,000 1/2 thousand
    # = 0.002, 2001 per 1 000 1/2 thousand =
    # 0.002, 2001 per 1,000 1/2 = 2, 2001 per
    # minus 1,000 1/2 thousand = -0.002) folds
    # to its exact quotient, signed or
    # unsigned, like the standalone spelling
    # (1,000 1/2 = 1000.5) and the plain mixed
    # coefficient (480 per 1 1/2 hundred =
    # 3.2).
    FORMS = (
        ("2001 per 1,000 1/2 thousand", "0.002"),
        ("2001 per 1 000 1/2 thousand", "0.002"),
        ("2001 per 1_000 1/2 thousand", "0.002"),
        ("2001 per 1'000 1/2 thousand", "0.002"),
        ("2001 per 1,000 1/2", "2"),
        ("2001 per 1 000 1/2", "2"),
        ("2001 per 1,000 1/2 score", "0.1"),
        ("2001 per 1,000 1/2 pair", "1"),
        ("2001 per 1,000 1/2 hundredth", "200"),
        ("2001 per 1,000 1/2 halves", "4"),
        ("2000001 per 1,000,000 1/2 thousand",
         "0.002"),
        ("2000001 per 1 000 000 1/2 thousand",
         "0.002"),
        ("2001 per minus 1,000 1/2 thousand",
         "-0.002"),
        ("2001 per -1,000 1/2 thousand",
         "-0.002"),
        ("2001 per minus 1 000 1/2 thousand",
         "-0.002"),
        ("2001 per plus 1,000 1/2 thousand",
         "0.002"),
        ("2001 per +1,000 1/2 thousand",
         "0.002"),
        ("2001 per minus 1,000 1/2", "-2"),
        ("2001 per -1 000 1/2", "-2"),
        ("2001 per minus 1 000 1/2", "-2"),
        ("2001 per +1 000 1/2", "2"),
        ("2001 parts per 1,000 1/2 thousand",
         "0.002"),
        ("two thousand one per 1,000 1/2 "
         "thousand", "0.002"),
        ("2001 per 1,000 1/2 thousand percent",
         "0.00002"),
        ("2001 per 1,000 1/2 thousand per pair",
         "0.001"),
        ("2001 per 1,000 1\u20442 thousand",
         "0.002"),
        ("480 per 1,000 1/2 hundred",
         "0.0047976011994002995"),
        ("480 per 1 000 1/2 hundred",
         "0.0047976011994002995"),
    )

    def test_grouped_mixed_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-0.002", "seed-0.002",
                "struct-0.002")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-2001 per 1,000 1/2 "
                    "thousand",
                    "struct-2001 per 1,000 1/2 "
                    "thousand")
        with self.assertRaises(ValueError):
            b.claim("lane-2001 per 1 000 1/2 "
                    "thousand",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.002",
                 "prism-2001 per 1,000 1/2 "
                 "thousand"),
                ("prism-0.002",
                 "prism-2001 per 1 000 1/2 "
                 "thousand"),
                ("prism-2",
                 "prism-2001 per 1,000 1/2"),
                ("prism--0.002",
                 "prism-2001 per minus 1,000 "
                 "1/2 thousand"),
                ("prism--0.002",
                 "prism-2001 per -1,000 1/2 "
                 "thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.002",
                 "margin > 2001 per 1,000 1/2 "
                 "thousand"),
                ("margin > 0.002",
                 "margin > 2001 per 1 000 1/2 "
                 "thousand"),
                ("margin > 2",
                 "margin > 2001 per 1,000 1/2"),
                ("margin > -0.002",
                 "margin > 2001 per minus 1,000 "
                 "1/2 thousand"),
                ("margin > -0.002",
                 "margin > 2001 per -1,000 1/2 "
                 "thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.002 and > 0.002 are distinct
        # claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.002")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 2001 per 1,000 1/2 thousand")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.002", "falsifier one")
        h.record("box-0.002", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-2001 per 1,000 1/2 thousand",
                "falsifier one")
        self.assertEqual(
            h.record("box-2001 per 1 000 1/2 "
                     "thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.002"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.002",
                 "phoenix-2001 per 1,000 1/2 "
                 "thousand"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.002", "struct")
        out = b.claim("lane-z",
                      "seed-2001 per 1,000 1/3 "
                      "thousand",
                      "struct")
        self.assertEqual(
            out["seed_family"],
            "seed-0-002000333222259247")
        # An honest plain mixed coefficient
        # still reads as mixed (480 per 1 1/2
        # hundred = 3.2), and the sign no
        # longer mints a wrong identity (2001
        # per -1,000 1/2 thousand and 2001 per
        # +1,000 1/2 thousand were both
        # seed-2-001, now -0.002 resp. 0.002 in
        # the fingerprint).
        out = b.claim(
            "lane-b",
            "seed-480 per 1 1/2 hundred",
            "struct-b")
        self.assertEqual(out["seed_family"],
                         "seed-3-2")
        # Lookalikes stay piecewise or
        # remainder-only, exactly as the plain
        # mixed form: a bare per 1,000 1/2
        # thousand, a zero denominator (per
        # 1,000 1/0 thousand), a malformed
        # group (per 1,00 1/2 thousand, per
        # 1 00 1/2 thousand, per 1,0000 1/2
        # thousand), a decimal whole part (per
        # 1,000.0 1/2 thousand), a
        # hyphen-joined mixed form, a
        # plural/hyphen/count tail (per 1,000
        # 1/2 thousands, per 1,000 1/2
        # thousand-rate, per 1,000 1/2
        # thousand dozen), a
        # fraction/percent-sign tail (per 1,000
        # 1/2 thousand/2, per 1,000 1/2
        # thousand%), a double sign, a literal
        # per 1000500, a remainder after the
        # divisor, the next residuals (per
        # 1 1/2 000 hundred, per 1,000 1/2,000,
        # per minus 1 000, per minus 1,000),
        # and a forged sentinel (stripped,
        # never a divisor).
        for lane, seed, norm in (
                ("lane-e",
                 "seed-per 1,000 1/2 thousand",
                 "seed-per-1000-0005"),
                ("lane-f",
                 "seed-2001 per 1,000 1/0 "
                 "thousand",
                 "seed-2001-per-1000-1-0"),
                ("lane-g",
                 "seed-2001 per 1,00 1/2 "
                 "thousand",
                 "seed-2001-per-1-00-0-0005"),
                ("lane-h",
                 "seed-2001 per 1 00 1/2 "
                 "thousand",
                 "seed-2001-per-1-0-0005"),
                ("lane-i",
                 "seed-2001 per 1,0000 1/2 "
                 "thousand",
                 "seed-2001-per-1-0000-0-0005"),
                ("lane-j",
                 "seed-2001 per 1,000.0 1/2 "
                 "thousand",
                 "seed-2001-per-1000-0-0005"),
                ("lane-k",
                 "seed-2001-per-1,000-1/2-"
                 "thousand",
                 "seed-2001-per-1000-0-0005"),
                ("lane-l",
                 "seed-2001 per 1,000 1/2 "
                 "thousands",
                 "seed-2-thousands"),
                ("lane-m",
                 "seed-2001 per 1,000 1/2 "
                 "thousand-rate",
                 "seed-2001-per-1000-0005-rate"),
                ("lane-n",
                 "seed-2001 per 1,000 1/2 "
                 "thousand dozen",
                 "seed-0-00016666666666666666"),
                ("lane-o",
                 "seed-2001 per 1,000 1/2 "
                 "thousand/2",
                 "seed-0-004"),
                ("lane-p",
                 "seed-2001 per 1,000 1/2 "
                 "thousand%",
                 "seed-0-2"),
                ("lane-q",
                 "seed-2001 per minus -1,000 "
                 "1/2 thousand",
                 "seed-2001-per-minus-1000-0005"),
                ("lane-r",
                 "seed-2001 per -1 000 1/2 "
                 "thousand-rate",
                 "seed-2001-per-1000-0005-rate"),
                ("lane-s",
                 "seed-2001 per 1000500",
                 "seed-2001-per-1000500"),
                ("lane-t",
                 "seed-2001 per 1,000 1/2 "
                 "thousand and one",
                 "seed-0-002-and-1"),
                ("lane-u",
                 "seed-480 per 1 1/2 000 "
                 "hundred",
                 "seed-4-7976011994003"),
                ("lane-v",
                 "seed-2001 per 1,000 1/2,000",
                 "seed-2-0009989995005"),
                ("lane-w",
                 "seed-480 per minus 1 000",
                 "seed-0-48"),
                ("lane-x",
                 "seed-480 per minus 1,000",
                 "seed-0-48"),
                ("lane-y",
                 "seed-2001 per "
                 "\ue0011000500:1\ue001",
                 "seed-2001-per-1000500-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.002")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 2001 per 1,000 1/3 thousand")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 2001 per 1,000 1/3 thousand")


class TestPerSignedGroupedPlainDivisor1814(
        unittest.TestCase):
    # 18:14: per plus a signed thousands-
    # grouped plain divisor (480 per minus
    # 1,000 = -0.48, 480 per minus 1 000 =
    # -0.48, 480 per -1,000 = -0.48, 480 per
    # plus 1,000 = 0.48) folds to its exact
    # quotient, like the signed ungrouped
    # plain divisor (480 per minus 1000 =
    # -0.48); an unsigned plain divisor (480
    # per 1,000, like 480 per 1000) stays
    # piecewise by design.
    FORMS = (
        ("480 per minus 1,000", "-0.48"),
        ("480 per minus 1 000", "-0.48"),
        ("480 per minus 1_000", "-0.48"),
        ("480 per minus 1'000", "-0.48"),
        ("480 per -1,000", "-0.48"),
        ("480 per -1 000", "-0.48"),
        ("480 per plus 1,000", "0.48"),
        ("480 per plus 1 000", "0.48"),
        ("480 per +1,000", "0.48"),
        ("480 per +1 000", "0.48"),
        ("480 parts per minus 1,000", "-0.48"),
        ("four hundred eighty per minus 1,000",
         "-0.48"),
        ("480 per minus 1,000 percent",
         "-0.0048"),
        ("480 per minus 1,000 per pair", "-0.24"),
        ("480000 per minus 1,000,000", "-0.48"),
        ("480000 per minus 1 000 000", "-0.48"),
        ("480 per minus 1,000.0", "-0.48"),
        ("480 per minus 1 000.0", "-0.48"),
        ("480-per-minus-1,000", "-0.48"),
    )

    def test_signed_grouped_plain_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane--0.48", "seed--0.48",
                "struct--0.48")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per minus 1,000",
                    "struct-480 per minus 1,000")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per minus 1 000",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism--0.48",
                 "prism-480 per minus 1,000"),
                ("prism--0.48",
                 "prism-480 per minus 1 000"),
                ("prism--0.48",
                 "prism-480 per -1,000"),
                ("prism-0.48",
                 "prism-480 per plus 1,000"),
                ("prism-0.48",
                 "prism-480 per +1 000")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > -0.48",
                 "margin > 480 per minus 1,000"),
                ("margin > -0.48",
                 "margin > 480 per minus 1 000"),
                ("margin > -0.48",
                 "margin > 480 per -1,000"),
                ("margin > 0.48",
                 "margin > 480 per plus 1,000")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -0.48 and > 0.48 are distinct claims.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.48")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per plus 1,000")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box--0.48", "falsifier one")
        h.record("box--0.48", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per minus 1,000",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per minus 1 000",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box--0.48"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix--0.48",
                 "phoenix-480 per minus 1,000"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, an unsigned plain
        # divisor (piecewise by design, like per
        # 1000), a bare per minus 1,000 with no
        # numerator, a zero divisor, a malformed
        # group, a scale lookalike tail, a
        # plural/count/fraction/percent-sign
        # tail, a double sign, a remainder after
        # the divisor, the next residuals (per
        # 1 1/2 000 hundred, per 1,000 1/2,000),
        # and a forged sentinel (stripped, never
        # a divisor) stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed--0.48", "struct")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-480 per minus 2,000",
                 "seed-0-24"),
                ("lane-c",
                 "seed-480 per 1,000",
                 "seed-480-per-1000"),
                ("lane-d",
                 "seed-per minus 1,000",
                 "seed-per-minus-1000"),
                ("lane-e",
                 "seed-480 per minus 0,000",
                 "seed-480-per-minus-0"),
                ("lane-f",
                 "seed-480 per minus 1,00",
                 "seed-480-per-minus-1-00"),
                ("lane-g",
                 "seed-480 per minus 1 00",
                 "seed-480-0"),
                ("lane-h",
                 "seed-480 per minus 1,0000",
                 "seed-480-per-minus-1-0000"),
                ("lane-i",
                 "seed-480 per minus 1 0000",
                 "seed-480-per-minus-1-0"),
                ("lane-j",  # grouped scale, 21:44
                 "seed-480 per minus 1,000 "
                 "thousand-rate",
                 "seed-480-per-minus-1000000-"
                 "rate"),
                ("lane-k",
                 "seed-480 per minus 1 000 "
                 "thousand-rate",
                 "seed-480-per-minus-1000000-"
                 "rate"),
                ("lane-l",
                 "seed-480 per minus 1,000 "
                 "thousands",
                 "seed-0-48-thousands"),
                ("lane-m",
                 "seed-480 per minus 1,000 dozen",
                 "seed-0-04"),
                ("lane-n",
                 "seed-480 per minus 1,000/2",
                 "seed-0-96"),
                ("lane-o",
                 "seed-480 per minus 1,000%",
                 "seed-48"),
                ("lane-p",
                 "seed-480 per minus -1,000",
                 "seed-480-per-minus-1000"),
                ("lane-q",
                 "seed-480 per -1 000 "
                 "thousand-rate",
                 "seed-480-per-1000000-rate"),
                ("lane-r",
                 "seed-480 per minus 1,000 "
                 "and one",
                 "seed-0-48-and-1"),
                ("lane-s",
                 "seed-480 per 1 1/2 000 "
                 "hundred",
                 "seed-4-7976011994003"),
                ("lane-t",
                 "seed-2001 per 1,000 1/2,000",
                 "seed-2-0009989995005"),
                ("lane-u",
                 "seed-480 per minus "
                 "\ue0011000:1\ue001",
                 "seed-480-per-minus-1000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -0.48")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per minus 2,000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per minus 2,000")


class TestPerMixedGroupedDenominator1844(
        unittest.TestCase):
    # 18:44: per plus a mixed coefficient whose
    # fraction numerator and/or denominator is
    # thousands-grouped (480 per 1 1/2 000
    # hundred = 4.7976011994003, 480 per
    # 1 1,000/2,000 hundred = 3.2, 2001 per
    # 1,000 1/2,000 = 2.0009989995005) folds to
    # its exact quotient, like the standalone
    # spelling (1 1/2 000 = 1.0005) and the
    # decimal coefficient (480 per 1.0005
    # hundred).
    FORMS = (
        ("480 per 1 1/2 000 hundred",
         "4.7976011994003"),
        ("480 per 1 1/2,000 hundred",
         "4.7976011994003"),
        ("480 per 1 1/2_000 hundred",
         "4.7976011994003"),
        ("480 per 1 1/2'000 hundred",
         "4.7976011994003"),
        ("480 per minus 1 1/2 000 hundred",
         "-4.7976011994003"),
        ("480 per -1 1/2,000 hundred",
         "-4.7976011994003"),
        ("480 per plus 1 1/2 000 hundred",
         "4.7976011994003"),
        ("480 per 1 1,000/2,000 hundred", "3.2"),
        ("480 per 1 1 000/2 000 hundred", "3.2"),
        ("480 per 1 1,000/2,000", "320"),
        ("480 per minus 1 1,000/2,000", "-320"),
        ("480 per -1 1 000/2 000", "-320"),
        ("2001 per 1,000 1/2,000",
         "2.0009989995005"),
        ("2001 per 1 000 1/2 000",
         "2.0009989995005"),
        ("480 per 1 1/2 000", "479.76011994003"),
        ("480 per 1 1/2 000 hundred percent",
         "0.047976011994003"),
        ("480 parts per 1 1/2 000 hundred",
         "4.7976011994003"),
        ("four hundred eighty per 1 1,000/2,000 "
         "hundred", "3.2"),
    )

    def test_mixed_grouped_denominator_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-4.7976011994003",
                "seed-4.7976011994003",
                "struct-4.7976011994003")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-480 per 1 1/2 000 hundred",
                    "struct-480 per 1 1/2 000 "
                    "hundred")
        with self.assertRaises(ValueError):
            b.claim("lane-480 per 1 1/2,000 hundred",
                    "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-4.7976011994003",
                 "prism-480 per 1 1/2 000 hundred"),
                ("prism-4.7976011994003",
                 "prism-480 per 1 1/2,000 hundred"),
                ("prism--4.7976011994003",
                 "prism-480 per minus 1 1/2 000 "
                 "hundred"),
                ("prism-3.2",
                 "prism-480 per 1 1,000/2,000 "
                 "hundred"),
                ("prism--320",
                 "prism-480 per minus 1 1,000/2,000")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 4.7976011994003",
                 "margin > 480 per 1 1/2 000 "
                 "hundred"),
                ("margin > -4.7976011994003",
                 "margin > 480 per minus 1 1/2 000 "
                 "hundred"),
                ("margin > 3.2",
                 "margin > 480 per 1 1,000/2,000 "
                 "hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -4.7976... and > 4.7976... differ.
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > -4.7976011994003")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1 1/2 000 hundred")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-4.7976011994003",
                   "falsifier one")
        h.record("box-4.7976011994003", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 1 1/2 000 hundred",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1 1/2,000 hundred",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active("box-4.7976011994003"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-4.7976011994003",
                 "phoenix-480 per 1 1/2 000 hundred"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, a bare per 1 1/2 000
        # hundred with no numerator, a zero
        # denominator, a malformed group, a
        # hyphen/plural/count/fraction/percent
        # tail, a double sign, a remainder after
        # the divisor, the next residuals (a
        # fraction remainder, a second count
        # phrase as remainder), and a forged
        # sentinel stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-4.7976011994003",
                "struct")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-480 per 1 1/3 000 hundred",
                 "seed-4-798400533155615"),
                ("lane-c",  # grouped scale, 21:44
                 "seed-per 1 1/2 000 hundred",
                 "seed-per-1-000005"),
                ("lane-d",
                 "seed-480 per 1 1/0,000 hundred",
                 "seed-480-per-1-1-0"),  # 21:44
                ("lane-e",
                 "seed-480 per 1 1/2,00 hundred",
                 "seed-480-per-1-5-00-hundred"),
                ("lane-f",
                 "seed-480 per 1 1/2 00 hundred",
                 "seed-320-0"),
                ("lane-g",
                 "seed-480 per 1 1/2,0000 hundred",
                 "seed-480-per-1-5-0000-hundred"),
                ("lane-h",
                 "seed-480 per 1 1/2 0000 hundred",
                 "seed-480-per-1-5-0"),
                ("lane-i",
                 "seed-480 per 1 1/2 000 "
                 "hundred-rate",
                 "seed-480-per-1-000005-rate"),
                ("lane-j",
                 "seed-480 per 1 1/2 000 hundreds",
                 "seed-479-76011994003-hundreds"),
                ("lane-k",
                 "seed-480 per 1 1/2 000 "
                 "hundred dozen",
                 "seed-0-39980009995002497"),
                ("lane-l",
                 "seed-480 per 1 1/2 000 hundred/2",
                 "seed-9-5952023988006"),
                ("lane-m",
                 "seed-480 per 1 1/2 000 hundred%",
                 "seed-479-76011994003"),
                ("lane-n",
                 "seed-480 per minus -1 1/2 000 "
                 "hundred",
                 "seed-480-per-minus-1-000005"),
                ("lane-o",
                 "seed-480 per 1 1/2 000 hundred "
                 "and one",
                 "seed-4-7976011994003-and-1"),
                ("lane-p",
                 "seed-a dozen and a half",
                 "seed-12-and-0-5"),
                ("lane-q",
                 "seed-four score and seven dozen",
                 "seed-164"),  # second count, 19:14
                ("lane-r",
                 "seed-480 per "
                 "\ue0011000:1\ue001",
                 "seed-480-per-1000-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 4.7976011994003")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 480 per 1 1/3 000 hundred")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 480 per 1 1/3 000 hundred")


class TestSecondCountRemainder1914(
        unittest.TestCase):
    # 19:14: a second count phrase as remainder
    # (four score and seven dozen = 164, four score
    # and a dozen = 92, four score and 7 dozen =
    # 164) folds to its exact sum, like each phrase
    # alone (four score = 80, seven dozen = 84) and
    # a cardinal remainder (four score and seven =
    # 87). A fraction remainder (a dozen and a half
    # -- 12.5 or 18, no one exact reading) stays
    # piecewise.
    FORMS = (
        ("four score and seven dozen", "164"),
        ("four score and a dozen", "92"),
        ("four score and 7 dozen", "164"),
        ("minus four score and seven dozen", "-164"),
        ("plus four score and seven dozen", "164"),
        ("four score and half a dozen", "86"),
        ("two dozen and six dozen", "96"),
        ("a dozen and two dozen", "36"),
        ("four score and dozen", "92"),
        ("four score and a baker's dozen", "93"),
        ("four score and a gross", "224"),
        ("four score and a century", "180"),
        ("four score and a pair", "82"),
        ("four score and one and a half dozen",
         "98"),
        ("four score and seven and a half dozen",
         "170"),
        ("four score and seven dozen dozen", "1088"),
        ("four score and seven dozen and one", "165"),
        ("four score and seven dozen and a dozen",
         "176"),
        ("four score and 1.5 dozen", "98"),
        ("four score and .5 dozen", "86"),
        ("four score and 1/2 dozen", "86"),
        ("four score and 1 1/2 dozen", "98"),
        ("four score and 1 and a half dozen", "98"),
        ("four score and seven dozen percent",
         "1.64"),
        ("four score and seven dozen per pair", "82"),
        ("4 score and seven dozen", "164"),
        ("four score and seven-dozen", "164"),
    )

    def test_second_count_remainder_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-164", "seed-164", "struct-164")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-four score and seven dozen",
                    "struct-four score and seven "
                    "dozen")
        # lane-92 is the a-dozen lane spelling.
        b2 = BasinRegistry()
        b2.claim("lane-92", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-four score and a dozen",
                     "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-164",
                 "prism-four score and seven dozen"),
                ("prism-92",
                 "prism-four score and a dozen"),
                ("prism-164",
                 "prism-four score and 7 dozen"),
                ("prism--164",
                 "prism-minus four score and seven "
                 "dozen"),
                ("prism-86",
                 "prism-four score and half a "
                 "dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 164",
                 "margin > four score and seven "
                 "dozen"),
                ("margin > -164",
                 "margin > minus four score and "
                 "seven dozen"),
                ("margin > 92",
                 "margin > four score and a "
                 "dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -164 and > 164 differ.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -164")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > four score and seven dozen")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-164", "falsifier one")
        h.record("box-164", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-four score and seven dozen",
                "falsifier one")
        self.assertEqual(
            h.record("box-four score and 7 dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-164"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-164",
                 "phoenix-four score and seven "
                 "dozen"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, a comma list, plural /
        # lookalike / hyphen tails, a fraction
        # remainder (no one exact reading), a sign
        # inside the remainder, a double sign, a bare
        # per, a percent-sign / fraction tail (the
        # exact quotient/value, distinct), a grouped
        # digit coefficient, a scale tail, and the
        # next residual (a thousands-grouped digit
        # remainder) stay
        # distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-164", "struct")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-four score and eight dozen",
                 "seed-176"),
                ("lane-c",
                 "seed-four score, and seven dozen",
                 "seed-80-and-84"),
                ("lane-d",
                 "seed-four score and seven dozens",
                 "seed-87-dozens"),
                ("lane-e",
                 "seed-four score and seven "
                 "dozenish",
                 "seed-87-dozenish"),
                ("lane-f",
                 "seed-four score and seven "
                 "dozen-rate",
                 "seed-164-rate"),
                ("lane-g",
                 "seed-four score and seven dozen "
                 "and a half",
                 "seed-164-and-0-5"),
                ("lane-h",
                 "seed-a dozen and a half",
                 "seed-12-and-0-5"),
                ("lane-i",
                 "seed-four score and minus seven "
                 "dozen",
                 "seed-80-and-84"),
                ("lane-j",
                 "seed-minus minus four score and "
                 "seven dozen",
                 "seed-minus-164"),
                ("lane-k",
                 "seed-per four score and seven "
                 "dozen",
                 "seed-per-164"),
                ("lane-l",
                 "seed-four score and seven dozen%",
                 "seed-1-64"),
                ("lane-m",
                 "seed-four score and seven "
                 "dozen/2",
                 "seed-82"),
                ("lane-n",  # grouped coeff, 21:14
                 "seed-four score and 1,000 dozen",
                 "seed-12080"),
                ("lane-o",
                 "seed-four score and seven dozen "
                 "hundred",
                 "seed-80-and-8400"),
                ("lane-p",
                 "seed-four score and 7/2",
                 "seed-83-5"),  # digit fraction, 19:44
                ("lane-q",
                 "seed-a dozen and 1,000",
                 "seed-1012")):  # grouped, 20:14
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 164")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > four score and eight dozen")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > four score and eight dozen")



class TestDigitFractionRemainder1944(
        unittest.TestCase):
    # 19:44: a digit fraction remainder (four
    # score and 7/2 = 83.5, a dozen and 7/2 =
    # 15.5) folds to its exact sum, like 7/2
    # alone (3.5), a digit remainder (four
    # score and 7 = 87), and a decimal
    # remainder (four score and 7.5 = 87.5). A
    # fraction remainder (a dozen and a half
    # -- 12.5 or 18, no one exact reading)
    # stays piecewise.
    FORMS = (
        ("four score and 7/2", "83.5"),
        ("a dozen and 7/2", "15.5"),
        ("two dozen and 3/2", "25.5"),
        ("four score and 1/2", "80.5"),
        ("minus four score and 7/2", "-83.5"),
        ("plus four score and 7/2", "83.5"),
        ("4 score and 7/2", "83.5"),
        ("four-score-and-7/2", "83.5"),
        ("four score and 10/4", "82.5"),
        ("four score and 0/2", "80"),
        ("four score and 07/02", "83.5"),
        ("four score and 7\u20442", "83.5"),
        ("four score and 7\u00f72", "83.5"),
        ("seven dozen and 7/2", "87.5"),
        ("four score and seven dozen and 7/2",
         "167.5"),
        ("four score and 7/2 percent", "0.835"),
        ("four score and 7/2 permille", "0.0835"),
        ("four score and 7/2 per pair", "41.75"),
        ("four score and 7/2 dozen", "122"),
    )

    def test_digit_fraction_remainder_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-83.5", "seed-83.5",
                "struct-83.5")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-four score and 7/2",
                    "struct-four score and 7/2")
        # lane-15.5 is the a-dozen lane spelling.
        b2 = BasinRegistry()
        b2.claim("lane-15.5", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-a dozen and 7/2",
                     "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-83.5",
                 "prism-four score and 7/2"),
                ("prism-15.5",
                 "prism-a dozen and 7/2"),
                ("prism-25.5",
                 "prism-two dozen and 3/2"),
                ("prism--83.5",
                 "prism-minus four score and 7/2"),
                ("prism-80.5",
                 "prism-four score and 1/2")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 83.5",
                 "margin > four score and 7/2"),
                ("margin > -83.5",
                 "margin > minus four score and "
                 "7/2"),
                ("margin > 15.5",
                 "margin > a dozen and 7/2")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -83.5 and > 83.5 differ.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -83.5")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > four score and 7/2")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-83.5", "falsifier one")
        h.record("box-83.5", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-four score and 7/2",
                "falsifier one")
        self.assertEqual(
            h.record("box-four score and 7/2",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-83.5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-83.5",
                 "phoenix-four score and 7/2"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, a comma list, the
        # spaced-slash division reading, ordinal/
        # plural tails, a zero denominator, a
        # second slash, a decimal numerator or
        # denominator, a sign inside the
        # remainder, a double sign, a bare per, a
        # percent-sign tail (the exact value,
        # distinct), scale/denominator/point
        # tails, and a fraction remainder (no
        # one exact reading) stay distinct; the
        # thousands-grouped digit remainder now
        # folds to its sum (20:14).
        b = BasinRegistry()
        b.claim("lane-a", "seed-83.5", "struct")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-four score and 9/2",
                 "seed-84-5"),
                ("lane-c",
                 "seed-four score, and 7/2",
                 "seed-80-and-3-5"),
                ("lane-d",
                 "seed-four score and 7 /2",
                 "seed-43-5"),
                ("lane-e",
                 "seed-four score and 7/2th",
                 "seed-80-and-3-5th"),
                ("lane-f",
                 "seed-four score and 7/2s",
                 "seed-80-and-3-5s"),
                ("lane-g",
                 "seed-four score and 7/0",
                 "seed-80-and-7-0"),
                ("lane-h",
                 "seed-four score and 7/2/2",
                 "seed-80-and-7-2-2"),
                ("lane-i",
                 "seed-four score and 7/2.5",
                 "seed-80-and-2-8"),
                ("lane-j",
                 "seed-four score and 7.5/2",
                 "seed-80-and-3-75"),
                ("lane-k",
                 "seed-four score and minus 7/2",
                 "seed-80-and-minus-3-5"),
                ("lane-l",
                 "seed-minus minus four score "
                 "and 7/2",
                 "seed-minus-83-5"),
                ("lane-m",
                 "seed-per four score and 7/2",
                 "seed-per-83-5"),
                ("lane-n",
                 "seed-four score and 7/2%",
                 "seed-0-835"),
                ("lane-o",
                 "seed-four score and 7/2 "
                 "hundred",
                 "seed-80-and-0-035"),
                ("lane-p",
                 "seed-four score and 7/2 "
                 "thousand",
                 "seed-80-and-0-0035"),
                ("lane-q",
                 "seed-four score and 7/2 "
                 "quarters",
                 "seed-80-and-14"),
                ("lane-r",
                 "seed-four score and 7/2 "
                 "point five",
                 "seed-80-and-3-5-point-5"),
                ("lane-s",
                 "seed-a dozen and a half",
                 "seed-12-and-0-5"),
                ("lane-t",
                 "seed-a dozen and 1,000",
                 "seed-1012")):  # grouped, 20:14
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 83.5")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > four score and 9/2")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > four score and 9/2")


class TestThousandsGroupedDigitRemainder2014(
        unittest.TestCase):
    # 20:14: a tight thousands-grouped digit
    # remainder (a dozen and 1,000 = 1012, four
    # score and 1,000 = 1080) folds to its exact
    # sum, like 1,000 alone (1000) and a plain
    # digit remainder (a dozen and 1000 = 1012).
    # A space-grouped remainder keeps the
    # grouping-of-the-sum reading (a dozen and
    # 1 000 = 13000); a grouped digit
    # coefficient (and 1,000 dozen) and a
    # fraction remainder stay piecewise.
    FORMS = (
        ("a dozen and 1,000", "1012"),
        ("four score and 1,000", "1080"),
        ("two dozen and 1,000", "1024"),
        ("a dozen and 1,000.5", "1012.5"),
        ("plus a dozen and 1,000", "1012"),
        ("a dozen and 1_000", "1012"),
        ("a dozen and 1'000", "1012"),
        ("a dozen and 1,000,000", "1000012"),
        ("a-dozen-and-1,000", "1012"),
        ("1 dozen and 1,000", "1012"),
        ("a dozen and 01,000", "1012"),
        ("a dozen and 0,000", "12"),
        ("a dozen and 1,000_000", "1000012"),
        ("a dozen and 12,345", "12357"),
        ("a dozen and 1,000 and a half", "1012.5"),
        ("a dozen and 1,000 percent", "10.12"),
        ("a dozen and 1,000 per pair", "506"),
        ("seven dozen and 1,000", "1084"),
    )

    def test_grouped_digit_remainder_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-1012", "seed-1012",
                "struct-1012")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-a dozen and 1,000",
                    "struct-a dozen and 1,000")
        b2 = BasinRegistry()
        b2.claim("lane-1080", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-four score and 1,000",
                     "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1012",
                 "prism-a dozen and 1,000"),
                ("prism-1080",
                 "prism-four score and 1,000"),
                ("prism-1024",
                 "prism-two dozen and 1,000"),
                ("prism--1012",
                 "prism-minus a dozen and 1,000"),
                ("prism-1012.5",
                 "prism-a dozen and 1,000.5")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1012",
                 "margin > a dozen and 1,000"),
                ("margin > -1012",
                 "margin > minus a dozen and "
                 "1,000"),
                ("margin > 1080",
                 "margin > four score and 1,000")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # The fingerprint keeps the unary minus:
        # > -1012 and > 1012 differ.
        h = HypothesisRegistry()
        h.register("chaos", "margin > -1012")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > a dozen and 1,000")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1012", "falsifier one")
        h.record("box-1012", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-a dozen and 1,000",
                "falsifier one")
        self.assertEqual(
            h.record("box-a dozen and 1,000",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1012"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-1012",
                 "phoenix-a dozen and 1,000"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, a comma list,
        # malformed groups (incl. space), a curly
        # apostrophe, ordinal/plural tails, a
        # slash tail, a dotted tail, a sign
        # inside the remainder, a double sign, a
        # bare per, a percent-sign tail (the
        # exact value, distinct), scale/
        # denominator/point tails, a grouped
        # digit coefficient, and a fraction
        # remainder (no one exact reading) stay
        # distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1012", "struct")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-a dozen and 2,000",
                 "seed-2012"),
                ("lane-c",
                 "seed-a dozen, and 1,000",
                 "seed-12-and-1000"),
                ("lane-d",
                 "seed-a dozen and 1 00",
                 "seed-13-0"),
                ("lane-e",
                 "seed-a dozen and 1,00",
                 "seed-12-and-1-00"),
                ("lane-f",
                 "seed-a dozen and 1,0000",
                 "seed-12-and-1-0000"),
                ("lane-g",
                 "seed-a dozen and 1\u2019000",
                 "seed-13-0"),
                ("lane-h",
                 "seed-a dozen and 1,000th",
                 "seed-12-and-1000"),
                ("lane-i",
                 "seed-a dozen and 1,000s",
                 "seed-12-and-1000s"),
                ("lane-j",
                 "seed-a dozen and 1,000/2",
                 "seed-12-and-500"),
                ("lane-k",
                 "seed-a dozen and 1,000.5.5",
                 "seed-12-and-1000-5-5"),
                ("lane-l",
                 "seed-a dozen and minus 1,000",
                 "seed-12-and-minus-1000"),
                ("lane-m",
                 "seed-minus minus a dozen and "
                 "1,000",
                 "seed-minus-1012"),
                ("lane-n",
                 "seed-per a dozen and 1,000",
                 "seed-per-1012"),
                ("lane-o",
                 "seed-a dozen and 1,000%",
                 "seed-10-12"),
                ("lane-p",  # grouped scale, 21:44
                 "seed-a dozen and 1,000 hundred",
                 "seed-12-and-100000"),
                ("lane-q",
                 "seed-a dozen and 1,000 "
                 "thousand",
                 "seed-12-and-1000000"),
                ("lane-r",  # grouped numerator, 21:14
                 "seed-a dozen and 1,000 "
                 "quarters",
                 "seed-12-and-250"),
                ("lane-s",
                 "seed-a dozen and 1,000 point "
                 "five",
                 "seed-12-and-1000-point-5"),
                ("lane-t",  # grouped coeff, 21:14
                 "seed-a dozen and 1,000 dozen",
                 "seed-12012"),
                ("lane-u",
                 "seed-a dozen and a half",
                 "seed-12-and-0-5")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1012")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > a dozen and 2,000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > a dozen and 2,000")


class TestSpaceGroupedDigitRemainder2044(
        unittest.TestCase):
    # 20:44: a space-grouped digit remainder
    # (a dozen and 1 000 = 1012, four score
    # and 1 000 = 1080) folds to its exact
    # sum, like 1 000 alone (1000), a plain
    # digit remainder (a dozen and 1000 =
    # 1012), and the tight grouped remainder
    # (a dozen and 1,000 = 1012). Before, the
    # plain remainder claimed only the head
    # group (a dozen and 1 = 13) and the
    # space-grouping pass grouped that sum
    # (13 000 = 13000). A grouped digit
    # coefficient (and 1 000 dozen) and a
    # fraction remainder stay piecewise.
    FORMS = (
        ("a dozen and 1 000", "1012"),
        ("four score and 1 000", "1080"),
        ("two dozen and 1 000", "1024"),
        ("a dozen and 1 000.5", "1012.5"),
        ("plus a dozen and 1 000", "1012"),
        ("a dozen and 1 000 000", "1000012"),
        ("a-dozen-and-1 000", "1012"),
        ("1 dozen and 1 000", "1012"),
        ("a dozen and 01 000", "1012"),
        ("a dozen and 0 000", "12"),
        ("a dozen and 1 000,000", "1000012"),
        ("a dozen and 1,000 000", "1000012"),
        ("a dozen and 12 345", "12357"),
        ("a dozen and 1 000 and a half",
         "1012.5"),
        ("a dozen and 1 000 percent", "10.12"),
        ("a dozen and 1 000 per pair", "506"),
        ("seven dozen and 1 000", "1084"),
    )

    def test_space_grouped_remainder_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-1012", "seed-1012",
                "struct-1012")
        with self.assertRaises(ValueError):
            b.claim("lane-z",
                    "seed-a dozen and 1 000",
                    "struct-a dozen and 1 000")
        b2 = BasinRegistry()
        b2.claim("lane-1080", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-four score and 1 000",
                     "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1012",
                 "prism-a dozen and 1 000"),
                ("prism-1080",
                 "prism-four score and 1 000"),
                ("prism-1024",
                 "prism-two dozen and 1 000"),
                ("prism--1012",
                 "prism-minus a dozen and 1 000"),
                ("prism-1012.5",
                 "prism-a dozen and 1 000.5")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1012",
                 "margin > a dozen and 1 000"),
                ("margin > -1012",
                 "margin > minus a dozen and "
                 "1 000"),
                ("margin > 1080",
                 "margin > four score and 1 000")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -1012")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > a dozen and 1 000")
        self.assertEqual(out["version"], 2)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1012", "falsifier one")
        h.record("box-1012", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-a dozen and 1 000",
                "falsifier one")
        self.assertEqual(
            h.record("box-a dozen and 1 000",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1012"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-1012",
                 "phoenix-a dozen and 1 000"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, a comma list,
        # malformed space groups, a double
        # space, an over-long head group,
        # ordinal/plural tails, a slash tail,
        # a dotted tail, a sign inside the
        # remainder, a double sign, a bare
        # per, a percent-sign tail (the exact
        # value, distinct), scale/denominator/
        # point tails, a grouped digit
        # coefficient, and a fraction
        # remainder (no one exact reading)
        # stay distinct; a standalone space
        # group still folds as itself.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1012", "struct")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-a dozen and 2 000",
                 "seed-2012"),
                ("lane-c",
                 "seed-a dozen, and 1 000",
                 "seed-12-and-1000"),
                ("lane-d",
                 "seed-a dozen and 1 00",
                 "seed-13-0"),
                ("lane-e",
                 "seed-a dozen and 1 0000",
                 "seed-12-and-1-0"),
                ("lane-f",
                 "seed-a dozen and 1  000",
                 "seed-13-0"),
                ("lane-g",
                 "seed-a dozen and 1000 000",
                 "seed-1012-0"),
                ("lane-h",
                 "seed-a dozen and 1 000th",
                 "seed-12-and-1000"),
                ("lane-i",
                 "seed-a dozen and 1 000s",
                 "seed-12-and-1000s"),
                ("lane-j",
                 "seed-a dozen and 1 000/2",
                 "seed-12-and-500"),
                ("lane-k",
                 "seed-a dozen and 1 000.5.5",
                 "seed-12-and-1000-5-5"),
                ("lane-l",
                 "seed-a dozen and minus 1 000",
                 "seed-12-and-minus-1000"),
                ("lane-m",
                 "seed-minus minus a dozen and "
                 "1 000",
                 "seed-minus-1012"),
                ("lane-n",
                 "seed-per a dozen and 1 000",
                 "seed-per-1012"),
                ("lane-o",
                 "seed-a dozen and 1 000%",
                 "seed-10-12"),
                ("lane-p",  # grouped scale, 21:44
                 "seed-a dozen and 1 000 hundred",
                 "seed-12-and-100000"),
                ("lane-q",
                 "seed-a dozen and 1 000 "
                 "thousand",
                 "seed-12-and-1000000"),
                ("lane-r",  # grouped numerator, 21:14
                 "seed-a dozen and 1 000 "
                 "quarters",
                 "seed-12-and-250"),
                ("lane-s",
                 "seed-a dozen and 1 000 point "
                 "five",
                 "seed-12-and-1000-point-5"),
                ("lane-t",  # grouped coeff, 21:14
                 "seed-a dozen and 1 000 dozen",
                 "seed-12012"),
                ("lane-u",
                 "seed-a dozen and a half",
                 "seed-12-and-0-5"),
                ("lane-v",
                 "seed-13 000",
                 "seed-13000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1012")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > a dozen and 2 000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > a dozen and 2 000")



class TestGroupedDigitCoefficient2114(
        unittest.TestCase):
    # 21:14: a grouped digit coefficient before a
    # count unit (1,000 dozen / 1 000 dozen =
    # 12000, a dozen and 1,000 dozen = 12012)
    # folds to its exact product/sum, like 1000
    # dozen (12000), a plain digit coefficient
    # remainder (a dozen and 1000 dozen =
    # 12012), and the grouped remainder (a dozen
    # and 1,000 = 1012). Before, it folded
    # piecewise (seed-1000-12 / seed-1-0 /
    # seed-12-and-1000-12). A grouped digit
    # numerator / mixed whole part folds whole
    # too (1,000 quarters = 250, 1,000 and a
    # half dozen = 12006). A fraction remainder
    # stays piecewise; a grouped digit scale
    # coefficient folds at 21:44.
    FORMS = (
        ("1,000 dozen", "12000"),
        ("1 000 dozen", "12000"),
        ("1_000 dozen", "12000"),
        ("1'000 dozen", "12000"),
        ("01,000 dozen", "12000"),
        ("0,000 dozen", "0"),
        ("1,000.5 dozen", "12006"),
        ("1 000.5 dozen", "12006"),
        ("12,345 dozen", "148140"),
        ("1,000,000 dozen", "12000000"),
        ("1 000 000 dozen", "12000000"),
        ("1,000 000 dozen", "12000000"),
        ("1,000 dozen dozen", "144000"),
        ("1,000 score", "20000"),
        ("1,000 pair", "2000"),
        ("1,000 great gross", "1728000"),
        ("1,000 baker's dozen", "13000"),
        ("1,000 dozen and one", "12001"),
        ("1,000 dozen and 1,000", "13000"),
        ("1,000 and a half dozen", "12006"),
        ("1,000 quarters", "250"),
        ("1,000 dozen percent", "120"),
        ("1,000 dozen per pair", "6000"),
        ("a dozen and 1,000 dozen", "12012"),
        ("a dozen and 1 000 dozen", "12012"),
        ("four score and 1 000 dozen", "12080"),
        ("a dozen and 1,000.5 dozen", "12018"),
        ("minus a dozen and 1,000 dozen",
         "-12012"),
        ("1,000 dozen and 1,000 dozen", "24000"),
    )

    def test_grouped_coefficient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-12000", "seed-12000",
                "struct-12000")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-1,000 dozen",
                    "struct-1,000 dozen")
        b2 = BasinRegistry()
        b2.claim("lane-12012", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-a dozen and 1,000 dozen",
                "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-12000",
                 "prism-1,000 dozen"),
                ("prism-12000",
                 "prism-1 000 dozen"),
                ("prism-12012",
                 "prism-a dozen and 1,000 dozen"),
                ("prism-12080",
                 "prism-four score and 1 000 "
                 "dozen"),
                ("prism-12006",
                 "prism-1,000.5 dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 12000",
                 "margin > 1,000 dozen"),
                ("margin > 12012",
                 "margin > a dozen and 1,000 "
                 "dozen"),
                ("margin > -12012",
                 "margin > minus a dozen and "
                 "1,000 dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -12012")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > a dozen and "
            "1,000 dozen")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > a dozen and 1,000 dozen")

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-12000", "falsifier one")
        h.record("box-12000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1,000 dozen",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1,000 dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-12000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-12000",
                        "phoenix-1 000 dozen"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, malformed groups, a
        # double space, an over-long head group,
        # plural/joined-unit lookalikes, a dotted
        # tail, a double sign, a bare per, a
        # percent-sign tail (the exact value,
        # distinct), denominator/point tails, a
        # comma list, a sign inside the remainder,
        # and a fraction remainder (no one exact
        # reading) stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-12000", "struct")
        for lane, seed, norm in (
                ("lane-b", "seed-2,000 dozen",
                 "seed-24000"),
                ("lane-c", "seed-1,00 dozen",
                 "seed-1-00-12"),
                ("lane-d", "seed-1,0000 dozen",
                 "seed-1-0000-12"),
                ("lane-e", "seed-1 00 dozen",
                 "seed-1-0"),
                ("lane-f", "seed-1  000 dozen",
                 "seed-1-0"),
                ("lane-g", "seed-1000 000 dozen",
                 "seed-1000-0"),
                ("lane-h", "seed-1,000 dozens",
                 "seed-1000-dozens"),
                ("lane-i", "seed-1,000 dozenx",
                 "seed-1000-dozenx"),
                ("lane-j", "seed-1,000.5.5 dozen",
                 "seed-1000-5-5-12"),
                ("lane-k",
                 "seed-minus minus 1,000 dozen",
                 "seed-minus-minus-12000"),
                ("lane-l", "seed-per 1,000 dozen",
                 "seed-per-12000"),
                ("lane-m", "seed-1,000 dozen%",
                 "seed-120"),
                ("lane-n",  # grouped scale, 21:44
                 "seed-1,000 thousand",
                 "seed-1000000"),
                ("lane-o",
                 "seed-1,000 dozen quarters",
                 "seed-12000-quarters"),
                ("lane-p",
                 "seed-1,000 dozen point five",
                 "seed-12000-point-5"),
                ("lane-q",
                 "seed-a dozen, and 1,000 dozen",
                 "seed-12-and-12000"),
                ("lane-r",
                 "seed-a dozen and minus 1,000 "
                 "dozen",
                 "seed-12-and-minus-12000"),
                ("lane-s", "seed-a dozen and a half",
                 "seed-12-and-0-5")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 12000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 2,000 dozen")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 2,000 dozen")


class TestGroupedDigitScaleCoefficient2144(
        unittest.TestCase):
    # 21:44: a grouped digit scale coefficient
    # (1,000 thousand / 1 000 thousand =
    # 1000000, 1,000.5 thousand = 1000500) folds
    # to its exact product, like 1000 thousand
    # (1000000). Before, it folded piecewise
    # (seed-1000-thousand / seed-1-0 /
    # seed-1000-5-thousand). Composing scale
    # words fold through the plain pass (1,000
    # hundred thousand = 100000000), and the
    # product flows through the numeric passes
    # (1,000 thousand percent = 10000, per pair
    # = 500000, 1/1,000 thousand = 0.000001).
    # A fraction remainder and a grouped ordinal
    # coefficient (1,000th thousand) stay
    # piecewise.
    FORMS = (
        ("1,000 thousand", "1000000"),
        ("1 000 thousand", "1000000"),
        ("1_000 thousand", "1000000"),
        ("1'000 thousand", "1000000"),
        ("01,000 thousand", "1000000"),
        ("0,000 thousand", "0"),
        ("1,000.5 thousand", "1000500"),
        ("1 000.5 thousand", "1000500"),
        ("12,345 thousand", "12345000"),
        ("1,000,000 thousand", "1000000000"),
        ("1 000 000 thousand", "1000000000"),
        ("1,000 000 thousand", "1000000000"),
        ("1,000 hundred", "100000"),
        ("1,000 hundred thousand", "100000000"),
        ("1,000 thousand thousand", "1000000000"),
        ("1,000 million", "1000000000"),
        ("1,000-thousand", "1000000"),
        ("minus 1,000 thousand", "minus-1000000"),
        ("1,000 thousand percent", "10000"),
        ("1,000 thousand per pair", "500000"),
        ("1/1,000 thousand", "0.000001"),
        # 08:44: a chained scale+count composition
        # claims exactly (was piecewise 1000000-12).
        ("1,000 thousand dozen", "12000000"),
        ("a dozen and 1,000 thousand",
         "12-and-1000000"),
    )

    def test_grouped_scale_coefficient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-1000000", "seed-1000000",
                "struct-1000000")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-1,000 thousand",
                    "struct-1,000 thousand")
        b2 = BasinRegistry()
        b2.claim("lane-1000500", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-1,000.5 thousand",
                "seed-3", "struct-3")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1000000",
                 "prism-1,000 thousand"),
                ("prism-1000000",
                 "prism-1 000 thousand"),
                ("prism-1000500",
                 "prism-1,000.5 thousand"),
                ("prism-12345000",
                 "prism-12,345 thousand"),
                ("prism-1000000000",
                 "prism-1,000 million")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1000000",
                 "margin > 1,000 thousand"),
                ("margin > 1000500",
                 "margin > 1,000.5 thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -1000000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > 1,000 thousand")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > 1,000 thousand")

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1000000", "falsifier one")
        h.record("box-1000000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1,000 thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1,000 thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1000000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1000000",
                        "phoenix-1 000 thousand"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Distinct values, malformed groups, a
        # double space, an over-long head group,
        # a grouped ordinal coefficient, plural/
        # joined-unit lookalikes, a dotted tail, a
        # double sign, a bare per, a percent-sign
        # tail (the exact value, distinct),
        # denominator/point tails, a comma list
        # (the plain reading, distinct), a sign
        # inside the remainder, and a fraction
        # remainder (no one exact reading) stay
        # distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1000000", "struct")
        for lane, seed, norm in (
                ("lane-b", "seed-2,000 thousand",
                 "seed-2000000"),
                ("lane-c", "seed-1,00 thousand",
                 "seed-1-00-thousand"),
                ("lane-d", "seed-1,0000 thousand",
                 "seed-1-0000-thousand"),
                ("lane-e", "seed-1 00 thousand",
                 "seed-1-0"),
                ("lane-f", "seed-1  000 thousand",
                 "seed-1-0"),
                ("lane-g", "seed-1000 000 thousand",
                 "seed-1000-0"),
                ("lane-h", "seed-1,000th thousand",
                 "seed-1000-thousand"),
                ("lane-i", "seed-1,000 thousands",
                 "seed-1000-thousands"),
                ("lane-j", "seed-1,000 thousandx",
                 "seed-1000-thousandx"),
                ("lane-k", "seed-1,000.5.5 thousand",
                 "seed-1000-5-5-thousand"),
                ("lane-l",
                 "seed-minus minus 1,000 thousand",
                 "seed-minus-minus-1000000"),
                ("lane-m", "seed-per 1,000 thousand",
                 "seed-per-1000000"),
                ("lane-n", "seed-1,000 thousand%",
                 "seed-10000"),
                ("lane-o",
                 "seed-1,000 thousand quarters",
                 "seed-1000000-quarters"),
                ("lane-p",
                 "seed-1,000 thousand point five",
                 "seed-1000000-point-5"),
                ("lane-q",
                 "seed-a dozen, and 1,000 "
                 "thousand",
                 "seed-12-and-1000000"),
                ("lane-r",
                 "seed-a dozen and minus 1,000 "
                 "thousand",
                 "seed-12-and-minus-1000000"),
                ("lane-s", "seed-a dozen and a half",
                 "seed-12-and-0-5")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1000000")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos",
            "margin > 2,000 thousand")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 2,000 thousand")


class TestHexFloat2214(unittest.TestCase):
    # 22:14: a hex-float spelling (0x1.8p1 = 3,
    # 0x1p4 = 16, 0x.8p1 = 1, 0x1.8p-1 = 0.75)
    # folds to its exact value, like 0x10 (16).
    # Before, it folded piecewise (seed-0x1-8p1 /
    # seed-1p4 / seed-0x0-8p1 / seed-0x1-8p-1).
    # The pass runs before number words, so the
    # value flows through count phrases, digit
    # scale, fractions, and percent like its
    # plain spelling (0x1.8p1 dozen = 36,
    # thousand = 3000, percent = 0.03, /2 = 1.5,
    # a dozen and 0x1.8p1 = 15). The p exponent
    # is required: a bare dotted hex form
    # (0x10.5) stays a dotted chain.
    FORMS = (
        ("0x1.8p1", "3"),
        ("0x1p4", "16"),
        ("0x.8p1", "1"),
        ("0x1.8p-1", "0.75"),
        ("0x1.8p2", "6"),
        ("0X1.8P1", "3"),
        ("0x10p-4", "1"),
        ("0x1.ffp0", "1.99609375"),
        ("0x0.0p100", "0"),
        ("0x1p10", "1024"),
        ("0xap0", "10"),
        ("0x1e3p0", "483"),
        ("0x1.8p\u22121", "0.75"),
        ("0x1.8p+1", "3"),
        ("0x1.p1", "2"),
        ("0x1.8p1%", "0.03"),
        ("0x1.8p1 percent", "0.03"),
        ("0x1.8p1/2", "1.5"),
        ("0x1.8p1 thousand", "3000"),
        ("0x1.8p1 dozen", "36"),
        ("minus 0x1.8p1", "minus-3"),
        ("a dozen and 0x1.8p1", "15"),
    )

    def test_hex_float_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-3", "seed-3", "struct-3")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-0x1.8p1",
                    "struct-0x1.8p1")
        b2 = BasinRegistry()
        b2.claim("lane-16", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-0x1p4", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-3", "prism-0x1.8p1"),
                ("prism-16", "prism-0x1p4"),
                ("prism-1", "prism-0x.8p1"),
                ("prism-0.75", "prism-0x1.8p-1"),
                ("prism-1024", "prism-0x1p10")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 3", "margin > 0x1.8p1"),
                ("margin > 16", "margin > 0x1p4")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        h = HypothesisRegistry()
        h.register("chaos", "margin > -3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 0x1.8p1")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 0x1.8p1")

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-3", "falsifier one")
        h.record("box-3", "tie")
        with self.assertRaises(ValueError):
            h.register("box-0x1.8p1", "falsifier one")
        self.assertEqual(
            h.record("box-0x1.8p1", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-3"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-3",
                        "phoenix-0x1.8p1"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # A distinct value, a bare dotted hex form
        # (no p exponent), no exponent digits, a
        # dotted tail, joined-letter lookalikes, no
        # mantissa digits, exponents past 999 (04:44:
        # exact values now, still distinct), a
        # missing 0x prefix, a wrong exponent
        # letter, a double sign, and a bare per
        # stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-3", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0x1.8p2", "seed-6"),
                ("lane-c", "seed-0x1.8",
                 "seed-0x1-8"),
                ("lane-d", "seed-0x1.8p",
                 "seed-0x1-8p"),
                ("lane-e", "seed-0x1.8p1.5",
                 "seed-0x1-8p1-5"),
                ("lane-f", "seed-0x1.8p1x",
                 "seed-0x1-8p1x"),
                ("lane-g", "seed-0x1.8pp1",
                 "seed-0x1-8pp1"),
                ("lane-h", "seed-0x.p1",
                 "seed-0x-p1"),
                ("lane-i", "seed-0x1.8p1th",
                 "seed-0x1-8p1th"),
                # 04:44: exponents past 999 now claim
                # their exact value (still distinct
                # from seed-3 above).
                ("lane-j", "seed-0x1.8p1000",
                 "seed-" + str(3 * 2 ** 999)),
                ("lane-k", "seed-0x1p-1000",
                 "seed-" + str(5 ** 1000) + "e-1000"),
                ("lane-l", "seed-0x1.8p1e3",
                 "seed-0x1-8p1000"),
                ("lane-m", "seed-1.8p1",
                 "seed-1-8p1"),
                ("lane-n", "seed-0x1.8q1",
                 "seed-0x1-8q1"),
                ("lane-o", "seed-0x10.5",
                 "seed-0x10-5"),
                ("lane-p",
                 "seed-minus minus 0x1.8p1",
                 "seed-minus-minus-3"),
                ("lane-q", "seed-per 0x1.8p1",
                 "seed-per-3")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 0x1.8p2")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 0x1.8p2")


class TestPrefixArabicPercent2244(unittest.TestCase):
    # 22:44: the Arabic percent sign stands before
    # its number; the prefix spelling dropped the
    # sign and kept the number (the sign then 3
    # folded to 3, not 0.03), while the suffix
    # spelling folded since 00:14. The Arabic-Indic
    # per mille / per ten thousand signs are prefix
    # signs too. The pass runs before and after
    # number words, so digit forms flow through
    # count phrases and digit scale and word forms
    # claim the folded digits.
    FORMS = (
        ("\u066a3", "0.03"),
        ("\u066a\u0663", "0.03"),
        ("\u0609500", "0.5"),
        ("\u060a5000", "0.5"),
        ("\u066athree", "0.03"),
        ("\u066aa dozen", "0.12"),
        ("\u066a3 dozen", "0.36"),
        ("\u066a3 thousand", "30"),
        ("\u066athree dozen", "0.36"),
        ("\u066a1/2", "0.005"),
        ("\u066a1 1/2", "0.015"),
        ("\u066a1,000", "10"),
        ("\u066a1e3", "10"),
        ("\u066a0x10", "0.16"),
        ("\u066a0x1.8p1", "0.03"),
        ("\u066a3rd", "0.03"),
        ("\u066athird", "0.03"),
        ("\u066a.5", "0.005"),
        ("\u066a 3", "0.03"),
        ("\u066a50 per pair", "0.25"),
        ("\u066a3 per million", "0.00000003"),
        ("a dozen and \u066a3", "12.03"),
        ("\u066aa dozen and three", "0.15"),
        ("\u066ax", "0.1"),
        ("minus \u066a3", "minus-0.03"),
        ("\u066a3%", "0.0003"),
        ("\u066a\u066a3", "0.0003"),
    )

    def test_prefix_arabic_percent_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.03", "struct-0.03")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-\u066a3",
                    "struct-\u066a3")
        b2 = BasinRegistry()
        b2.claim("lane-0.5", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-\u0609500", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.03", "prism-\u066a3"),
                ("prism-0.03", "prism-\u066athree"),
                ("prism-0.5", "prism-\u0609500"),
                ("prism-0.5", "prism-\u060a5000"),
                ("prism-0.12", "prism-\u066aa dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.03", "margin > \u066a3"),
                ("margin > 0.5",
                 "margin > \u0609500"),
                ("margin > -0.03",
                 "margin > \u066a-3")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.03")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > \u066a6")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > \u066a6")

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.03", "falsifier one")
        h.record("box-0.03", "tie")
        with self.assertRaises(ValueError):
            h.register("box-\u066a3", "falsifier one")
        self.assertEqual(
            h.record("box-\u066a3", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.03"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.03",
                        "phoenix-\u066a3"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # A distinct value, an ASCII % / permille
        # sign before a number (23:44: now folds
        # like the Arabic prefix, to the same
        # value -- a different structure keeps the
        # basin distinct), joined letters, a
        # dotted tail, a malformed group, a zero
        # denominator, a slash chain, a double sign,
        # a bare sign, a bare scale word, a bare
        # per, a sign in suffix position between
        # digits, and exponents past 999 stay
        # distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.03", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-\u066a6",
                 "seed-0-06"),
                ("lane-c", "seed-%3", "seed-0-03"),
                ("lane-d", "seed-\u2030500",
                 "seed-0-5"),
                ("lane-e", "seed-\u066a3x",
                 "seed-3x"),
                ("lane-f", "seed-\u066a3.5.2",
                 "seed-3-5-2"),
                ("lane-g", "seed-\u066a3,05",
                 "seed-3-05"),
                ("lane-h", "seed-\u066a3/0",
                 "seed-3-0"),
                ("lane-i", "seed-\u066a1/2/3",
                 "seed-1-2-3"),
                ("lane-j", "seed-\u066a--3",
                 "seed-3"),
                ("lane-k", "seed-\u066a", "seed"),
                ("lane-l", "seed-\u066ahundred",
                 "seed-1"),
                ("lane-m", "seed-per \u066a3",
                 "seed-per-0-03"),
                ("lane-n", "seed-3\u066a3",
                 "seed-3-3"),
                ("lane-o", "seed-\u066a1e1000",
                 "seed-" + "1" + "0" * 998)):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.03")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > \u066a6")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > \u066a6")


class TestOhForZero2314(unittest.TestCase):
    # 23:14: "oh" is how zero is read aloud in a
    # digit sequence (one oh one, oh seven,
    # double oh seven) and a point decimal (oh
    # point five, one point oh five), but it
    # folded as a plain word. It now reads as
    # zero only inside a joined digit-word /
    # point chain containing a real digit word,
    # or joined onto a digit character.
    FORMS = (
        ("one oh one", "one zero one"),
        ("oh seven", "zero seven"),
        ("seven oh", "seven zero"),
        ("oh oh seven", "zero zero seven"),
        ("one point oh five", "1.05"),
        ("oh point five", "0.5"),
        ("five point oh", "5"),
        ("double oh seven", "double zero seven"),
        ("one-oh-one", "one-zero-one"),
        ("minus oh seven", "minus zero seven"),
        ("point oh five", "point zero five"),
        ("1 oh", "1-0"),
        ("oh 1", "0-1"),
        ("one point oh oh five", "1.005"),
        ("one oh", "one zero"),
        ("oh one hundred", "zero one hundred"),
    )

    def test_oh_for_zero_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-one zero one",
                "struct-one zero one")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-one oh one",
                    "struct-one oh one")
        b2 = BasinRegistry()
        b2.claim("lane-0.5", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-oh point five", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-one zero one",
                 "prism-one oh one"),
                ("prism-0.5", "prism-oh point five"),
                ("prism-1.05",
                 "prism-one point oh five"),
                ("prism-zero seven",
                 "prism-oh seven"),
                ("prism-double zero seven",
                 "prism-double oh seven")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 101",
                 "margin > one oh one"),
                ("margin > 0.5",
                 "margin > oh point five"),
                ("margin > 1.05",
                 "margin > one point oh five")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 101")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > oh")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > oh")

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-one zero one",
                   "falsifier one")
        h.record("box-one zero one", "tie")
        with self.assertRaises(ValueError):
            h.register("box-one oh one",
                       "falsifier one")
        self.assertEqual(
            h.record("box-one oh one", "tie")
            ["status"], "retired-ties")
        self.assertFalse(
            h.is_active("box-one zero one"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.5",
                        "phoenix-oh point five"])

    def test_distinct_values_and_words_stay_distinct(
            self):
        # Standalone "oh" is an interjection, not
        # zero: "oh", "oh oh" and "double oh" with
        # no digit word, "oh no", "oh
        # percent/dozen/hundred" (no digit
        # sequence), a comma list, joined letters,
        # "oh point"/"point oh" with no digit
        # word, and "twenty oh" stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-oh", "seed-oh"),
                ("lane-c", "seed-oh oh",
                 "seed-oh-oh"),
                ("lane-d", "seed-oh no",
                 "seed-oh-no"),
                ("lane-e", "seed-oh percent",
                 "seed-oh-percent"),
                ("lane-f", "seed-oh dozen",
                 "seed-oh-12"),
                ("lane-g", "seed-one, oh, one",
                 "seed-1-oh-1"),
                ("lane-h", "seed-ohseven",
                 "seed-ohseven"),
                ("lane-i", "seed-double oh",
                 "seed-double-oh"),
                ("lane-j", "seed-oh point",
                 "seed-oh-point"),
                ("lane-k", "seed-point oh",
                 "seed-point-oh"),
                ("lane-l", "seed-twenty oh",
                 "seed-20-oh"),
                ("lane-m", "seed-oh hundred",
                 "seed-oh-100"),
                ("lane-n", "seed-one oh one",
                 "seed-1-0-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > oh")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > oh")


class TestAsciiPrefixPercent2344(unittest.TestCase):
    # 23:44: the percent sign stands before its
    # number in Turkish/Basque-style formatting,
    # but the ASCII prefix spelling dropped the
    # sign and kept the number (%3 folded to 3,
    # not 0.03; permille-500 to 500, not 0.5).
    # The 22:44 prefix pass now claims %, the
    # permille sign, and the per-ten-thousand
    # sign too, modulo-guarded: a sign right
    # after an operand is the modulo operator.
    FORMS = (
        ("%3", "0.03"),
        ("\u2030500", "0.5"),
        ("\u20315000", "0.5"),
        ("%three", "0.03"),
        ("%a dozen", "0.12"),
        ("%1,000", "10"),
        ("%1/2", "0.005"),
        ("%1e3", "10"),
        ("%0x10", "0.16"),
        ("% 3", "0.03"),
        ("%+3", "0.03"),
        ("%3 dozen", "0.36"),
        ("%3 thousand", "30"),
        ("%50 per pair", "0.25"),
        ("\uff053", "0.03"),
        ("%3rd", "0.03"),
        ("%3 %6", "0.03 0.06"),
    )

    def test_ascii_prefix_percent_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.03",
                "struct-0.03")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-%3",
                    "struct-%3")
        b2 = BasinRegistry()
        b2.claim("lane-0.5", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-\u2030500", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.03", "prism-%3"),
                ("prism-0.03", "prism-%three"),
                ("prism-0.5", "prism-\u2030500"),
                ("prism-0.5", "prism-\u20315000"),
                ("prism-0.12", "prism-%a dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.03", "margin > %3"),
                ("margin > 0.5",
                 "margin > \u2030500"),
                ("margin > -0.03",
                 "margin > %-3")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)
        # Modulo is a distinct claim, stored
        # verbatim: "margin % 3" is not a percent.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.03")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin % 3 > 0")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin % 3 > 0")

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.03", "falsifier one")
        h.record("box-0.03", "tie")
        with self.assertRaises(ValueError):
            h.register("box-%3", "falsifier one")
        self.assertEqual(
            h.record("box-%3", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.03"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.03",
                        "phoenix-%3"])

    def test_distinct_values_and_modulo_stay_distinct(
            self):
        # A distinct value, modulo spellings (a
        # sign right after an operand: "count %3",
        # "margin % 3", "50%5", "3%3", "%%3"),
        # joined letters, a dotted tail, a zero
        # denominator, a slash chain, a double
        # sign, a bare sign, a bare scale word, a
        # bare per, and exponents past 999 stay
        # distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.03", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-%6", "seed-0-06"),
                ("lane-c", "seed-count %3",
                 "seed-count-3"),
                ("lane-d", "seed-margin % 3",
                 "seed-margin-3"),
                ("lane-e", "seed-50%5", "seed-50-5"),
                ("lane-f", "seed-3%3", "seed-3-3"),
                ("lane-g", "seed-%%3", "seed-3"),
                ("lane-h", "seed-%3x", "seed-3x"),
                ("lane-i", "seed-%3.5.2",
                 "seed-3-5-2"),
                ("lane-j", "seed-%3/0", "seed-3-0"),
                ("lane-k", "seed-%1/2/3",
                 "seed-1-2-3"),
                ("lane-l", "seed-%--3", "seed-3"),
                ("lane-m", "seed-%", "seed"),
                ("lane-n", "seed-%hundred",
                 "seed-1"),
                ("lane-o", "seed-per %3",
                 "seed-per-3"),
                ("lane-p", "seed-%1e1000",
                 "seed-" + "1" + "0" * 998)):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.03")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > %6")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > %6")


class TestBareScaleWord0014(unittest.TestCase):
    """00:14 (Dec 20): a bare scale word folds to value.

    hundred/thousand/million alone survived as words
    while a hundred / one hundred / a thousand folded
    (probe: all 30 gate trials accepted), so a status
    key prism-hundred never matched member prism-100
    and the blocked member submitted.
    """

    FORMS = (
        ("hundred", "100"), ("thousand", "1000"),
        ("million", "1000000"),
        ("billion", "1000000000"),
        ("hundred and first", "101"),
        ("hundred and one", "101"),
        ("thousand and one", "1001"),
        ("hundred thousand", "100000"),
        ("hundred million", "100000000"),
        ("thousand five hundred", "1500"),
        ("hundred percent", "1"),
        ("hundred dozen", "1200"),
        ("hundred point five", "100.5"),
        ("hundred quarters", "25"),
        ("480 per hundred twenty", "4"),
        ("480 per hundred and one",
         "4.752475247524752"),
        ("hundred hundred", "10000"),
        ("thousand hundred", "100000"),
        ("thousand thousand", "1000000"),
        ("four score and hundred", "180"),
    )

    def test_bare_scale_forms_fold(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-100",
                "struct-100")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-hundred",
                    "struct-hundred")
        b2 = BasinRegistry()
        b2.claim("lane-1000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-thousand", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-100", "prism-hundred"),
                ("prism-1000", "prism-thousand"),
                ("prism-101",
                 "prism-hundred and first"),
                ("prism-100000",
                 "prism-hundred thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 100", "margin > hundred"),
                ("margin > 1000",
                 "margin > thousand"),
                ("margin > -100",
                 "margin > minus hundred")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-100", "falsifier one")
        h.record("box-100", "tie")
        with self.assertRaises(ValueError):
            h.register("box-hundred",
                       "falsifier one")
        self.assertEqual(
            h.record("box-hundred", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-100"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-100",
                        "phoenix-hundred"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, plurals (hundreds --
        # inexact), joined letters, a zero
        # coefficient (zero hundred = 0, composing
        # multiplier), and a non-number remainder
        # stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-100", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-two hundred",
                 "seed-200"),
                ("lane-c", "seed-hundreds",
                 "seed-hundreds"),
                ("lane-d", "seed-hundredx",
                 "seed-hundredx"),
                ("lane-e", "seed-zero hundred",
                 "seed-0"),
                ("lane-f", "seed-hundred and eggs",
                 "seed-100-and-eggs"),
                ("lane-g", "seed-thousands",
                 "seed-thousands")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)


class TestOrdinalPluralsAdverbs0044(unittest.TestCase):
    """00:44 (Dec 20): ordinal plurals/adverbs fold.

    first/twenty-first/hundredth folded since 03:44,
    but firsts/firstly/twenty-firsts/hundredths
    survived as words (probe: all 30 gate trials
    accepted), so a status key prism-firsts never
    matched member prism-1 and the blocked member
    submitted.
    """

    FORMS = (
        ("firsts", "1"), ("firstly", "1"),
        ("seconds", "2"), ("secondly", "2"),
        ("thirds", "3"), ("thirdly", "3"),
        ("twentieths", "20"), ("twentiethly", "20"),
        ("twenty-firsts", "21"),
        ("twenty-firstly", "21"),
        ("twenty-seconds", "22"),
        ("twenty-thirdly", "23"),
        ("hundredths", "100"),
        ("hundredthly", "100"),
        ("one hundred and firsts", "101"),
        ("one hundred and firstly", "101"),
        ("hundred and firsts", "101"),
        ("one hundred and thirds", "103"),
        ("zeroths", "0"), ("zerothly", "0"),
        ("firsts percent", "0.01"),
        ("firstly percent", "0.01"),
        ("480 per firsts", "480"),
        ("480 per firstly", "480"),
        ("firsts hundred", "100"),
        ("firstly hundred", "100"),
        ("480 per firsts hundred", "4.8"),
        ("firsts per pair", "0.5"),
    )

    def test_ordinal_plural_adverb_forms_fold(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-firsts",
                    "struct-firsts")
        b2 = BasinRegistry()
        b2.claim("lane-21", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-twenty-firsts", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1", "prism-firsts"),
                ("prism-1", "prism-firstly"),
                ("prism-21", "prism-twenty-firsts"),
                ("prism-100", "prism-hundredths"),
                ("prism-101",
                 "prism-one hundred and firsts")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1", "margin > firsts"),
                ("margin > 1", "margin > firstly"),
                ("margin > 21",
                 "margin > twenty-firsts"),
                ("margin > -1",
                 "margin > minus firsts")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1", "falsifier one")
        h.record("box-1", "tie")
        with self.assertRaises(ValueError):
            h.register("box-firsts",
                       "falsifier one")
        self.assertEqual(
            h.record("box-firstly", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1",
                        "phoenix-firsts"])

    def test_distinct_fraction_and_lookalikes(self):
        # Distinct values, joined letters, and the
        # inexact hundreds stay distinct (the digit
        # forms 1sts/1stly fold since 01:14
        # Dec 20); a plural
        # denominator keeps its fraction reading
        # where one already claimed the phrase
        # (two thirds, twenty thirds, three
        # hundredths, hundred thirds, a thirds).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-seconds",
                 "seed-2"),
                ("lane-c", "seed-firstses",
                 "seed-firstses"),
                ("lane-d", "seed-firstlyx",
                 "seed-firstlyx"),
                ("lane-e", "seed-hundreds",
                 "seed-hundreds"),
                ("lane-f", "seed-1stses",
                 "seed-1stses"),
                ("lane-g", "seed-1stlyx",
                 "seed-1stlyx"),
                ("lane-h", "seed-twenty thirds",
                 "seed-6-666666666666667"),
                ("lane-i", "seed-two thirds",
                 "seed-0-6666666666666666"),
                ("lane-j", "seed-three hundredths",
                 "seed-0-03"),
                ("lane-k", "seed-hundred thirds",
                 "seed-33-333333333333336"),
                ("lane-l", "seed-a thirds",
                 "seed-0-3333333333333333")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)


class TestDigitOrdinalPluralsAdverbs0114(unittest.TestCase):
    """01:14 (Dec 20): digit ordinal plurals/adverbs fold.

    1st/21st/100th folded since 03:44 and the spelled
    firsts/firstly since 00:44, but 1sts/1stly/21sts/
    100ths survived as words (probe: all 30 gate trials
    accepted), so a status key prism-1sts never
    matched member prism-1 and the blocked member
    submitted.
    """

    FORMS = (
        ("1sts", "1"), ("1stly", "1"),
        ("2nds", "2"), ("2ndly", "2"),
        ("3rds", "3"), ("3rdly", "3"),
        ("4ths", "4"), ("4thly", "4"),
        ("21sts", "21"), ("21stly", "21"),
        ("100ths", "100"), ("100thly", "100"),
        ("0ths", "0"), ("0thly", "0"),
        ("1,000ths", "1000"), ("1,000thly", "1000"),
        ("1.5ths", "1.5"), ("01sts", "1"),
        ("1ths", "1"), ("2sts", "2"),
        ("minus 1sts", "minus 1"),
        ("1sts percent", "0.01"),
        ("1stly percent", "0.01"),
        ("%1sts", "0.01"), ("1sts%", "0.01"),
        ("480 per 1sts", "480"),
        ("480 per 1stly", "480"),
        ("480 per 2nds", "240"),
        ("480 per 1,000ths", "0.48"),
        ("1sts hundred", "100"),
        ("1stly hundred", "100"),
        ("480 per 1sts hundred", "4.8"),
        ("480 per 2nds hundred", "2.4"),
        ("480 per 2nds dozen", "20"),
        ("480 per 2nds hundredth", "24000"),
        ("1sts per pair", "0.5"),
    )

    def test_digit_ordinal_plural_adverb_forms_fold(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                b.claim("lane-z", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-1sts",
                    "struct-1sts")
        b2 = BasinRegistry()
        b2.claim("lane-21", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-21sts", "seed-2",
                     "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1", "prism-1sts"),
                ("prism-1", "prism-1stly"),
                ("prism-21", "prism-21sts"),
                ("prism-100", "prism-100ths"),
                ("prism-2", "prism-2ndly")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1", "margin > 1sts"),
                ("margin > 1", "margin > 1stly"),
                ("margin > 21", "margin > 21sts"),
                ("margin > minus 1",
                 "margin > minus 1sts")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1", "falsifier one")
        h.record("box-1", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1sts",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1stly", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1",
                        "phoenix-1sts"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a bare
        # s/ly tail with no ordinal suffix, and a
        # spaced suffix stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-2nds",
                 "seed-2"),
                ("lane-c", "seed-1stses",
                 "seed-1stses"),
                ("lane-d", "seed-1stlyx",
                 "seed-1stlyx"),
                ("lane-e", "seed-1stone",
                 "seed-1stone"),
                ("lane-f", "seed-1s",
                 "seed-1s"),
                ("lane-g", "seed-1ly",
                 "seed-1ly"),
                ("lane-h", "seed-21stses",
                 "seed-21stses"),
                ("lane-i", "seed-100s",
                 "seed-100s"),
                ("lane-j", "seed-1 sts",
                 "seed-1-sts"),
                ("lane-k", "seed-480 per 1 sts",
                 "seed-480-per-1-sts"),
                ("lane-l", "seed-480 per 0ths",
                 "seed-480-per-0")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)


class TestCrossedP0144(unittest.TestCase):
    """01:44 Dec 20: crossed P folds to the letter P.

    Negative circled/squared and regional-indicator
    letters folded since 21:14 and the multi-letter
    squared words since 22:44, but crossed P
    (U+1F18A, a capital P under a slash) is category
    So and vanished as non-alphanumeric: "prism-" +
    crossed P normalized to "prism", never "prism-p",
    and crossed-P + "rism" to "rism" (probe: all 30
    gate trials accepted on the 01:14 base).
    """

    CP = "\U0001f18a"  # crossed negative squared P

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-prism", "struct-prism")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-" + self.CP + "rism",
                    "struct-" + self.CP + "rism")
        b2 = BasinRegistry()
        b2.claim("lane-prism-p", "s1", "st1")
        with self.assertRaises(ValueError):
            b2.claim("lane-prism-" + self.CP, "s2", "st2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-p", "prism-" + self.CP),
                ("prism", self.CP + "rism"),
                ("prism-pp", "prism-" + self.CP + self.CP),
                ("prism-park", "prism-" + self.CP + "ark")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("p > 0", self.CP + " > 0"),
                ("margin > p", "margin > " + self.CP),
                ("prism > 0", self.CP + "rism > 0")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-p", "falsifier one")
        h.record("box-p", "tie")
        with self.assertRaises(ValueError):
            h.register("box-" + self.CP,
                       "falsifier one")
        self.assertEqual(
            h.record("box-" + self.CP, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-p"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-p",
                        "phoenix-" + self.CP])

    def test_standalone_and_joined_fold(self):
        b = BasinRegistry()
        out = b.claim("lane-a", "seed-" + self.CP,
                      "struct-" + self.CP + self.CP)
        self.assertEqual(out["seed_family"], "seed-p")
        self.assertEqual(out["structure"], "struct-pp")
        out = b.claim("lane-b", "seed-" + self.CP + "ark",
                      "struct-b")
        self.assertEqual(out["seed_family"], "seed-park")

    def test_distinct_letters_and_residuals(self):
        # Distinct letters, the words "no parking",
        # and squared second screen (2-scr since
        # 02:14 Dec 20) stay distinct from p.
        b = BasinRegistry()
        b.claim("lane-a", "seed-p", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-q", "seed-q"),
                ("lane-c", "seed-b", "seed-b"),
                ("lane-d", "seed-qrism", "seed-qrism"),
                ("lane-e", "seed-no-parking",
                 "seed-no-parking"),
                ("lane-f", "seed-\U0001f19c", "seed-2-scr"),
                ("lane-g", "seed-pp", "seed-pp"),
                ("lane-h", "seed-bark", "seed-bark")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)


class TestSquaredSecondScreen0214(unittest.TestCase):
    """02:14 Dec 20: squared second screen folds to 2-scr.

    The multi-letter squared words folded since 22:44
    and crossed P since 01:44, but squared second
    screen (U+1F19C, glyph "2nd SCR") was skipped in
    the table and vanished as category So: "prism-" +
    it normalized to "prism", never "prism-2-scr"
    (probe: all 30 gate trials accepted on the
    01:44 base, blocked member submitted).
    """

    SS = "\U0001f19c"  # squared second screen

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-2-scr", "struct-2-scr")
        with self.assertRaises(ValueError):
            b.claim("lane-z", "seed-" + self.SS,
                    "struct-" + self.SS)
        b2 = BasinRegistry()
        b2.claim("lane-prism-2-scr", "s1", "st1")
        with self.assertRaises(ValueError):
            b2.claim("lane-prism-" + self.SS, "s2", "st2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-2-scr", "prism-" + self.SS),
                ("prism-second-scr", "prism-" + self.SS),
                ("2-scr", self.SS),
                ("prism-2nd-scr", "prism-" + self.SS)):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("2-scr > 0", self.SS + " > 0"),
                ("margin > 2-scr", "margin > " + self.SS),
                ("second-scr > 0", self.SS + " > 0")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-2-scr", "falsifier one")
        h.record("box-2-scr", "tie")
        with self.assertRaises(ValueError):
            h.register("box-" + self.SS,
                       "falsifier one")
        self.assertEqual(
            h.record("box-" + self.SS, "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-2-scr"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-2-scr",
                        "phoenix-" + self.SS])

    def test_standalone_and_joined_fold(self):
        b = BasinRegistry()
        out = b.claim("lane-a", "seed-" + self.SS,
                      "struct-prism-" + self.SS)
        self.assertEqual(out["seed_family"], "seed-2-scr")
        self.assertEqual(out["structure"],
                         "struct-prism-2-scr")

    def test_distinct_words_stay_distinct(self):
        # The full word "second-screen" (2-screen),
        # bare "scr", and the neighboring broadcast
        # forms 3d/2k stay distinct from 2-scr.
        b = BasinRegistry()
        b.claim("lane-a", "seed-2-scr", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-second-screen",
                 "seed-2-screen"),
                ("lane-c", "seed-scr", "seed-scr"),
                ("lane-d", "seed-3d", "seed-3d"),
                ("lane-e", "seed-2k", "seed-2k"),
                ("lane-f", "seed-p", "seed-p")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)


class TestExponentPast9990244(unittest.TestCase):
    """02:44 Dec 20: scientific exponents past 999
    canonicalize to one identity.

    Squared CJK/katakana, the first pick, already folds
    through NFKC to the plain kanji/kana, so the next
    residual was taken: a canonical exponent past +-999
    stayed as spelled, so 1e1000, 10e999 (which
    expanded), 1e+1000 (whose plus became a dash,
    normalizing as 1e-1000), and 0.1e1001 were different
    identities, 1e-1000 differed from 10e-1001, and
    0e1000 was not 0 (probe: all 30 gate trials accepted
    on the 02:14 base, blocked member submitted).
    """

    FORMS = (
        ("10e999", "1e1000"), ("100e998", "1e1000"),
        ("1e+1000", "1e1000"), ("0.1e1001", "1e1000"),
        ("20e999", "2e1000"), ("10e-1001", "1e-1000"),
        ("0.1e-999", "1e-1000"), ("1.5e-999", "15e-1000"),
        ("0e1000", "0"), ("0.0e1000", "0"),
    )

    def test_past_999_spellings_fold_to_canonical(self):
        for spelling, canonical in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{canonical}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")
        # A canonical exponent within +-999 expands as
        # before: 1.5e1000 is one identity with 15e999.
        b = BasinRegistry()
        b.claim("lane-a", "seed-15e999", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1.5e1000", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-1e1000", "seed-1e1000", "struct-1e-1000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-10e999", "struct-10e-1001")
        with self.assertRaises(ValueError):
            b.claim("lane-1e+1000", "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1e1000", "prism-10e999"),
                ("prism-1e1000", "prism-1e+1000"),
                ("prism-1e-1000", "prism-10e-1001"),
                ("prism-0", "prism-0e1000")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1e1000", "margin > 10e999"),
                ("margin > 1e1000", "margin > 1e+1000"),
                ("margin > 1e-1000", "margin > 10e-1001"),
                ("margin > 0", "margin > 0e1000")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1e1000", "falsifier one")
        h.record("box-1e1000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-10e999", "falsifier one")
        self.assertEqual(
            h.record("box-10e999", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1e1000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1e1000", "phoenix-1e+1000"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values stay distinct, the exponent sign
        # included; a bare e and joined letters stay words.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e1000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-2e1000", "seed-2e1000"),
                ("lane-c", "seed-1e1001", "seed-1e1001"),
                ("lane-d", "seed-1e-1000", "seed-1e-1000"),
                ("lane-e", "seed-1east", "seed-1east"),
                ("lane-f", "seed-1e1000x", "seed-1e1000x"),
                ("lane-g", "seed-1e100000", "seed-1e100000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        # Distinct falsifier still allowed, stored verbatim:
        # 1e-1000 is not 1e1000.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1e1000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1e-1000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 1e-1000")


class TestSuffixPast9990314(unittest.TestCase):
    """03:14 Dec 20: suffix/prefix-composed past-999
    forms shift the exponent exactly.

    Earlier residuals checked first, skipped honestly
    (fraction remainder / squared romanization have no
    one exact reading; MIX already folds, mix/oh are
    honest words). The 02:44 sentinel left compositions
    piecewise: 1e1000% and %1e1000 normalized to plain
    1e1000 (sign dropped, false merge), never 1e998,
    and 1e1000 thousand stayed 1e1000-1000, never
    1e1003 (probe: all 30 gate trials accepted on the
    02:44 base, blocked member submitted).
    """

    FORMS = (
        ("1e1000%", "1e998"), ("%1e1000", "1e998"),
        ("1e1000 thousand", "1e1003"),
        ("1e1000 hundred", "1e1002"),
        ("1e1000 million", "1e1006"),
        ("1e-1000%", "1e-1002"), ("%1e-1000", "1e-1002"),
        ("2e1000%", "2e998"),
        ("1e1000 percent", "1e998"),
        ("1e1000 permille", "1e997"),
        ("1e1000\u2030", "1e997"),
        ("\u066a1e1000", "1e998"),
        ("1e1000% thousand", "1e1001"),
        ("1e1000 thousand thousand", "1e1006"),
        ("1e1000 per thousand", "1e997"),
    )

    def test_composed_spellings_fold_to_canonical(self):
        for spelling, canonical in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{canonical}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-1e1003", "seed-1e1003", "struct-1e-1002")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e1000 thousand",
                    "struct-1e-1000%")
        with self.assertRaises(ValueError):
            b.claim("lane-1e1000 thousand", "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1e998", "prism-1e1000%"),
                ("prism-1e998", "prism-%1e1000"),
                ("prism-1e1003", "prism-1e1000 thousand"),
                ("prism-1e-1002", "prism-1e-1000%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1e998", "margin > 1e1000%"),
                ("margin > 1e998", "margin > %1e1000"),
                ("margin > 1e1003", "margin > 1e1000 thousand"),
                ("margin > 1e-1002", "margin > 1e-1000%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1e1003", "falsifier one")
        h.record("box-1e1003", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1e1000 thousand", "falsifier one")
        self.assertEqual(
            h.record("box-1e1000 thousand", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1e1003"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1e998", "phoenix-1e1000%"])

    def test_distinct_values_and_lookalikes(self):
        # The un-composed value, a distinct mantissa,
        # modulo/chain lookalikes, joined letters, a
        # modulo-position prefix sign stays distinct;
        # a count-unit composition folds to its exact
        # value since 03:44 (seed-12e1000).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e998", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1e1000", "seed-1e1000"),
                ("lane-c", "seed-2e1000%",
                 "seed-" + "2" + "0" * 998),
                ("lane-d", "seed-1e1000%%", "seed-1e1000"),
                ("lane-e", "seed-%%1e1000", "seed-1e1000"),
                ("lane-f", "seed-1e1000thousand",
                 "seed-1e10001000"),
                ("lane-g", "seed-1e1000 thousandx",
                 "seed-1e1000-thousandx"),
                ("lane-h", "seed-count %1e1000",
                 "seed-count-1e1000"),
                ("lane-i", "seed-1e1000 dozen",
                 "seed-12e1000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        # Distinct falsifier still allowed, stored verbatim:
        # 1e1000 is not 1e1000%.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1e1000%")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1e1000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 1e1000")



class TestCountFractionPast9990344(unittest.TestCase):
    """03:44 Dec 20: count-unit/fraction compositions
    on past-999 forms rescale the mantissa exactly.

    Earlier residuals checked first, skipped honestly
    (fraction remainder / squared romanization have no
    one exact reading; MIX already folds, mix/oh are
    honest words; plain expanded spelling and
    hex-float past 999 are separate exact residuals).
    The sentinel left mantissa compositions piecewise:
    1e1000 dozen stayed 1e1000-12, never 12e1000, and
    1e1000/10 stayed 1e1000-10, never 1e999 (probe:
    all 30 gate trials accepted on the 03:14 base,
    blocked member submitted).
    """

    FORMS = (
        ("1e1000 dozen", "12e1000"),
        ("1e1000 gross", "144e1000"),
        ("1e1000 score", "2e1001"),
        ("1e1000 pair", "2e1000"),
        ("1e1000 century", "1e1002"),
        ("1e1000 baker's dozen", "13e1000"),
        ("1e1000 great gross", "1728e1000"),
        ("2e1000 dozen", "24e1000"),
        ("1e1000 dozen dozen", "144e1000"),
        ("1e1000 dozen thousand", "12e1003"),
        ("1e1000 myriad", "1e1004"),
        ("1e1000/10", "1e999"),
        ("1e1000/2", "5e999"),
        ("1e1000/4", "25e998"),
        ("1e1000/5", "2e999"),
        ("1e1000/100", "1e998"),
        ("1e1000 per pair", "5e999"),
        ("1e1000 per century", "1e998"),
        ("3e1000/12", "25e998"),
        ("1e1000/10/2", "5e998"),
        ("1e-1000/10", "1e-1001"),
        ("1e-1000 dozen", "12e-1000"),
    )

    def test_composed_spellings_fold_to_canonical(self):
        for spelling, canonical in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{canonical}", "struct")
            with self.assertRaises(ValueError, msg=spelling):
                b.claim("lane-c", f"seed-{spelling}", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-12e1000", "seed-12e1000",
                "struct-12e-1000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e1000 dozen",
                    "struct-1e-1000 dozen")
        with self.assertRaises(ValueError):
            b.claim("lane-1e1000 dozen", "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-12e1000", "prism-1e1000 dozen"),
                ("prism-144e1000", "prism-1e1000 gross"),
                ("prism-1e999", "prism-1e1000/10"),
                ("prism-5e999", "prism-1e1000/2")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError, msg=key):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 12e1000", "margin > 1e1000 dozen"),
                ("margin > 144e1000", "margin > 1e1000 gross"),
                ("margin > 1e999", "margin > 1e1000/10"),
                ("margin > 5e999", "margin > 1e1000/2")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError, msg=spelling):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-12e1000", "falsifier one")
        h.record("box-12e1000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1e1000 dozen", "falsifier one")
        self.assertEqual(
            h.record("box-1e1000 dozen", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-12e1000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-12e1000",
                        "phoenix-1e1000 dozen"])

    def test_distinct_values_and_lookalikes(self):
        # The un-composed value, plurals/lookalikes,
        # joined letters, a non-terminating quotient, a
        # zero denominator, and a trailing remainder
        # stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-12e1000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1e1000", "seed-1e1000"),
                ("lane-c", "seed-1e1000 dozens",
                 "seed-1e1000-dozens"),
                ("lane-d", "seed-1e1000 dozenx",
                 "seed-1e1000-dozenx"),
                ("lane-e", "seed-1e1000dozen",
                 "seed-1e100012"),
                ("lane-f", "seed-1e1000/3", "seed-1e1000-3"),
                ("lane-g", "seed-1e1000/0", "seed-1e1000-0"),
                # 06:14: the per-dozen quotient now
                # claims its exact rational, still
                # distinct from 12e1000.
                ("lane-h", "seed-1e1000 per dozen",
                 "seed-25e998-3"),
                ("lane-i", "seed-1e1000 dozen and one",
                 "seed-12e1000-and-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed)
        # Distinct falsifier still allowed, stored
        # verbatim: 1e1000 is not 1e1000 dozen.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1e1000 dozen")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1e1000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], "margin > 1e1000")


class TestPlainExpandedPast9990414(unittest.TestCase):
    """04:14 Dec 20: the plain expanded spelling past
    999 canonicalizes to the scientific identity.

    Earlier residuals checked first, skipped honestly
    (fraction remainder / squared romanization have no
    one exact reading; MIX already folds, mix/oh are
    honest words; a non-terminating quotient has no
    finite decimal mantissa; hex-float past 999 is a
    separate exact residual). Scientific forms
    canonicalized since 02:44, but 1 followed by 1000
    zeros stayed a thousand-digit identity, never
    1e1000, and 0. followed by 999 zeros and a 1 never
    matched 1e-1000 (probe: all 30 gate trials accepted
    on the 03:44 base, blocked member submitted).
    """

    H = "1" + "0" * 1000
    SMALL = "0." + "0" * 999 + "1"
    GROUPED = ",".join(["1"] + ["000"] * 334)
    FORMS = (
        (H, "1e1000"), ("12" + "0" * 1000, "12e1000"),
        ("15" + "0" * 1000, "15e1000"),
        ("120" + "0" * 999, "12e1000"),
        (SMALL, "1e-1000"),
        ("." + "0" * 999 + "1", "1e-1000"),
        (H + ".0", "1e1000"), ("000" + H, "1e1000"),
        ("0." + "0" * 999 + "10", "1e-1000"),
        (GROUPED, "1e1002"), (GROUPED + "th", "1e1002"),
        (H + "th", "1e1000"), (H + "ths", "1e1000"),
        (H + " dozen", "12e1000"),
        (H + " thousand", "1e1003"),
        ("1" + "0" * 1002 + " percent", "1e1000"),
        ("1" + "0" * 1002 + "percent", "1e1000"),
        ("%" + "1" + "0" * 1002, "1e1000"),
        ("1" + "0" * 1001 + "/10", "1e1000"),
        (SMALL + " dozen", "12e-1000"),
        (SMALL + "%", "1e-1002"),
    )

    def test_expanded_spellings_fold_to_canonical(self):
        for spelling, canonical in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{canonical}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: a canonical exponent within +-999
        # keeps the plain expanded identity as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-" + "1" + "0" * 999,
                "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e999", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-1e1000", "seed-1e1000",
                "struct-1e-1000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", f"seed-{self.H}",
                    f"struct-{self.SMALL}")
        with self.assertRaises(ValueError):
            b.claim(f"lane-{self.H}", "seed-2",
                    "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1e1000", f"prism-{self.H}"),
                ("prism-12e1000",
                 "prism-" + "12" + "0" * 1000),
                ("prism-1e-1000", f"prism-{self.SMALL}"),
                ("prism-1e1002", f"prism-{self.GROUPED}")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1e1000", f"margin > {self.H}"),
                ("margin > 12e1000",
                 "margin > " + "12" + "0" * 1000),
                ("margin > 1e-1000",
                 f"margin > {self.SMALL}"),
                ("margin > 1e1002",
                 f"margin > {self.GROUPED}")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1e1000", "falsifier one")
        h.record("box-1e1000", "tie")
        with self.assertRaises(ValueError):
            h.register(f"box-{self.H}", "falsifier one")
        self.assertEqual(
            h.record(f"box-{self.H}", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1e1000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1e1000",
                        f"phoenix-{self.H}"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a dotted
        # chain, a malformed group, a plural, and a
        # trailing remainder stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e1000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-" + "2" + "0" * 1000,
                 "seed-2e1000"),
                ("lane-c", "seed-" + "1" + "0" * 1001,
                 "seed-1e1001"),
                ("lane-d", f"seed-{self.H}x",
                 f"seed-{self.H}x"),
                ("lane-e", f"seed-{self.H}dozen",
                 f"seed-{self.H}dozen"),
                ("lane-f", f"seed-{self.H}thousand",
                 f"seed-{self.H}thousand"),
                ("lane-g", f"seed-{self.H}.5.2",
                 f"seed-{self.H}-5-2"),
                ("lane-h", f"seed-{self.H},05",
                 f"seed-{self.H}-05"),
                ("lane-i", f"seed-{self.H} dozens",
                 "seed-1e1000-dozens"),
                ("lane-j", f"seed-{self.H} and one",
                 "seed-1e1000-and-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: 1e1000 is not the expanded 2e1000.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1e1000")
        h.record("chaos", "falsified")
        spelling = "margin > " + "2" + "0" * 1000
        out = h.register("chaos", spelling)
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], spelling)



class TestHexFloatPast9990444(unittest.TestCase):
    # 04:44: hex-float exponents past +-999 claim
    # their exact dyadic value. Before, 0x1p1000
    # never matched 2**1000 spelled out, 0x1p-1000
    # never matched its exact decimal, a zero
    # mantissa at a huge exponent was not 0, and a
    # hex mantissa of 5**1000 at p1000 never matched
    # 1e1000 (the scientific pass claimed an e-run
    # inside the long mantissa). Now the value flows
    # like its plain spelling, sentinel-encoded when
    # its canonical decimal exponent is past +-999
    # so dozen/thousand/percent/fraction compose.
    # The expansion is bounded: an effective binary
    # exponent past +-3999 stays spelled.
    P1000 = str(2 ** 1000)
    SMALL = "0." + "0" * 301 + str(5 ** 1000)
    HEX_5_1000 = "0x" + format(5 ** 1000, "x") + "p1000"
    FORMS = (
        ("0x1p1000", P1000),
        ("0x2p1000", str(2 ** 1001)),
        ("0x1.0p1000", P1000),
        ("0x.8p1001", P1000),
        ("0x1p+1000", P1000),
        ("0X1P1000", P1000),
        ("0x1p-1000", SMALL),
        ("0x1.8p1000", str(3 * 2 ** 999)),
        ("0x1.8p-1000",
         "0." + "0" * 300 + str(3 * 5 ** 1001)),
        ("0x0p1000", "0"),
        ("0x0.0p-1000", "0"),
        ("0x0p100000", "0"),
        (HEX_5_1000, "1e1000"),
        (HEX_5_1000 + " dozen", "12e1000"),
        (HEX_5_1000 + " thousand", "1e1003"),
        (HEX_5_1000 + "%", "1e998"),
        ("%" + HEX_5_1000, "1e998"),
        (HEX_5_1000 + "/10", "1e999"),
        ("0x1p1000 dozen", str(12 * 2 ** 1000)),
        ("0x1p1000 thousand", str(1000 * 2 ** 1000)),
        ("0x1p1000/2", str(2 ** 999)),
    )

    def test_hex_float_past_999_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: p=999 already folded as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-" + str(2 ** 999),
                "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-0x1p999", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", f"seed-{self.P1000}",
                f"struct-{self.SMALL}")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-0x1p1000",
                    "struct-0x1p-1000")
        b2 = BasinRegistry()
        b2.claim("lane-1e1000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(f"lane-{self.HEX_5_1000}",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                (f"prism-{self.P1000}", "prism-0x1p1000"),
                (f"prism-{self.SMALL}",
                 "prism-0x1p-1000"),
                ("prism-1e1000",
                 f"prism-{self.HEX_5_1000}")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                (f"margin > {self.P1000}",
                 "margin > 0x1p1000"),
                (f"margin > {self.SMALL}",
                 "margin > 0x1p-1000"),
                ("margin > 1e1000",
                 f"margin > {self.HEX_5_1000}")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register(f"box-{self.P1000}", "falsifier one")
        h.record(f"box-{self.P1000}", "tie")
        with self.assertRaises(ValueError):
            h.register("box-0x1p1000", "falsifier one")
        self.assertEqual(
            h.record("box-0x1p1000", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active(f"box-{self.P1000}"))
        with self.assertRaises(ValueError):
            BlindRound([f"phoenix-{self.P1000}",
                        "phoenix-0x1p1000"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a dotted
        # tail, a trailing remainder, and an exponent
        # past the expansion bound stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", f"seed-{self.P1000}",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0x1p1001",
                 "seed-" + str(2 ** 1001)),
                ("lane-c", "seed-1e1000", "seed-1e1000"),
                ("lane-d", "seed-0x1p1000x",
                 "seed-1p1000x"),
                ("lane-e", "seed-0x1p1000th",
                 "seed-1p1000th"),
                ("lane-f", "seed-0x1p1000.5",
                 "seed-1p1000-5"),
                ("lane-g", "seed-0x1p1000 dozenx",
                 f"seed-{self.P1000}-dozenx"),
                ("lane-h", "seed-0x1p1000 and one",
                 f"seed-{self.P1000}-and-1"),
                ("lane-i", "seed-0x1p100000",
                 "seed-1p100000"),
                ("lane-j", "seed-0x1p4000",
                 "seed-1p4000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: 2**1000 is not 1e1000.
        h = HypothesisRegistry()
        h.register("chaos", f"margin > {self.P1000}")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1e1000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 1e1000")



class TestExpandedDenominator0514(unittest.TestCase):
    # 05:14 Dec 20: an expanded denominator claims
    # its exact quotient. Before, 1 over the expanded
    # 1e1000 never matched 1e-1000, 1 over the
    # expanded 1e-1000 never matched 1e1000, the
    # expanded spelling over itself was not 1, and
    # 1 over 25 followed by 999 zeros spelled its
    # quotient out instead of matching 4e-1001 --
    # while 1 over 3 followed by 999 zeros folded
    # to plain 0, a false merge (probe: all 30 gate
    # trials accepted on the 04:44 base, blocked
    # member submitted). Now the exact terminating
    # quotient claims as the sentinel token before
    # the composition loop, so dozen/thousand/
    # percent compose on the quotient with plain
    # precedence; a non-terminating quotient stays
    # piecewise, never 0.
    H = "1" + "0" * 1000
    SMALL = "0." + "0" * 999 + "1"
    GROUPED = ",".join(["1"] + ["000"] * 334)
    FORMS = (
        ("1/" + H, "1e-1000"),
        ("3/" + H, "3e-1000"),
        ("1/" + "2" + "0" * 1000, "5e-1001"),
        ("5/" + "2" + "0" * 1000, "25e-1001"),
        ("1.5/" + H, "15e-1001"),
        ("0/" + H, "0"),
        ("1,000/" + H, "1e-997"),
        ("1/" + GROUPED, "1e-1002"),
        ("1/" + SMALL, "1e1000"),
        ("3/" + SMALL, "3e1000"),
        (H + "/" + H, "1"),
        ("2" + "0" * 1000 + "/" + H, "2"),
        (H + "/" + "2" + "0" * 1000, "0.5"),
        (SMALL + "/" + H, "1e-2000"),
        (H + "/" + SMALL, "1e2000"),
        ("1/" + "25" + "0" * 999, "4e-1001"),
        ("1/25e999", "4e-1001"),
        ("1/1e1000", "1e-1000"),
        ("1/" + H + " dozen", "12e-1000"),
        ("1/" + H + " thousand", "1e-997"),
        ("1/" + H + "%", "1e-1002"),
        ("%1/" + H, "1e-1002"),
        ("1/" + H + " per pair", "5e-1001"),
    )

    def test_expanded_denominator_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: a denominator exponent of 999
        # already folded as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e-999", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-1/" + "1" + "0" * 999,
                    "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e-1000",
                "struct-1e1000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", f"seed-1/{self.H}",
                    f"struct-1/{self.SMALL}")
        b2 = BasinRegistry()
        b2.claim("lane-1e-1000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(f"lane-1/{self.H}",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1e-1000", f"prism-1/{self.H}"),
                ("prism-1e1000",
                 f"prism-1/{self.SMALL}"),
                ("prism-1", f"prism-{self.H}/{self.H}")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1e-1000",
                 f"margin > 1/{self.H}"),
                ("margin > 1e1000",
                 f"margin > 1/{self.SMALL}"),
                ("margin > 1",
                 f"margin > {self.H}/{self.H}")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1e-1000", "falsifier one")
        h.record("box-1e-1000", "tie")
        with self.assertRaises(ValueError):
            h.register(f"box-1/{self.H}",
                       "falsifier one")
        self.assertEqual(
            h.record(f"box-1/{self.H}", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1e-1000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1e-1000",
                        f"phoenix-1/{self.H}"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a non-terminating quotient
        # (piecewise, never 0), slash chains, a signed
        # denominator, and a trailing remainder stay
        # distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e-1000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-2/" + self.H,
                 "seed-2e-1000"),
                # 06:14: the non-terminating quotient
                # now claims its exact rational, still
                # distinct from plain 1e-1000.
                ("lane-c", "seed-1/" + "3" + "0" * 1000,
                 "seed-1e-1000-3"),
                ("lane-d",
                 "seed-1/" + "3" + "0" * 999,
                 "seed-1e-999-3"),
                ("lane-e", f"seed-1/{self.H}/2",
                 "seed-1-1e1000-2"),
                ("lane-f", f"seed-1/2/{self.H}",
                 "seed-0-5-1e1000"),
                ("lane-g", f"seed-1/-{self.H}",
                 "seed-1-1e1000"),
                # 05:44: the mixed sum now folds to
                # its expanded-decimal identity, still
                # distinct from plain 1e-1000.
                ("lane-h", f"seed-1 1/{self.H}",
                 "seed-" + "1" + "0" * 999 + "1e-1000"),
                ("lane-i", f"seed-1/{self.H} and one",
                 "seed-1e-1000-and-1")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: 1e-1000 is not 2 over expanded.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1e-1000")
        h.record("chaos", "falsified")
        spelling = "margin > 2/" + self.H
        out = h.register("chaos", spelling)
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], spelling)


class TestMixedExpandedDenominator0544(unittest.TestCase):
    # 05:44 Dec 20: a mixed sum over an expanded
    # denominator claims its exact sum. Before,
    # 1 1 over the expanded 1e1000 never matched
    # the expanded decimal 1.000...001, 1 1 over
    # the expanded 1e-1000 never matched 1 plus
    # 1e1000 spelled out, the expanded whole plus
    # a half was not its expanded decimal, and
    # dozen/percent composed on the quotient piece
    # alone (probe: all 30 gate trials accepted on
    # the 05:14 base, blocked member submitted).
    # Now the exact terminating sum claims as the
    # sentinel token the expanded decimal claims,
    # before the denominator pass, so dozen/
    # percent/per-pair compose on the sum with
    # plain precedence; a scale word right after
    # the denominator still binds the denominator,
    # as plain (1 1/2 thousand = 1.0005).
    H = "1" + "0" * 1000
    SMALL = "0." + "0" * 999 + "1"
    GROUPED = ",".join(["1"] + ["000"] * 334)
    SUM = "1." + "0" * 999 + "1"
    FORMS = (
        ("1 1/" + H, SUM),
        ("2 1/" + H, "2." + "0" * 999 + "1"),
        ("1 3/" + H, "1." + "0" * 999 + "3"),
        ("0 1/" + H, "1e-1000"),
        ("1 0/" + H, "1"),
        ("0 0/" + H, "0"),
        ("1,000 1/" + H, "1000." + "0" * 999 + "1"),
        ("1 1,000/" + H, "1." + "0" * 996 + "1"),
        ("1 1/" + GROUPED, "1." + "0" * 1001 + "1"),
        ("1 1/" + "2" + "0" * 1000,
         "1." + "0" * 1000 + "5"),
        ("1 1/" + SMALL, "1" + "0" * 999 + "1"),
        ("1 1/1e1000", SUM),
        ("1 1/2e999", "1." + "0" * 999 + "5"),
        ("1 1/25e999", "1." + "0" * 1000 + "4"),
        (H + " 1/2", H + ".5"),
        ("1e1000 1/2", H + ".5"),
        ("1 " + H + "/2", "5" + "0" * 998 + "1"),
        ("1 1/" + H + " dozen",
         "12." + "0" * 998 + "12"),
        ("1 1/" + H + "%", "0.01" + "0" * 999 + "1"),
        ("1 1/" + H + " percent",
         "0.01" + "0" * 999 + "1"),
        ("1 1/" + H + " per pair",
         "0.5" + "0" * 999 + "5"),
        ("%1 1/" + H, "0.01" + "0" * 999 + "1"),
    )

    def test_mixed_expanded_denominator_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: a denominator exponent of 999
        # already folded as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-" + "1." + "0" * 998
                + "1", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1 1/1e999", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", f"seed-{self.SUM}",
                f"struct-{self.SUM}")
        with self.assertRaises(ValueError):
            b.claim("lane-c", f"seed-1 1/{self.H}",
                    f"struct-1 1/{self.H}")
        b2 = BasinRegistry()
        b2.claim(f"lane-{self.SUM}", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(f"lane-1 1/{self.H}",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                (f"prism-{self.SUM}",
                 f"prism-1 1/{self.H}"),
                ("prism-" + "1" + "0" * 999 + "1",
                 f"prism-1 1/{self.SMALL}"),
                (f"prism-{self.H}.5",
                 f"prism-{self.H} 1/2")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                (f"margin > {self.SUM}",
                 f"margin > 1 1/{self.H}"),
                ("margin > " + "1" + "0" * 999 + "1",
                 f"margin > 1 1/{self.SMALL}"),
                (f"margin > {self.H}.5",
                 f"margin > {self.H} 1/2")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register(f"box-{self.SUM}", "falsifier one")
        h.record(f"box-{self.SUM}", "tie")
        with self.assertRaises(ValueError):
            h.register(f"box-1 1/{self.H}",
                       "falsifier one")
        self.assertEqual(
            h.record(f"box-1 1/{self.H}", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active(f"box-{self.SUM}"))
        with self.assertRaises(ValueError):
            BlindRound([f"phoenix-{self.SUM}",
                        f"phoenix-1 1/{self.H}"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a non-terminating sum,
        # slash chains, a signed denominator, a
        # decimal whole or numerator, a hyphen form,
        # a scale word binding the denominator, and
        # a trailing remainder stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", f"seed-{self.SUM}", "struct-a")
        for lane, seed in (
                ("lane-b", "seed-1"),
                ("lane-c", "seed-1 1/" + "3" + "0" * 1000),
                ("lane-d", f"seed-1 1/{self.H}/2"),
                ("lane-e", f"seed-1 1/-{self.H}"),
                ("lane-f", f"seed-1 .5/{self.H}"),
                ("lane-g", f"seed-1 1.5/{self.H}"),
                ("lane-h", f"seed-1.5 1/{self.H}"),
                ("lane-i", f"seed-1-1/{self.H}"),
                ("lane-j", f"seed-1 1/{self.H} thousand"),
                ("lane-k", f"seed-1 1/{self.H} and one")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertNotEqual(
                out["seed_family"],
                "seed-" + "1" + "0" * 999 + "1e-1000",
                msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: the sum is not 1.
        h = HypothesisRegistry()
        h.register("chaos", f"margin > {self.SUM}")
        h.record("chaos", "falsified")
        spelling = "margin > 1"
        out = h.register("chaos", spelling)
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"], spelling)


class TestNonterminatingQuotient0614(unittest.TestCase):
    # 06:14: a non-terminating quotient past the
    # float range claims its exact rational. Before,
    # 2e1000/6 never matched 1e1000/3, 1 over 3e-1000
    # never matched either, dozen/percent composed on
    # the denominator piece alone, and 1e1000 per
    # dozen stayed spelled (probe: all 30 gate trials
    # accepted on the 05:44 base, blocked member
    # submitted); 1e400/3, 1e998/3, 1e400 per dozen,
    # and 1e400 1/3 crashed normalization with
    # OverflowError, and 1e-400/3 underflowed to 0.
    # Now the reduced rational A e E / B claims as a
    # sentinel token in the composition loop, so
    # compositions rescale it exactly; within the
    # float range the float skeleton stands.
    H = "1" + "0" * 1000
    FORMS = (
        ("2e1000/6", "1e1000/3"),
        ("1e1001/30", "1e1000/3"),
        ("1/3e-1000", "1e1000/3"),
        (H + "/3", "1e1000/3"),
        ("1e1000/6", "5e999/3"),
        ("1/" + "3" + "0" * 1000, "1e-1000/3"),
        ("1/3e1000", "1e-1000/3"),
        ("1e1000/3 dozen", "4e1000"),
        ("1e1000/3%", "1e998/3"),
        ("%1e1000/3", "1e998/3"),
        ("1e1000/3 percent", "1e998/3"),
        ("1e1000/3 per pair", "5e999/3"),
        ("1e1000 per dozen", "25e998/3"),
        ("1e1000/3 thousand", "1e1003/3"),
        ("1e400/3", "2e400/6"),
        ("1" + "0" * 400 + "/3", "1e400/3"),
        ("1e400 per dozen", "25e398/3"),
        ("0 1e400/3", "1e400/3"),
        ("1e-400/3", "2e-400/6"),
    )

    def test_nonterminating_quotient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: within the float range the float
        # skeleton already folded, as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/3", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-2/6", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e1000/3",
                "struct-1e1000/3")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-2e1000/6",
                    "struct-1/3e-1000")
        b2 = BasinRegistry()
        b2.claim("lane-4e1000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1e1000/3 dozen",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1e1000/3", "prism-2e1000/6"),
                ("prism-1e1000/3", "prism-1/3e-1000"),
                ("prism-4e1000", "prism-1e1000/3 dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1e1000/3",
                 "margin > 2e1000/6"),
                ("margin > 1e1000/3",
                 "margin > 1/3e-1000"),
                ("margin > 1e-1000/3",
                 "margin > 1/" + "3" + "0" * 1000)):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1e1000/3", "falsifier one")
        h.record("box-1e1000/3", "tie")
        with self.assertRaises(ValueError):
            h.register("box-2e1000/6", "falsifier one")
        self.assertEqual(
            h.record("box-2e1000/6", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1e1000/3"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1e1000/3",
                        "phoenix-1/3e-1000"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a signed
        # denominator, a trailing remainder, and a
        # non-terminating sum within the float range
        # stay distinct; the tiny quotient is not 0.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1e1000/3", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1e1000/7",
                 "seed-1e1000-7"),
                ("lane-c", "seed-2e1000/3",
                 "seed-2e1000-3"),
                ("lane-d", "seed-1e999/3",
                 "seed-1e999-3"),
                ("lane-e", "seed-1e1000/3x",
                 "seed-1e1000-3x"),
                ("lane-f", "seed-1/-3e1000",
                 "seed-1-3e1000"),
                ("lane-g", "seed-1e1000/3 and one",
                 "seed-1e1000-3-and-1"),
                ("lane-h", "seed-1e-400/3",
                 "seed-1e-400-3")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: the quotient is not 1e1000.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1e1000/3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1e1000")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 1e1000")


class TestNonterminatingSentinelInrange0644(unittest.TestCase):
    # 06:44: a non-terminating quotient/sum within
    # the float range in sentinel spelling claims
    # the rational token and decodes to the plain
    # float skeleton. Before, 1e1000/3e1000 never
    # matched 1/3, the expanded spelling over the
    # expanded 3e1000 never matched either,
    # 1 1e1000/3e1000 was not 1 1/3, and
    # dozen/percent composed on the denominator
    # piece alone (probe: all 30 gate trials
    # accepted on the 06:14 base, blocked member
    # submitted).
    H = "1" + "0" * 1000
    T = "3" + "0" * 1000
    FORMS = (
        ("1e1000/3e1000", "1/3"),
        ("2e1000/6e1000", "1/3"),
        (H + "/" + T, "1/3"),
        ("1e1000/" + T, "1/3"),
        ("1e-1000/3e-1000", "1/3"),
        ("1e1000/3e999", "10/3"),
        ("1e999/3e1000", "1/30"),
        ("1e1000/3e692", "1e308/3"),
        ("1e-1000/3e-692", "1e-308/3"),
        ("999e1000/101e692", "999e1001/101e693"),
        ("1 1e1000/3e1000", "1 1/3"),
        ("0 1e1000/3e1000", "1/3"),
        ("1e1000/3e1000 dozen", "4"),
        ("1e1000/3e1000%", "1/300"),
        ("%1e1000/3e1000", "1/300"),
        ("1e1000/3e1000 per pair", "1/6"),
        ("1e1000/3e1000 thousand", "1000/3"),
        ("1 1e1000/3e1000 dozen", "16"),
        ("1 1e1000/3e1000%", "1/75"),
    )

    def test_sentinel_inrange_quotient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: no sentinel operand, already
        # folded exactly as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/3", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e999/3e999",
                    "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/3", "struct-1/3")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e1000/3e1000",
                    "struct-" + self.H + "/" + self.T)
        b2 = BasinRegistry()
        b2.claim("lane-4", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1e1000/3e1000 dozen",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1/3", "prism-1e1000/3e1000"),
                ("prism-1 1/3", "prism-1 1e1000/3e1000"),
                ("prism-4", "prism-1e1000/3e1000 dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1/3",
                 "margin > 1e1000/3e1000"),
                ("margin > 1/3",
                 "margin > 2e1000/6e1000"),
                ("margin > 1 1/3",
                 "margin > 1 1e1000/3e1000")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1/3", "falsifier one")
        h.record("box-1/3", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1e1000/3e1000",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1e1000/3e1000", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1/3"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1/3",
                        "phoenix-1e1000/3e1000"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a signed
        # denominator, a slash chain, and a trailing
        # remainder stay distinct; the magnitude-308
        # value past the float max spells its exact
        # rational, never a crash.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/3", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1e1000/7e1000",
                 "seed-0-14285714285714285"),
                ("lane-c", "seed-1e1000/3e1000x",
                 "seed-1e1000-3e1000x"),
                ("lane-d", "seed-1e1000/-3e1000",
                 "seed-1e1000-3e1000"),
                ("lane-e", "seed-1e1000/3e1000/2",
                 "seed-1e1000-3e1000-2"),
                ("lane-f", "seed-999e1000/101e692",
                 "seed-999e308-101")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: the quotient is not 1/7.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1/3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1/7")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 1/7")


class TestPlainQuotientComposition0714(unittest.TestCase):
    # 07:14: a plain/scientific non-terminating
    # quotient or mixed sum within the float range
    # claims the rational token, so compositions
    # rescale it exactly. Before, the plain spelling
    # folded to the float skeleton first and the
    # composition rescaled the float: 1/3% never
    # matched 1/300, 100/3% was not 1/3, 1/3 per
    # pair was not 1/6, 1 1/3% was not 1/75, and
    # 999e308/101 crashed normalization (probe: all
    # 30 gate trials accepted on the 06:44 base,
    # blocked member submitted).
    FORMS = (
        ("1/3%", "1/300"),
        ("1/3 percent", "1/300"),
        ("1/3 per cent", "1/300"),
        ("100/3%", "1/3"),
        ("33 1/3%", "1/3"),
        ("2/3%", "1/150"),
        ("1/7%", "1/700"),
        ("1/7 permille", "1/7000"),
        ("1/7 per thousand", "1/7000"),
        ("1/3 per million", "1/3000000"),
        ("1/7 ppm", "1/7000000"),
        ("1/3 per pair", "1/6"),
        ("1/3 per dozen", "1/36"),
        ("1 1/3%", "1/75"),
        ("2 1/3 per pair", "7/6"),
        ("1e2/3%", "1/3"),
        ("0.1/0.3%", "1/300"),
        ("1,000/3%", "10/3"),
        ("999e308/101", "999e1000/101e692"),
        ("1/3 thousand", "1/3000"),
        ("1/3 thousand %", "1/300000"),
        ("1/3 hundred thousand", "1/300000"),
        ("1/3 thousand dozen", "0.004"),
        ("1 1/3 thousand", "3001/3000"),
        ("one 1/3", "1 1/3"),
        ("first 1/3", "1 1/3"),
        ("1st 1/3", "1 1/3"),
        ("0x1 1/3", "1 1/3"),
        ("480 per 1/3", "1440"),
        ("480 per -1/24", "11520"),
    )

    def test_plain_quotient_composition_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: the sentinel spelling already
        # folded exactly as before (06:44), and an
        # unconsumed plain quotient keeps its float
        # skeleton.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/300", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1e1000/3e1000%",
                    "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/300", "struct-1/300")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1/3%",
                    "struct-1/3 percent")
        b2 = BasinRegistry()
        b2.claim("lane-1/6", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1/3 per pair",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1/300", "prism-1/3%"),
                ("prism-1/3", "prism-100/3%"),
                ("prism-1/75", "prism-1 1/3%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1/300",
                 "margin > 1/3%"),
                ("margin > 1/3",
                 "margin > 100/3%"),
                ("margin > 1/6",
                 "margin > 1/3 per pair")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1/300", "falsifier one")
        h.record("box-1/300", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1/3%",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1/3%", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1/300"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1/300",
                        "phoenix-1/3%"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a slash
        # chain, and a trailing remainder stay
        # distinct; the magnitude-308 value past the
        # float max spells its exact rational, never
        # a crash. A scale-word numerator composed
        # folded at 08:14, so its seed spells the
        # exact 10/3 skeleton, still distinct here.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/300", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1/7%",
                 "seed-0-0014285714285714286"),
                ("lane-c", "seed-1/3x",
                 "seed-0-3333333333333333x"),
                ("lane-d", "seed-1/3/2",
                 "seed-1-3-2"),
                ("lane-e", "seed-999e308/101",
                 "seed-999e308-101"),
                ("lane-f", "seed-1 thousand/3%",
                 "seed-3-3333333333333335")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: 1/3% is not 1/700.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1/300")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 1/700")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 1/700")


class TestSpelledFractionComposition0744(unittest.TestCase):
    # 07:44: a spelled fraction composed claims the
    # rational token, so compositions rescale it
    # exactly. Before, _fold_number_words ran after
    # the composition loop and folded one third to
    # the float skeleton first, so one third percent
    # never matched 1/300, two thirds percent was
    # not 1/150, one third per pair was not 1/6, one
    # and one third percent was not 1/75, and one
    # seventh thousand was not 1000/7 (probe: all 30
    # gate trials accepted on the 07:14 base,
    # blocked member submitted). The vulgar spelling
    # already folded exactly.
    FORMS = (
        ("one third percent", "1/300"),
        ("one third %", "1/300"),
        ("one third per cent", "1/300"),
        ("two thirds percent", "1/150"),
        ("one seventh percent", "1/700"),
        ("one third permyriad", "1/30000"),
        ("one third per million", "1/3000000"),
        ("one third ppm", "1/3000000"),
        ("one third parts per million", "1/3000000"),
        ("one twenty-first percent", "1/2100"),
        ("a third percent", "1/300"),
        ("one third per pair", "1/6"),
        ("one third per dozen", "1/36"),
        ("one third per two", "1/6"),
        ("one third per one third", "1"),
        ("one and one third percent", "1/75"),
        ("1 and one third percent", "1/75"),
        ("two and one third per pair", "7/6"),
        ("1 third percent", "1/300"),
        ("2 thirds percent", "1/150"),
        ("1,000 thirds percent", "10/3"),
        ("one seventh thousand", "1000/7"),
        ("one third hundred", "100/3"),
        ("one seventh dozen percent", "12/700"),
        ("one seventh gross percent", "144/700"),
        ("%one third", "1/300"),
        ("one third /2", "1/6"),
        ("one third", "1/3"),
        ("half percent", "0.005"),
        ("three quarters percent", "0.0075"),
        ("480 per one third", "1440"),
    )

    def test_spelled_fraction_composition_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: the vulgar spelling already
        # folded exactly as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/300", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-⅓%", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/300", "struct-1/300")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-one third percent",
                    "struct-one third percent")
        b2 = BasinRegistry()
        b2.claim("lane-1/6", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-one third per pair",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-1/300",
                 "prism-one third percent"),
                ("prism-1/150",
                 "prism-two thirds percent"),
                ("prism-1/75",
                 "prism-one and one third percent")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1/300",
                 "margin > one third percent"),
                ("margin > 1/150",
                 "margin > two thirds percent"),
                ("margin > 1/6",
                 "margin > one third per pair")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1/300", "falsifier one")
        h.record("box-1/300", "tie")
        with self.assertRaises(ValueError):
            h.register("box-one third percent",
                       "falsifier one")
        self.assertEqual(
            h.record("box-one third percent",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1/300"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-1/300",
                        "phoenix-one third percent"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a modulo
        # tail, plural per-count lookalikes, and a
        # trailing remainder stay distinct. A
        # scale-word numerator composed folded at
        # 08:14 (exact 10/3 skeleton, distinct here);
        # a chained composition after an in-range
        # rescale folded at 08:44 (one third percent
        # dozen is 0.04, distinct from 1/300 here).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1/300", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-one seventh percent",
                 "seed-0-0014285714285714286"),
                ("lane-c", "seed-one thirdx",
                 "seed-1-thirdx"),
                ("lane-d", "seed-one third per pairs",
                 "seed-0-3333333333333333-per-pairs"),
                ("lane-e", "seed-one third and one",
                 "seed-0-3333333333333333-and-1"),
                ("lane-f", "seed-1 thousand/3%",
                 "seed-3-3333333333333335"),
                ("lane-g",
                 "seed-one third percent dozens",
                 "seed-0-0033333333333333335-dozens")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: one third percent is not 1/700.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1/300")
        h.record("chaos", "falsified")
        out = h.register(
            "chaos", "margin > one seventh percent")
        self.assertEqual(out["version"], 2)
        self.assertEqual(
            out["falsifier"],
            "margin > one seventh percent")


class TestScaleWordNumeratorComposition0814(
        unittest.TestCase):
    # 08:14: a scale-word numerator composed claims
    # the rational token, so compositions rescale it
    # exactly. Before, digit scale claimed 1 thousand
    # as 1000 only after the composition loop, so the
    # fraction folded to the float skeleton first and
    # a composition rescaled the float: 1 thousand/3%
    # never matched 10/3, 1 hundred/3% was not 1/3,
    # 1 thousand/3 per pair was not 500/3,
    # 1 thousand/7 dozen stayed piecewise, and
    # 1.5 thousand/7% was not 15/7 (probe: all 30
    # gate trials accepted on the 07:44 base, blocked
    # member submitted). The plain spelling already
    # folded exactly.
    FORMS = (
        ("1 thousand/3%", "10/3"),
        ("1 thousand/3 percent", "10/3"),
        ("1 thousand/3 per cent", "10/3"),
        ("2 thousand/3%", "20/3"),
        ("1 thousand/7 percent", "10/7"),
        ("1 hundred/3%", "1/3"),
        ("1 million/3%", "10000/3"),
        ("1 thousand/3 permyriad", "1/30"),
        ("1 thousand/3 per million", "1/3000"),
        ("1 thousand/3 ppm", "1/3000"),
        ("1 thousand/3 parts per million", "1/3000"),
        ("1 thousand/3 per pair", "500/3"),
        ("1 thousand/3 per dozen", "250/9"),
        ("1 thousand/3 dozen", "4000"),
        ("1 thousand/7 dozen", "12000/7"),
        ("1 thousand/7 gross", "144000/7"),
        ("1 thousand/3 dozen percent", "40"),
        ("1.5 thousand/7%", "15/7"),
        (".5 thousand/3%", "5/3"),
        ("1,000 thousand/3%", "10000/3"),
        ("1 000 thousand/3%", "10000/3"),
        ("one thousand/3%", "10/3"),
        ("five hundred/3%", "5/3"),
        ("thousand/3%", "10/3"),
        ("5 hundred thousand/3%", "5000/3"),
        ("1 thousand thousand/3%", "10000/3"),
        ("1 hundred thousand/3%", "1000/3"),
        ("1st thousand/3%", "10/3"),
        ("%1 thousand/3", "10/3"),
        ("-1 thousand/3%", "-10/3"),
        ("1 thousand/3.5%", "20/7"),
        # Boundary: a denominator scale tail binds
        # the denominator, an unconsumed quotient
        # keeps its float skeleton, and a terminating
        # quotient keeps its exact decimal, as in the
        # plain flow.
        ("1 thousand/7 thousand", "1/7"),
        ("1 thousand/7 hundred", "10/7"),
        ("1 thousand/3", "1000/3"),
        ("1 thousand/2%", "5"),
        ("1 thousand/8 percent", "1.25"),
    )

    def test_scale_word_numerator_composition_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")
        # Boundary: the plain spelling already
        # folded exactly as before.
        b = BasinRegistry()
        b.claim("lane-a", "seed-10/3", "struct")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1000/3%", "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-10/3", "struct-10/3")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1 thousand/3%",
                    "struct-1 thousand/3%")
        b2 = BasinRegistry()
        b2.claim("lane-500/3", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1 thousand/3 per pair",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-10/3",
                 "prism-1 thousand/3%"),
                ("prism-1/3",
                 "prism-1 hundred/3%"),
                ("prism-12000/7",
                 "prism-1 thousand/7 dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 10/3",
                 "margin > 1 thousand/3%"),
                ("margin > 1/3",
                 "margin > 1 hundred/3%"),
                ("margin > 500/3",
                 "margin > 1 thousand/3 per pair")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-10/3", "falsifier one")
        h.record("box-10/3", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1 thousand/3%",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1 thousand/3%",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-10/3"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-10/3",
                        "phoenix-1 thousand/3%"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined letters, a modulo
        # tail, plural per-count lookalikes, and a
        # trailing remainder stay distinct. A chained
        # composition after an in-range rescale folded
        # at 08:44 (1 thousand/3% dozen is 40).
        b = BasinRegistry()
        b.claim("lane-a", "seed-10/3", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1 thousand/7%",
                 "seed-1-4285714285714286"),
                ("lane-c", "seed-1 thousandx/3%",
                 "seed-1-thousandx-0-03"),
                ("lane-d", "seed-1 thousand/3 per pairs",
                 "seed-333-3333333333333-per-pairs"),
                ("lane-e", "seed-1 thousand/3 and one",
                 "seed-333-3333333333333-and-1"),
                ("lane-f", "seed-1 thousand/3% dozens",
                 "seed-3-3333333333333335-dozens"),
                ("lane-g", "seed-1/3% dozenx",
                 "seed-0-0033333333333333335-dozenx")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        # Distinct falsifier still allowed, stored
        # verbatim: 1 thousand/3% is not 20/7.
        h = HypothesisRegistry()
        h.register("chaos", "margin > 10/3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 20/7")
        self.assertEqual(out["version"], 2)
        self.assertEqual(out["falsifier"],
                         "margin > 20/7")


class TestChainedComposition0844(unittest.TestCase):
    # 08:44: a chained composition after an in-range
    # rescale claims exactly. Before, the first
    # composition on the rational token landing
    # within the float range spelled the float
    # skeleton, so a second composition stayed
    # piecewise: 1/3% dozen never matched 0.04,
    # 1 thousand/3% dozen was not 40, 1/3% per pair
    # was not 1/600, one third percent dozen stayed
    # piecewise (the words pass folded the bare dozen
    # to 12 first), and 1/7 dozen percent was not
    # 3/175 (probe: all 30 gate trials accepted on
    # the 08:14 base, blocked member submitted).
    FORMS = (
        ("1/3% dozen", "0.04"),
        ("1/3 percent dozen", "0.04"),
        ("1/3% gross", "0.48"),
        ("1/3% thousand", "10/3"),
        ("1/3% per pair", "1/600"),
        ("1/3% per dozen", "1/3600"),
        ("1/7% dozen", "3/175"),
        ("2/3% dozen", "0.08"),
        ("1 thousand/3% dozen", "40"),
        ("10/3% dozen", "0.4"),
        ("1/3 per pair percent", "1/600"),
        ("1/3 per pair dozen", "2"),
        ("1/7 dozen percent", "3/175"),
        ("1/7 dozen thousand", "12000/7"),
        ("one third thousand dozen", "4000"),
        ("%1/3 dozen", "0.04"),
        ("one third percent dozen", "0.04"),
        ("one third per pair percent", "1/600"),
        ("one third percent per pair", "1/600"),
        ("one third thousand percent", "10/3"),
        ("1 1/3% dozen", "0.16"),
        ("1/3% dozen percent", "0.0004"),
        ("1/3% dozen dozen", "0.48"),
        ("1/3 percent percent", "1/30000"),
        ("1/7% dozen thousand", "120/7"),
        ("1/3% /2", "1/600"),
        ("one third percent /2", "1/600"),
        ("50% dozen", "6"),
        ("1/2% dozen", "0.06"),
        ("50 percent dozen percent", "0.06"),
        ("one third percent dozen percent", "0.0004"),
        ("one third per pair dozen", "2"),
        # Boundary: a scale tail binds a plain
        # denominator, an unconsumed token keeps its
        # float skeleton, and a single composition is
        # unchanged.
        ("1/3 thousand percent", "1/300000"),
        ("1/3 thousand dozen", "0.004"),
        ("1/3%", "1/300"),
        ("1/3", "1/3"),
        ("one third dozen percent", "0.04"),
    )

    def test_chained_composition_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.04", "struct-0.04")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1/3% dozen",
                    "struct-1/3% dozen")
        b2 = BasinRegistry()
        b2.claim("lane-40", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1 thousand/3% dozen",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.04", "prism-1/3% dozen"),
                ("prism-40",
                 "prism-1 thousand/3% dozen"),
                ("prism-1/600", "prism-1/3% per pair")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.04",
                 "margin > 1/3% dozen"),
                ("margin > 40",
                 "margin > 1 thousand/3% dozen"),
                ("margin > 1/600",
                 "margin > 1/3% per pair")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.04", "falsifier one")
        h.record("box-0.04", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1/3% dozen",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1/3% dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.04"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-0.04",
                        "phoenix-1/3% dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, plural/joined lookalikes, a
        # modulo tail, a literal digit or spelled
        # cardinal after the tail, a slash chain, and
        # a per-divisor scale tail stay distinct.
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.04", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1/7% dozen",
                 "seed-0-017142857142857144"),
                ("lane-c", "seed-1/3% dozens",
                 "seed-0-0033333333333333335-dozens"),
                ("lane-d", "seed-1/3% dozenx",
                 "seed-0-0033333333333333335-dozenx"),
                ("lane-e", "seed-one third percent twelve",
                 "seed-0-0033333333333333335-12"),
                ("lane-f", "seed-one third percent 12",
                 "seed-0-0033333333333333335-12"),
                ("lane-g", "seed-480 per 2 hundred dozen",
                 "seed-0-2"),
                ("lane-h", "seed-1/3/2", "seed-1-3-2")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.04")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 0.05")
        self.assertEqual(out["version"], 2)


class TestPlainQuotientPerDivisor0914(unittest.TestCase):
    # 09:14: a plain/scale quotient over a spelled
    # per-divisor claims exactly. Before, the quotient
    # claimed the rational token in the first
    # composition loop, before the number-words pass,
    # and that pass did not recognize a sentinel token
    # as a numerator, so per two folded to a literal
    # per 2 (which stays piecewise) instead of the
    # sentinel exact divisor: 1000/3 per two never
    # matched 500/3, 1 thousand/3 per two was not
    # 500/3, 1/3 per two was not 1/6, 1/3 dozen per
    # two stayed 4-per-2, and 1000/3% per two was not
    # 5/3 (probe: all 30 gate trials accepted on the
    # 08:44 base, blocked member submitted). A digit
    # or spelled numerator already divided exactly.
    FORMS = (
        ("1000/3 per two", "500/3"),
        ("1/3 per two", "1/6"),
        ("2/3 per two", "1/3"),
        ("1 1/3 per two", "2/3"),
        ("1000/3 per twenty-four", "1000/72"),
        ("1000/3 per one third", "1000"),
        ("1000/3 per half", "2000/3"),
        ("1000/3 per minus two", "-500/3"),
        ("1000/3 parts per two", "500/3"),
        ("1000/3 per two dozen", "1000/72"),
        ("1000/3 per a dozen", "250/9"),
        ("1000/3 per hundred", "10/3"),
        ("1000/3 per second", "500/3"),
        ("1000/3 per 2nd", "500/3"),
        ("1000/3 per 2 hundred", "5/3"),
        ("1000/3 per two hundred", "5/3"),
        ("1000/3 per two point five", "400/3"),
        ("1 thousand/3 per two", "500/3"),
        ("1 hundred/3 per two", "50/3"),
        ("1000/3% per two", "5/3"),
        ("1/3% per two", "1/600"),
        ("1/3 dozen per two", "2"),
        ("1000/3 per two percent", "5/3"),
        ("1000/3 per two dozen percent", "5/36"),
        ("1000/3 per two per pair", "250/3"),
        ("1000/3 per two per two", "250/3"),
        ("1e1000 per two", "5e999"),
        ("1e1000 per two dozen", "1e1000/24"),
        ("1e1000 per minus two", "-5e999"),
        ("-1000/3 per two", "-500/3"),
        # Boundary: unconsumed and already-exact
        # spellings are unchanged.
        ("1000/3", "1000/3"),
        ("one third per two", "1/6"),
        ("480 per two", "240"),
        ("1000/3 per pair", "500/3"),
    )

    def test_plain_quotient_per_divisor_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-500/3", "struct-500/3")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-1000/3 per two",
                    "struct-1000/3 per two")
        b2 = BasinRegistry()
        b2.claim("lane-500/3", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1 thousand/3 per two",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-500/3",
                 "prism-1000/3 per two"),
                ("prism-1/6", "prism-1/3 per two"),
                ("prism-2", "prism-1/3 dozen per two")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 500/3",
                 "margin > 1000/3 per two"),
                ("margin > 1/6",
                 "margin > 1/3 per two"),
                ("margin > 5/3",
                 "margin > 1000/3% per two")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-500/3", "falsifier one")
        h.record("box-500/3", "tie")
        with self.assertRaises(ValueError):
            h.register("box-1000/3 per two",
                       "falsifier one")
        self.assertEqual(
            h.record("box-1000/3 per two",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-500/3"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-500/3",
                        "phoenix-1000/3 per two"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a literal per 2, a zero
        # divisor, plural/joined lookalikes, a
        # remainder after the divisor, a percent-sign
        # tail, and a hyphen tail stay distinct; a
        # bare per two with no numerator keeps its
        # piecewise fold.
        b = BasinRegistry()
        b.claim("lane-a", "seed-500/3", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1000/3 per 2",
                 "seed-333-3333333333333-per-2"),
                ("lane-c", "seed-1000/3 per zero",
                 "seed-333-3333333333333-per-0"),
                ("lane-d", "seed-1000/3 per twos",
                 "seed-333-3333333333333-per-twos"),
                ("lane-e", "seed-1000/3 per twox",
                 "seed-333-3333333333333-per-twox"),
                ("lane-f", "seed-1000/3 per two and one",
                 "seed-166-66666666666666-and-1"),
                ("lane-g", "seed-1000/3 per two%",
                 "seed-16666-666666666668"),
                ("lane-h", "seed-1000/3 per two-rate",
                 "seed-333-3333333333333-per-2-rate"),
                ("lane-i", "seed-widgets per two",
                 "seed-widgets-per-2")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 500/3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 500/4")
        self.assertEqual(out["version"], 2)


class TestWordMinusQuotient0944(unittest.TestCase):
    # 09:44: a word-minus (sign word) before a digit
    # quotient claims exactly. Before, the sign word
    # sat in _NUMBERISH_BEFORE, so the quotient never
    # claimed the rational sentinel token and a
    # composition after it rescaled the float
    # skeleton: minus 1000/3% never matched minus
    # 10/3, minus 1000/3 per two was not minus 500/3,
    # minus 1/3 percent was not minus 1/300, minus
    # 1 thousand/3% was not minus 10/3, and minus
    # 1000/3% dozen stayed minus-39.999999999999996
    # (probe: all 30 gate trials accepted on the
    # 09:14 base, blocked member submitted). The
    # plain quotient spelling already claimed exactly.
    FORMS = (
        ("minus 1000/3%", "minus 10/3"),
        ("minus 1000/3 per two", "minus 500/3"),
        ("minus 1000/3 per pair", "minus 500/3"),
        ("minus 1/3 percent", "minus 1/300"),
        ("minus 1/3%", "minus 1/300"),
        ("minus 1000/3% dozen", "minus 40"),
        ("minus 1000/3% per two", "minus 5/3"),
        ("plus 1000/3%", "plus 10/3"),
        ("negative 1000/3%", "negative 10/3"),
        ("one minus 1000/3%", "one minus 10/3"),
        ("seed-minus-1000/3%", "seed-minus-10/3"),
        ("minus-1000/3%", "minus-10/3"),
        ("minus 1 thousand/3%", "minus 10/3"),
        ("minus 1 hundred/3%", "minus 1/3"),
        ("minus 1 1/3%", "minus 1/75"),
        # Boundary: unconsumed and already-exact
        # spellings are unchanged, and a sign word
        # right after per keeps the plain
        # per-signed-fraction divisor flow.
        ("minus 1000/3", "minus 1000/3"),
        ("minus 2/3", "minus 0.6666666666666666"),
        ("minus 1/3 thousand", "minus 1/3000"),
        ("480 per minus 1/3", "1440"),
        ("480 per minus 1000/3", "1.44"),
        ("1000/3%", "10/3"),
    )

    def test_word_minus_quotient_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-minus 10/3",
                "struct-minus 10/3")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-minus 1000/3%",
                    "struct-minus 1000/3%")
        b2 = BasinRegistry()
        b2.claim("lane-minus 10/3", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-minus 1 thousand/3%",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-minus 10/3",
                 "prism-minus 1000/3%"),
                ("prism-minus 500/3",
                 "prism-minus 1000/3 per two"),
                ("prism-minus 40",
                 "prism-minus 1000/3% dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > minus 10/3",
                 "margin > minus 1000/3%"),
                ("margin > minus 500/3",
                 "margin > minus 1000/3 per two"),
                ("margin > minus 1/300",
                 "margin > minus 1/3 percent")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-minus 10/3", "falsifier one")
        h.record("box-minus 10/3", "tie")
        with self.assertRaises(ValueError):
            h.register("box-minus 1000/3%",
                       "falsifier one")
        self.assertEqual(
            h.record("box-minus 1000/3%",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-minus 10/3"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-minus 10/3",
                        "phoenix-minus 1000/3%"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, the sign word itself, a
        # joined lookalike, a remainder after the
        # composition, a zero denominator, and a
        # slash chain stay distinct; a sign word
        # right after per and a per-fraction divisor
        # with a scale-word numerator keep their
        # piecewise fold (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-minus 10/3", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-minus 11/3",
                 "seed-minus-3-6666666666666665"),
                ("lane-c", "seed-10/3",
                 "seed-3-3333333333333335"),
                ("lane-d", "seed-plus 10/3",
                 "seed-plus-3-3333333333333335"),
                ("lane-e", "seed-minus 1000/3",
                 "seed-minus-333-3333333333333"),
                ("lane-f", "seed-minus 5",
                 "seed-minus-5"),
                ("lane-g", "seed-minus five",
                 "seed-5"),
                ("lane-h", "seed-minusx 1000/3%",
                 "seed-minusx-3-3333333333333335"),
                ("lane-i",
                 "seed-minus 1000/3% and one",
                 "seed-minus-3-3333333333333335-and-1"),
                ("lane-j", "seed-minus 1000/0%",
                 "seed-minus-1000-0"),
                ("lane-k", "seed-minus 1000/3/2",
                 "seed-minus-1000-3-2"),
                ("lane-l", "seed-per minus 1000/3%",
                 "seed-per-minus-3-333333333333333"),
                ("lane-m", "seed-480 per 1 thousand/3",
                 "seed-1-44")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > minus 10/3")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > minus 11/3")
        self.assertEqual(out["version"], 2)


class TestPerSignPercent1014(unittest.TestCase):
    # 10:14: a sign word right after per with an
    # attached percent-sign tail claims exactly.
    # Before, the signed fraction divisor claim
    # refused the percent sign, so the fraction
    # folded to its float skeleton and the sign
    # word stayed literal: 480 per minus 1000/3%
    # never matched 144, 480 per minus 1/3% was
    # not 144000, 480 per minus 1 1/3% was not
    # 36000, and 480 per minus one third% was
    # not 144000 (probe: all 30 gate trials
    # accepted on the 09:44 base, blocked member
    # submitted). The percent-word tail already
    # divided exactly.
    FORMS = (
        ("480 per minus 1000/3%", "144"),
        ("480 per minus 1000/3%", "480 per minus 10/3"),
        ("480 per plus 1000/3%", "144"),
        ("480 per negative 1000/3%", "144"),
        ("480 per -1000/3%", "144"),
        ("480 per +1000/3%", "144"),
        ("480 per minus 1/3%", "144000"),
        ("480 per minus 2/3‰", "720000"),
        ("480 per minus 1000/3‱", "14400"),
        ("480 per minus 1000/3٪", "144"),
        ("480 per minus 1,000/3%", "144"),
        ("480 per minus 1 000/3%", "144"),
        ("480 per minus 1000.0/3%", "144"),
        ("480 per minus 1000/3% and one", "144 and 1"),
        ("480 per minus 1000/3% eggs", "144 eggs"),
        ("480 per minus 1000/3% per two", "72"),
        ("480 per minus 1000/3% percent", "1.44"),
        ("480 per minus 1 1/3%", "36000"),
        ("480 per minus one third%", "144000"),
        ("480 per minus half%", "96000"),
        ("four hundred eighty per minus 1000/3%",
         "144"),
        ("1000/3 per minus 1000/3%", "100"),
        ("60% per minus 1000/3%", "0.18"),
        # Boundary: already-exact spellings are
        # unchanged.
        ("480 per minus 1000/3", "1.44"),
        ("480 per minus 1/3", "1440"),
        ("480 per minus 1000/3 percent", "0.0144"),
        ("480 per minus 1000/3 %", "0.0144"),
        ("480 per minus 1000/3 dozen", "0.12"),
        ("minus 1000/3%", "minus 10/3"),
    )

    def test_per_sign_percent_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-144", "struct-144")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per minus 1000/3%",
                    "struct-480 per minus 1000/3%")
        b2 = BasinRegistry()
        b2.claim("lane-144", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per minus 1000/3%",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-144",
                 "prism-480 per minus 1000/3%"),
                ("prism-144000",
                 "prism-480 per minus 1/3%"),
                ("prism-36000",
                 "prism-480 per minus 1 1/3%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > -144",
                 "margin > 480 per minus 1000/3%"),
                ("margin > -144000",
                 "margin > 480 per minus 1/3%"),
                ("margin > 144",
                 "margin > 480 per plus 1000/3%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-144", "falsifier one")
        h.record("box-144", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per minus 1000/3%",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per minus 1000/3%",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-144"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-144",
                        "phoenix-480 per minus "
                        "1000/3%"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a joined lookalike, a
        # second percent sign, a zero
        # numerator/denominator, and a slash
        # chain stay distinct; a
        # composing count/scale word after the
        # sign, and a per-fraction divisor with
        # a scale-word numerator keep their
        # piecewise fold (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-144", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-145", "seed-145"),
                ("lane-c", "seed-1.44", "seed-1-44"),
                ("lane-d",
                 "seed-480 per minusx 1000/3%",
                 "seed-480-per-minusx-"
                 "3-3333333333333335"),
                ("lane-e",
                 "seed-480 per minus 1000/3%x",
                 "seed-480-per-minus-"
                 "333-3333333333333-10"),
                ("lane-f",
                 "seed-480 per minus 1000/3%%",
                 "seed-480-per-minus-"
                 "333-3333333333333"),
                ("lane-g",
                 "seed-480 per minus 1000/0%",
                 "seed-480-per-minus-1000-0"),
                ("lane-h",
                 "seed-480 per minus 0/3%",
                 "seed-480-per-minus-0"),
                ("lane-i",
                 "seed-480 per minus 1000/3/2",
                 "seed-480-per-minus-1000-3-2"),
                ("lane-k",
                 "seed-480 per minus 1000/3% dozen",
                 "seed-12"),
                ("lane-l",
                 "seed-480 per minus 1000/3% "
                 "thousand",
                 "seed-0-144"),
                ("lane-m",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > -144")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > -145")
        self.assertEqual(out["version"], 2)


class TestPerUnsignedPercent1044(unittest.TestCase):
    # 10:44: an unsigned per quotient with an
    # attached percent-sign tail claims exactly.
    # The unsigned fraction divisor already
    # divided (480 per 1000/3 is 1.44, 480 per
    # one third is 1440) and the signed form
    # divided since 10:14, but the percent-sign
    # claim was signed-only, so 480 per 1000/3%
    # never matched 144, 480 per 1/3% was not
    # 144000, 480 per 1 1/3% was not 36000,
    # 480 per one third% was not 144000, and
    # 480 per half% was not 96000 (probe: all
    # 30 gate trials accepted on the 10:14
    # base, blocked member submitted).
    FORMS = (
        ("480 per 1000/3%", "144"),
        ("480 per 1000/3%", "480 per 10/3"),
        ("480 per 1/3%", "144000"),
        ("480 per 2/3\u2030", "720000"),
        ("480 per 1000/3\u2031", "14400"),
        ("480 per 1000/3\u066a", "144"),
        ("480 per 1,000/3%", "144"),
        ("480 per 1 000/3%", "144"),
        ("480 per 1000.0/3%", "144"),
        ("480 per 1000/3% and one", "144 and 1"),
        ("480 per 1000/3% eggs", "144 eggs"),
        ("480 per 1000/3% per two", "72"),
        ("480 per 1000/3% percent", "1.44"),
        ("480 per 1 1/3%", "36000"),
        ("480 per one third%", "144000"),
        ("480 per half%", "96000"),
        ("four hundred eighty per 1000/3%", "144"),
        ("1000/3 per 1000/3%", "100"),
        ("60% per 1000/3%", "0.18"),
        # Boundary: already-exact spellings are
        # unchanged.
        ("480 per 1000/3", "1.44"),
        ("480 per 1/3", "1440"),
        ("480 per 1000/3 percent", "0.0144"),
        ("480 per 1000/3 %", "0.0144"),
        ("480 per minus 1000/3%", "144"),
    )

    def test_per_unsigned_percent_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-144", "struct-144")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-480 per 1000/3%",
                    "struct-480 per 1000/3%")
        b2 = BasinRegistry()
        b2.claim("lane-144", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 1000/3%",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-144", "prism-480 per 1000/3%"),
                ("prism-144000",
                 "prism-480 per 1/3%"),
                ("prism-36000",
                 "prism-480 per 1 1/3%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 144",
                 "margin > 480 per 1000/3%"),
                ("margin > 144000",
                 "margin > 480 per 1/3%"),
                ("margin > 96000",
                 "margin > 480 per half%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-144", "falsifier one")
        h.record("box-144", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 1000/3%",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1000/3%",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-144"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-144",
                        "phoenix-480 per 1000/3%"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a joined lookalike, a
        # second percent sign, a zero
        # numerator/denominator, and a slash
        # chain stay distinct; a composing
        # count/scale word after the sign, a
        # per-fraction divisor with a scale-word
        # numerator keep their piecewise fold
        # (residual, not claimed; a plain
        # unsigned divisor percent tail is
        # claimed since 11:14).
        b = BasinRegistry()
        b.claim("lane-a", "seed-144", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-145", "seed-145"),
                ("lane-c", "seed-1.44", "seed-1-44"),
                ("lane-d", "seed-480 per 1000/3%x",
                 "seed-480-per-333-3333333333333-10"),
                ("lane-e", "seed-480 per 1000/3%%",
                 "seed-480-per-333-3333333333333"),
                ("lane-f", "seed-480 per 1000/0%",
                 "seed-480-per-1000-0"),
                ("lane-g", "seed-480 per 0/3%",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per 1000/3/2",
                 "seed-480-per-1000-3-2"),
                ("lane-i",
                 "seed-480 per 1000/3% dozen",
                 "seed-12"),
                ("lane-j",
                 "seed-480 per 1000/3% thousand",
                 "seed-0-144"),
                ("lane-k", "seed-480 per 1 thousand/3",
                 "seed-1-44")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 144")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 145")
        self.assertEqual(out["version"], 2)


class TestPerPlainPercent1114(unittest.TestCase):
    # 11:14: a plain (non-fraction) per divisor
    # with an attached percent-sign tail claims
    # exactly. The spelled plain divisor already
    # divided (480 per two is 240), the signed
    # plain digit divisor divided (480 per
    # minus 2), an attached sign binds a
    # standalone plain value (2% is 0.02), and
    # the fraction divisor claimed the sign
    # since 10:44, but no plain branch did, so
    # 480 per 2% never matched 24000, 480 per
    # two% was not 24000, 480 per minus 2% was
    # not -24000, 480 per 2 dozen% was not
    # 2000, and 480 per second% was not 24000
    # (probe: all 30 gate trials accepted on
    # the 10:44 base, blocked member
    # submitted). An unsigned plain digit
    # divisor with no sign (480 per 2) stays
    # piecewise by design.
    FORMS = (
        ("480 per 2%", "24000"),
        ("480 per two%", "24000"),
        ("480 per minus 2%", "-24000"),
        ("480 per -2%", "-24000"),
        ("480 per +2%", "24000"),
        ("480 per plus 2%", "24000"),
        ("480 per minus two%", "-24000"),
        ("480 per 2 dozen%", "2000"),
        ("480 per two dozen%", "2000"),
        ("480 per dozen%", "4000"),
        ("480 per minus dozen%", "-4000"),
        ("480 per half a dozen%", "8000"),
        ("480 per a dozen%", "4000"),
        ("480 per 2 hundred%", "240"),
        ("480 per two hundred%", "240"),
        ("480 per hundred%", "480"),
        ("480 per minus hundred%", "-480"),
        ("480 per thousand%", "48"),
        ("480 per a hundred%", "480"),
        ("480 per 2 hundredth%", "2400000"),
        ("480 per 2nd%", "24000"),
        ("480 per second%", "24000"),
        ("480 per hundredth%", "480"),
        ("480 per 2nd hundred%", "240"),
        ("480 per second hundred%", "240"),
        ("480 per 2nd dozen%", "2000"),
        ("480 per second dozen%", "2000"),
        ("480 per 2nd hundredth%", "2400000"),
        ("480 per 2.5%", "19200"),
        ("480 per two point five%", "19200"),
        ("480 per two and a half%", "19200"),
        ("480 per 1,000%", "48"),
        ("480 per 1 000%", "48"),
        ("480 per minus 1 000%", "-48"),
        ("480 per 1,000th%", "48"),
        ("480 per twenty-four%", "2000"),
        ("480 per 2\u2030", "240000"),
        ("480 per 2\u2031", "2400000"),
        ("480 per 2\u066a", "24000"),
        ("480 per 2% eggs", "24000 eggs"),
        ("480 per 2% per two", "12000"),
        ("480 per 2% percent", "240"),
        ("four hundred eighty per 2%", "24000"),
        # Boundary: already-exact spellings are
        # unchanged, and an unsigned plain digit
        # divisor with no sign stays piecewise.
        ("480 per two", "240"),
        ("480 per minus 2", "-240"),
        ("480 per 1/2%", "96000"),
    )

    def test_per_plain_percent_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct-24000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-480 per 2%",
                    "struct-480 per 2%")
        b2 = BasinRegistry()
        b2.claim("lane-24000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2%",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-24000", "prism-480 per 2%"),
                ("prism-24000",
                 "prism-480 per two%"),
                ("prism-2000",
                 "prism-480 per 2 dozen%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 24000",
                 "margin > 480 per 2%"),
                ("margin > 2000",
                 "margin > 480 per 2 dozen%"),
                ("margin > 480",
                 "margin > 480 per hundred%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-24000", "falsifier one")
        h.record("box-24000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2%",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2%",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-24000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-24000",
                        "phoenix-480 per 2%"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a joined lookalike, a
        # second percent sign, and a zero divisor
        # stay distinct; an unsigned plain digit
        # divisor with no sign, a composing
        # count/scale word after the sign and a
        # per-fraction divisor with a scale-word
        # numerator keep their piecewise fold
        # (residual, not claimed). A spaced
        # percent sign after an unsigned plain
        # digit divisor claims since 11:44.
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-240", "seed-240"),
                ("lane-c", "seed-480 per 3%",
                 "seed-16000"),
                ("lane-d", "seed-480 per 2%%",
                 "seed-480-per-2"),
                ("lane-e", "seed-480 per 2%x",
                 "seed-480-per-2-10"),
                ("lane-f", "seed-480 per 0%",
                 "seed-480-per-0"),
                ("lane-g", "seed-480 per two%%",
                 "seed-480-per-2"),
                ("lane-h", "seed-480 per 2",
                 "seed-480-per-2"),
                ("lane-i", "seed-480 per 2% dozen",
                 "seed-2000"),
                ("lane-j",
                 "seed-480 per minus 2% dozen",
                 "seed-2000"),
                ("lane-k", "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-l", "seed-480 per 2 %",
                 "seed-24000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 24000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 24001")
        self.assertEqual(out["version"], 2)


class TestPerSpacedPercent1144(unittest.TestCase):
    # 11:44: an unsigned plain digit per divisor
    # with a spaced percent sign claims exactly.
    # A spaced sign binds a standalone plain value
    # (2 % is 0.02) and an attached sign claimed
    # this divisor since 11:14 (480 per 2% is
    # 24000), but the unsigned plain digit divisor
    # does not divide with no sign, so the spaced
    # sign folded piecewise after a literal per:
    # 480 per 2 % never matched 24000, 480 per
    # 24 % was not 2000, 480 per 2.5 % was not
    # 19200, 480 per 1,000 % was not 48, and
    # 480 per 2 permille-sign was not 240000
    # (probe: all 30 gate trials accepted on the
    # 11:14 base, blocked member submitted).
    # Every other divisor form already divides,
    # so a spaced sign there stays percent of
    # the quotient.
    FORMS = (
        ("480 per 2 %", "24000"),
        ("480 per 24 %", "2000"),
        ("480 per 2.5 %", "19200"),
        ("480 per 1,000 %", "48"),
        ("480 per 1 000 %", "48"),
        ("480 per .5 %", "96000"),
        ("480 per 2  %", "24000"),
        ("480 per 2\t%", "24000"),
        ("480 per 2 \u2030", "240000"),
        ("480 per 2 \u2031", "2400000"),
        ("480 per 2 \u066a", "24000"),
        ("480 per 2 % eggs", "24000 eggs"),
        ("480 per 2 % per two", "12000"),
        ("480 per 2 % percent", "240"),
        ("480 per 2 % %", "240"),
        ("four hundred eighty per 2 %", "24000"),
        ("480 per 2 % and one", "24000 and 1"),
        # Boundary: already-exact spellings are
        # unchanged, including a spaced sign as
        # percent of an already-divided quotient,
        # and an unsigned plain digit divisor with
        # no sign stays piecewise by design.
        ("480 per 2%", "24000"),
        ("480 per two %", "2.4"),
        ("480 per minus 2 %", "2.4"),
        ("480 per 1000/3 %", "0.0144"),
        ("480 per dozen %", "0.4"),
        ("480 per second %", "2.4"),
    )

    def test_per_spaced_percent_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct-24000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-480 per 2 %",
                    "struct-480 per 2 %")
        b2 = BasinRegistry()
        b2.claim("lane-24000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2 %",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-24000", "prism-480 per 2 %"),
                ("prism-2000", "prism-480 per 24 %"),
                ("prism-48", "prism-480 per 1,000 %")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 24000",
                 "margin > 480 per 2 %"),
                ("margin > 2000",
                 "margin > 480 per 24 %"),
                ("margin > 48",
                 "margin > 480 per 1,000 %")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-24000", "falsifier one")
        h.record("box-24000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 %",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 %",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-24000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-24000",
                        "phoenix-480 per 2 %"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a joined lookalike, a
        # second attached percent sign, a zero
        # divisor, a malformed group, and a
        # hyphen/underscore-joined sign stay
        # distinct; a composing count/scale/
        # denominator word after the sign and a
        # per-fraction divisor with a scale-word
        # numerator keep their piecewise fold
        # (residual, not claimed). A percent word
        # after this divisor claims since 12:14.
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-240", "seed-240"),
                ("lane-c", "seed-480 per 3 %",
                 "seed-16000"),
                ("lane-d", "seed-480 per 2 %%",
                 "seed-480-per-2"),
                ("lane-e", "seed-480 per 2 %x",
                 "seed-480-per-2-10"),
                ("lane-f", "seed-480 per 2 %5",
                 "seed-480-per-2-5"),
                ("lane-g", "seed-480 per 0 %",
                 "seed-480-per-0"),
                ("lane-h", "seed-480 per 2 % dozen",
                 "seed-2000"),
                ("lane-i",
                 "seed-480 per 2 % thousand",
                 "seed-24"),
                ("lane-j",
                 "seed-480 per 2 % hundredth",
                 "seed-480-per-0-02-100"),
                ("lane-k", "seed-480 per 1,00 %",
                 "seed-480-per-1-00"),
                ("lane-l", "seed-480 per 2-%",
                 "seed-480-per-2"),
                ("lane-m", "seed-480 per 2_%",
                 "seed-480-per-2"),
                ("lane-n", "seed-480 per 2",
                 "seed-480-per-2"),
                ("lane-o", "seed-480 per 2 percent",
                 "seed-24000"),
                ("lane-p",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 24000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 24001")
        self.assertEqual(out["version"], 2)


class TestPerPercentWord1214(unittest.TestCase):
    # 12:14: a percent word after an unsigned plain
    # digit per divisor claims exactly. The word
    # binds a standalone plain value (2 percent is
    # 0.02) and signs claim this divisor (480 per 2%
    # and 480 per 2 % are 24000), but the unsigned
    # plain digit divisor does not divide with no
    # tail, so the word folded piecewise after a
    # literal per: 480 per 2 percent never matched
    # 24000, 480 per 24 percent was not 2000,
    # 480 per 2.5 percent was not 19200, 480 per
    # 1,000 percent was not 48, and 480 per 2 per
    # cent was not 24000 (probe: all 30 gate trials
    # accepted on the 11:44 base, blocked member
    # submitted). Every other divisor form already
    # divides, so a percent word there stays
    # percent of the quotient.
    FORMS = (
        ("480 per 2 percent", "24000"),
        ("480 per 24 percent", "2000"),
        ("480 per 2.5 percent", "19200"),
        ("480 per 1,000 percent", "48"),
        ("480 per 1 000 percent", "48"),
        ("480 per .5 percent", "96000"),
        ("480 per 2 per cent", "24000"),
        ("480 per 2 per-cent", "24000"),
        ("480 per 2 percents", "24000"),
        ("480 per 2 per cents", "24000"),
        ("480 per 2percent", "24000"),
        ("480 per 2-percent", "24000"),
        ("480 per 2  percent", "24000"),
        ("480 per 2 percent eggs", "24000 eggs"),
        ("480 per 2 percent per two", "12000"),
        ("480 per 2 percent percent", "240"),
        ("480 per 2 percent %", "240"),
        ("four hundred eighty per 2 percent",
         "24000"),
        ("480 per 2 percent and one",
         "24000 and 1"),
        # Boundary: already-exact spellings are
        # unchanged, including a percent word as
        # percent of an already-divided quotient,
        # and an unsigned plain digit divisor with
        # no tail stays piecewise by design.
        ("480 per 2%", "24000"),
        ("480 per 2 %", "24000"),
        ("480 per two percent", "2.4"),
        ("480 per minus 2 percent", "2.4"),
        ("480 per 1000/3 percent", "0.0144"),
        ("480 per dozen percent", "0.4"),
        ("480 per second percent", "2.4"),
    )

    def test_per_percent_word_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct-24000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-480 per 2 percent",
                    "struct-480 per 2 percent")
        b2 = BasinRegistry()
        b2.claim("lane-24000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2 percent",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-24000",
                 "prism-480 per 2 percent"),
                ("prism-2000",
                 "prism-480 per 24 percent"),
                ("prism-48",
                 "prism-480 per 1,000 percent")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 24000",
                 "margin > 480 per 2 percent"),
                ("margin > 2000",
                 "margin > 480 per 24 percent"),
                ("margin > 48",
                 "margin > 480 per 1,000 percent")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-24000", "falsifier one")
        h.record("box-24000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 percent",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 percent",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-24000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-24000",
                        "phoenix-480 per 2 percent"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined lookalikes, an
        # attached percent sign after the word, a
        # zero divisor, a malformed group, and an
        # underscore/tab-joined word stay distinct;
        # a composing count/scale/denominator word
        # after the word, a per-fraction divisor with
        # a scale-word numerator, and a composing
        # count-unit divisor percent tail keep
        # their piecewise fold (residual, not
        # claimed). A permille word after this
        # divisor claims since 12:44.
        b = BasinRegistry()
        b.claim("lane-a", "seed-24000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-240", "seed-240"),
                ("lane-c", "seed-480 per 3 percent",
                 "seed-16000"),
                ("lane-d", "seed-480 per 2 percentx",
                 "seed-480-per-2-percentx"),
                ("lane-e", "seed-480 per 2 percentile",
                 "seed-480-per-2-percentile"),
                ("lane-f", "seed-480 per 2 percentage",
                 "seed-480-per-2-percentage"),
                ("lane-g", "seed-480 per 2 per center",
                 "seed-480-per-2-per-center"),
                ("lane-h", "seed-480 per 2 percent%",
                 "seed-480-per-2-percent"),
                ("lane-i", "seed-480 per 0 percent",
                 "seed-480-per-0"),
                ("lane-j",
                 "seed-480 per 2 percent dozen",
                 "seed-2000"),
                ("lane-k",
                 "seed-480 per 2 per cent dozen",
                 "seed-2000"),
                ("lane-l",
                 "seed-480 per 2 percent thousand",
                 "seed-24"),
                ("lane-m",
                 "seed-480 per 2 percent hundredth",
                 "seed-480-per-0-02-100"),
                ("lane-n", "seed-480 per 1,00 percent",
                 "seed-480-per-1-00-percent"),
                ("lane-o", "seed-480 per 2_percent",
                 "seed-480-per-2-percent"),
                ("lane-p", "seed-480 per 2\tpercent",
                 "seed-480-per-2-percent"),
                ("lane-q", "seed-480 per 2",
                 "seed-480-per-2"),
                ("lane-r", "seed-480 per 2 permille",
                 "seed-240000"),
                ("lane-s",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-t",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 24000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 24001")
        self.assertEqual(out["version"], 2)


class TestPerPermilleWord1244(unittest.TestCase):
    # 12:44: a permille/permyriad word after an
    # unsigned plain digit per divisor claims
    # exactly. The words bind a standalone plain
    # value (2 permille is 0.002, 2 permyriad is
    # 0.0002) and signs claim this divisor (480 per
    # 2 with a permille sign is 240000, with a
    # permyriad sign 2400000), but the unsigned
    # plain digit divisor does not divide with no
    # tail, so the word folded piecewise after a
    # literal per: 480 per 2 permille never matched
    # 240000, 480 per 24 permille was not 20000,
    # 480 per 1,000 permille was not 480, 480 per
    # 2 per mille was not 240000, and 480 per 2
    # permyriad was not 2400000 (probe: all 36 gate
    # trials accepted on the 12:14 base, blocked
    # member submitted). Every other divisor form
    # already divides, so a permille word there
    # stays permille of the quotient.
    FORMS = (
        ("480 per 2 permille", "240000"),
        ("480 per 24 permille", "20000"),
        ("480 per 2.5 permille", "192000"),
        ("480 per 1,000 permille", "480"),
        ("480 per 1 000 permille", "480"),
        ("480 per .5 permille", "960000"),
        ("480 per 2 per mille", "240000"),
        ("480 per 2 per-mille", "240000"),
        ("480 per 2 permilles", "240000"),
        ("480 per 2 per milles", "240000"),
        ("480 per 2permille", "240000"),
        ("480 per 2-permille", "240000"),
        ("480 per 2  permille", "240000"),
        ("480 per 2 permyriad", "2400000"),
        ("480 per 24 permyriad", "200000"),
        ("480 per 2.5 permyriad", "1920000"),
        ("480 per 1,000 permyriad", "4800"),
        ("480 per .5 permyriad", "9600000"),
        ("480 per 2 per myriad", "2400000"),
        ("480 per 2 per-myriad", "2400000"),
        ("480 per 2 permyriads", "2400000"),
        ("480 per 2 per myriads", "2400000"),
        ("480 per 2permyriad", "2400000"),
        ("480 per 2-permyriad", "2400000"),
        ("480 per 2 permille eggs", "240000 eggs"),
        ("480 per 2 permille per two", "120000"),
        ("480 per 2 permille permille", "240"),
        ("480 per 2 permille \u2030", "240"),
        ("480 per 2 permille percent", "2400"),
        ("480 per 2 permyriad per two", "1200000"),
        ("480 per 2 permyriad permyriad", "240"),
        ("480 per 2 per myriad per two", "1200000"),
        ("four hundred eighty per 2 permille",
         "240000"),
        ("480 per 2 permille and one",
         "240000 and 1"),
        # Boundary: already-exact spellings are
        # unchanged, including a permille word as
        # permille of an already-divided quotient,
        # and an unsigned plain digit divisor with
        # no tail stays piecewise by design.
        ("480 per 2\u2030", "240000"),
        ("480 per 2 \u2030", "240000"),
        ("480 per 2\u2031", "2400000"),
        ("480 per 2 percent", "24000"),
        ("480 per two permille", "0.24"),
        ("480 per minus 2 permille", "0.24"),
        ("480 per 1000/3 permille", "0.00144"),
        ("480 per dozen permille", "0.04"),
        ("480 per second permille", "0.24"),
        ("480 per two permyriad", "0.024"),
    )

    def test_per_permille_word_folds(self):
        for spelling, value in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{value}", "struct")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                b.claim("lane-c", f"seed-{spelling}",
                        "struct")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-240000", "struct-240000")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-480 per 2 permille",
                    "struct-480 per 2 permille")
        b2 = BasinRegistry()
        b2.claim("lane-240000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2 permille",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-240000",
                 "prism-480 per 2 permille"),
                ("prism-20000",
                 "prism-480 per 24 permille"),
                ("prism-480",
                 "prism-480 per 1,000 permille"),
                ("prism-2400000",
                 "prism-480 per 2 permyriad")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 240000",
                 "margin > 480 per 2 permille"),
                ("margin > 20000",
                 "margin > 480 per 24 permille"),
                ("margin > 480",
                 "margin > 480 per 1,000 permille"),
                ("margin > 2400000",
                 "margin > 480 per 2 permyriad")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-240000", "falsifier one")
        h.record("box-240000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 permille",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 permille",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-240000"))
        with self.assertRaises(ValueError):
            BlindRound(["phoenix-240000",
                        "phoenix-480 per 2 permille"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined lookalikes, an
        # attached permille sign after the word, a
        # zero divisor, a malformed group, and an
        # underscore/tab-joined word stay distinct;
        # a composing count/scale/denominator word
        # after the word, a per-fraction divisor with
        # a scale-word numerator, and a composing
        # count-unit divisor percent tail keep
        # their piecewise fold (residual, not
        # claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-240000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-24000", "seed-24000"),
                ("lane-c", "seed-480 per 3 permille",
                 "seed-160000"),
                ("lane-d", "seed-480 per 2 permillex",
                 "seed-480-per-2-permillex"),
                ("lane-e", "seed-480 per 2 permill",
                 "seed-480-per-2-permill"),
                ("lane-f",
                 "seed-480 per 2 permilleage",
                 "seed-480-per-2-permilleage"),
                ("lane-g", "seed-480 per 2 per million",
                 "seed-480-per-0-000002"),
                ("lane-h", "seed-480 per 2 per mill",
                 "seed-480-per-2-per-mill"),
                ("lane-i",
                 "seed-480 per 2 permille\u2030",
                 "seed-480-per-2-permille"),
                ("lane-j", "seed-480 per 0 permille",
                 "seed-480-per-0"),
                ("lane-k",
                 "seed-480 per 2 permille dozen",
                 "seed-20000"),
                ("lane-l",
                 "seed-480 per 2 per mille dozen",
                 "seed-20000"),
                ("lane-m",
                 "seed-480 per 2 permille thousand",
                 "seed-240"),
                ("lane-n",
                 "seed-480 per 2 permille hundredth",
                 "seed-480-per-0-002-100"),
                ("lane-o", "seed-480 per 1,00 permille",
                 "seed-480-per-1-00-permille"),
                ("lane-p", "seed-480 per 2_permille",
                 "seed-480-per-2-permille"),
                ("lane-q", "seed-480 per 2\tpermille",
                 "seed-480-per-2-permille"),
                ("lane-r", "seed-480 per 2",
                 "seed-480-per-2"),
                ("lane-s",
                 "seed-480 per 2 permyriad dozen",
                 "seed-200000"),
                ("lane-t",
                 "seed-480 per 2 per myriad dozen",
                 "seed-200000"),
                ("lane-u",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-v",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 240000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 240001")
        self.assertEqual(out["version"], 2)


class TestChainedPerRateTail1314(unittest.TestCase):
    # 13:14: a chained per after a per-cent /
    # per-mille tail divides exactly. The joined
    # rate words chain (480 per 2 percent per two
    # is 12000, 480 per 2 permille per two is
    # 120000, 480 per 2 per myriad per two is
    # 1200000), but the spaced per-cent / per-mille
    # spelling and every plural tail did not count
    # as a numerator ending, so the chained divisor
    # folded to a literal per 2 after the quotient:
    # 480 per 2 per cent per two never matched
    # 12000, 480 per 2 per mille per two was not
    # 120000, and 480 per 2 percents per two was
    # not 12000 (probe: all 36 gate trials accepted
    # on the 12:44 base, blocked member submitted).
    FORMS = (
        ("480 per 2 per cent per two", "12000"),
        ("480 per 24 per cent per two", "1000"),
        ("480 per 2.5 per cent per two", "9600"),
        ("480 per 1,000 per cent per two", "24"),
        ("480 per 1 000 per cent per two", "24"),
        ("480 per .5 per cent per two", "48000"),
        ("480 per 2 per cents per two", "12000"),
        ("480 per 2 percents per two", "12000"),
        ("480 per 2 per-cent per two", "12000"),
        ("480 per 2 per - cent per two", "12000"),
        ("480 per 2 per  cent per two", "12000"),
        ("480 per 2 per mille per two", "120000"),
        ("480 per 24 per mille per two", "10000"),
        ("480 per 2.5 per mille per two", "96000"),
        ("480 per 1,000 per mille per two", "240"),
        ("480 per .5 per mille per two", "480000"),
        ("480 per 2 per milles per two", "120000"),
        ("480 per 2 permilles per two", "120000"),
        ("480 per 2 per-mille per two", "120000"),
        ("480 per 2 per myriads per two", "1200000"),
        ("480 per 2 permyriads per two", "1200000"),
        ("480 per 2 per cent per two eggs",
         "12000 eggs"),
        ("480 per 2 per cent per two and one",
         "12000 and 1"),
        ("four hundred eighty per 2 per cent per two",
         "12000"),
        ("480 per 2 per cent per dozen", "2000"),
        ("480 per 2 per cent per pair", "12000"),
        ("480 per 2 per cent per century", "240"),
        ("480 per 2 per cent per two dozen", "1000"),
        ("480 per 2 per cent per two thousand", "12"),
        ("480 per 2 per cent per second", "12000"),
        ("480 per 2 per cent per 2 percent",
         "1200000"),
        ("480 per 2 per cent per 1000/3", "72"),
        ("480 per 2 per cent per two per two", "6000"),
        ("480 per 2 per mille per two per two",
         "60000"),
        ("480 per 2 per cent per two per cent per two",
         "60"),
        ("480 per two per cent per two", "1.2"),
        ("480 per dozen per cent per two", "0.2"),
        ("480 per 1000/3 per cent per two", "0.0072"),
        ("2 per cent per two", "0.01"),
        ("2 per mille per two", "0.001"),
        ("hundred per cent per two", "0.5"),
        ("480 per cent per two", "2.4"),
        # Boundary: already-exact spellings are
        # unchanged, including a bare chained
        # per cent / per mille as percent /
        # permille of the quotient.
        ("480 per 2 percent per two", "12000"),
        ("480 per 2 permille per two", "120000"),
        ("480 per 2 per myriad per two", "1200000"),
        ("480 per 2 per cent", "24000"),
        ("480 per 2 per mille", "240000"),
        ("480 per 2 per cent per cent", "240"),
        ("480 per 2 per cent per mille", "24"),
        ("480 per 2 per cent percent", "240"),
    )

    def test_chained_per_rate_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-12000", "struct-12000")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per 2 per cent per two",
                    "struct-480 per 2 per cent per two")
        b2 = BasinRegistry()
        b2.claim("lane-12000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2 per cent per two",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-12000",
                 "prism-480 per 2 per cent per two"),
                ("prism-1000",
                 "prism-480 per 24 per cent per two"),
                ("prism-24",
                 "prism-480 per 1,000 per cent per two"),
                ("prism-120000",
                 "prism-480 per 2 per mille per two")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 12000",
                 "margin > 480 per 2 per cent per two"),
                ("margin > 1000",
                 "margin > 480 per 24 per cent per two"),
                ("margin > 24",
                 "margin > 480 per 1,000 per cent per two"),
                ("margin > 120000",
                 "margin > 480 per 2 per mille per two")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-12000", "falsifier one")
        h.record("box-12000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 per cent per two",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 per cent per two",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-12000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-12000",
                 "phoenix-480 per 2 per cent per two"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, joined lookalikes, an
        # underscore/tab/comma join, a bare cent
        # with no per, a tail with no value before
        # it, a plain digit / zero chained divisor,
        # and a composing count word after the tail
        # stay distinct; a per-fraction divisor with
        # a scale-word numerator and a composing
        # count-unit divisor percent tail keep
        # their piecewise fold (residual, not
        # claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-12000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-24000", "seed-24000"),
                ("lane-c",
                 "seed-480 per 3 per cent per two",
                 "seed-8000"),
                ("lane-d",
                 "seed-480 per 2 per center per two",
                 "seed-480-per-2-per-center-per-2"),
                ("lane-e",
                 "seed-480 per 2 per mill per two",
                 "seed-480-per-2-per-mill-per-2"),
                ("lane-f",
                 "seed-480 per 2 per_cent per two",
                 "seed-480-per-2-per-cent-per-2"),
                ("lane-g",
                 "seed-480 per 2 per\tcent per two",
                 "seed-480-per-2-per-cent-per-2"),
                ("lane-h",
                 "seed-480 per 2 per cent\tper two",
                 "seed-24000-per-2"),
                ("lane-i",
                 "seed-480 per 2 per cent, per two",
                 "seed-24000-per-2"),
                ("lane-j",
                 "seed-480 per 2 per cent per twos",
                 "seed-24000-per-twos"),
                ("lane-k",
                 "seed-480 per 0 per cent per two",
                 "seed-480-per-0"),
                ("lane-l", "seed-eggs per cent per two",
                 "seed-eggs-per-cent-per-2"),
                ("lane-m", "seed-2 cent per two",
                 "seed-2-cent-per-2"),
                ("lane-n",
                 "seed-480 per 2 per cent dozen",
                 "seed-2000"),
                ("lane-o",
                 "seed-480 per 2 per cent per 1,000",
                 "seed-24000-per-1000"),
                ("lane-p",
                 "seed-480 per 2 per cent per zero",
                 "seed-24000-per-0"),
                ("lane-q",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-r",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 12000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 12001")
        self.assertEqual(out["version"], 2)


class TestPerComposingAfterSign1344(unittest.TestCase):
    # 13:44: a composing count/scale word after an
    # attached sign binds the per divisor, as it
    # binds a standalone signed value (1000/3%
    # dozen is 40, 1000/3% thousand is 3333.33,
    # 2% dozen is 0.24) and as the sign alone
    # already claimed the divisor (480 per
    # 1000/3% is 144, 480 per 2% is 24000), but
    # refusing the composing word left the whole
    # divisor piecewise: 480 per 1000/3% dozen
    # never matched 12, 480 per minus 1000/3%
    # dozen was not 12, 480 per 1000/3% thousand
    # was not 0.144, 480 per 2% dozen was not
    # 2000, and 480 per 2% thousand was not 24
    # (probe: all 36 gate trials accepted on the
    # 13:14 base, blocked member submitted); a
    # symbol sign composed on the quotient
    # instead (480 per +2% dozen was 288000).
    FORMS = (
        ("480 per 1000/3% dozen", "12"),
        ("480 per minus 1000/3% dozen", "-12"),
        ("480 per 1000/3% thousand", "0.144"),
        ("480 per 2% dozen", "2000"),
        ("480 per 2% thousand", "24"),
        ("480 per 2\u2030 dozen", "20000"),
        ("480 per 2.5% dozen", "1600"),
        ("480 per 1,000% dozen", "4"),
        ("480 per 1 000% dozen", "4"),
        ("480 per .5% dozen", "8000"),
        ("480 per 1/2% dozen", "8000"),
        ("480 per 1 1/3% dozen", "3000"),
        ("480 per one third% dozen", "12000"),
        ("480 per two% dozen", "2000"),
        ("480 per minus two% dozen", "-2000"),
        ("480 per -2% dozen", "-2000"),
        ("480 per +2% dozen", "2000"),
        ("480 per plus 2% dozen", "2000"),
        ("480 per minus 2% thousand", "-24"),
        ("480 per 2 % dozen", "2000"),
        ("480 per 2 % thousand", "24"),
        ("480 per 1000/3% gross", "1"),
        ("480 per 1000/3% score", "7.2"),
        ("480 per 1000/3% pair", "72"),
        ("480 per 1000/3% century", "1.44"),
        ("480 per 1000/3% myriad", "0.0144"),
        ("480 per 1000/3% hundred", "1.44"),
        ("480 per 1000/3% million", "0.000144"),
        ("480 per 2% score", "1200"),
        ("480 per 2% pair", "12000"),
        ("480 per 2% century", "240"),
        ("480 per 2% hundred", "240"),
        ("480 per 2% million", "0.024"),
        ("480 per 1000/3% dozen dozen", "1"),
        ("480 per 1000/3% dozen thousand", "0.012"),
        ("480 per 1000/3% thousand dozen", "0.012"),
        ("480 per 1000/3% hundred thousand",
         "0.00144"),
        ("480 per 2% dozen thousand", "2"),
        ("480 per 2% thousand dozen", "2"),
        ("480 per 2% hundred thousand", "0.24"),
        ("480 per 2%-dozen", "2000"),
        ("480 per 1000/3%-thousand", "0.144"),
        ("480 per 1000/3% dozen-dozen", "1"),
        ("480 per 2% dozen eggs", "2000 eggs"),
        ("480 per 2% dozen and one", "2000 and one"),
        ("four hundred eighty per 2% dozen", "2000"),
        ("480 per 2% dozen per two", "1000"),
        ("480 per 2% dozen percent", "20"),
        ("480 per 2 dozen% thousand", "2"),
        ("480 per two dozen% thousand", "2"),
        ("480 per dozen% thousand", "4"),
        ("480 per hundred% dozen", "40"),
        ("480 per thousand% dozen", "4"),
        ("480 per 2 hundred% dozen", "20"),
        ("480 per two hundred% dozen", "20"),
        ("480 per second% dozen", "2000"),
        ("480 per 2nd% dozen", "2000"),
        ("480 per 2 hundredth% dozen", "200000"),
        ("480 per second hundred% dozen", "20"),
        ("480 per 1000/3\u2030 dozen", "120"),
        ("480 per 1000/3\u2031 dozen", "1200"),
        ("480 per 1000/3\u066a dozen", "12"),
    )

    def test_composing_after_sign_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-12", "struct-12")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per 1000/3% dozen",
                    "struct-480 per 1000/3% dozen")
        b2 = BasinRegistry()
        b2.claim("lane-12", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 1000/3% dozen",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-12",
                 "prism-480 per 1000/3% dozen"),
                ("prism--12",
                 "prism-480 per minus 1000/3% dozen"),
                ("prism-0.144",
                 "prism-480 per 1000/3% thousand"),
                ("prism-2000",
                 "prism-480 per 2% dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 12",
                 "margin > 480 per 1000/3% dozen"),
                ("margin > -12",
                 "margin > 480 per minus "
                 "1000/3% dozen"),
                ("margin > 0.144",
                 "margin > 480 per 1000/3% "
                 "thousand"),
                ("margin > 2000",
                 "margin > 480 per 2% dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-12", "falsifier one")
        h.record("box-12", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 1000/3% dozen",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1000/3% dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-12"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-12",
                 "phoenix-480 per 1000/3% dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, plural/lookalike stems, a
        # denominator word after the sign, a
        # tab/underscore/comma join, a joined
        # lookalike, a second sign, and a zero
        # divisor stay distinct; a composing tail
        # after a percent word, a per-fraction
        # divisor with a scale-word numerator, and
        # a composing count-unit divisor percent
        # tail keep their piecewise fold (residual,
        # not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-12", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-13", "seed-13"),
                ("lane-c",
                 "seed-480 per 3% dozen",
                 "seed-1333-3333333333333"),
                ("lane-d",
                 "seed-480 per 2% dozens",
                 "seed-480-per-0-02-dozens"),
                ("lane-e",
                 "seed-480 per 2% thousands",
                 "seed-480-per-0-02-thousands"),
                ("lane-f",
                 "seed-480 per 2% dozenx",
                 "seed-480-per-0-02-dozenx"),
                ("lane-g",
                 "seed-480 per 2% hundredish",
                 "seed-480-per-0-02-hundredish"),
                ("lane-h",
                 "seed-480 per 2% hundredth",
                 "seed-480-per-0-02-100"),
                ("lane-i",
                 "seed-480 per 2% third",
                 "seed-480-per-0-02-3"),
                ("lane-j",
                 "seed-480 per 2% half",
                 "seed-480-per-0-02-0-5"),
                ("lane-k",
                 "seed-480 per 2%\tdozen",
                 "seed-480-per-0-02-12"),
                ("lane-l",
                 "seed-480 per 2%_dozen",
                 "seed-480-per-0-02-12"),
                ("lane-m",
                 "seed-480 per 2%, dozen",
                 "seed-24000-12"),
                ("lane-n",
                 "seed-480 per 2%dozen",
                 "seed-480-per-2-12"),
                ("lane-o",
                 "seed-480 per 2%% dozen",
                 "seed-480-per-2-12"),
                ("lane-p",
                 "seed-480 per 0% dozen",
                 "seed-480-per-0-12"),
                ("lane-q",
                 "seed-480 per 2 percent dozen",
                 "seed-2000"),
                ("lane-r",
                 "seed-480 per 2 per cent dozen",
                 "seed-2000"),
                ("lane-s",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-t",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 12")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 13")
        self.assertEqual(out["version"], 2)


class TestPerComposingAfterPercentWord1414(unittest.TestCase):
    # 14:14: a composing count/scale word after a
    # percent/permille word binds the unsigned
    # plain-digit per divisor, as it binds a
    # standalone rate-word value (2 percent dozen
    # is 0.24, 2 per cent dozen is 0.24, 2
    # permille dozen is 0.024) and as the word
    # alone already claimed the divisor (480 per
    # 2 percent is 24000, 480 per 2 per cent is
    # 24000, 480 per 2 permille is 240000), but
    # refusing the composing word left the whole
    # divisor piecewise: 480 per 2 percent dozen
    # never matched 2000, 480 per 2 per cent
    # dozen was not 2000, 480 per 2 percent
    # thousand was not 24, and 480 per 2 permille
    # dozen was not 20000 (probe: all 36 gate
    # trials accepted on the 13:44 base, blocked
    # member submitted).
    FORMS = (
        ("480 per 2 percent dozen", "2000"),
        ("480 per 2 per cent dozen", "2000"),
        ("480 per 2 percent thousand", "24"),
        ("480 per 2 per cent thousand", "24"),
        ("480 per 2 permille dozen", "20000"),
        ("480 per 2 per mille dozen", "20000"),
        ("480 per 2 permyriad dozen", "200000"),
        ("480 per 2 per myriad dozen", "200000"),
        ("480 per 2.5 percent dozen", "1600"),
        ("480 per 1,000 percent dozen", "4"),
        ("480 per 1 000 percent dozen", "4"),
        ("480 per .5 percent dozen", "8000"),
        ("480 per 24 percent dozen",
         "166.66666666666666"),
        ("480 per 2 percent gross",
         "166.66666666666666"),
        ("480 per 2 percent small gross",
         "166.66666666666666"),
        ("480 per 2 per cent small gross",
         "166.66666666666666"),
        ("480 per 2 percent baker's dozen",
         "1846.1538461538462"),
        ("480 per 2 per cent baker's dozen",
         "1846.1538461538462"),
        ("480 per 2 percent score", "1200"),
        ("480 per 2 percent pair", "12000"),
        ("480 per 2 percent century", "240"),
        ("480 per 2 percent myriad", "2.4"),
        ("480 per 2 percent hundred", "240"),
        ("480 per 2 percent million", "0.024"),
        ("480 per 2 percent dozen dozen",
         "166.66666666666666"),
        ("480 per 2 per cent dozen dozen",
         "166.66666666666666"),
        ("480 per 2 percent dozen thousand", "2"),
        ("480 per 2 per cent dozen thousand", "2"),
        ("480 per 2 percent thousand dozen", "2"),
        ("480 per 2 percent hundred thousand", "0.24"),
        ("480 per 2 percent-dozen", "2000"),
        ("480 per 2 percent dozen-dozen",
         "166.66666666666666"),
        ("480 per 2-percent dozen", "2000"),
        ("480 per 2 percents dozen", "2000"),
        ("480 per 2 per cents dozen", "2000"),
        ("480 per 2 percent dozen eggs", "2000 eggs"),
        ("480 per 2 per cent dozen eggs", "2000 eggs"),
        ("480 per 2 percent dozen and one",
         "2000 and one"),
        ("four hundred eighty per 2 percent dozen",
         "2000"),
        ("480 per 2 percent dozen per two", "1000"),
        ("480 per 2 per cent dozen per two", "1000"),
        ("480 per 2 percent dozen percent", "20"),
        ("480 per 2 per cent dozen percent", "20"),
    )

    def test_composing_after_percent_word_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-2000", "struct-2000")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per 2 percent dozen",
                    "struct-480 per 2 percent dozen")
        b2 = BasinRegistry()
        b2.claim("lane-2000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2 per cent dozen",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-2000",
                 "prism-480 per 2 percent dozen"),
                ("prism-2000",
                 "prism-480 per 2 per cent dozen"),
                ("prism-24",
                 "prism-480 per 2 percent thousand"),
                ("prism-20000",
                 "prism-480 per 2 permille dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 2000",
                 "margin > 480 per 2 percent dozen"),
                ("margin > 2000",
                 "margin > 480 per 2 per cent dozen"),
                ("margin > 24",
                 "margin > 480 per 2 percent "
                 "thousand"),
                ("margin > 20000",
                 "margin > 480 per 2 permille "
                 "dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-2000", "falsifier one")
        h.record("box-2000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 percent dozen",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 percent dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-2000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-2000",
                 "phoenix-480 per 2 per cent dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, plural/lookalike stems, a
        # denominator word after the word, a
        # tab/underscore/comma join, a joined
        # lookalike, an attached sign, and a zero
        # divisor stay distinct; a per-fraction
        # divisor with a scale-word numerator and
        # a composing count-unit divisor percent
        # tail keep their piecewise fold
        # (residual, not claimed; the spelled/
        # signed/fraction percent-word composing
        # count tail folds since 14:44).
        b = BasinRegistry()
        b.claim("lane-a", "seed-2000", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-2001", "seed-2001"),
                ("lane-c",
                 "seed-480 per 3 percent dozen",
                 "seed-1333-3333333333333"),
                ("lane-d",
                 "seed-480 per 2 percent dozens",
                 "seed-480-per-0-02-dozens"),
                ("lane-e",
                 "seed-480 per 2 percent thousands",
                 "seed-480-per-0-02-thousands"),
                ("lane-f",
                 "seed-480 per 2 percent dozenx",
                 "seed-480-per-0-02-dozenx"),
                ("lane-g",
                 "seed-480 per 2 percent hundredish",
                 "seed-480-per-0-02-hundredish"),
                ("lane-h",
                 "seed-480 per 2 percent hundredth",
                 "seed-480-per-0-02-100"),
                ("lane-i",
                 "seed-480 per 2 percent third",
                 "seed-480-per-0-02-3"),
                ("lane-j",
                 "seed-480 per 2 percent half",
                 "seed-480-per-0-02-0-5"),
                ("lane-k",
                 "seed-480 per 2 percent\tdozen",
                 "seed-480-per-0-02-12"),
                ("lane-l",
                 "seed-480 per 2 percent_dozen",
                 "seed-480-per-0-02-12"),
                ("lane-m",
                 "seed-480 per 2 percent, dozen",
                 "seed-24000-12"),
                ("lane-n",
                 "seed-480 per 2 percentdozen",
                 "seed-480-per-2-percentdozen"),
                ("lane-o",
                 "seed-480 per 2 percent% dozen",
                 "seed-480-per-2-percent-12"),
                ("lane-p",
                 "seed-480 per 0 percent dozen",
                 "seed-480-per-0-12"),
                ("lane-q",
                 "seed-480 per two percent dozens",
                 "seed-2-4-dozens"),
                ("lane-r",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 2000")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 2001")
        self.assertEqual(out["version"], 2)

class TestPerComposingTailSpelledSignedFraction1444(
        unittest.TestCase):
    # 14:44: a composing count unit after a joined
    # percent/permille/permyriad word in a spelled/
    # signed/fraction per divisor claims the same
    # percent-of-the-quotient composition the
    # spaced spelling already had (480 per two per
    # cent dozen is 28.8, 480 per minus 2 per cent
    # dozen is 28.8 in magnitude, 480 per 1/2 per
    # cent dozen is 115.2) and the joined word
    # alone already had (480 per two percent is
    # 2.4), but refusing the composing unit left
    # the tail piecewise: 480 per two percent
    # dozen never matched 28.8, 480 per minus 2
    # percent dozen was not 28.8, 480 per 1/2
    # percent dozen was not 115.2, 480 per two
    # permille dozen was not 2.88, and 480 per
    # half percent dozen was not 115.2 (probe:
    # all 36 gate trials accepted on the 14:14
    # base, blocked member submitted).
    FORMS = (
        ("480 per two percent dozen", "28.8"),
        ("480 per two permille dozen", "2.88"),
        ("480 per two permyriad dozen", "0.288"),
        ("480 per two percent gross", "345.6"),
        ("480 per two percent small gross", "345.6"),
        ("480 per two percent baker's dozen", "31.2"),
        ("480 per two percent score", "48"),
        ("480 per two percent pair", "4.8"),
        ("480 per two percent century", "240"),
        ("480 per two percent myriad", "24000"),
        ("480 per two percents dozen", "28.8"),
        ("480 per two percent-dozen", "28.8"),
        ("480 per two-percent dozen", "28.8"),
        ("480 per minus 2 percent dozen", "28.8"),
        ("480 per minus two percent dozen", "28.8"),
        ("480 per minus 2-percent dozen", "28.8"),
        ("480 per minus 2 permille dozen", "2.88"),
        ("480 per minus 2 permyriad dozen", "0.288"),
        ("480 per 1/2 percent dozen", "115.2"),
        ("480 per half percent dozen", "115.2"),
        ("480 per one half percent dozen", "115.2"),
        ("480 per one third percent dozen", "172.8"),
        ("480 per 1000/3 percent dozen", "0.1728"),
        ("480 per 1 1/2 percent dozen", "38.4"),
        ("480 per two percent dozen eggs", "28.8 eggs"),
        ("480 per two percent dozen and one",
         "28.8 and one"),
        ("four hundred eighty per two percent dozen",
         "28.8"),
        ("480 per two percent dozen per two", "14.4"),
        ("480 per two percent dozen percent", "0.288"),
        ("480 per two percent dozen dozen", "345.6"),
        ("480 per two percent dozen thousand",
         "28800"),
    )

    def test_composing_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-28.8", "struct-28.8")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per two percent dozen",
                    "struct-480 per two percent dozen")
        b2 = BasinRegistry()
        b2.claim("lane-28.8", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per minus 2 percent dozen",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-28.8",
                 "prism-480 per two percent dozen"),
                ("prism-28.8",
                 "prism-480 per minus 2 percent "
                 "dozen"),
                ("prism-115.2",
                 "prism-480 per 1/2 percent dozen"),
                ("prism-2.88",
                 "prism-480 per two permille "
                 "dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 28.8",
                 "margin > 480 per two percent "
                 "dozen"),
                ("margin > -28.8",
                 "margin > 480 per minus 2 percent "
                 "dozen"),
                ("margin > 115.2",
                 "margin > 480 per 1/2 percent "
                 "dozen"),
                ("margin > 2.88",
                 "margin > 480 per two permille "
                 "dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-28.8", "falsifier one")
        h.record("box-28.8", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per two percent dozen",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per two percent dozen",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-28.8"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-115.2",
                 "phoenix-480 per half percent "
                 "dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike stem,
        # a denominator word after the word, a
        # tab/underscore/comma join, a joined
        # lookalike, an attached sign, an article,
        # a great-dozen lookalike, and a zero
        # divisor stay distinct; the unsigned
        # plain-digit divisor keeps its 14:14
        # divisor claim (480 per 2 percent dozen
        # is 2000); a per-fraction divisor with a
        # scale-word numerator and a composing
        # count-unit divisor percent tail keep
        # their piecewise fold (residual, not
        # claimed; the scale-word composing tail
        # folds since 15:14, the ordinal divisor
        # composing tail since 15:44).
        b = BasinRegistry()
        b.claim("lane-a", "seed-28.8", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-28.9", "seed-28-9"),
                ("lane-c",
                 "seed-480 per three percent dozen",
                 "seed-19-2"),
                ("lane-d",
                 "seed-480 per two percent dozens",
                 "seed-2-4-dozens"),
                ("lane-e",
                 "seed-480 per two percent dozenx",
                 "seed-2-4-dozenx"),
                ("lane-f",
                 "seed-480 per two percent "
                 "hundredth",
                 "seed-2-4-100"),
                ("lane-g",
                 "seed-480 per two percent third",
                 "seed-2-4-3"),
                ("lane-h",
                 "seed-480 per two percent half",
                 "seed-2-4-0-5"),
                ("lane-i",
                 "seed-480 per two percent\tdozen",
                 "seed-2-4-12"),
                ("lane-j",
                 "seed-480 per two percent_dozen",
                 "seed-2-4-12"),
                ("lane-k",
                 "seed-480 per two percent, dozen",
                 "seed-2-4-12"),
                ("lane-l",
                 "seed-480 per two percentdozen",
                 "seed-240-percentdozen"),
                ("lane-m",
                 "seed-480 per two percent% dozen",
                 "seed-240-percent-12"),
                ("lane-n",
                 "seed-480 per two percent a dozen",
                 "seed-2-4-12"),
                ("lane-o",
                 "seed-480 per two percent great "
                 "dozen",
                 "seed-2-4-great-12"),
                ("lane-p",
                 "seed-480 per zero percent dozen",
                 "seed-480-per-0"),
                ("lane-q",
                 "seed-480 per two percent "
                 "thousands",
                 "seed-2-4-thousands"),
                ("lane-r",
                 "seed-480 per two per cent "
                 "thousands",
                 "seed-2-4-thousands"),
                ("lane-s",
                 "seed-480 per second percent "
                 "dozen",
                 "seed-28-8"),
                ("lane-t",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-u",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-v",
                 "seed-480 per 2 percent dozen",
                 "seed-2000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 28.8")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 28.9")
        self.assertEqual(out["version"], 2)


class TestPerScaleTailPercentWord1514(
        unittest.TestCase):
    # 15:14: a scale word after a percent /
    # permille / permyriad word in either
    # spelling in a spelled/signed/fraction per
    # divisor claims the same percent-of-the-
    # quotient composition the count unit had
    # (480 per two percent dozen is 28.8 since
    # 14:44, 2.4 thousand is 2400), but the
    # scale word was never protected through
    # the words pass, so the tail folded
    # piecewise: 480 per two percent thousand
    # never matched 2400, 480 per two per cent
    # thousand was not 2400, 480 per minus 2
    # percent thousand was not 2400, 480 per
    # 1/2 percent thousand was not 9600, 480
    # per two permille thousand was not 240,
    # and 480 per half percent thousand was
    # not 9600 (probe: all 36 gate trials
    # accepted on the 14:44 base, blocked
    # member submitted).
    FORMS = (
        ("480 per two percent thousand", "2400"),
        ("480 per two per cent thousand", "2400"),
        ("480 per two permille thousand", "240"),
        ("480 per two per mille thousand", "240"),
        ("480 per two permyriad thousand", "24"),
        ("480 per two per myriad thousand", "24"),
        ("480 per two percent hundred", "240"),
        ("480 per two percent million", "2400000"),
        ("480 per two percent billion",
         "2400000000"),
        ("480 per two percent trillion",
         "2400000000000"),
        ("480 per two percent quadrillion",
         "2400000000000000"),
        ("480 per two percents thousand", "2400"),
        ("480 per two percent-thousand", "2400"),
        ("480 per two-percent thousand", "2400"),
        ("480 per minus 2 percent thousand",
         "2400"),
        ("480 per minus two percent thousand",
         "2400"),
        ("480 per minus 2-percent thousand",
         "2400"),
        ("480 per +2 percent thousand", "2400"),
        ("480 per minus 2 per cent thousand",
         "2400"),
        ("480 per minus 2 permille thousand",
         "240"),
        ("480 per 1/2 percent thousand", "9600"),
        ("480 per half percent thousand", "9600"),
        ("480 per one half percent thousand",
         "9600"),
        ("480 per one third percent thousand",
         "14400"),
        ("480 per 1000/3 percent thousand",
         "14.4"),
        ("480 per 1 1/2 percent thousand",
         "3200"),
        ("480 per two percent thousand eggs",
         "2400 eggs"),
        ("480 per two percent thousand and one",
         "2400 and one"),
        ("four hundred eighty per two percent "
         "thousand", "2400"),
        ("480 per two percent thousand per two",
         "1200"),
        ("480 per two percent thousand percent",
         "24"),
        ("50 percent thousand", "500"),
        ("50 per cent thousand", "500"),
        ("480 per two percent thousand dozen",
         "28800"),
        ("480 per two percent thousand thousand",
         "2400000"),
    )

    def test_scale_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-2400", "struct-2400")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per two percent "
                    "thousand",
                    "struct-480 per two percent "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-2400", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per two per cent thousand",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-2400",
                 "prism-480 per two percent "
                 "thousand"),
                ("prism-2400",
                 "prism-480 per minus 2 percent "
                 "thousand"),
                ("prism-9600",
                 "prism-480 per 1/2 percent "
                 "thousand"),
                ("prism-240",
                 "prism-480 per two permille "
                 "thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 2400",
                 "margin > 480 per two percent "
                 "thousand"),
                ("margin > -2400",
                 "margin > 480 per minus 2 percent "
                 "thousand"),
                ("margin > 9600",
                 "margin > 480 per 1/2 percent "
                 "thousand"),
                ("margin > 240",
                 "margin > 480 per two permille "
                 "thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-2400", "falsifier one")
        h.record("box-2400", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per two percent thousand",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per two percent "
                     "thousand", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-2400"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-9600",
                 "phoenix-480 per half percent "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, a denominator word after the
        # word, a tab/underscore/comma join, a
        # joined lookalike, an attached sign, an
        # article, and a zero divisor stay
        # distinct; the unsigned plain-digit
        # divisor keeps its divisor claim (480
        # per 2 percent thousand is 24); a
        # per-fraction divisor with a scale-word
        # numerator and a composing count-unit
        # divisor percent tail keep their
        # piecewise fold (residual, not
        # claimed; the percent-sign scale tail
        # folds since 16:14).
        b = BasinRegistry()
        b.claim("lane-a", "seed-2400", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-2401", "seed-2401"),
                ("lane-c",
                 "seed-480 per three percent "
                 "thousand",
                 "seed-1600"),
                ("lane-d",
                 "seed-480 per two percent "
                 "thousands",
                 "seed-2-4-thousands"),
                ("lane-e",
                 "seed-480 per two percent "
                 "thousandx",
                 "seed-2-4-thousandx"),
                ("lane-f",
                 "seed-480 per two percent "
                 "thousandth",
                 "seed-2-4-1000"),
                ("lane-g",
                 "seed-480 per two percent third",
                 "seed-2-4-3"),
                ("lane-h",
                 "seed-480 per two percent half",
                 "seed-2-4-0-5"),
                ("lane-i",
                 "seed-480 per two percent"
                 "\tthousand",
                 "seed-2-4-1000"),
                ("lane-j",
                 "seed-480 per two percent_"
                 "thousand",
                 "seed-2-4-1000"),
                ("lane-k",
                 "seed-480 per two percent, "
                 "thousand",
                 "seed-2-4-1000"),
                ("lane-l",
                 "seed-480 per two "
                 "percentthousand",
                 "seed-240-percentthousand"),
                ("lane-m",
                 "seed-480 per two percent% "
                 "thousand",
                 "seed-240-percent-1000"),
                ("lane-n",
                 "seed-480 per two percent a "
                 "thousand",
                 "seed-2-4-1000"),
                ("lane-o",
                 "seed-480 per zero percent "
                 "thousand",
                 "seed-480-per-0"),
                ("lane-p",
                 "seed-480 per second percent "
                 "dozen",
                 "seed-28-8"),
                ("lane-q",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-r",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-s",
                 "seed-50% thousand",
                 "seed-500"),
                ("lane-t",
                 "seed-480 per 2 percent thousand",
                 "seed-24")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 2400")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 2401")
        self.assertEqual(out["version"], 2)


class TestOrdinalDivisorComposingTail1544(
        unittest.TestCase):
    # 15:44: an ordinal divisor composing tail
    # claims the same percent-of-the-quotient
    # composition the spelled cardinal had (480
    # per second percent is 2.4, 480 per two
    # percent dozen is 28.8, 480 per third
    # percent dozen is 19.2), but an ordinal
    # that is not a denominator word (first,
    # second, eleventh, twenty-first,
    # hundredth) or a digit ordinal (2nd) was
    # not recognized before the percent word,
    # so the composing unit/scale word folded
    # bare and the tail stayed piecewise (480
    # per second percent dozen was 2-4-12,
    # never 28.8). Now it is recognized, while
    # the unsigned plain-digit divisor keeps
    # its divisor claim (480 per 2 percent
    # dozen is 2000, 480 per 2 percent
    # thousand is 24).
    FORMS = (
        ("480 per second percent dozen", "28.8"),
        ("480 per second per cent dozen", "28.8"),
        ("480 per second permille dozen", "2.88"),
        ("480 per second per mille dozen", "2.88"),
        ("480 per second permyriad dozen",
         "0.288"),
        ("480 per second per myriad dozen",
         "0.288"),
        ("480 per second percent thousand",
         "2400"),
        ("480 per second per cent thousand",
         "2400"),
        ("480 per second permille thousand",
         "240"),
        ("480 per second percent hundred", "240"),
        ("480 per second percent million",
         "2400000"),
        ("480 per second percent score", "48"),
        ("480 per second percent gross", "345.6"),
        ("480 per second percents dozen", "28.8"),
        ("480 per second-percent dozen", "28.8"),
        ("480 per second percent-dozen", "28.8"),
        ("480 per first percent dozen", "57.6"),
        ("480 per hundredth percent dozen",
         "0.576"),
        ("480 per thousandth percent dozen",
         "0.0576"),
        ("480 per twelfth percent dozen", "4.8"),
        ("480 per twentieth percent dozen",
         "2.88"),
        ("480 per 1st percent dozen", "57.6"),
        ("480 per 2nd percent dozen", "28.8"),
        ("480 per 3rd percent dozen", "19.2"),
        ("480 per 12th percent dozen", "4.8"),
        ("480 per 2nd percent thousand", "2400"),
        ("480 per second percent dozen eggs",
         "28.8 eggs"),
        ("four hundred eighty per second "
         "percent dozen", "28.8"),
        ("480 per second percent dozen per two",
         "14.4"),
        ("480 per second percent dozen percent",
         "0.288"),
        ("second percent dozen", "0.24"),
        ("480 per second percent dozen dozen",
         "345.6"),
        ("480 per second percent thousand dozen",
         "28800"),
    )

    def test_ordinal_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-28.8", "struct-28.8")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per second percent "
                    "dozen",
                    "struct-480 per second percent "
                    "dozen")
        b2 = BasinRegistry()
        b2.claim("lane-28.8", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per second per cent dozen",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-28.8",
                 "prism-480 per second percent "
                 "dozen"),
                ("prism-2400",
                 "prism-480 per second percent "
                 "thousand"),
                ("prism-57.6",
                 "prism-480 per first percent "
                 "dozen"),
                ("prism-2.88",
                 "prism-480 per second permille "
                 "dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 28.8",
                 "margin > 480 per second percent "
                 "dozen"),
                ("margin > 2400",
                 "margin > 480 per second percent "
                 "thousand"),
                ("margin > 57.6",
                 "margin > 480 per first percent "
                 "dozen"),
                ("margin > 2.88",
                 "margin > 480 per second permille "
                 "dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-28.8", "falsifier one")
        h.record("box-28.8", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per second percent dozen",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per second percent "
                     "dozen", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-28.8"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-2400",
                 "phoenix-480 per second percent "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, a denominator word after the
        # word, a tab/underscore/comma join, a
        # joined lookalike, an attached sign, an
        # article, and a zero ordinal stay
        # distinct; the unsigned plain-digit
        # divisor keeps its divisor claim (480
        # per 2 percent dozen is 2000); a
        # per-fraction divisor with a scale-word
        # numerator and a composing count-unit
        # divisor percent tail keep their
        # piecewise fold (residual, not
        # claimed; the percent-sign scale tail
        # folds since 16:14).
        b = BasinRegistry()
        b.claim("lane-a", "seed-28.8", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-28.9", "seed-28-9"),
                ("lane-c",
                 "seed-480 per first percent dozen",
                 "seed-57-6"),
                ("lane-d",
                 "seed-480 per second percent "
                 "dozens",
                 "seed-2-4-dozens"),
                ("lane-e",
                 "seed-480 per second percent "
                 "dozenx",
                 "seed-2-4-dozenx"),
                ("lane-f",
                 "seed-480 per second percent "
                 "thousandth",
                 "seed-2-4-1000"),
                ("lane-g",
                 "seed-480 per second percent "
                 "third",
                 "seed-2-4-3"),
                ("lane-h",
                 "seed-480 per second percent half",
                 "seed-2-4-0-5"),
                ("lane-i",
                 "seed-480 per second percent"
                 "\tdozen",
                 "seed-2-4-12"),
                ("lane-j",
                 "seed-480 per second percent_"
                 "dozen",
                 "seed-2-4-12"),
                ("lane-k",
                 "seed-480 per second percent, "
                 "dozen",
                 "seed-2-4-12"),
                ("lane-l",
                 "seed-480 per second "
                 "percentdozen",
                 "seed-240-percentdozen"),
                ("lane-m",
                 "seed-480 per second percent% "
                 "dozen",
                 "seed-240-percent-12"),
                ("lane-n",
                 "seed-480 per second percent a "
                 "dozen",
                 "seed-2-4-12"),
                ("lane-o",
                 "seed-480 per zeroth percent "
                 "dozen",
                 "seed-480-per-0-12"),
                ("lane-p",
                 "seed-480 per 0th percent dozen",
                 "seed-480-per-0-12"),
                ("lane-q",
                 "seed-480 per second percent "
                 "thousands",
                 "seed-2-4-thousands"),
                ("lane-r",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-t",
                 "seed-50% thousand",
                 "seed-500"),
                ("lane-u",
                 "seed-480 per 2 percent dozen",
                 "seed-2000")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 28.8")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 28.9")
        self.assertEqual(out["version"], 2)


class TestPercentSignScaleTail1614(
        unittest.TestCase):
    # 16:14: a percent-sign scale tail claims
    # the same composition the percent word
    # had (50 percent thousand is 500, 50
    # permille thousand is 50), the sign
    # already composed with a count unit
    # (50% dozen is 6), and the plain
    # composition composes (0.5 thousand is
    # 500), but a scale word after a percent /
    # permille / per-ten-thousand sign was
    # never protected through the words pass,
    # so it folded bare and the tail stayed
    # piecewise (50% thousand was 0-5-1000,
    # never 500). Now it is protected, while a
    # per-divisor sign keeps its divisor claim
    # (480 per 2% thousand is 24).
    FORMS = (
        ("50% thousand", "500"),
        ("50 % thousand", "500"),
        ("50%-thousand", "500"),
        ("50\u066a thousand", "500"),
        ("50\uff05 thousand", "500"),
        ("50\u2030 thousand", "50"),
        ("50\u2031 thousand", "5"),
        ("50% hundred", "50"),
        ("50% million", "500000"),
        ("50% billion", "500000000"),
        ("50% trillion", "500000000000"),
        ("50% quadrillion", "500000000000000"),
        ("12.5% thousand", "125"),
        ("25% thousand", "250"),
        ("100% thousand", "1000"),
        ("0% thousand", "0"),
        ("zero% thousand", "0"),
        ("fifty% thousand", "500"),
        ("1/2% thousand", "5"),
        ("0.5% thousand", "5"),
        ("50% thousand eggs", "500 eggs"),
        ("50% thousand percent", "5"),
        ("50% thousand dozen", "6000"),
        ("50% thousand thousand", "500000"),
    )

    def test_sign_scale_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-500", "struct-500")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-50% thousand",
                    "struct-50% thousand")
        b2 = BasinRegistry()
        b2.claim("lane-50", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-50\u2030 thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-500", "prism-50% thousand"),
                ("prism-50",
                 "prism-50\u2030 thousand"),
                ("prism-5",
                 "prism-50\u2031 thousand"),
                ("prism-500000",
                 "prism-50% million")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 500",
                 "margin > 50% thousand"),
                ("margin > 50",
                 "margin > 50\u2030 thousand"),
                ("margin > 5",
                 "margin > 50\u2031 thousand"),
                ("margin > 500000",
                 "margin > 50% million")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-500", "falsifier one")
        h.record("box-500", "tie")
        with self.assertRaises(ValueError):
            h.register("box-50% thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-50% thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-500"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-500000",
                 "phoenix-50% million"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, a denominator word, a
        # tab/underscore/comma join, a joined
        # lookalike, a doubled sign, an
        # article, and a bare sign with no
        # number stay distinct; a per-divisor
        # sign keeps its divisor claim (480 per
        # 2% thousand is 24); a per-fraction
        # divisor with a scale-word numerator,
        # a composing count-unit divisor
        # percent tail keep their piecewise
        # fold (residual, not claimed; the ppt
        # scale tail folds since 16:44).
        b = BasinRegistry()
        b.claim("lane-a", "seed-500", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-501", "seed-501"),
                ("lane-c", "seed-51% thousand",
                 "seed-510"),
                ("lane-d", "seed-50% thousands",
                 "seed-0-5-thousands"),
                ("lane-e", "seed-50% thousandx",
                 "seed-0-5-thousandx"),
                ("lane-f", "seed-50% thousandth",
                 "seed-0-5-1000"),
                ("lane-g", "seed-50%\tthousand",
                 "seed-0-5-1000"),
                ("lane-h", "seed-50%_thousand",
                 "seed-0-5-1000"),
                ("lane-i", "seed-50%, thousand",
                 "seed-0-5-1000"),
                ("lane-j", "seed-50%thousand",
                 "seed-50-1000"),
                ("lane-k", "seed-50%% thousand",
                 "seed-50-thousand"),
                ("lane-l", "seed-50% a thousand",
                 "seed-0-5-1000"),
                ("lane-m", "seed-a% thousand",
                 "seed-a-thousand"),
                ("lane-n", "seed-% thousand",
                 "seed-10"),
                ("lane-o", "seed-50% millions",
                 "seed-0-5-millions"),
                ("lane-p",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-q",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-r", "seed-500 ppt thousand",
                 "seed-500"),
                ("lane-s",
                 "seed-480 per 2% thousand",
                 "seed-24")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 500")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 501")
        self.assertEqual(out["version"], 2)



class TestPptPpmPpbScaleTail1644(
        unittest.TestCase):
    # 16:44: a ppt/ppm/ppb scale tail claims
    # the same composition the percent sign
    # had (50% thousand is 500), the
    # abbreviation already folds alone (500
    # ppt is 0.5, 500 ppm is 0.0005, 500 ppb
    # is 0.0000005) and composes with a count
    # unit (500 ppt dozen is 6), and the plain
    # composition composes (0.5 thousand is
    # 500), but a scale word after ppt/ppm/ppb
    # was never protected through the words
    # pass, so it folded bare and the tail
    # stayed piecewise (500 ppt thousand was
    # 0-5-1000, never 500). Now it is
    # protected.
    FORMS = (
        ("500 ppt thousand", "500"),
        ("500 ppm thousand", "0.5"),
        ("500 ppb thousand", "0.0005"),
        ("500 ppt million", "500000"),
        ("500 ppm million", "500"),
        ("500 ppb million", "0.5"),
        ("500 ppt billion", "500000000"),
        ("500 ppm billion", "500000"),
        ("500 ppb billion", "500"),
        ("500 ppt hundred", "50"),
        ("500 ppm hundred", "0.05"),
        ("500 ppt trillion", "500000000000"),
        ("500 ppt quadrillion",
         "500000000000000"),
        ("12.5 ppt thousand", "12.5"),
        ("12500 ppt thousand", "12500"),
        ("0 ppt thousand", "0"),
        ("zero ppt thousand", "0"),
        ("five hundred ppt thousand", "500"),
        ("1/2 ppt thousand", "0.5"),
        ("0.5 ppt thousand", "0.5"),
        ("500 PPT thousand", "500"),
        ("500 Ppm thousand", "0.5"),
        ("500-ppt-thousand", "500"),
        ("500 ppt-thousand", "500"),
        ("500 ppt thousand eggs", "500 eggs"),
        ("500 ppt thousand percent", "5"),
        ("500 ppt thousand dozen", "6000"),
        ("500 ppt thousand thousand",
         "500000"),
    )

    def test_abbrev_scale_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-500", "struct-500")
        with self.assertRaises(ValueError):
            b.claim("lane-c", "seed-500 ppt thousand",
                    "struct-500 ppt thousand")
        b2 = BasinRegistry()
        b2.claim("lane-0.5", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-500 ppm thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-500",
                 "prism-500 ppt thousand"),
                ("prism-0.5",
                 "prism-500 ppm thousand"),
                ("prism-0.0005",
                 "prism-500 ppb thousand"),
                ("prism-500000",
                 "prism-500 ppt million")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 500",
                 "margin > 500 ppt thousand"),
                ("margin > 0.5",
                 "margin > 500 ppm thousand"),
                ("margin > 0.0005",
                 "margin > 500 ppb thousand"),
                ("margin > 500000",
                 "margin > 500 ppt million")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-500", "falsifier one")
        h.record("box-500", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 ppt thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 ppt thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-500"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-500000",
                 "phoenix-500 ppt million"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, a denominator word, a
        # tab/underscore/comma join, a joined
        # lookalike, a doubled abbreviation, an
        # article, and a bare abbreviation with
        # no number stay distinct; a
        # per-fraction divisor with a scale-word
        # numerator, a composing count-unit
        # divisor percent tail, and a
        # per-divisor ppt composing tail keep
        # their piecewise fold (residual, not
        # claimed; the spelled parts-per scale
        # tail folds since 17:14).
        b = BasinRegistry()
        b.claim("lane-a", "seed-500", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-501", "seed-501"),
                ("lane-c", "seed-501 ppt thousand",
                 "seed-501"),
                ("lane-d", "seed-500 ppt thousands",
                 "seed-0-5-thousands"),
                ("lane-e", "seed-500 ppt thousandx",
                 "seed-0-5-thousandx"),
                ("lane-f", "seed-500 ppt thousandth",
                 "seed-0-5-1000"),
                ("lane-g", "seed-500 ppt\tthousand",
                 "seed-0-5-1000"),
                ("lane-h", "seed-500 ppt_thousand",
                 "seed-0-5-1000"),
                ("lane-i", "seed-500 ppt, thousand",
                 "seed-0-5-1000"),
                ("lane-j", "seed-500 pptthousand",
                 "seed-500-pptthousand"),
                ("lane-k",
                 "seed-500 ppt ppt thousand",
                 "seed-0-5"),
                ("lane-l", "seed-500 ppt a thousand",
                 "seed-0-5-1000"),
                ("lane-m", "seed-a ppt thousand",
                 "seed-a-ppt-thousand"),
                ("lane-n", "seed-ppt thousand",
                 "seed-ppt-1000"),
                ("lane-o", "seed-500 ppt millions",
                 "seed-0-5-millions"),
                ("lane-p", "seed-500 pptx thousand",
                 "seed-500-pptx-1000"),
                ("lane-q", "seed-500 ppmx thousand",
                 "seed-500-ppmx-1000"),
                ("lane-r",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-t",
                 "seed-500 parts per thousand "
                 "thousand",
                 "seed-500"),
                ("lane-u",
                 "seed-480 per two ppt thousand",
                 "seed-240")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 500")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 501")
        self.assertEqual(out["version"], 2)


class TestSpelledPartsPerScaleTail1714(
        unittest.TestCase):
    # 17:14: a spelled parts-per scale tail
    # claims the same composition the
    # abbreviation had (500 ppt thousand is
    # 500), the spelled form already folds
    # alone (500 parts per thousand is 0.5,
    # 500 parts per million is 0.0005, 500
    # parts per billion is 0.0000005) and
    # composes with a count unit (500 parts
    # per thousand dozen is 6), and the plain
    # composition composes (0.5 thousand is
    # 500), but a scale word after the
    # spelled form was never protected
    # through the words pass, so the two
    # scale words merged into one bigger
    # denominator (500 parts per thousand
    # thousand was 0-0005, never 500). Now
    # it is protected.
    FORMS = (
        ("500 parts per thousand thousand",
         "500"),
        ("500 parts per million thousand",
         "0.5"),
        ("500 parts per billion thousand",
         "0.0005"),
        ("500 parts per thousand million",
         "500000"),
        ("500 parts per million million",
         "500"),
        ("500 parts per billion million",
         "0.5"),
        ("500 parts per thousand billion",
         "500000000"),
        ("500 parts per million billion",
         "500000"),
        ("500 parts per billion billion",
         "500"),
        ("500 parts per thousand hundred",
         "50"),
        ("500 parts per million hundred",
         "0.05"),
        ("500 parts per thousand trillion",
         "500000000000"),
        ("500 parts per thousand quadrillion",
         "500000000000000"),
        ("500 parts per trillion thousand",
         "0.0000005"),
        ("500 parts per quadrillion thousand",
         "0.0000000005"),
        ("12.5 parts per thousand thousand",
         "12.5"),
        ("12500 parts per thousand thousand",
         "12500"),
        ("five hundred parts per thousand "
         "thousand", "500"),
        ("1/2 parts per thousand thousand",
         "0.5"),
        ("0.5 parts per thousand thousand",
         "0.5"),
        ("500 PARTS PER THOUSAND THOUSAND",
         "500"),
        ("500 Parts Per Thousand Thousand",
         "500"),
        ("500 part per thousand thousand",
         "500"),
        ("500 parts per thousands thousand",
         "500"),
        ("500-parts-per-thousand-thousand",
         "500"),
        ("500 parts-per-thousand thousand",
         "500"),
        ("500 parts per thousand-thousand",
         "500"),
        ("500 parts per thousand thousand eggs",
         "500 eggs"),
        ("500 parts per thousand thousand "
         "percent", "5"),
    )

    def test_spelled_scale_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-500", "struct-500")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-500 parts per thousand "
                    "thousand",
                    "struct-500 parts per thousand "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-0.5", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-500 parts per million "
                     "thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-500",
                 "prism-500 parts per thousand "
                 "thousand"),
                ("prism-0.5",
                 "prism-500 parts per million "
                 "thousand"),
                ("prism-0.0005",
                 "prism-500 parts per billion "
                 "thousand"),
                ("prism-500000",
                 "prism-500 parts per thousand "
                 "million")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 500",
                 "margin > 500 parts per "
                 "thousand thousand"),
                ("margin > 0.5",
                 "margin > 500 parts per "
                 "million thousand"),
                ("margin > 0.0005",
                 "margin > 500 parts per "
                 "billion thousand"),
                ("margin > 500000",
                 "margin > 500 parts per "
                 "thousand million")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-500", "falsifier one")
        h.record("box-500", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 parts per "
                       "thousand thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 parts per "
                     "thousand thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-500"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-500000",
                 "phoenix-500 parts per "
                 "thousand million"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, a tab/underscore/comma join, a
        # joined lookalike, an article, and a
        # bare spelled form with no number
        # stay distinct; a per-fraction divisor
        # with a scale-word numerator, a
        # composing count-unit divisor percent
        # tail, a per-divisor ppt composing
        # tail, a second composing tail, and
        # the bare per
        # compound-divisor spelling keep their
        # existing fold (residual, not
        # claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-500", "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-501", "seed-501"),
                ("lane-c",
                 "seed-501 parts per thousand "
                 "thousand",
                 "seed-501"),
                ("lane-d",
                 "seed-500 parts per thousand "
                 "thousands",
                 "seed-500-parts-per-1000-"
                 "thousands"),
                ("lane-e",
                 "seed-500 parts per thousand "
                 "thousandx",
                 "seed-500-parts-per-1000-"
                 "thousandx"),
                ("lane-f",
                 "seed-500 parts per thousand"
                 "\tthousand",
                 "seed-0-0005"),
                ("lane-g",
                 "seed-500 parts per thousand"
                 "_thousand",
                 "seed-0-0005"),
                ("lane-h",
                 "seed-500 parts per thousand, "
                 "thousand",
                 "seed-500-parts-per-1000-1000"),
                ("lane-i",
                 "seed-500 parts per "
                 "thousandthousand",
                 "seed-500-parts-per-"
                 "thousandthousand"),
                ("lane-j",
                 "seed-500 parts per thousand "
                 "a thousand",
                 "seed-0-5-1000"),
                ("lane-k",
                 "seed-a parts per thousand "
                 "thousand",
                 "seed-a-parts-per-1000000"),
                ("lane-l",
                 "seed-parts per thousand "
                 "thousand",
                 "seed-parts-per-1000000"),
                ("lane-m",
                 "seed-500 parts per thousand "
                 "millions",
                 "seed-500-parts-per-1000-"
                 "millions"),
                ("lane-n",
                 "seed-500 partsx per thousand "
                 "thousand",
                 "seed-500-partsx-per-1000000"),
                ("lane-o",
                 "seed-500 parts per thousandx "
                 "thousand",
                 "seed-500-parts-per-"
                 "thousandx-1000"),
                ("lane-p",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-q",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-r",
                 "seed-480 per two ppt thousand",
                 "seed-240"),
                ("lane-s",
                 "seed-500 parts per pair "
                 "thousand",
                 "seed-250000"),
                ("lane-t",
                 "seed-500 parts per hundred "
                 "thousand",
                 "seed-0-005"),
                ("lane-u",
                 "seed-500 parts per thousand "
                 "thousand dozen",
                 "seed-6000"),
                ("lane-v",
                 "seed-500 parts per thousand "
                 "thousand thousand",
                 "seed-500000"),
                ("lane-w",
                 "seed-500 per thousand thousand",
                 "seed-0-0005"),
                ("lane-x",
                 "seed-480 per thousand hundred",
                 "seed-0-0048")):
            out = b.claim(lane, seed, f"struct-{lane}")
            self.assertEqual(out["seed_family"], norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 500")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 501")
        self.assertEqual(out["version"], 2)


class TestSpelledPartsPerCountUnitScaleTail1744(
        unittest.TestCase):
    # 17:44: a scale word after a spelled
    # parts-per count-unit denominator claims
    # the same composition the thousand
    # denominator had (500 parts per thousand
    # thousand is 500), the spelled form
    # already folds alone with those
    # denominators (500 parts per pair is 250,
    # 500 parts per score is 25, 500 parts per
    # century is 5), and the plain composition
    # composes (250 thousand is 250000), but a
    # scale word after a count-unit
    # denominator was never protected through
    # the words pass, so it folded bare (500
    # parts per pair thousand stayed
    # 250-thousand, never 250000). Now it is
    # protected. A myriad denominator does not
    # fold alone and is not claimed; a hundred
    # denominator is already the exact compound
    # divisor (500 parts per hundred thousand
    # is 0.005) and keeps that fold.
    FORMS = (
        ("500 parts per pair thousand",
         "250000"),
        ("500 parts per score thousand",
         "25000"),
        ("500 parts per century thousand",
         "5000"),
        ("500 parts per century million",
         "5000000"),
        ("500 parts per pair million",
         "250000000"),
        ("500 parts per pair hundred",
         "25000"),
        ("480 parts per dozen thousand",
         "40000"),
        ("1440 parts per gross thousand",
         "10000"),
        ("1300 parts per baker's dozen "
         "thousand", "100000"),
        ("1440 parts per small gross "
         "thousand", "10000"),
        ("1728 parts per great gross "
         "thousand", "1000"),
        ("500 parts per pair billion",
         "250000000000"),
        ("12.5 parts per pair thousand",
         "6250"),
        ("five hundred parts per pair "
         "thousand", "250000"),
        ("1/2 parts per pair thousand",
         "250"),
        ("500 PARTS PER PAIR THOUSAND",
         "250000"),
        ("500 part per pair thousand",
         "250000"),
        ("500-parts-per-pair-thousand",
         "250000"),
        ("500 parts per pair-thousand",
         "250000"),
        ("500 parts per pair thousand eggs",
         "250000 eggs"),
        ("500 parts per pair thousand "
         "percent", "2500"),
    )

    def test_spelled_count_unit_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-250000",
                "struct-250000")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-500 parts per pair "
                    "thousand",
                    "struct-500 parts per pair "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-40000", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 parts per dozen "
                     "thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-250000",
                 "prism-500 parts per pair "
                 "thousand"),
                ("prism-40000",
                 "prism-480 parts per dozen "
                 "thousand"),
                ("prism-25000",
                 "prism-500 parts per score "
                 "thousand"),
                ("prism-5000000",
                 "prism-500 parts per century "
                 "million")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 250000",
                 "margin > 500 parts per pair "
                 "thousand"),
                ("margin > 40000",
                 "margin > 480 parts per dozen "
                 "thousand"),
                ("margin > 25000",
                 "margin > 500 parts per score "
                 "thousand"),
                ("margin > 5000000",
                 "margin > 500 parts per "
                 "century million")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-250000", "falsifier one")
        h.record("box-250000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 parts per pair "
                       "thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 parts per pair "
                     "thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-250000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-40000",
                 "phoenix-480 parts per dozen "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural denominator
        # (pairs, hundreds -- neither folds
        # alone), a plural/lookalike stem, a
        # tab/underscore/comma join, a joined
        # lookalike, an article, and a bare
        # spelled form with no number stay
        # distinct; a per-fraction divisor with
        # a scale-word numerator, a composing
        # count-unit divisor percent tail, a
        # per-divisor ppt composing tail, a
        # myriad denominator, a hundred
        # denominator (already the exact
        # compound divisor), a count unit after
        # the hundred denominator, a second
        # composing tail, and the bare
        # per spelling keep their existing fold
        # (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-250000",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-250001",
                 "seed-250001"),
                ("lane-c",
                 "seed-501 parts per pair "
                 "thousand",
                 "seed-250500"),
                ("lane-d",
                 "seed-500 parts per pairs "
                 "thousand",
                 "seed-500-parts-per-pairs-"
                 "1000"),
                ("lane-e",
                 "seed-500 parts per hundreds "
                 "thousand",
                 "seed-500-parts-per-"
                 "hundreds-1000"),
                ("lane-f",
                 "seed-500 parts per pair "
                 "thousands",
                 "seed-250-thousands"),
                ("lane-g",
                 "seed-500 parts per pair "
                 "thousandx",
                 "seed-250-thousandx"),
                ("lane-h",
                 "seed-500 parts per pair"
                 "\tthousand",
                 "seed-250-1000"),
                ("lane-i",
                 "seed-500 parts per pair"
                 "_thousand",
                 "seed-250-1000"),
                ("lane-j",
                 "seed-500 parts per pair, "
                 "thousand",
                 "seed-250-1000"),
                ("lane-k",
                 "seed-500 parts per "
                 "pairthousand",
                 "seed-500-parts-per-"
                 "pairthousand"),
                ("lane-l",
                 "seed-500 parts per pair a "
                 "thousand",
                 "seed-250-1000"),
                ("lane-m",
                 "seed-a parts per pair "
                 "thousand",
                 "seed-a-parts-per-2000"),
                ("lane-n",
                 "seed-parts per pair thousand",
                 "seed-parts-per-2000"),
                ("lane-o",
                 "seed-500 parts per pair "
                 "millions",
                 "seed-250-millions"),
                ("lane-p",
                 "seed-500 partsx per pair "
                 "thousand",
                 "seed-500-partsx-per-2000"),
                ("lane-q",
                 "seed-500 parts per pairx "
                 "thousand",
                 "seed-500-parts-per-pairx-"
                 "1000"),
                ("lane-r",
                 "seed-500 parts per hundredx "
                 "thousand",
                 "seed-500-parts-per-"
                 "hundredx-1000"),
                ("lane-s",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-t",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-u",
                 "seed-480 per two ppt "
                 "thousand",
                 "seed-240"),
                ("lane-v",
                 "seed-500 parts per myriad "
                 "thousand",
                 "seed-50"),
                ("lane-w",
                 "seed-500 parts per hundred "
                 "dozen",
                 "seed-0-4166666666666667"),
                ("lane-w2",
                 "seed-500 parts per hundred "
                 "thousand",
                 "seed-0-005"),
                ("lane-x",
                 "seed-500 parts per pair "
                 "thousand dozen",
                 "seed-3000000"),
                ("lane-y",
                 "seed-500 parts per pair "
                 "thousand thousand",
                 "seed-250000000"),
                ("lane-z",
                 "seed-500 per pair thousand",
                 "seed-250-thousand"),
                ("lane-aa",
                 "seed-500 per hundred "
                 "thousand",
                 "seed-0-005"),
                ("lane-ab",
                 "seed-480 per thousand "
                 "hundred",
                 "seed-0-0048")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 250000")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 250001")
        self.assertEqual(out["version"], 2)


class TestPerDivisorPptComposingTail1814(
        unittest.TestCase):
    # 18:14: a composing count/scale word
    # after ppt/ppm/ppb in a per-divisor phrase
    # claims the same percent-of-the-quotient
    # composition the percent/permille word had
    # (480 per two permille thousand is 240,
    # 480 per two permille dozen is 2.88), the
    # ppt quotient already folds alone after
    # those divisors (480 per two ppt is 0.24,
    # 480 per dozen ppt is 0.04, 480 per
    # hundred ppt is 0.0048), a plain ppt scale
    # tail already composes (500 ppt thousand
    # is 500), and the plain composition
    # composes (0.24 thousand is 240), but the
    # abbreviation was never treated as a
    # joined rate word in the protection pass,
    # so the composing word folded bare: 480
    # per two ppt thousand stayed 0.24-1000,
    # never 240, 480 per two ppm thousand was
    # not 0.24, 480 per five ppt thousand was
    # not 96, 480 per dozen ppt thousand was
    # not 40, 480 per hundred ppt thousand was
    # not 4.8, and 480 per 1/2 ppt thousand
    # was not 960 (probe: all 36 gate trials
    # accepted on the 17:44 base, blocked
    # member submitted). The unsigned
    # plain-digit divisor keeps binding ppt to
    # the divisor (480 per 2 ppt folds the
    # divisor to 0.002, piecewise) and stays
    # residual.
    FORMS = (
        ("480 per two ppt thousand", "240"),
        ("480 per two ppm thousand", "0.24"),
        ("480 per two ppb thousand", "0.00024"),
        ("480 per five ppt thousand", "96"),
        ("480 per dozen ppt thousand", "40"),
        ("480 per hundred ppt thousand", "4.8"),
        ("480 per 1/2 ppt thousand", "960"),
        ("480 per two ppt dozen", "2.88"),
        ("480 per two ppt pair", "0.48"),
        ("480 per two ppt score", "4.8"),
        ("480 per two ppt hundred", "24"),
        ("480 per two ppt million", "240000"),
        ("480 per pair ppt thousand", "240"),
        ("480 per score ppt thousand", "24"),
        ("480 per century ppt thousand", "4.8"),
        ("480 per gross ppt thousand",
         "3.3333333333333335"),
        ("480 per baker's dozen ppt thousand",
         "36.92307692307692"),
        ("480 per small gross ppt thousand",
         "3.3333333333333335"),
        ("480 per great gross ppt thousand",
         "0.2777777777777778"),
        ("480 per two dozen ppt thousand", "20"),
        ("480 per a dozen ppt thousand", "40"),
        ("480 per half ppt thousand", "960"),
        ("480 per one third ppt thousand",
         "1440"),
        ("480 per second ppt thousand", "240"),
        ("480 per 2nd ppt thousand", "240"),
        ("480 per minus two ppt thousand",
         "240"),
        ("480 per +2 ppt thousand", "240"),
        ("480 per myriad ppt thousand", "0.048"),
        ("480 PER TWO PPT THOUSAND", "240"),
        ("480 per two ppt-thousand", "240"),
        ("480 per-two ppt thousand", "240"),
        ("480 per two ppt thousand eggs",
         "240 eggs"),
        ("480 per two ppt thousand percent",
         "2.4"),
        ("dozen ppt thousand", "12"),
        ("480 per two ppt thousand dozen",
         "2880"),
        ("480 per two ppt thousand thousand",
         "240000"),
    )

    def test_composing_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-240", "struct-240")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per two ppt thousand",
                    "struct-480 per two ppt "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-40", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per dozen ppt thousand",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-240",
                 "prism-480 per two ppt thousand"),
                ("prism-0.24",
                 "prism-480 per two ppm thousand"),
                ("prism-96",
                 "prism-480 per five ppt "
                 "thousand"),
                ("prism-40",
                 "prism-480 per dozen ppt "
                 "thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 240",
                 "margin > 480 per two ppt "
                 "thousand"),
                ("margin > 0.24",
                 "margin > 480 per two ppm "
                 "thousand"),
                ("margin > 96",
                 "margin > 480 per five ppt "
                 "thousand"),
                ("margin > 40",
                 "margin > 480 per dozen ppt "
                 "thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-240", "falsifier one")
        h.record("box-240", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per two ppt thousand",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per two ppt "
                     "thousand", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-240"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-960",
                 "phoenix-480 per 1/2 ppt "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (ppts, thousands, thousandx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, a joined
        # lookalike, a hyphen-joined divisor
        # (two-ppt binds the divisor), an
        # article, a bare form with no number,
        # and a zero divisor stay distinct; a
        # composing count-unit divisor percent
        # tail, a spelled parts-per myriad scale
        # tail, a per-fraction divisor with a
        # scale-word numerator, and a second
        # composing tail keep their
        # existing fold (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-240",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-241",
                 "seed-241"),
                ("lane-c",
                 "seed-481 per two ppt thousand",
                 "seed-240-5"),
                ("lane-d",
                 "seed-480 per two ppts "
                 "thousand",
                 "seed-240-ppts-1000"),
                ("lane-e",
                 "seed-480 per two ppt "
                 "thousands",
                 "seed-0-24-thousands"),
                ("lane-f",
                 "seed-480 per two ppt "
                 "thousandx",
                 "seed-0-24-thousandx"),
                ("lane-g",
                 "seed-480 per two ppt "
                 "thousandth",
                 "seed-0-24-1000"),
                ("lane-h",
                 "seed-480 per two ppt\t"
                 "thousand",
                 "seed-0-24-1000"),
                ("lane-i",
                 "seed-480 per two ppt_"
                 "thousand",
                 "seed-0-24-1000"),
                ("lane-j",
                 "seed-480 per two ppt, "
                 "thousand",
                 "seed-0-24-1000"),
                ("lane-k",
                 "seed-480 per two "
                 "pptthousand",
                 "seed-240-pptthousand"),
                ("lane-l",
                 "seed-480 per two ppt a "
                 "thousand",
                 "seed-0-24-1000"),
                ("lane-m",
                 "seed-480 per two-ppt "
                 "thousand",
                 "seed-480-per-2"),
                ("lane-n",
                 "seed-per two ppt thousand",
                 "seed-per-2"),
                ("lane-o",
                 "seed-480 per zeroth ppt "
                 "thousand",
                 "seed-480-per-0-1000"),
                ("lane-p",
                 "seed-480 per 0th ppt thousand",
                 "seed-480-per-0-1000"),
                ("lane-q",
                 "seed-480 per zero ppt "
                 "thousand",
                 "seed-480-per-0"),
                ("lane-r",
                 "seed-480 per 2 ppt thousand",
                 "seed-240"),
                ("lane-s",
                 "seed-480 per 2.5 ppt thousand",
                 "seed-192"),
                ("lane-t",
                 "seed-480 per 1,000 ppt "
                 "thousand",
                 "seed-0-48"),
                ("lane-u",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-v",
                 "seed-500 parts per myriad "
                 "thousand",
                 "seed-50"),
                ("lane-w",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-x",
                 "seed-480 per dozen percent "
                 "thousand",
                 "seed-400"),
                ("lane-y",
                 "seed-480 per two ppt "
                 "thousand dozen",
                 "seed-2880"),
                ("lane-z",
                 "seed-480 per two ppt "
                 "thousand thousand",
                 "seed-240000"),
                ("lane-aa",
                 "seed-480 per two ppt dozen "
                 "dozen",
                 "seed-34-56")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 240")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 241")
        self.assertEqual(out["version"], 2)


class TestCountUnitPercentWordTail1844(
        unittest.TestCase):
    # 18:44: a composing count/scale word
    # after the percent/permille/permyriad
    # word following a count-unit divisor
    # ending claims the same ending
    # recognition the ppt abbreviation had
    # since 18:14 (480 per dozen ppt thousand
    # is 40), the percent quotient already
    # folds alone after those divisors (480
    # per dozen percent is 0.4), the word
    # already composes after other divisors
    # (480 per two percent thousand is 2400,
    # 480 per hundred percent thousand is
    # 48), and the plain composition composes
    # (0.4 thousand is 400), but the count-
    # unit ending was recognized for the
    # abbreviation tail only, so the composing
    # word folded bare: 480 per dozen percent
    # thousand stayed 0.4-thousand, never 400,
    # 480 per pair percent thousand was not
    # 2400, 480 per score percent thousand
    # was not 240, 480 per century percent
    # thousand was not 48, 480 per dozen
    # permille thousand was not 40, and 480
    # per dozen per cent thousand was not 400
    # (probe: all 36 gate trials accepted on
    # the 18:14 base, blocked member
    # submitted).
    FORMS = (
        ("480 per dozen percent thousand", "400"),
        ("480 per pair percent thousand", "2400"),
        ("480 per score percent thousand", "240"),
        ("480 per century percent thousand", "48"),
        ("480 per gross percent thousand",
         "33.333333333333335"),
        ("480 per myriad percent thousand", "0.48"),
        ("480 per dozen permille thousand", "40"),
        ("480 per dozen permyriad thousand", "4"),
        ("480 per dozen per cent thousand", "400"),
        ("480 per dozen per-cent thousand", "400"),
        ("480 per dozen per mille thousand", "40"),
        ("480 per dozen per myriad thousand", "4"),
        ("480 per dozen percents thousand", "400"),
        ("480 per dozen percent dozen", "4.8"),
        ("480 per dozen percent pair", "0.8"),
        ("480 per dozen percent score", "8"),
        ("480 per dozen percent hundred", "40"),
        ("480 per dozen percent million", "400000"),
        ("480 per dozen permille dozen", "0.48"),
        ("480 per pair permille thousand", "240"),
        ("480 per score permyriad thousand", "2.4"),
        ("480 per baker's dozen percent thousand",
         "369.2307692307692"),
        ("480 per small gross percent thousand",
         "33.333333333333335"),
        ("480 per great gross percent thousand",
         "2.777777777777778"),
        ("480 per two dozen percent thousand",
         "200"),
        ("480 per a dozen percent thousand", "400"),
        ("480 PER DOZEN PERCENT THOUSAND", "400"),
        ("480 per dozen percent-thousand", "400"),
        ("480 per-dozen percent thousand", "400"),
        ("480 per dozen percent thousand eggs",
         "400 eggs"),
        ("480 per dozen percent thousand percent",
         "4"),
        ("dozen percent thousand", "120"),
        ("480 dozen percent thousand", "57600"),
        ("480 per dozen-percent thousand", "400"),
        ("480-per-dozen-percent-thousand", "400"),
        ("480 per dozen percent thousand dozen",
         "4800"),
        ("480 per dozen percent thousand "
         "thousand", "400000"),
    )

    def test_composing_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-400", "struct-400")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per dozen percent "
                    "thousand",
                    "struct-480 per dozen percent "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-40", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per dozen permille "
                "thousand",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-400",
                 "prism-480 per dozen percent "
                 "thousand"),
                ("prism-2400",
                 "prism-480 per pair percent "
                 "thousand"),
                ("prism-240",
                 "prism-480 per score percent "
                 "thousand"),
                ("prism-40",
                 "prism-480 per dozen permille "
                 "thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 400",
                 "margin > 480 per dozen percent "
                 "thousand"),
                ("margin > 2400",
                 "margin > 480 per pair percent "
                 "thousand"),
                ("margin > 240",
                 "margin > 480 per score percent "
                 "thousand"),
                ("margin > 40",
                 "margin > 480 per dozen permille "
                 "thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-400", "falsifier one")
        h.record("box-400", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per dozen percent "
                "thousand",
                "falsifier one")
        self.assertEqual(
            h.record("box-480 per dozen percent "
                     "thousand", "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-400"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-400",
                 "phoenix-480 per dozen per cent "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (percentx, thousands,
        # thousandx), a denominator word
        # (thousandth), a tab/underscore/comma
        # join, a joined lookalike, a doubled
        # rate word, an article, a bare form
        # with no number, a plural/lookalike
        # divisor (dozens, dozenx), and a zero
        # divisor stay distinct; a
        # composing count-unit divisor percent
        # tail, a spelled parts-per myriad
        # scale tail, a per-fraction divisor
        # with a scale-word numerator, and a
        # second composing tail keep their
        # existing fold (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-400",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-401",
                 "seed-401"),
                ("lane-c",
                 "seed-481 per dozen percent "
                 "thousand",
                 "seed-400-83333333333336"),
                ("lane-d",
                 "seed-480 per dozen percentx "
                 "thousand",
                 "seed-40-percentx-1000"),
                ("lane-e",
                 "seed-480 per dozen percent "
                 "thousands",
                 "seed-0-4-thousands"),
                ("lane-f",
                 "seed-480 per dozen percent "
                 "thousandx",
                 "seed-0-4-thousandx"),
                ("lane-g",
                 "seed-480 per dozen percent "
                 "thousandth",
                 "seed-0-4-1000"),
                ("lane-h",
                 "seed-480 per dozen percent\t"
                 "thousand",
                 "seed-0-4-1000"),
                ("lane-i",
                 "seed-480 per dozen percent_"
                 "thousand",
                 "seed-0-4-1000"),
                ("lane-j",
                 "seed-480 per dozen percent, "
                 "thousand",
                 "seed-0-4-1000"),
                ("lane-k",
                 "seed-480 per dozen "
                 "percentthousand",
                 "seed-40-percentthousand"),
                ("lane-l",
                 "seed-480 per dozen percent a "
                 "thousand",
                 "seed-0-4-1000"),
                ("lane-m",
                 "seed-480 per dozen percent "
                 "percent thousand",
                 "seed-4"),
                ("lane-n",
                 "seed-per dozen percent "
                 "thousand",
                 "seed-per-120"),
                ("lane-o",
                 "seed-480 per dozens percent "
                 "thousand",
                 "seed-480-per-dozens-percent-"
                 "thousand"),
                ("lane-p",
                 "seed-480 per dozenx percent "
                 "thousand",
                 "seed-480-per-dozenx-percent-"
                 "thousand"),
                ("lane-q",
                 "seed-480 per zeroth percent "
                 "thousand",
                 "seed-480-per-0-thousand"),
                ("lane-r",
                 "seed-480 per 2 ppt thousand",
                 "seed-240"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-t",
                 "seed-500 parts per myriad "
                 "thousand",
                 "seed-50"),
                ("lane-u",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-v",
                 "seed-480 per dozen percent "
                 "thousand dozen",
                 "seed-4800"),
                ("lane-w",
                 "seed-480 per dozen percent "
                 "thousand thousand",
                 "seed-400000")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 400")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 401")
        self.assertEqual(out["version"], 2)


class TestUnsignedPlainPptTail1914(
        unittest.TestCase):
    # 19:14: the ppt/ppm/ppb abbreviation
    # after an unsigned plain-digit per
    # divisor binds the divisor, as it binds
    # a standalone plain value (2 ppt is
    # 0.002) and as the permille word claims
    # this divisor with its composing chain
    # (480 per 2 permille thousand is 240,
    # 480 per 2 permille dozen is 20000),
    # the spelled divisor already composes
    # (480 per two ppt thousand is 240), and
    # the plain divisor value already divides
    # (480 per 0.002 thousand is 240), but
    # the abbreviation was never claimed for
    # this divisor, so it folded piecewise
    # after a literal per: 480 per 2 ppt
    # thousand stayed 480-per-0-002-1000,
    # never 240, 480 per 2 ppt dozen was
    # not 20000 (the divisor-bound reading,
    # as percent), 480 per 2 ppm thousand
    # was not 240000, 480 per 2 ppb
    # thousand was not 240000000, 480 per
    # 5 ppt thousand was not 96, and 480
    # per 2 ppt hundred was not 2400
    # (probe: all 36 gate trials accepted
    # on the 18:44 base, blocked member
    # submitted).
    FORMS = (
        ("480 per 2 ppt thousand", "240"),
        ("480 per 2 ppt dozen", "20000"),
        ("480 per 2 ppm thousand", "240000"),
        ("480 per 2 ppb thousand",
         "240000000"),
        ("480 per 5 ppt thousand", "96"),
        ("480 per 2 ppt hundred", "2400"),
        ("480 per 2 ppt", "240000"),
        ("480 per 24 ppt", "20000"),
        ("480 per 2.5 ppt", "192000"),
        ("480 per 1,000 ppt", "480"),
        ("480 per 2 ppm", "240000000"),
        ("480 per 2 ppb", "240000000000"),
        ("480 per 2 ppt pair", "120000"),
        ("480 per 2 ppt score", "12000"),
        ("480 per 2 ppt century", "2400"),
        ("480 per 2 ppt gross",
         "1666.6666666666667"),
        ("480 per 2 ppt myriad", "24"),
        ("480 per 2 ppt million", "0.24"),
        ("480 per 2 ppt baker's dozen",
         "18461.53846153846"),
        ("480 per 2 ppt small gross",
         "1666.6666666666667"),
        ("480 per 2 ppt great gross",
         "138.88888888888889"),
        ("480 per 2 ppm million", "240"),
        ("480 per 2 ppb billion", "240"),
        ("480 per 2.5 ppt thousand", "192"),
        ("480 per .5 ppt thousand", "960"),
        ("480 per 1,000 ppt thousand", "0.48"),
        ("480 per 2,000 ppt thousand", "0.24"),
        ("480 per 2 000 ppt thousand", "0.24"),
        ("480 per 2.0 ppt thousand", "240"),
        ("480 per 1000 ppt dozen", "40"),
        ("480 per 1 ppt thousand", "480"),
        ("480 per 1 ppm million", "480"),
        ("480 per 1 ppb billion", "480"),
        ("480 PER 2 PPT THOUSAND", "240"),
        ("480 per 2 ppt-thousand", "240"),
        ("480 per-2 ppt thousand", "240"),
        ("480 per 2-ppt thousand", "240"),
        ("480 per 2 ppt thousand eggs",
         "240 eggs"),
        ("480 per 2 ppt eggs", "240000 eggs"),
        ("480 per 2 ppt thousand percent",
         "2.4"),
        ("480 per 2 ppt percent", "2400"),
        ("480 per 2 ppt ppt", "240"),
        ("480 per 2 ppt thousand dozen", "20"),
        ("480 per 2 ppt dozen thousand", "20"),
        ("480 per 2 ppt thousand thousand",
         "0.24"),
    )

    def test_unsigned_plain_ppt_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-240", "struct-240")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per 2 ppt thousand",
                    "struct-480 per 2 ppt thousand")
        b2 = BasinRegistry()
        b2.claim("lane-20000", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 2 ppt dozen",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-240",
                 "prism-480 per 2 ppt thousand"),
                ("prism-20000",
                 "prism-480 per 2 ppt dozen"),
                ("prism-240000",
                 "prism-480 per 2 ppm thousand"),
                ("prism-96",
                 "prism-480 per 5 ppt thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 240",
                 "margin > 480 per 2 ppt thousand"),
                ("margin > 20000",
                 "margin > 480 per 2 ppt dozen"),
                ("margin > 240000",
                 "margin > 480 per 2 ppm thousand"),
                ("margin > 96",
                 "margin > 480 per 5 ppt thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-240", "falsifier one")
        h.record("box-240", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 2 ppt thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 2 ppt thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-240"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-20000",
                 "phoenix-480 per 2 ppt dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (ppts, pptx, thousands,
        # thousandx), a denominator word
        # (thousandth), a tab/underscore/comma
        # join, a joined lookalike, an article,
        # a bare form with no number, a zero
        # divisor, and an underscore/apostrophe
        # grouped divisor stay distinct; a
        # composing count-unit divisor percent
        # tail, a spelled parts-per myriad
        # scale tail and a per-fraction divisor
        # with a scale-word numerator keep
        # their existing fold (residual, not
        # claimed); a chained per after the
        # abbreviation claims since 19:44.
        b = BasinRegistry()
        b.claim("lane-a", "seed-240",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-241",
                 "seed-241"),
                ("lane-c",
                 "seed-481 per 2 ppt thousand",
                 "seed-240-5"),
                ("lane-d",
                 "seed-480 per 2 pptx thousand",
                 "seed-480-per-2-pptx-1000"),
                ("lane-e",
                 "seed-480 per 2 ppts thousand",
                 "seed-480-per-2-ppts-1000"),
                ("lane-f",
                 "seed-480 per 2 ppt thousands",
                 "seed-480-per-0-002-thousands"),
                ("lane-g",
                 "seed-480 per 2 ppt thousandx",
                 "seed-480-per-0-002-"
                 "thousandx"),
                ("lane-h",
                 "seed-480 per 2 ppt thousandth",
                 "seed-480-per-0-002-1000"),
                ("lane-i",
                 "seed-480 per 2 ppt\tthousand",
                 "seed-480-per-0-002-1000"),
                ("lane-j",
                 "seed-480 per 2 ppt_thousand",
                 "seed-480-per-0-002-1000"),
                ("lane-k",
                 "seed-480 per 2 ppt, thousand",
                 "seed-240000-1000"),
                ("lane-l",
                 "seed-480 per 2 pptthousand",
                 "seed-480-per-2-pptthousand"),
                ("lane-m",
                 "seed-480 per 2 ppt a thousand",
                 "seed-240000-1000"),
                ("lane-n",
                 "seed-480 per 2 ppt ppt "
                 "thousand",
                 "seed-240000"),
                ("lane-o",
                 "seed-per 2 ppt thousand",
                 "seed-per-0-002-1000"),
                ("lane-p",
                 "seed-480 per 0 ppt thousand",
                 "seed-480-per-0-1000"),
                ("lane-q",
                 "seed-480 per 2_000 ppt "
                 "thousand",
                 "seed-0-24"),
                ("lane-r",
                 "seed-480 per 2'000 ppt "
                 "thousand",
                 "seed-0-24"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-t",
                 "seed-500 parts per myriad "
                 "thousand",
                 "seed-50"),
                ("lane-u",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-v",
                 "seed-480 per 2 ppt per two",
                 "seed-120000")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 240")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 241")
        self.assertEqual(out["version"], 2)


class TestChainedPerPpt1944(unittest.TestCase):
    # 19:44: a chained per after the
    # ppt/ppm/ppb abbreviation divides, as
    # it binds a standalone value (500 ppt
    # is 0.5), as the permille/percent word
    # and the spelled parts-per form already
    # chain (500 permille per two, 50
    # percent per two, and 500 parts per
    # thousand per two are all 0.25), and
    # as the plain value already divides
    # (0.5 per two is 0.25), but the
    # abbreviation was never a numerator
    # word before the chained per, so the
    # divisor folded to a literal per 2:
    # 500 ppt per two stayed 0-5-per-2,
    # never 0.25, 500 ppm per two was not
    # 0.00025, 500 ppb per two was not
    # 0.00000025, 1000 ppt per two was not
    # 0.5, 250 ppt per two was not 0.125,
    # and 2000 ppt per two was not 1
    # (probe: all 36 gate trials accepted
    # on the 19:14 base, blocked member
    # submitted).
    FORMS = (
        ("500 ppt per two", "0.25"),
        ("500 ppm per two", "0.00025"),
        ("500 ppb per two", "0.00000025"),
        ("1000 ppt per two", "0.5"),
        ("250 ppt per two", "0.125"),
        ("2000 ppt per two", "1"),
        ("500 ppt per four", "0.125"),
        ("500 ppt per pair", "0.25"),
        ("500 ppt per dozen",
         "0.041666666666666664"),
        ("500 ppt per two dozen",
         "0.020833333333333332"),
        ("500 ppt per two thousand", "0.00025"),
        ("500 ppt per thousand", "0.0005"),
        ("500 ppt per hundred", "0.005"),
        ("500 ppt per two hundred", "0.0025"),
        ("500 ppt per half", "1"),
        ("500 ppt per a dozen",
         "0.041666666666666664"),
        ("500 ppt per second", "0.25"),
        ("500 ppt per 2nd", "0.25"),
        ("500 ppt per two thousandth", "250"),
        ("500 ppt per two percent", "0.0025"),
        ("500 ppt per two ppt", "0.00025"),
        ("500 ppt per two dozen percent",
         "0.00020833333333333332"),
        ("500 ppt per minus two", "0.25"),
        ("500 ppt per +2", "0.25"),
        ("500 ppt per -2", "0.25"),
        ("five hundred ppt per two", "0.25"),
        ("1/2 ppt per two", "0.00025"),
        ("2.5 ppt per two", "0.00125"),
        ("1,000 ppt per two", "0.5"),
        ("500 PPT PER TWO", "0.25"),
        ("500 ppt-per-two", "0.25"),
        ("500-ppt per two", "0.25"),
        ("500ppt per two", "0.25"),
        ("500 ppt_per_two", "0.25"),
        ("500 ppt per two eggs", "0.25 eggs"),
        ("500 ppt per two per two", "0.125"),
        ("480 per 2 ppt per two", "120000"),
        ("500 ppt dozen per two", "3"),
        ("500 ppt thousand per two", "250"),
    )

    def test_chained_per_ppt_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.25", "struct-0.25")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-500 ppt per two",
                    "struct-500 ppt per two")
        b2 = BasinRegistry()
        b2.claim("lane-0.00025", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-500 ppm per two",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-0.25",
                 "prism-500 ppt per two"),
                ("prism-0.00025",
                 "prism-500 ppm per two"),
                ("prism-0.00000025",
                 "prism-500 ppb per two"),
                ("prism-0.5",
                 "prism-1000 ppt per two")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.25",
                 "margin > 500 ppt per two"),
                ("margin > 0.00025",
                 "margin > 500 ppm per two"),
                ("margin > 0.00000025",
                 "margin > 500 ppb per two"),
                ("margin > 0.5",
                 "margin > 1000 ppt per two")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.25", "falsifier one")
        h.record("box-0.25", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 ppt per two",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 ppt per two",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.25"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.00025",
                 "phoenix-500 ppm per two"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (ppts, pptx, twox, twos,
        # dozenx, thousands), a tab/comma join
        # before the chained per, an article,
        # a bare abbreviation with no number,
        # a zero divisor, and an unsigned plain
        # digit divisor stay distinct; a
        # spelled parts-per myriad scale tail,
        # a per-fraction divisor with a
        # scale-word numerator, and a composing
        # count-unit divisor percent tail keep
        # their existing fold (residual, not
        # claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.25",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.26",
                 "seed-0-26"),
                ("lane-c",
                 "seed-501 ppt per two",
                 "seed-0-2505"),
                ("lane-d",
                 "seed-500 pptx per two",
                 "seed-500-pptx-per-2"),
                ("lane-e",
                 "seed-500 ppts per two",
                 "seed-500-ppts-per-2"),
                ("lane-f",
                 "seed-500 ppt per twox",
                 "seed-0-5-per-twox"),
                ("lane-g",
                 "seed-500 ppt per twos",
                 "seed-0-5-per-twos"),
                ("lane-h",
                 "seed-500 ppt per two dozenx",
                 "seed-0-5-per-2-dozenx"),
                ("lane-i",
                 "seed-500 ppt per two thousands",
                 "seed-0-5-per-2-thousands"),
                ("lane-j",
                 "seed-500 ppt\tper two",
                 "seed-0-5-per-2"),
                ("lane-k",
                 "seed-500 ppt, per two",
                 "seed-0-5-per-2"),
                ("lane-l",
                 "seed-500 ppt per the two",
                 "seed-0-5-per-the-2"),
                ("lane-m",
                 "seed-500 ppt per a two",
                 "seed-0-5-per-a-2"),
                ("lane-n",
                 "seed-ppt per two",
                 "seed-ppt-per-2"),
                ("lane-o",
                 "seed-eggs ppt per two",
                 "seed-eggs-ppt-per-2"),
                ("lane-p",
                 "seed-500 ppt per zero",
                 "seed-0-5-per-0"),
                ("lane-q",
                 "seed-500 ppt per 0",
                 "seed-0-5-per-0"),
                ("lane-r",
                 "seed-500 ppt per",
                 "seed-0-5-per"),
                ("lane-s",
                 "seed-500 parts per myriad "
                 "thousand",
                 "seed-50"),
                ("lane-t",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-u",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-v",
                 "seed-500 ppt per 2",
                 "seed-0-5-per-2")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.25")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 0.26")
        self.assertEqual(out["version"], 2)


class TestPartsPerMyriadScaleTail2014(
        unittest.TestCase):
    # 20:14: a scale word after a spelled
    # parts-per myriad denominator composes,
    # as the bare per spelling already folds
    # and composes (500 per myriad is 0.05,
    # 500 per myriad thousand is 50), as the
    # spelled parts-per form already does
    # with the other denominators (500 parts
    # per thousand thousand is 500, 500
    # parts per century thousand is 5000),
    # and as the plain value composes (0.05
    # thousand is 50), but myriad was in
    # neither the per-scale denominator list
    # nor the scale-tail protection list, so
    # the spelled form never folded at all:
    # 500 parts per myriad stayed spelled,
    # never 0.05, 500 parts per myriad
    # thousand was not 50, 1000 parts per
    # myriad thousand was not 100, 250 parts
    # per myriad thousand was not 25, 500
    # parts per myriad million was not
    # 50000, 500 parts per myriad hundred
    # was not 5, and 12.5 parts per myriad
    # thousand was not 1.25 (probe: all 36
    # gate trials accepted on the 19:44
    # base, blocked member submitted).
    FORMS = (
        ("500 parts per myriad thousand", "50"),
        ("1000 parts per myriad thousand",
         "100"),
        ("250 parts per myriad thousand", "25"),
        ("500 parts per myriad million",
         "50000"),
        ("500 parts per myriad hundred", "5"),
        ("12.5 parts per myriad thousand",
         "1.25"),
        ("500 parts per myriad", "0.05"),
        ("1000 parts per myriad", "0.1"),
        ("500 part per myriad", "0.05"),
        ("500 parts per myriads", "0.05"),
        ("500 parts per myriads thousand",
         "50"),
        ("500 parts per myriad dozen", "0.6"),
        ("500 parts per myriad percent",
         "0.0005"),
        ("500 parts per myriad per two",
         "0.025"),
        ("five hundred parts per myriad "
         "thousand", "50"),
        ("1/2 parts per myriad thousand",
         "0.05"),
        ("2.5 parts per myriad thousand",
         "0.25"),
        ("1,000 parts per myriad thousand",
         "100"),
        ("500 PARTS PER MYRIAD THOUSAND",
         "50"),
        ("500 parts-per-myriad thousand",
         "50"),
        ("500 parts per myriad-thousand",
         "50"),
        ("500parts per myriad thousand",
         "50"),
        ("500 partspermyriad thousand",
         "50"),
        ("500 parts per myriad thousand eggs",
         "50 eggs"),
        ("500 parts per myriad billion",
         "50000000"),
        ("500 parts per myriad pair", "0.1"),
        ("500 parts per myriad myriad", "500"),
    )

    def test_parts_per_myriad_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-50", "struct-50")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-500 parts per myriad "
                    "thousand",
                    "struct-500 parts per myriad "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-100", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-1000 parts per myriad "
                     "thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-50",
                 "prism-500 parts per myriad "
                 "thousand"),
                ("prism-100",
                 "prism-1000 parts per myriad "
                 "thousand"),
                ("prism-25",
                 "prism-250 parts per myriad "
                 "thousand"),
                ("prism-0.05",
                 "prism-500 parts per myriad")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 50",
                 "margin > 500 parts per myriad "
                 "thousand"),
                ("margin > 100",
                 "margin > 1000 parts per myriad "
                 "thousand"),
                ("margin > 25",
                 "margin > 250 parts per myriad "
                 "thousand"),
                ("margin > 0.05",
                 "margin > 500 parts per myriad")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-50", "falsifier one")
        h.record("box-50", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 parts per myriad "
                       "thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 parts per myriad "
                     "thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-50"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-100",
                 "phoenix-1000 parts per myriad "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (myriadx, partsx, thousands,
        # thousandx), a tab/underscore/comma
        # join, an article, and a bare spelled
        # form with no number stay distinct;
        # parts per cent/mille, a per-fraction
        # divisor with a scale-word numerator,
        # a composing count-unit divisor
        # percent tail, and a second composing
        # tail keep their existing fold
        # (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-50",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-51",
                 "seed-51"),
                ("lane-c",
                 "seed-501 parts per myriad "
                 "thousand",
                 "seed-50-1"),
                ("lane-d",
                 "seed-500 parts per myriadx "
                 "thousand",
                 "seed-500-parts-per-myriadx-"
                 "1000"),
                ("lane-e",
                 "seed-500 partsx per myriad "
                 "thousand",
                 "seed-500-partsx-per-myriad-"
                 "thousand"),
                ("lane-f",
                 "seed-500 parts per myriad "
                 "thousandx",
                 "seed-0-05-thousandx"),
                ("lane-g",
                 "seed-500 parts per myriad "
                 "thousands",
                 "seed-0-05-thousands"),
                ("lane-h",
                 "seed-500 parts per myriad"
                 "\tthousand",
                 "seed-0-05-1000"),
                ("lane-i",
                 "seed-500 parts_per_myriad_"
                 "thousand",
                 "seed-500-parts-per-myriad-"
                 "1000"),
                ("lane-j",
                 "seed-500 parts per myriad, "
                 "thousand",
                 "seed-0-05-1000"),
                ("lane-k",
                 "seed-500 parts per the "
                 "myriad thousand",
                 "seed-500-parts-per-the-"
                 "10000000"),
                ("lane-l",
                 "seed-parts per myriad "
                 "thousand",
                 "seed-parts-per-myriad-"
                 "thousand"),
                ("lane-m",
                 "seed-eggs parts per myriad "
                 "thousand",
                 "seed-eggs-parts-per-myriad-"
                 "thousand"),
                ("lane-n",
                 "seed-500 parts per myriad "
                 "zero",
                 "seed-0-05-0"),
                ("lane-o",
                 "seed-500 parts per cent",
                 "seed-5"),
                ("lane-p",
                 "seed-500 parts per mille",
                 "seed-0-5"),
                ("lane-q",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-r",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-s",
                 "seed-500 parts per myriad "
                 "thousand thousand",
                 "seed-50000")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 50")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 51")
        self.assertEqual(out["version"], 2)


class TestPartsPerCentMille2044(
        unittest.TestCase):
    # 20:44: parts per cent/mille fold, as
    # the bare spellings already fold and
    # compose (500 per cent is 5, 500 percent
    # is 5, 500 per mille is 0.5, 500
    # permille is 0.5, 500 per cent thousand
    # is 5000, 500 per mille thousand is
    # 500), as the spelled parts-per form
    # already does with the other
    # denominators (500 parts per hundred is
    # 5, 500 parts per thousand is 0.5, 500
    # parts per myriad thousand is 50), and
    # as the plain values compose, but
    # cent/mille were in neither the
    # per-scale denominator list nor the
    # scale-tail protection lists, so the
    # spelled form never folded at all: 500
    # parts per cent stayed spelled, never
    # 5, 500 parts per mille was not 0.5,
    # 1000 parts per cent was not 10, 250
    # parts per mille was not 0.25, 500 parts
    # per cent thousand was not 5000, and
    # 500 parts per mille thousand was not
    # 500 (probe: all 36 gate trials accepted
    # on the 20:14 base, blocked member
    # submitted).
    FORMS = (
        ("500 parts per cent", "5"),
        ("500 parts per mille", "0.5"),
        ("1000 parts per cent", "10"),
        ("250 parts per mille", "0.25"),
        ("500 parts per cent thousand",
         "5000"),
        ("500 parts per mille thousand",
         "500"),
        ("500 part per cent", "5"),
        ("500 parts per cents", "5"),
        ("500 part per mille", "0.5"),
        ("500 parts per milles", "0.5"),
        ("500 parts per cent hundred", "500"),
        ("500 parts per mille hundred", "50"),
        ("12.5 parts per cent", "0.125"),
        ("12.5 parts per mille", "0.0125"),
        ("five hundred parts per cent", "5"),
        ("five hundred parts per mille",
         "0.5"),
        ("1/2 parts per cent", "0.005"),
        ("1,000 parts per mille", "1"),
        ("500 PARTS PER CENT", "5"),
        ("500 parts-per-cent", "5"),
        ("500 parts per-cent", "5"),
        ("500parts per cent", "5"),
        ("500 partsper cent", "5"),
        ("500 partspercent", "5"),
        ("500 parts percent", "5"),
        ("500 parts permille", "0.5"),
        ("500 parts per mille eggs",
         "0.5 eggs"),
        ("500 parts per cent dozen", "60"),
        ("500 parts per mille dozen", "6"),
        ("500 parts per cent percent",
         "0.05"),
        ("500 parts per mille percent",
         "0.005"),
        ("500 parts per cent per two", "2.5"),
        ("500 parts per mille per pair",
         "0.25"),
        ("500 parts per cent pair", "10"),
        ("500 parts per mille myriad",
         "5000"),
        ("500 parts per cent million",
         "5000000"),
    )

    def test_parts_per_cent_mille_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-5", "struct-5")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-500 parts per cent",
                    "struct-500 parts per cent")
        b2 = BasinRegistry()
        b2.claim("lane-5000", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-500 parts per cent "
                     "thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-5",
                 "prism-500 parts per cent"),
                ("prism-0.5",
                 "prism-500 parts per mille"),
                ("prism-5000",
                 "prism-500 parts per cent "
                 "thousand"),
                ("prism-500",
                 "prism-500 parts per mille "
                 "thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 5",
                 "margin > 500 parts per cent"),
                ("margin > 0.5",
                 "margin > 500 parts per mille"),
                ("margin > 5000",
                 "margin > 500 parts per cent "
                 "thousand"),
                ("margin > 500",
                 "margin > 500 parts per mille "
                 "thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-5", "falsifier one")
        h.record("box-5", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 parts per cent",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 parts per cent",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-5000",
                 "phoenix-500 parts per cent "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (centx, center, centum,
        # percentile, millex, milleage, partsx,
        # thousands, thousandx), a
        # tab/underscore/comma join, an
        # article, and a bare spelled form with
        # no number stay distinct; a
        # per-fraction divisor with a
        # scale-word numerator, a composing
        # count-unit divisor percent tail, and
        # a second composing tail keep their
        # existing fold (residual, not
        # claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-5",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-6",
                 "seed-6"),
                ("lane-c",
                 "seed-501 parts per cent",
                 "seed-5-01"),
                ("lane-d",
                 "seed-500 parts per centx",
                 "seed-500-parts-per-centx"),
                ("lane-e",
                 "seed-500 partsx per cent",
                 "seed-500-partsx-per-cent"),
                ("lane-f",
                 "seed-500 parts per center",
                 "seed-500-parts-per-center"),
                ("lane-g",
                 "seed-500 parts per centum",
                 "seed-500-parts-per-centum"),
                ("lane-h",
                 "seed-500 parts percentile",
                 "seed-500-parts-percentile"),
                ("lane-i",
                 "seed-500 parts per millex",
                 "seed-500-parts-per-millex"),
                ("lane-j",
                 "seed-500 parts per milleage",
                 "seed-500-parts-per-"
                 "milleage"),
                ("lane-k",
                 "seed-500 parts per cent "
                 "thousandx",
                 "seed-5-thousandx"),
                ("lane-l",
                 "seed-500 parts per cent "
                 "thousands",
                 "seed-5-thousands"),
                ("lane-m",
                 "seed-500 parts per cent"
                 "\tthousand",
                 "seed-5-1000"),
                ("lane-n",
                 "seed-500 parts_per_cent",
                 "seed-500-parts-per-cent"),
                ("lane-o",
                 "seed-500 parts per cent, "
                 "thousand",
                 "seed-5-1000"),
                ("lane-p",
                 "seed-500 parts per the cent",
                 "seed-500-parts-per-the-"
                 "cent"),
                ("lane-q",
                 "seed-parts per cent",
                 "seed-parts-per-cent"),
                ("lane-r",
                 "seed-eggs parts per mille",
                 "seed-eggs-parts-per-mille"),
                ("lane-s",
                 "seed-500 parts per cent zero",
                 "seed-5-0"),
                ("lane-t",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-u",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-v",
                 "seed-500 parts per cent "
                 "thousand thousand",
                 "seed-5000000")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 6")
        self.assertEqual(out["version"], 2)




class TestSecondComposingTail2114(unittest.TestCase):
    # 21:14 Dec 20: a second composing tail --
    # one composing tail already folds and
    # composes (500 parts per cent thousand is
    # 5000, 500 percent thousand is 5000, 50%
    # thousand is 500, 500 ppt thousand is 500,
    # 500 percent dozen is 60), and the plain
    # values already chain (5 thousand
    # thousand is 5000000, 5 dozen dozen is
    # 720) -- but protection claimed only ONE
    # composing unit after the tail, so the
    # second folded bare: 500 parts per cent
    # thousand thousand stayed 5000-1000,
    # never 5000000, 500 parts per mille
    # thousand thousand was not 500000, 500
    # percent thousand thousand was not
    # 5000000, 50% thousand thousand was not
    # 500000, 500 percent dozen dozen was not
    # 720, and 500 percent thousand dozen was
    # not 60000 (probe: all 36 gate trials
    # accepted, blocked member submitted).
    # Now the whole adjacent chain of
    # composing units protects together and
    # composes exactly.
    FORMS = (
        ("500 parts per cent thousand thousand",
         "5000000"),
        ("500 parts per mille thousand thousand",
         "500000"),
        ("500 percent thousand thousand",
         "5000000"),
        ("500 per cent thousand thousand",
         "5000000"),
        ("50% thousand thousand", "500000"),
        ("500 ppt thousand thousand", "500000"),
        ("500 parts per pair thousand thousand",
         "250000000"),
        ("500 percent dozen dozen", "720"),
        ("500 percent thousand dozen", "60000"),
        ("500 percent dozen thousand", "60000"),
        ("500 percent hundred hundred", "50000"),
        ("500 percent thousand million",
         "5000000000"),
        ("500 percent million thousand",
         "5000000000"),
        ("500 parts per cent dozen dozen", "720"),
        ("500 parts per cent thousand dozen",
         "60000"),
        ("500 parts per mille dozen thousand",
         "6000"),
        ("12.5 percent thousand thousand",
         "125000"),
        ("five hundred percent thousand thousand",
         "5000000"),
        ("1/2 percent thousand thousand", "5000"),
        ("500 PERCENT THOUSAND THOUSAND",
         "5000000"),
        ("500 percent-thousand-thousand",
         "5000000"),
        ("500 percent thousand thousand eggs",
         "5000000 eggs"),
        ("500 percent thousand thousand percent",
         "50000"),
        ("500 percent thousand thousand per two",
         "2500000"),
        ("500 percent thousand thousand thousand",
         "5000000000"),
        ("480 per two percent thousand thousand",
         "2400000"),
        ("500 parts per myriad thousand thousand",
         "50000"),
        ("500 permille thousand thousand",
         "500000"),
        ("500 per mille thousand thousand",
         "500000"),
        ("500 parts per century thousand thousand",
         "5000000"),
        ("500 percent pair pair", "20"),
        ("500 percent score dozen", "1200"),
        ("500 percent gross hundred", "72000"),
        ("500 percent baker's dozen thousand",
         "65000"),
        ("500 percent thousand baker's dozen",
         "65000"),
    )

    def test_second_composing_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-5000000",
                "struct-5000000")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-500 parts per cent "
                    "thousand thousand",
                    "struct-500 parts per cent "
                    "thousand thousand")
        b2 = BasinRegistry()
        b2.claim("lane-500000", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-500 parts per mille "
                     "thousand thousand",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(self):
        for member, key in (
                ("prism-5000000",
                 "prism-500 parts per cent "
                 "thousand thousand"),
                ("prism-500000",
                 "prism-500 parts per mille "
                 "thousand thousand"),
                ("prism-720",
                 "prism-500 percent dozen dozen"),
                ("prism-60000",
                 "prism-500 percent thousand "
                 "dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 5000000",
                 "margin > 500 parts per cent "
                 "thousand thousand"),
                ("margin > 500000",
                 "margin > 500 parts per mille "
                 "thousand thousand"),
                ("margin > 720",
                 "margin > 500 percent dozen "
                 "dozen"),
                ("margin > 60000",
                 "margin > 500 percent thousand "
                 "dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-5000000", "falsifier one")
        h.record("box-5000000", "tie")
        with self.assertRaises(ValueError):
            h.register("box-500 parts per cent "
                       "thousand thousand",
                       "falsifier one")
        self.assertEqual(
            h.record("box-500 parts per cent "
                     "thousand thousand",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-5000000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-500000",
                 "phoenix-500 parts per mille "
                 "thousand thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (thousands, thousandx, dozens),
        # a denominator word (thousandth), a
        # tab/underscore/comma join, an
        # article, and a bare tail with no
        # number stay distinct; a per-fraction
        # divisor with a scale-word numerator
        # and a composing count-unit divisor
        # percent tail keep their existing fold
        # (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-5000000",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-5000001",
                 "seed-5000001"),
                ("lane-c",
                 "seed-501 percent thousand "
                 "thousand",
                 "seed-5010000"),
                ("lane-d",
                 "seed-500 percent thousand "
                 "thousands",
                 "seed-5000-thousands"),
                ("lane-e",
                 "seed-500 percent thousand "
                 "thousandx",
                 "seed-5000-thousandx"),
                ("lane-f",
                 "seed-500 percent thousands "
                 "thousand",
                 "seed-5-thousands-1000"),
                ("lane-g",
                 "seed-500 percent thousand"
                 "\tthousand",
                 "seed-5000-1000"),
                ("lane-h",
                 "seed-500 percent thousand, "
                 "thousand",
                 "seed-5000-1000"),
                ("lane-i",
                 "seed-500 percent_thousand_"
                 "thousand",
                 "seed-5-1000-1000"),
                ("lane-j",
                 "seed-500 percent thousand "
                 "the thousand",
                 "seed-5000-the-1000"),
                ("lane-k",
                 "seed-percent thousand "
                 "thousand",
                 "seed-percent-thousand-"
                 "thousand"),
                ("lane-l",
                 "seed-eggs percent thousand "
                 "thousand",
                 "seed-eggs-percent-thousand-"
                 "thousand"),
                ("lane-m",
                 "seed-500 percent thousand "
                 "zero",
                 "seed-5000-0"),
                ("lane-n",
                 "seed-500 percent dozen "
                 "dozens",
                 "seed-60-dozens"),
                ("lane-o",
                 "seed-500 percent thousand "
                 "thousandth",
                 "seed-5000-1000"),
                ("lane-p",
                 "seed-480 per 1 thousand/3",
                 "seed-1-44"),
                ("lane-q",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 5000000")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 5000001")
        self.assertEqual(out["version"], 2)


class TestPerFractionUnitNumerator2144(
        unittest.TestCase):
    # 21:44 Dec 20: a per-fraction divisor
    # with a scale-word numerator -- the plain
    # divisor already folds (480 per 1000/3 is
    # 1.44, 480 per 1/3 thousand is 1.44, 480
    # per 12/3 is 120) and the unit numerator
    # alone already folds (1 thousand/3% is
    # 10/3), but in per-divisor position the
    # scale-numerator claim refused and no
    # later pass claimed it, so 480 per 1
    # thousand/3 stayed 480-per-333.333...,
    # never 1.44, 480 per 2 thousand/3 was not
    # 0.72, 480 per 1 hundred/3 was not 14.4,
    # 480 per 1 million/3 was not 0.00144, 480
    # per 1 dozen/3 was not 120, and 480 per 7
    # thousand/3 was not 0.2057142857142857
    # (probe: all 36 gate trials accepted,
    # blocked member submitted). Now the exact
    # quotient claims in the composition loop.
    # Older rows that encoded the piecewise
    # norm (480 per 1 thousand/3, 480 per 2nd
    # hundred/2, 480 per 1,000 hundred/2) now
    # assert the exact value.
    FORMS = (
        ("480 per 1 thousand/3", "1.44"),
        ("480 per 2 thousand/3", "0.72"),
        ("480 per 1 hundred/3", "14.4"),
        ("480 per 1 million/3", "0.00144"),
        ("480 per 1 dozen/3", "120"),
        ("480 per 7 thousand/3",
         "0.2057142857142857"),
        ("480 per 1 pair/3", "720"),
        ("480 per 1 score/3", "72"),
        ("480 per 1 gross/3", "10"),
        ("480 per 1 century/3", "14.4"),
        ("480 per 1 myriad/3", "0.144"),
        ("480 per 1 baker's dozen/3",
         "110.76923076923077"),
        ("480 per 1 small gross/3", "10"),
        ("480 per 1 great gross/3",
         "0.8333333333333334"),
        ("480 per 1.5 thousand/3", "0.96"),
        ("480 per .5 thousand/3", "2.88"),
        ("480 per 1,000 thousand/3", "0.00144"),
        ("480 per 1 thousand thousand/3",
         "0.00144"),
        ("480 per 1 hundred thousand/3",
         "0.0144"),
        ("480 per 1 dozen dozen/3", "10"),
        ("480 per 1 thousand dozen/3", "0.12"),
        ("480 per 1 dozen thousand/3", "0.12"),
        ("480 per 1st thousand/3", "1.44"),
        ("480 parts per 1 thousand/3", "1.44"),
        ("480 PER 1 THOUSAND/3", "1.44"),
        ("480-per-1-thousand/3", "1.44"),
        ("480 per 1 thousand / 3", "1.44"),
        ("480 per 1 thousand/3.5", "1.68"),
        ("480 per 1 thousand/2", "0.96"),
        ("1.5 per 1 thousand/3", "0.0045"),
        ("1,000 per 1 thousand/3", "3"),
        ("five hundred per 1 thousand/3", "1.5"),
        ("480th per 1 thousand/3", "1.44"),
        ("480 per 1 thousand/3 eggs",
         "1.44 eggs"),
        ("480 per 1 thousand/3 percent",
         "0.0144"),
        ("480 per 1 thousand/3 permille",
         "0.00144"),
        ("480 per 1 thousand/3 ppt", "0.00144"),
        ("480 per 1 thousand/3 per thousand",
         "0.00144"),
        ("480 per 1 thousand/3 per pair",
         "0.72"),
        ("480 per 1 thousand/3 per two", "0.72"),
    )

    def test_per_fraction_unit_numerator_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.44",
                "struct-1.44")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per 1 thousand/3",
                    "struct-480 per 1 thousand/3")
        b2 = BasinRegistry()
        b2.claim("lane-120", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per 1 dozen/3",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1.44",
                 "prism-480 per 1 thousand/3"),
                ("prism-0.72",
                 "prism-480 per 2 thousand/3"),
                ("prism-120",
                 "prism-480 per 1 dozen/3"),
                ("prism-0.00144",
                 "prism-480 per 1 million/3")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1.44",
                 "margin > 480 per 1 thousand/3"),
                ("margin > -1.44",
                 "margin > 480 per minus 1 "
                 "thousand/3"),
                ("margin > 120",
                 "margin > 480 per 1 dozen/3"),
                ("margin > 14.4",
                 "margin > 480 per 1 hundred/3")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1.44", "falsifier one")
        h.record("box-1.44", "tie")
        with self.assertRaises(ValueError):
            h.register("box-480 per 1 thousand/3",
                       "falsifier one")
        self.assertEqual(
            h.record("box-480 per 1 thousand/3",
                     "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1.44"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-120",
                 "phoenix-480 per 1 dozen/3"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (thousands, thousandx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, a slash
        # chain, a zero coefficient or
        # denominator, a bare per with no
        # numerator stay distinct; a spelled/bare
        # unit numerator now claims its exact
        # value (22:44, rows q-s), a composing
        # tail after the denominator now claims
        # its exact value (22:14, rows t-v), and
        # a composing count-unit divisor percent
        # tail keeps its existing fold
        # (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.44",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1.45",
                 "seed-1-45"),
                ("lane-c",
                 "seed-481 per 1 thousand/3",
                 "seed-1-443"),
                ("lane-d",
                 "seed-480 per 1 thousands/3",
                 "seed-480-per-1-thousands-3"),
                ("lane-e",
                 "seed-480 per 1 thousandx/3",
                 "seed-480-per-1-thousandx-3"),
                ("lane-f",
                 "seed-480 per 1 thousandth/3",
                 "seed-1440000"),
                ("lane-g",
                 "seed-480 per 1\tthousand/3",
                 "seed-1-44"),
                ("lane-h",
                 "seed-480 per 1_thousand/3",
                 "seed-1-44"),
                ("lane-i",
                 "seed-480 per 1, thousand/3",
                 "seed-480-per-1-"
                 "333-3333333333333"),
                ("lane-j",
                 "seed-480 per 1 thousand/3x",
                 "seed-480-per-"
                 "333-3333333333333x"),
                ("lane-k",
                 "seed-480 per 1 thousand/3rd",
                 "seed-480-per-"
                 "333-3333333333333rd"),
                ("lane-l",
                 "seed-480 per 1 thousand/3/2",
                 "seed-0-48-3-2"),
                ("lane-m",
                 "seed-480 per 1 thousand/0",
                 "seed-0-48-0"),
                ("lane-n",
                 "seed-480 per 0 thousand/3",
                 "seed-480-per-0"),
                ("lane-o",
                 "seed-eggs per 1 thousand/3",
                 "seed-eggs-per-"
                 "333-3333333333333"),
                ("lane-p",
                 "seed-per 1 thousand/3",
                 "seed-per-333-3333333333333"),
                ("lane-q",
                 "seed-480 per one thousand/3",
                 "seed-1-44"),
                ("lane-r",
                 "seed-480 per thousand/3",
                 "seed-1-44"),
                ("lane-s",
                 "seed-480 per a thousand/3",
                 "seed-1-44"),
                ("lane-t",
                 "seed-480 per 1 thousand/3 "
                 "thousand",
                 "seed-0-00144"),
                ("lane-u",
                 "seed-480 per 1 thousand/3 "
                 "dozen",
                 "seed-0-12"),
                ("lane-v",
                 "seed-480 per 1 thousand/3%",
                 "seed-144"),
                ("lane-w",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1.44")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1.45")
        self.assertEqual(out["version"], 2)


class TestPerFractionComposingTail2214(
        unittest.TestCase):
    # 22:14 Dec 20: a composing tail after the
    # per-fraction denominator -- the plain
    # spelling already folds (480 per 1000/3
    # thousand is 0.00144, /3 dozen is 0.12,
    # /3% is 144) and the unit numerator
    # without a tail already folds (480 per 1
    # thousand/3 is 1.44 since 21:44), but the
    # 21:44 claim refused a composing
    # scale/count unit or an attached percent
    # sign right after the denominator and no
    # later pass claimed it, so 480 per 1
    # thousand/3 thousand stayed
    # 480-per-0.333..., never 0.00144, 480 per
    # 2 thousand/3 thousand was not 0.00072,
    # 480 per 1 hundred/3 thousand was not
    # 0.0144, 480 per 1 million/3 thousand was
    # not 0.00000144, 480 per 1 dozen/3
    # thousand was not 0.12, and 480 per 7
    # thousand/3 thousand was not
    # 0.00020571428571428572 (probe: all 36
    # gate trials accepted, blocked member
    # submitted). Now the claim consumes the
    # composing tail as a divisor factor in the
    # same exact quotient. Older rows that
    # encoded the piecewise tail norm (480 per
    # 1 thousand/3 thousand, /3 dozen, /3%)
    # now assert the exact value.
    FORMS = (
        ("480 per 1 thousand/3 thousand",
         "0.00144"),
        ("480 per 2 thousand/3 thousand",
         "0.00072"),
        ("480 per 1 hundred/3 thousand",
         "0.0144"),
        ("480 per 1 million/3 thousand",
         "0.00000144"),
        ("480 per 1 dozen/3 thousand", "0.12"),
        ("480 per 7 thousand/3 thousand",
         "0.00020571428571428572"),
        ("480 per 1 thousand/3 dozen", "0.12"),
        ("480 per 1 thousand/3%", "144"),
        ("480 per 1 thousand/3‰", "1440"),
        ("480 per 1 thousand/3‱", "14400"),
        ("480 per 1 thousand/3٪", "144"),
        ("480 per 1 thousand/3 hundred",
         "0.0144"),
        ("480 per 1 thousand/3 million",
         "0.00000144"),
        ("480 per 1 thousand/3 pair", "0.72"),
        ("480 per 1 thousand/3 score", "0.072"),
        ("480 per 1 thousand/3 gross", "0.01"),
        ("480 per 1 thousand/3 century",
         "0.0144"),
        ("480 per 1 thousand/3 myriad",
         "0.000144"),
        ("480 per 1 thousand/3 baker's dozen",
         "0.11076923076923077"),
        ("480 per 1 thousand/3 small gross",
         "0.01"),
        ("480 per 1 thousand/3 great gross",
         "0.0008333333333333334"),
        ("480 per 1 thousand/3 thousand "
         "thousand", "0.00000144"),
        ("480 per 1 thousand/3 thousand dozen",
         "0.00012"),
        ("480 per 1 thousand/3 dozen thousand",
         "0.00012"),
        ("480 per 1 thousand/3 dozen dozen",
         "0.01"),
        ("480 per 1 thousand/3 thousand%",
         "0.144"),
        ("480 per 1 thousand/3% thousand",
         "0.144"),
        ("480 per 1 thousand/3 dozen%", "12"),
        ("480 per 1 thousand/3% dozen", "12"),
        ("480 per 1 pair/3 thousand", "0.72"),
        ("480 per 1 score/3 thousand", "0.072"),
        ("480 per 1 gross/3 thousand", "0.01"),
        ("480 per 1 century/3 thousand",
         "0.0144"),
        ("480 per 1 myriad/3 thousand",
         "0.000144"),
        ("480 per 1 baker's dozen/3 thousand",
         "0.11076923076923077"),
        ("480 per 1.5 thousand/3 thousand",
         "0.00096"),
        ("480 per 1 thousand/3.5 thousand",
         "0.00168"),
        ("480 parts per 1 thousand/3 thousand",
         "0.00144"),
        ("480 PER 1 THOUSAND/3 THOUSAND",
         "0.00144"),
        ("480-per-1-thousand/3-thousand",
         "0.00144"),
        ("480 per 1 thousand / 3 thousand",
         "0.00144"),
        ("480 per 1 thousand/3  thousand",
         "0.00144"),
        ("five hundred per 1 thousand/3 "
         "thousand", "0.0015"),
        ("five hundred per 1 thousand/3 "
         "thousand thousand", "0.0000015"),
        ("480 per 1 thousand/3 thousand eggs",
         "0.00144 eggs"),
        ("480 per 1 thousand/3 thousand "
         "percent", "0.0000144"),
        ("480 per 1 thousand/3 thousand "
         "permille", "0.00000144"),
        ("480 per 1 thousand/3 thousand ppt",
         "0.00000144"),
        ("480 per 1 thousand/3 thousand per "
         "thousand", "0.00000144"),
        ("480 per 1 thousand/3 thousand per "
         "pair", "0.00072"),
        ("480 per 1 thousand/3 thousand per "
         "two", "0.00072"),
    )

    def test_per_fraction_composing_tail_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.00144",
                "struct-0.00144")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per 1 thousand/3 "
                    "thousand",
                    "struct-480 per 1 thousand/3 "
                    "thousand")
        b2 = BasinRegistry()
        b2.claim("lane-0.12", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per 1 dozen/3 thousand",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-0.00144",
                 "prism-480 per 1 thousand/3 "
                 "thousand"),
                ("prism-0.00072",
                 "prism-480 per 2 thousand/3 "
                 "thousand"),
                ("prism-0.12",
                 "prism-480 per 1 dozen/3 "
                 "thousand"),
                ("prism-144",
                 "prism-480 per 1 thousand/3%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.00144",
                 "margin > 480 per 1 thousand/3 "
                 "thousand"),
                ("margin > -0.00144",
                 "margin > 480 per minus 1 "
                 "thousand/3 thousand"),
                ("margin > 0.12",
                 "margin > 480 per 1 dozen/3 "
                 "thousand"),
                ("margin > 144",
                 "margin > 480 per 1 "
                 "thousand/3%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.00144", "falsifier one")
        h.record("box-0.00144", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 1 thousand/3 thousand",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-480 per 1 thousand/3 thousand",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-0.00144"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.12",
                 "phoenix-480 per 1 dozen/3 "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (thousands, thousandx), a
        # denominator word (thousandth), a
        # tab/underscore/comma join, a slash
        # chain or modulo lookalike after the
        # tail (/3 thousand/2, /3%%, /3%5 -- the
        # whole claim refuses, piecewise as
        # before), a zero coefficient or
        # denominator, and a bare per with no
        # numerator stay distinct; a spelled/bare
        # unit numerator now claims its exact
        # value (22:44, row r), a spelled numerator
        # with a count-unit composing tail, and
        # a composing count-unit divisor percent
        # tail keep their existing fold
        # (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.00144",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.00145",
                 "seed-0-00145"),
                ("lane-c",
                 "seed-481 per 1 thousand/3 "
                 "thousand",
                 "seed-0-001443"),
                ("lane-d",
                 "seed-480 per 1 thousand/3 "
                 "thousands",
                 "seed-1-44-thousands"),
                ("lane-e",
                 "seed-480 per 1 thousand/3 "
                 "thousandx",
                 "seed-1-44-thousandx"),
                ("lane-f",
                 "seed-480 per 1 thousand/3 "
                 "thousandth",
                 "seed-1-44-1000"),
                ("lane-g",
                 "seed-480 per 1 thousand/3"
                 "\tthousand",
                 "seed-1-44-1000"),
                ("lane-h",
                 "seed-480 per 1 thousand/3"
                 "_thousand",
                 "seed-1-44-1000"),
                ("lane-i",
                 "seed-480 per 1 thousand/3, "
                 "thousand",
                 "seed-1-44-1000"),
                ("lane-j",
                 "seed-480 per 1 thousand/3 "
                 "thousand/2",
                 "seed-0-48-3000-2"),
                ("lane-k",
                 "seed-480 per 1 thousand/3%%",
                 "seed-0-48-3"),
                ("lane-l",
                 "seed-480 per 1 thousand/3%5",
                 "seed-0-48-3-5"),
                ("lane-m",
                 "seed-480 per 1 thousand/3 "
                 "thousand%%",
                 "seed-0-48-3000"),
                ("lane-n",
                 "seed-480 per 0 thousand/3 "
                 "thousand",
                 "seed-480-per-0"),
                ("lane-o",
                 "seed-480 per 1 thousand/0 "
                 "thousand",
                 "seed-0-48-0"),
                ("lane-p",
                 "seed-eggs per 1 thousand/3 "
                 "thousand",
                 "seed-eggs-per-0-"
                 "3333333333333333"),
                ("lane-q",
                 "seed-per 1 thousand/3 thousand",
                 "seed-per-0-3333333333333333"),
                ("lane-r",
                 "seed-480 per one thousand/3",
                 "seed-1-44"),
                ("lane-s",
                 "seed-five hundred per 1 "
                 "thousand/3 dozen",
                 "seed-0-125"),
                ("lane-t",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.00144")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 0.00145")
        self.assertEqual(out["version"], 2)


class TestPerFractionSpelledBareNumerator2244(
        unittest.TestCase):
    # 22:44 Dec 20: a spelled/bare unit
    # numerator in a per-fraction divisor --
    # the digit spelling already folds (480
    # per 1 thousand/3 is 1.44 since 21:44,
    # composing tail since 22:14) and the
    # spelled/bare divisor without the
    # fraction already folds (480 per one
    # thousand and 480 per thousand are both
    # 0.48), but the claim required a digit
    # coefficient, so 480 per one thousand/3
    # and 480 per thousand/3 folded piecewise
    # to 0.48-3, never 1.44, 480 per two
    # thousand/3 was not 0.72, 480 per an
    # hundred/3 was not 14.4, 480 per one
    # million/3 was not 0.00144, 480 per one
    # dozen/3 was not 120, and 480 per seven
    # thousand/3 was not 0.2057142857142857
    # (probe: all 42 gate trials accepted,
    # blocked member submitted). Now a spelled
    # cardinal, a/an, or no coefficient before
    # the unit chain claims the same exact
    # quotient, composing tail included. Older
    # rows that encoded the piecewise norm
    # (480 per one thousand/3, per thousand/3,
    # per a thousand/3) now assert 1.44.
    FORMS = (
        ("480 per one thousand/3", "1.44"),
        ("480 per thousand/3", "1.44"),
        ("480 per a thousand/3", "1.44"),
        ("480 per two thousand/3", "0.72"),
        ("480 per an hundred/3", "14.4"),
        ("480 per one million/3", "0.00144"),
        ("480 per one dozen/3", "120"),
        ("480 per seven thousand/3",
         "0.2057142857142857"),
        ("480 per dozen/3", "120"),
        ("480 per a dozen/3", "120"),
        ("480 per million/3", "0.00144"),
        ("480 per hundred/3", "14.4"),
        ("480 per twelve thousand/3", "0.12"),
        ("480 per twenty thousand/3", "0.072"),
        ("480 per twenty-four thousand/3",
         "0.06"),
        ("480 per twenty four thousand/3",
         "0.06"),
        ("480 per ninety thousand/3", "0.016"),
        ("480 per one pair/3", "720"),
        ("480 per pair/3", "720"),
        ("480 per one score/3", "72"),
        ("480 per score/3", "72"),
        ("480 per one gross/3", "10"),
        ("480 per gross/3", "10"),
        ("480 per one century/3", "14.4"),
        ("480 per century/3", "14.4"),
        ("480 per one myriad/3", "0.144"),
        ("480 per myriad/3", "0.144"),
        ("480 per one baker's dozen/3",
         "110.76923076923077"),
        ("480 per baker's dozen/3",
         "110.76923076923077"),
        ("480 per one small gross/3", "10"),
        ("480 per small gross/3", "10"),
        ("480 per one great gross/3",
         "0.8333333333333334"),
        ("480 per thousand thousand/3",
         "0.00144"),
        ("480 per one thousand dozen/3",
         "0.12"),
        ("480 per thousand dozen/3", "0.12"),
        ("480 per one hundred thousand/3",
         "0.0144"),
        ("480 per hundred thousand/3",
         "0.0144"),
        ("480 per one thousand/3 thousand",
         "0.00144"),
        ("480 per thousand/3 thousand",
         "0.00144"),
        ("480 per one thousand/3 dozen",
         "0.12"),
        ("480 per one thousand/3%", "144"),
        ("480 per thousand/3%", "144"),
        ("480 per one thousand/3\u2030",
         "1440"),
        ("480 parts per one thousand/3",
         "1.44"),
        ("480 PER ONE THOUSAND/3", "1.44"),
        ("480-per-one-thousand/3", "1.44"),
        ("480-per-thousand/3", "1.44"),
        ("480 per one thousand / 3", "1.44"),
        ("480 per one thousand/3 eggs",
         "1.44 eggs"),
        ("480 per one thousand/3 percent",
         "0.0144"),
        ("480 per one thousand/3 per pair",
         "0.72"),
        ("480 per one thousand/3 per two",
         "0.72"),
    )

    def test_spelled_bare_numerator_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.44",
                "struct-1.44")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per one thousand/3",
                    "struct-480 per one thousand/3")
        b2 = BasinRegistry()
        b2.claim("lane-120", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per one dozen/3",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1.44",
                 "prism-480 per one thousand/3"),
                ("prism-1.44",
                 "prism-480 per thousand/3"),
                ("prism-0.72",
                 "prism-480 per two thousand/3"),
                ("prism-120",
                 "prism-480 per one dozen/3")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1.44",
                 "margin > 480 per one "
                 "thousand/3"),
                ("margin > -1.44",
                 "margin > 480 per minus one "
                 "thousand/3"),
                ("margin > 120",
                 "margin > 480 per one dozen/3"),
                ("margin > 144",
                 "margin > 480 per one "
                 "thousand/3%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1.44", "falsifier one")
        h.record("box-1.44", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per one thousand/3",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-480 per one thousand/3",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1.44"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-120",
                 "phoenix-480 per one dozen/3"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (thousands, thousandx, ones), an
        # article lookalike (the), a zero spelled
        # coefficient or denominator, a slash
        # chain or modulo lookalike after the
        # tail, and a bare per with no numerator
        # stay distinct; no unit (per one/3), a
        # summed coefficient, a spelled left
        # numerator, and a spelled numerator
        # count tail now assert the exact value
        # (23:14), and a composing count-unit
        # divisor percent tail keeps its
        # existing fold (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.44",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1.45",
                 "seed-1-45"),
                ("lane-c",
                 "seed-481 per one thousand/3",
                 "seed-1-443"),
                ("lane-d",
                 "seed-480 per one thousands/3",
                 "seed-480-per-1-thousands-3"),
                ("lane-e",
                 "seed-480 per one thousandx/3",
                 "seed-480-per-1-thousandx-3"),
                ("lane-f",
                 "seed-480 per ones thousand/3",
                 "seed-480-per-ones-"
                 "333-3333333333333"),
                ("lane-g",
                 "seed-480 per a thousands/3",
                 "seed-480-per-a-thousands-3"),
                ("lane-h",
                 "seed-480 per the thousand/3",
                 "seed-480-per-the-"
                 "333-3333333333333"),
                ("lane-i",
                 "seed-480 per zero thousand/3",
                 "seed-480-per-zero-thousand-3"),
                ("lane-j",
                 "seed-480 per one thousand/0",
                 "seed-0-48-0"),
                ("lane-k", "seed-480 per one/3",
                 "seed-1440"),
                ("lane-l",
                 "seed-480 per one thousand "
                 "two hundred/3",
                 "seed-1-2"),
                ("lane-m",
                 "seed-480 per one thousand/3 "
                 "thousands",
                 "seed-1-44-thousands"),
                ("lane-n",
                 "seed-480 per one thousand/3 "
                 "thousand/2",
                 "seed-0-48-3000-2"),
                ("lane-o",
                 "seed-480 per one thousand/3%%",
                 "seed-0-48-3"),
                ("lane-p",
                 "seed-eggs per one thousand/3",
                 "seed-eggs-per-"
                 "333-3333333333333"),
                ("lane-q",
                 "seed-per one thousand/3",
                 "seed-per-333-3333333333333"),
                ("lane-r",
                 "seed-five hundred per one "
                 "thousand/3",
                 "seed-1-5"),
                ("lane-s",
                 "seed-five hundred per 1 "
                 "thousand/3 dozen",
                 "seed-0-125"),
                ("lane-t",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1.44")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1.45")
        self.assertEqual(out["version"], 2)



class TestSpelledLeftPerFraction2314(
        unittest.TestCase):
    # 23:14 Dec 20: a spelled left numerator
    # with a spelled/bare per-fraction divisor
    # -- the digit left already folds (500 per
    # one thousand/3 is 1.5 since 22:44), the
    # spelled left with a digit divisor already
    # folds (five hundred per 1 thousand/3 and
    # five hundred per 1000/3 are 1.5), and the
    # spelled divisor without the fraction
    # already folds (five hundred per one
    # thousand is 0.5), but the per-fraction
    # claim requires a digit left, so in the
    # words pass the divisor phrase claimed its
    # sentinel value and the slash denominator
    # stayed piecewise: five hundred per one
    # thousand/3 folded to 0.5-3, never 1.5,
    # two thousand per one thousand/3 was not
    # 6, five hundred per two thousand/3 was
    # not 0.75, twenty-four per one dozen/3
    # was not 6, seven per seven thousand/3
    # was not 0.003, and five hundred per one
    # dozen/3 was not 125 (probe: all 42 gate
    # trials accepted, blocked member
    # submitted). Now an unsigned digit
    # denominator (and its composing tail)
    # claims into the exact divisor sentinel
    # value. Older rows that encoded the
    # piecewise norm (per one/3, a summed
    # coefficient, a spelled left numerator, a
    # spelled numerator count tail) now assert
    # the exact value.
    FORMS = (
        ("five hundred per one thousand/3", "1.5"),
        ("five hundred per thousand/3", "1.5"),
        ("five hundred per a thousand/3", "1.5"),
        ("two thousand per one thousand/3", "6"),
        ("one thousand per one thousand/3", "3"),
        ("five hundred per two thousand/3", "0.75"),
        ("twenty-four per one dozen/3", "6"),
        ("twenty four per one dozen/3", "6"),
        ("seven per seven thousand/3", "0.003"),
        ("five hundred per one dozen/3", "125"),
        ("five hundred per an hundred/3", "15"),
        ("five hundred per one million/3",
         "0.0015"),
        ("five hundred per one pair/3", "750"),
        ("five hundred per one score/3", "75"),
        ("five hundred per twenty-four/3", "62.5"),
        ("480 per twenty-four/3", "60"),
        ("five hundred per one hundred twenty/3",
         "12.5"),
        ("five hundred per two point five/3",
         "600"),
        ("five hundred per a half/3", "3000"),
        ("five hundred per half/3", "3000"),
        ("five hundred per first/3", "1500"),
        ("five hundred per second/3", "750"),
        ("five hundred per two dozen/3", "62.5"),
        ("five hundred per 2 dozen/3", "62.5"),
        ("five hundred per 2 hundredth/3",
         "75000"),
        ("five hundred per two and a half/3",
         "600"),
        ("one hundred twenty per one thousand/3",
         "0.36"),
        ("a hundred per one thousand/3", "0.3"),
        ("hundred per one thousand/3", "0.3"),
        ("a thousand per one thousand/3", "3"),
        ("thousand per one thousand/3", "3"),
        ("five dozen per one thousand/3", "0.18"),
        ("five hundred dozen per one thousand/3",
         "18"),
        ("a dozen per one thousand/3", "0.036"),
        ("half per one thousand/3", "0.0015"),
        ("first per one thousand/3", "0.003"),
        ("five point five per one thousand/3",
         "0.0165"),
        ("one and a half per one thousand/3",
         "0.0045"),
        ("zero per one thousand/3", "0"),
        ("five hundred parts per one thousand/3",
         "1.5"),
        ("FIVE HUNDRED PER ONE THOUSAND/3",
         "1.5"),
        ("five-hundred-per-one-thousand/3", "1.5"),
        ("five hundred per one thousand / 3",
         "1.5"),
        ("five hundred per one thousand\u20443",
         "1.5"),
        ("five hundred per one thousand/3 eggs",
         "1.5 eggs"),
        ("five hundred per one thousand/3 "
         "thousand", "0.0015"),
        ("five hundred per one thousand/3 dozen",
         "0.125"),
        ("five hundred per 1 thousand/3 dozen",
         "0.125"),
        ("five hundred per one thousand/3%", "150"),
        ("five hundred per one thousand/3\u2030",
         "1500"),
        ("five hundred per one thousand/3 "
         "percent", "0.015"),
        ("five hundred per one thousand/3 "
         "permille", "0.0015"),
        ("five hundred per one thousand/3 "
         "thousand percent", "0.000015"),
        ("five hundred per one thousand/3 per "
         "thousand", "0.0015"),
        ("five hundred per one thousand/3 per "
         "pair", "0.75"),
        ("five hundred per one thousand/3 per "
         "two", "0.75"),
        ("five hundred per one thousand/3.5",
         "1.75"),
        ("five hundred per one thousand/1,000",
         "500"),
        ("five hundred per one thousand/.5",
         "0.25"),
        ("five hundred percent per one "
         "thousand/3", "0.015"),
        ("480 per two per one thousand/3", "0.72"),
        ("480 per one thousand two hundred/3",
         "1.2"),
        ("five hundred per one thousand two "
         "hundred/3", "1.25"),
        ("480 per one/3", "1440"),
        ("five hundred per one/3", "1500"),
        ("five hundred per one thousand%/3",
         "150"),
        ("five hundred per dozen%/3", "12500"),
        ("five hundred per one third/3", "4500"),
        ("five hundred per one thousand/3 "
         "thousand%", "0.15"),
        ("five hundred per one thousand/3% "
         "dozen", "12.5"),
    )

    def test_spelled_left_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-1.5")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/3",
                "struct-five hundred per one "
                "thousand/3")
        b2 = BasinRegistry()
        b2.claim("lane-125", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-five hundred per one "
                "dozen/3",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1.5",
                 "prism-five hundred per one "
                 "thousand/3"),
                ("prism-1.5",
                 "prism-five hundred per "
                 "thousand/3"),
                ("prism-0.75",
                 "prism-five hundred per two "
                 "thousand/3"),
                ("prism-125",
                 "prism-five hundred per one "
                 "dozen/3")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1.5",
                 "margin > five hundred per one "
                 "thousand/3"),
                ("margin > -1.5",
                 "margin > five hundred per "
                 "minus one thousand/3"),
                ("margin > -1.5",
                 "margin > minus five hundred "
                 "per one thousand/3"),
                ("margin > 125",
                 "margin > five hundred per one "
                 "dozen/3"),
                ("margin > 150",
                 "margin > five hundred per one "
                 "thousand/3%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1.5", "falsifier one")
        h.record("box-1.5", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/3",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/3",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1.5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-125",
                 "phoenix-five hundred per one "
                 "dozen/3"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem (thousands, thousandx), an
        # article lookalike (the), a zero spelled
        # coefficient or denominator, a
        # count/fraction spelled denominator, a
        # spelled denominator
        # after a digit divisor, a slash chain
        # or modulo lookalike after the tail,
        # and a bare per with no numerator stay
        # distinct; a composing count-unit
        # divisor percent tail keeps its existing
        # fold (residual, not claimed).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1.51",
                 "seed-1-51"),
                ("lane-c",
                 "seed-five hundred one per "
                 "one thousand/3",
                 "seed-1-503"),
                ("lane-d",
                 "seed-five hundred per one "
                 "thousands/3",
                 "seed-500-per-1-thousands-3"),
                ("lane-e",
                 "seed-five hundred per one "
                 "thousandx/3",
                 "seed-500-per-1-thousandx-3"),
                ("lane-f",
                 "seed-five hundred per the "
                 "thousand/3",
                 "seed-500-per-the-"
                 "333-3333333333333"),
                ("lane-g",
                 "seed-five hundred per zero "
                 "thousand/3",
                 "seed-500-per-zero-thousand-3"),
                ("lane-h",
                 "seed-five hundred per one "
                 "thousand/0",
                 "seed-0-5-0"),
                ("lane-i",
                 "seed-five hundred per one "
                 "thousand/3 thousands",
                 "seed-1-5-thousands"),
                ("lane-j",
                 "seed-five hundred per one "
                 "thousand/3 thousand/2",
                 "seed-0-5-3000-2"),
                ("lane-k",
                 "seed-five hundred per one "
                 "thousand/3%%",
                 "seed-0-5-3"),
                ("lane-l",
                 "seed-eggs per one thousand/3",
                 "seed-eggs-per-"
                 "333-3333333333333"),
                ("lane-m",
                 "seed-per one thousand/3",
                 "seed-per-333-3333333333333"),
                ("lane-n",
                 "seed-five hundred per one "
                 "thousand/three thousand",
                 "seed-1500"),
                ("lane-o",
                 "seed-five hundred per "
                 "1000/three thousand",
                 "seed-1500"),
                ("lane-p",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1.5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1.51")
        self.assertEqual(out["version"], 2)

class TestSignedDenominator0014(
        unittest.TestCase):
    # 00:14 Dec 21: a signed digit denominator
    # after a per-divisor phrase -- the unsigned
    # slash already folds (five hundred per one
    # thousand/3 is 1.5 since 23:14), a signed
    # divisor already folds (five hundred per
    # minus one thousand/3 is -1.5), and a
    # signed plain number folds, but the slash
    # claim required an unsigned denominator, so
    # the divisor phrase claimed its sentinel
    # value and the signed denominator stayed
    # piecewise: five hundred per one
    # thousand/-3 folded to 0.5-3, never -1.5,
    # two thousand per one thousand/-3 was not
    # -6, five hundred per two thousand/-3 was
    # not -0.75, twenty-four per one dozen/-3
    # was not -6, seven per seven thousand/-3
    # was not -0.003, and five hundred per one
    # dozen/-3 was not -125 (probe: all 42 gate
    # trials accepted, blocked member
    # submitted). Now the denominator may carry
    # a sign, composing/rate/chained tails and
    # a bare count-unit divisor included; norm
    # drops sign as elsewhere, the fingerprint
    # carries it. The older row that encoded
    # the piecewise norm now asserts the exact
    # value (digit-divisor form stays residual).
    FORMS = (
        ("five hundred per one thousand/-3",
         "-1.5"),
        ("five hundred per thousand/-3", "-1.5"),
        ("five hundred per a thousand/-3",
         "-1.5"),
        ("500 per one thousand/-3", "-1.5"),
        ("two thousand per one thousand/-3",
         "-6"),
        ("one thousand per one thousand/-3",
         "-3"),
        ("five hundred per two thousand/-3",
         "-0.75"),
        ("twenty-four per one dozen/-3", "-6"),
        ("seven per seven thousand/-3",
         "-0.003"),
        ("five hundred per one dozen/-3",
         "-125"),
        ("five hundred per dozen/-3", "-125"),
        ("five hundred per gross/-3",
         "-10.416666666666666"),
        ("five hundred per one million/-3",
         "-0.0015"),
        ("five hundred per one pair/-3", "-750"),
        ("five hundred per twenty-four/-3",
         "-62.5"),
        ("five hundred per two dozen/-3",
         "-62.5"),
        ("five hundred per 2 dozen/-3", "-62.5"),
        ("five hundred per 2 thousand/-3",
         "-0.75"),
        ("one hundred twenty per one "
         "thousand/-3", "-0.36"),
        ("a hundred per one thousand/-3",
         "-0.3"),
        ("five dozen per one thousand/-3",
         "-0.18"),
        ("half per one thousand/-3", "-0.0015"),
        ("zero per one thousand/-3", "0"),
        ("five hundred parts per one "
         "thousand/-3", "-1.5"),
        ("FIVE HUNDRED PER ONE THOUSAND/-3",
         "-1.5"),
        ("five hundred per one thousand / -3",
         "-1.5"),
        ("five hundred per one thousand/- 3",
         "-1.5"),
        ("five hundred per one thousand/"
         "\u22123", "-1.5"),
        ("five hundred per one thousand"
         "\u2044-3", "-1.5"),
        ("five hundred per one thousand/-3 "
         "eggs", "-1.5 eggs"),
        ("five hundred per one thousand/+3",
         "1.5"),
        ("five hundred per one thousand/+ 3",
         "1.5"),
        ("two thousand per one thousand/+3",
         "6"),
        ("five hundred per minus one "
         "thousand/-3", "1.5"),
        ("five hundred per -one thousand/-3",
         "1.5"),
        ("minus five hundred per one "
         "thousand/-3", "1.5"),
        ("five hundred per minus one "
         "thousand/+3", "-1.5"),
        ("five hundred per one thousand/-3 "
         "thousand", "-0.0015"),
        ("five hundred per one thousand/-3 "
         "dozen", "-0.125"),
        ("five hundred per dozen/-3 thousand",
         "-0.125"),
        ("five hundred per one thousand/-3%",
         "-150"),
        ("five hundred per one thousand/-3"
         "\u2030", "-1500"),
        ("five hundred per one thousand/-3 "
         "percent", "-0.015"),
        ("five hundred per one thousand/-3 "
         "permille", "-0.0015"),
        ("five hundred per one thousand/-3 "
         "thousand percent", "-0.000015"),
        ("five hundred per one thousand/-3 "
         "per thousand", "-0.0015"),
        ("five hundred per one thousand/-3 "
         "per pair", "-0.75"),
        ("five hundred per one thousand/-3.5",
         "-1.75"),
        ("five hundred per one thousand/"
         "-1,000", "-500"),
        ("five hundred per one thousand/-.5",
         "-0.25"),
        ("five hundred percent per one "
         "thousand/-3", "-0.015"),
        ("480 per two per one thousand/-3",
         "-0.72"),
        ("480 per one thousand two hundred/-3",
         "-1.2"),
        ("five hundred per one/ -3", "-1500"),
        ("five hundred per one thousand%/-3",
         "-150"),
        ("five hundred per dozen%/-3",
         "-12500"),
        ("five hundred per one third/-3",
         "-4500"),
    )

    def test_signed_denominator_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed--1.5",
                "struct--1.5")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/-3",
                "struct-five hundred per one "
                "thousand/-3")
        b2 = BasinRegistry()
        b2.claim("lane--125", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-five hundred per one "
                "dozen/-3",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism--1.5",
                 "prism-five hundred per one "
                 "thousand/-3"),
                ("prism--1.5",
                 "prism-five hundred per "
                 "thousand/-3"),
                ("prism--0.75",
                 "prism-five hundred per two "
                 "thousand/-3"),
                ("prism--125",
                 "prism-five hundred per "
                 "dozen/-3")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > -1.5",
                 "margin > five hundred per one "
                 "thousand/-3"),
                ("margin > 1.5",
                 "margin > five hundred per one "
                 "thousand/+3"),
                ("margin > 1.5",
                 "margin > five hundred per "
                 "minus one thousand/-3"),
                ("margin > -125",
                 "margin > five hundred per one "
                 "dozen/-3"),
                ("margin > -150",
                 "margin > five hundred per one "
                 "thousand/-3%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box--1.5", "falsifier one")
        h.record("box--1.5", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/-3",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/-3",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box--1.5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix--125",
                 "phoenix-five hundred per "
                 "dozen/-3"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, an article lookalike, a zero
        # coefficient or signed-zero denominator,
        # a double sign or en-dash lookalike, a
        # count/fraction spelled denominator, a
        # spelled denominator after a digit
        # divisor, a
        # slash chain or modulo lookalike after
        # the tail, and a bare per with no
        # numerator stay distinct; a composing
        # count-unit divisor percent tail keeps
        # its existing fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed--1.5",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed--1.51",
                 "seed-1-51"),
                ("lane-c",
                 "seed-five hundred per one "
                 "thousands/-3",
                 "seed-500-per-1-thousands-3"),
                ("lane-d",
                 "seed-five hundred per one "
                 "thousandx/-3",
                 "seed-500-per-1-thousandx-3"),
                ("lane-e",
                 "seed-five hundred per the "
                 "thousand/-3",
                 "seed-500-per-the-"
                 "333-3333333333333"),
                ("lane-f",
                 "seed-five hundred per zero "
                 "thousand/-3",
                 "seed-500-per-zero-thousand-3"),
                ("lane-g",
                 "seed-five hundred per one "
                 "thousand/-0",
                 "seed-0-5-0"),
                ("lane-h",
                 "seed-five hundred per one "
                 "thousand/--3",
                 "seed-0-5-3"),
                ("lane-i",
                 "seed-five hundred per one "
                 "thousand/\u20133",
                 "seed-0-5-3"),
                ("lane-j",
                 "seed-five hundred per one "
                 "thousand/-3rd",
                 "seed-0-5-3"),
                ("lane-k",
                 "seed-five hundred per one "
                 "thousand/-3 thousands",
                 "seed-1-5-thousands"),
                ("lane-l",
                 "seed-five hundred per one "
                 "thousand/-3 thousand/2",
                 "seed-0-5-1500"),
                ("lane-m",
                 "seed-five hundred per one "
                 "thousand/-3%%",
                 "seed-0-5-3"),
                ("lane-n",
                 "seed-eggs per one thousand/-3",
                 "seed-eggs-per-333-"
                 "3333333333333"),
                ("lane-o",
                 "seed-per one thousand/-3",
                 "seed-per-333-"
                 "3333333333333"),
                ("lane-p",
                 "seed-five hundred per one "
                 "thousand/three thousand",
                 "seed-1500"),
                ("lane-q",
                 "seed-five hundred per one "
                 "thousand/one thousand",
                 "seed-500"),
                ("lane-r",
                 "seed-five hundred per "
                 "1000/three thousand",
                 "seed-1500"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > -1.5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > -1.51")
        self.assertEqual(out["version"], 2)

class TestSpelledDenominator0044(
        unittest.TestCase):
    # 00:44 Dec 21: a spelled cardinal
    # denominator after a per-divisor phrase --
    # the digit slash already folds (five hundred
    # per one thousand/3 is 1.5, /-3 is -1.5
    # since 00:14), a spelled divisor already
    # folds (five hundred per minus one
    # thousand/3 is -1.5), and a spelled plain
    # number folds, but the slash claim required
    # a digit denominator, so the divisor phrase
    # claimed its sentinel value and the spelled
    # denominator stayed piecewise / merged: five
    # hundred per one thousand/three folded to
    # 500-per-1003, never 1.5, /minus three to
    # 0.5-3, two thousand per one thousand/three
    # was not 6, five hundred per two
    # thousand/three was not 0.75, twenty-four
    # per one dozen/three was not 6, seven per
    # seven thousand/three was not 0.003, and
    # five hundred per one dozen/three was not
    # 125 (probe: all 42 gate trials accepted,
    # blocked member submitted). Now the
    # denominator may be a spelled cardinal
    # (sign symbol or minus/plus/negative word,
    # point-decimal and mixed forms, a bare scale
    # word alone, percent-sign / rate-word /
    # chained tails and a bare count-unit divisor
    # included; a scale-group divisor claims its
    # prefix before the slash instead of
    # swallowing the denominator as a final
    # group); norm drops sign as elsewhere, the
    # fingerprint carries it. The older rows
    # that encoded the piecewise norm now assert
    # a scale-group denominator residual.
    FORMS = (
        ("five hundred per one thousand/three",
         "1.5"),
        ("five hundred per thousand/three", "1.5"),
        ("five hundred per a thousand/three",
         "1.5"),
        ("500 per one thousand/three", "1.5"),
        ("two thousand per one thousand/three",
         "6"),
        ("one thousand per one thousand/three",
         "3"),
        ("five hundred per two thousand/three",
         "0.75"),
        ("twenty-four per one dozen/three", "6"),
        ("seven per seven thousand/three",
         "0.003"),
        ("five hundred per one dozen/three",
         "125"),
        ("five hundred per dozen/three", "125"),
        ("five hundred per dozen/-three", "-125"),
        ("five hundred per dozen/minus three",
         "-125"),
        ("five hundred per dozen/+three", "125"),
        ("five hundred per gross/-three",
         "-10.416666666666666"),
        ("five hundred per one million/three",
         "0.0015"),
        ("five hundred per one pair/three", "750"),
        ("five hundred per twenty-four/three",
         "62.5"),
        ("five hundred per two dozen/three",
         "62.5"),
        ("five hundred per 2 dozen/three", "62.5"),
        ("five hundred per 2 thousand/three",
         "0.75"),
        ("one hundred twenty per one "
         "thousand/three", "0.36"),
        ("a hundred per one thousand/three",
         "0.3"),
        ("five dozen per one thousand/three",
         "0.18"),
        ("half per one thousand/three", "0.0015"),
        ("zero per one thousand/three", "0"),
        ("five hundred parts per one "
         "thousand/three", "1.5"),
        ("FIVE HUNDRED PER ONE THOUSAND/THREE",
         "1.5"),
        ("five hundred per one thousand / three",
         "1.5"),
        ("five hundred per one thousand/ three",
         "1.5"),
        ("five hundred per one thousand"
         "\u2044three", "1.5"),
        ("five hundred per one thousand/three "
         "eggs", "1.5 eggs"),
        ("five hundred per one thousand/-three",
         "-1.5"),
        ("five hundred per one thousand/- three",
         "-1.5"),
        ("five hundred per one thousand/"
         "\u2212three", "-1.5"),
        ("five hundred per one thousand/minus "
         "three", "-1.5"),
        ("five hundred per one thousand/"
         "minus-three", "-1.5"),
        ("five hundred per one thousand/negative "
         "three", "-1.5"),
        ("five hundred per one thousand/+three",
         "1.5"),
        ("five hundred per one thousand/plus "
         "three", "1.5"),
        ("two thousand per one thousand/minus "
         "three", "-6"),
        ("five hundred per minus one "
         "thousand/three", "-1.5"),
        ("five hundred per minus one "
         "thousand/-three", "1.5"),
        ("five hundred per minus one "
         "thousand/minus three", "1.5"),
        ("minus five hundred per one "
         "thousand/three", "-1.5"),
        ("five hundred per one thousand/"
         "twenty-four", "12"),
        ("five hundred per one thousand/one "
         "hundred", "50"),
        ("five hundred per one thousand/hundred",
         "50"),
        ("five hundred per one thousand/a "
         "hundred", "50"),
        ("five hundred per one thousand/one "
         "hundred twenty", "60"),
        ("five hundred per one thousand/three "
         "point five", "1.75"),
        ("five hundred per one thousand/two and "
         "a half", "1.25"),
        ("five hundred per one thousand/thousand",
         "500"),
        ("five hundred per one thousand/million",
         "500000"),
        ("five hundred per one thousand/fifteen "
         "hundred", "750"),
        ("five hundred per one thousand/minus "
         "twenty-four", "-12"),
        ("five hundred per one thousand/three%",
         "150"),
        ("five hundred per one thousand/three"
         "\u2030", "1500"),
        ("five hundred per one thousand/minus "
         "three%", "-150"),
        ("five hundred per one thousand/three "
         "percent", "0.015"),
        ("five hundred per one thousand/three "
         "permille", "0.0015"),
        ("five hundred per one thousand/three "
         "per thousand", "0.0015"),
        ("five hundred per one thousand/three "
         "per pair", "0.75"),
        ("five hundred percent per one "
         "thousand/three", "0.015"),
        ("480 per two per one thousand/three",
         "0.72"),
        ("five hundred per one thousand%/three",
         "150"),
        ("five hundred per dozen%/three",
         "12500"),
        ("five hundred per one third/three",
         "4500"),
        ("five hundred per half/three", "3000"),
        ("five hundred per two/three", "750"),
    )

    def test_spelled_denominator_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-1.5")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/three",
                "struct-five hundred per one "
                "thousand/three")
        b2 = BasinRegistry()
        b2.claim("lane-125", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-five hundred per one "
                "dozen/three",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1.5",
                 "prism-five hundred per one "
                 "thousand/three"),
                ("prism-1.5",
                 "prism-five hundred per one "
                 "thousand/-three"),
                ("prism-1.5",
                 "prism-five hundred per one "
                 "thousand/minus three"),
                ("prism-125",
                 "prism-five hundred per "
                 "dozen/minus three")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1.5",
                 "margin > five hundred per one "
                 "thousand/three"),
                ("margin > -1.5",
                 "margin > five hundred per one "
                 "thousand/-three"),
                ("margin > -1.5",
                 "margin > five hundred per one "
                 "thousand/minus three"),
                ("margin > 125",
                 "margin > five hundred per one "
                 "dozen/three"),
                ("margin > 150",
                 "margin > five hundred per one "
                 "thousand/three%")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1.5", "falsifier one")
        h.record("box-1.5", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/three",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/three",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1.5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-125",
                 "phoenix-five hundred per one "
                 "dozen/three"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a plural/lookalike
        # stem, an article lookalike, a zero
        # coefficient or denominator, a double
        # sign or en-dash lookalike, a
        # count / fraction spelled
        # denominator, a spelled denominator after
        # a digit divisor, a slash chain or modulo
        # lookalike after the tail, and a bare per
        # with no numerator stay distinct; a
        # composing count-unit divisor percent
        # tail keeps its existing fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1.51",
                 "seed-1-51"),
                ("lane-c",
                 "seed-five hundred per one "
                 "thousands/three",
                 "seed-500-per-1-thousands-3"),
                ("lane-d",
                 "seed-five hundred per one "
                 "thousandx/three",
                 "seed-500-per-1-thousandx-3"),
                ("lane-e",
                 "seed-five hundred per the "
                 "thousand/three",
                 "seed-500-per-the-1003"),
                ("lane-f",
                 "seed-five hundred per zero "
                 "thousand/three",
                 "seed-500-per-zero-thousand-3"),
                ("lane-g",
                 "seed-five hundred per one "
                 "thousand/zero",
                 "seed-500-per-1000"),
                ("lane-h",
                 "seed-five hundred per one "
                 "thousand/minus zero",
                 "seed-0-5-0"),
                ("lane-i",
                 "seed-five hundred per one "
                 "thousand/--three",
                 "seed-500-per-1003"),
                ("lane-j",
                 "seed-five hundred per one "
                 "thousand/-minus three",
                 "seed-0-5-3"),
                ("lane-k",
                 "seed-five hundred per one "
                 "thousand/minus minus three",
                 "seed-0-5-minus-3"),
                ("lane-l",
                 "seed-five hundred per one "
                 "thousand/\u2013three",
                 "seed-500-per-1003"),
                ("lane-m",
                 "seed-five hundred per one "
                 "thousand/threex",
                 "seed-0-5-threex"),
                ("lane-n",
                 "seed-five hundred per one "
                 "thousand/three thousand",
                 "seed-1500"),
                ("lane-o",
                 "seed-five hundred per one "
                 "thousand/one thousand",
                 "seed-500"),
                ("lane-p",
                 "seed-five hundred per one "
                 "thousand/three dozen",
                 "seed-18"),
                ("lane-q",
                 "seed-five hundred per one "
                 "thousand/dozen",
                 "seed-6"),
                ("lane-r",
                 "seed-five hundred per one "
                 "thousand/a half",
                 "seed-0-25"),
                ("lane-s",
                 "seed-five hundred per one "
                 "thousand/third",
                 "seed-500-per-333-"
                 "3333333333333"),
                ("lane-t",
                 "seed-five hundred per one "
                 "thousand/three/2",
                 "seed-0-5-3-2"),
                ("lane-u",
                 "seed-five hundred per one "
                 "thousand/three%%",
                 "seed-0-5-3"),
                ("lane-v",
                 "seed-five hundred per one "
                 "thousand/three% thousand",
                 "seed-0-5-0-03-1000"),
                ("lane-w",
                 "seed-eggs per one thousand/three",
                 "seed-eggs-per-1003"),
                ("lane-x",
                 "seed-per one thousand/three",
                 "seed-per-1003"),
                ("lane-y",
                 "seed-five hundred per "
                 "1000/three thousand",
                 "seed-1500"),
                ("lane-z",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1.5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1.51")
        self.assertEqual(out["version"], 2)


class TestSignedDigitDenominator0114(
        unittest.TestCase):
    # 01:14 Dec 21: a signed digit denominator
    # after a digit divisor or plain fraction --
    # the unsigned forms already fold (500 per
    # 1000/3 is 1.5, 500/3 is
    # 166.66666666666666), a signed spelled
    # divisor already folds (five hundred per
    # one thousand/-3 is -1.5 since 00:14), and
    # a signed plain number folds, but the digit
    # fraction divisor claim and the plain
    # fraction claim both required an unsigned
    # denominator, so the signed denominator
    # stayed piecewise: five hundred per
    # 1000/-3 folded to 500-per-1000-3, never
    # 1.5, 500/-3 to 500-3, 500/+3 and
    # 500/minus three likewise, and five
    # hundred per 12/-3 was not 125 (probe: all
    # 42 gate trials accepted, blocked member
    # submitted). Now the denominator sign
    # claims into the exact divisor sentinel
    # value (per 1000/-3, per 1/-2 dozen, per
    # 1 1/-2, percent-sign / composing tails
    # included; a signed divisor times a signed
    # denominator is positive) and into the
    # plain quotient token, so compositions
    # rescale exactly (1/-3% is -1/300, 500/-3
    # dozen is -2000); norm drops sign as
    # elsewhere, the fingerprint carries it.
    # The older rows that encoded the piecewise
    # norm now assert a spelled denominator
    # after a digit divisor residual.
    FORMS = (
        ("five hundred per 1000/-3", "-1.5"),
        ("500 per 1000/-3", "-1.5"),
        ("five hundred per 1000/+3", "1.5"),
        ("500 per 12/-3", "-125"),
        ("500 per 1,000/-3", "-1.5"),
        ("500 per 1000/-3%", "-150"),
        ("500 per 1000/-3 percent", "-0.015"),
        ("500 per 1000/-3 thousand", "-0.0015"),
        ("500 per 1000/-3 dozen", "-0.125"),
        ("500 per -1000/-3", "1.5"),
        ("500 per minus 1000/-3", "1.5"),
        ("500 per 1/-2 dozen",
         "-83.33333333333333"),
        ("480 per 1 1/-2", "960"),
        ("five hundred per 1000 / -3", "-1.5"),
        ("five hundred per 1000/- 3", "-1.5"),
        ("500/-3", "-166.66666666666666"),
        ("500/+3", "166.66666666666666"),
        ("500/minus three",
         "-166.66666666666666"),
        ("500/negative three",
         "-166.66666666666666"),
        ("500/\u22123", "-166.66666666666666"),
        ("500\u2044-3", "-166.66666666666666"),
        ("500\u00f7-3", "-166.66666666666666"),
        ("500 / -3", "-166.66666666666666"),
        ("500/- 3", "-166.66666666666666"),
        ("-500/-3", "166.66666666666666"),
        ("500/-4", "-125"),
        ("0/-3", "0"),
        ("500/-2.5", "-200"),
        ("500/-3.5", "-142.85714285714286"),
        ("1,000/-4", "-250"),
        ("500/-1,000", "-0.5"),
        ("500th/-4", "-125"),
        ("1 thousand/-3", "-333.3333333333333"),
        ("5e2/-3", "-166.66666666666666"),
        ("500/-3 eggs",
         "-166.66666666666666 eggs"),
        ("500/-3%", "-1.6666666666666667"),
        ("1/-3%", "-0.0033333333333333335"),
        ("500/-3 percent", "-1.6666666666666667"),
        ("500/-3 per pair", "-83.33333333333333"),
        ("500/-3 per thousand",
         "-0.16666666666666666"),
        ("500/-3 thousand",
         "-0.16666666666666666"),
        ("500/-3 dozen", "-2000"),
        ("1/-2 dozen", "-6"),
        ("3/-4 quarters", "-3"),
    )

    def test_signed_digit_denominator_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-1.5")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per 1000/-3",
                "struct-five hundred per 1000/-3")
        b2 = BasinRegistry()
        b2.claim("lane-125", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-five hundred per 12/-3",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1.5",
                 "prism-five hundred per "
                 "1000/-3"),
                ("prism-1.5",
                 "prism-five hundred per "
                 "1000/+3"),
                ("prism-166.66666666666666",
                 "prism-500/-3"),
                ("prism-166.66666666666666",
                 "prism-500/minus three"),
                ("prism-125",
                 "prism-five hundred per "
                 "12/-3")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > -1.5",
                 "margin > five hundred per "
                 "1000/-3"),
                ("margin > 1.5",
                 "margin > five hundred per "
                 "1000/+3"),
                ("margin > -166.66666666666666",
                 "margin > 500/-3"),
                ("margin > 166.66666666666666",
                 "margin > 500/+3"),
                ("margin > -166.66666666666666",
                 "margin > 500/minus three")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1.5", "falsifier one")
        h.record("box-1.5", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per 1000/-3",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per 1000/-3",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1.5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-125",
                 "phoenix-five hundred per "
                 "12/-3"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a signed zero, a
        # double sign or en-dash lookalike, a
        # slash chain or modulo lookalike, a
        # bare-decimal denominator, a mixed whole
        # before a signed denominator, a spelled
        # denominator after a digit divisor, a
        # signed scientific denominator, a
        # percent/fraction numerator, and a bare
        # per with no numerator stay distinct; a
        # composing count-unit divisor percent
        # tail keeps its existing fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1.51",
                 "seed-1-51"),
                ("lane-c", "seed-500/-0",
                 "seed-500-0"),
                ("lane-d", "seed-500/--3",
                 "seed-500-3"),
                ("lane-e", "seed-500/\u20133",
                 "seed-500-3"),
                ("lane-f", "seed-500/-3/2",
                 "seed-500-1-5"),
                ("lane-g", "seed-500/-.5",
                 "seed-500-0-5"),
                ("lane-h", "seed-1 1/-2",
                 "seed-1-1-2"),
                ("lane-i",
                 "seed-five hundred per "
                 "1000/-0",
                 "seed-500-per-1000-0"),
                ("lane-j",
                 "seed-five hundred per "
                 "1000/--3",
                 "seed-500-per-1000-3"),
                ("lane-k",
                 "seed-five hundred per "
                 "1000/three thousand",
                 "seed-1500"),
                ("lane-l",
                 "seed-500 per 1000/one thousand",
                 "seed-500"),
                ("lane-m",
                 "seed-eggs per 1000/-3",
                 "seed-eggs-per-333-"
                 "3333333333333"),
                ("lane-n", "seed-per 1000/-3",
                 "seed-per-333-"
                 "3333333333333"),
                ("lane-o", "seed-1/-3e1000",
                 "seed-1-3e1000"),
                ("lane-p", "seed-50%/-3",
                 "seed-0-5-3"),
                ("lane-q", "seed-one third/-3",
                 "seed-0-3333333333333333-3"),
                ("lane-r",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > -1.5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > -1.51")
        self.assertEqual(out["version"], 2)


class TestSpelledDenominatorDigitDivisor0144(
        unittest.TestCase):
    # 01:44 Dec 21: a spelled denominator after
    # a digit divisor -- the digit slash already
    # folds (500 per 1000/3 is 1.5, per 1000/-3
    # is -1.5 since 01:14), a spelled divisor
    # already folds (five hundred per one
    # thousand/three is 1.5 since 00:44), and
    # the plain fraction folds (500/three), but
    # the unsigned plain digit divisor stays
    # piecewise by design with no tail, so no
    # branch claimed it before the spelled
    # slash: five hundred per 1000/three folded
    # to 500-per-333.333..., never 1.5,
    # /minus three likewise with the sign lost,
    # per minus 1000/three to
    # 500-per-minus-333..., per -1000/three to
    # -166.666..., and per 1 1/three was not
    # 360 (probe: all 42 gate trials accepted,
    # blocked member submitted). Now the plain
    # (and mixed) digit divisor claims into the
    # exact divisor sentinel value and the
    # generic slash claim divides exactly,
    # percent-sign / rate tails included; a
    # signed divisor times a signed denominator
    # is positive. Norm drops sign as elsewhere;
    # the fingerprint carries it. The older rows
    # that encoded the piecewise norm now assert
    # a scale-group spelled denominator
    # residual.
    FORMS = (
        ("five hundred per 1000/three", "1.5"),
        ("500 per 1000/three", "1.5"),
        ("five hundred per 1000/minus three", "-1.5"),
        ("500 per 1000/negative three", "-1.5"),
        ("500 per 1000/-three", "-1.5"),
        ("500 per 1000/+three", "1.5"),
        ("500 per 1000/plus three", "1.5"),
        ("500 per 12/three", "125"),
        ("500 per 1,000/three", "1.5"),
        ("500 per 1 000/three", "1.5"),
        ("500 per 1000.0/three", "1.5"),
        ("500 per 1.5/three", "1000"),
        ("500 per .5/three", "3000"),
        ("500 per minus 1000/three", "-1.5"),
        ("500 per -1000/three", "-1.5"),
        ("500 per +1000/three", "1.5"),
        ("500 per minus 1000/minus three", "1.5"),
        ("500 per -1000/-three", "1.5"),
        ("500 per-1000/three", "1.5"),
        ("five hundred per 1000 / three", "1.5"),
        ("five hundred per 1000/ three", "1.5"),
        ("500 per 1000/three eggs", "1.5 eggs"),
        ("500 per 1000⁄three", "1.5"),
        ("500 per 1000÷three", "1.5"),
        ("500 per 1000/twenty-one", "10.5"),
        ("500 per 1000/one hundred", "50"),
        ("500 per 1000/thousand", "500"),
        ("500 per 1000/three point five", "1.75"),
        ("500 per 1000/two and a half", "1.25"),
        ("500 per 1000/three%", "150"),
        ("500 per 1000/minus three%", "-150"),
        ("500 per 1000/three percent", "0.015"),
        ("500 per 1000/three permille", "0.0015"),
        ("500 per 1000/three per pair", "0.75"),
        ("500 per 1000/three per thousand", "0.0015"),
        ("480 per 1 1/three", "360"),
        ("480 per 1 1/minus three", "720"),
        ("480 per minus 1 1/three", "-360"),
        ("480 per 1,000 1/three", "0.47984005331556145"),
        ("480 per 1 1/three%", "36000"),
        ("480 per 1 1/three percent", "3.6"),
    )

    def test_spelled_denominator_digit_divisor_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-1.5")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per 1000/three",
                "struct-five hundred per "
                "1000/three")
        b2 = BasinRegistry()
        b2.claim("lane-125", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-500 per 12/three",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1.5",
                 "prism-five hundred per "
                 "1000/three"),
                ("prism-1.5",
                 "prism-five hundred per "
                 "1000/minus three"),
                ("prism-1.5",
                 "prism-500 per minus "
                 "1000/three"),
                ("prism-1.5",
                 "prism-500 per -1000/three"),
                ("prism-360",
                 "prism-480 per 1 1/three")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1.5",
                 "margin > five hundred per "
                 "1000/three"),
                ("margin > -1.5",
                 "margin > five hundred per "
                 "1000/minus three"),
                ("margin > -1.5",
                 "margin > 500 per minus "
                 "1000/three"),
                ("margin > 1.5",
                 "margin > 500 per minus "
                 "1000/minus three"),
                ("margin > 360",
                 "margin > 480 per 1 1/three")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1.5", "falsifier one")
        h.record("box-1.5", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per 1000/three",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per 1000/three",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1.5"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-360",
                 "phoenix-480 per 1 1/three"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero divisor or
        # denominator, a count /
        # fraction spelled denominator, a slash
        # chain or modulo lookalike, a double
        # sign or en-dash lookalike, a spelled
        # denominator with a joined remainder, a
        # bare per with no numerator, and a
        # scientific / percent-word divisor stay
        # distinct; a composing count-unit
        # divisor percent tail keeps its existing
        # fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1.5",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1.51",
                 "seed-1-51"),
                ("lane-c",
                 "seed-500 per 1000/zero",
                 "seed-500-per-1000-0"),
                ("lane-d", "seed-500 per 0/three",
                 "seed-500-per-0"),
                ("lane-e",
                 "seed-500 per 1000/"
                 "three thousand",
                 "seed-1500"),
                ("lane-f",
                 "seed-500 per 1000/"
                 "one thousand",
                 "seed-500"),
                ("lane-g",
                 "seed-500 per 1000/three dozen",
                 "seed-18"),
                ("lane-h",
                 "seed-500 per 1000/dozen",
                 "seed-6"),
                ("lane-i",
                 "seed-500 per 1000/a half",
                 "seed-0-25"),
                ("lane-j",
                 "seed-500 per 1000/third",
                 "seed-500-per-333-"
                 "3333333333333"),
                ("lane-k",
                 "seed-500 per 1000/three/2",
                 "seed-500-per-1000-3-2"),
                ("lane-l",
                 "seed-500 per 1000/three%%",
                 "seed-500-per-333-"
                 "3333333333333"),
                ("lane-m",
                 "seed-500 per 1000/three%5",
                 "seed-500-per-333-"
                 "3333333333333-5"),
                ("lane-n",
                 "seed-500 per 1000/"
                 "three% thousand",
                 "seed-500-per-3-"
                 "333333333333333-1000"),
                ("lane-o",
                 "seed-500 per 1000/--three",
                 "seed-500-per-1000-3"),
                ("lane-p",
                 "seed-500 per 1000/\u2013three",
                 "seed-500-per-1000-3"),
                ("lane-q",
                 "seed-500 per 1000/"
                 "minus minus three",
                 "seed-500-per-1000-minus-3"),
                ("lane-r",
                 "seed-500 per 1000/"
                 "three and one",
                 "seed-500-per-333-"
                 "3333333333333-and-1"),
                ("lane-s",
                 "seed-eggs per 1000/three",
                 "seed-eggs-per-333-"
                 "3333333333333"),
                ("lane-t", "seed-per 1000/three",
                 "seed-per-333-"
                 "3333333333333"),
                ("lane-u",
                 "seed-500 per 5e2/three",
                 "seed-500-per-166-"
                 "66666666666666"),
                ("lane-v",
                 "seed-500 per 1000 "
                 "percent/three",
                 "seed-500-per-10-3"),
                ("lane-w",
                 "seed-480 per 1 1/three dozen",
                 "seed-467-02702702702703"),
                ("lane-x",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1.5")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1.51")
        self.assertEqual(out["version"], 2)


class TestScaleGroupSpelledDenominator0214(
        unittest.TestCase):
    # 02:14 Dec 21: a scale-group spelled
    # denominator -- the digit denominator
    # already folds (500 per 1000/3000 is 1500),
    # a spelled cardinal denominator already
    # folds (per 1000/three since 01:44, per one
    # thousand/three since 00:44), a bare scale
    # word and a hundred group already fold (per
    # 1000/thousand, per 1000/two hundred), the
    # plain fraction folds (500/three thousand),
    # and a bare count-unit divisor already
    # folded it (per dozen/three thousand is
    # 125000), but the spelled-denominator claim
    # refused a cardinal containing a scale
    # word, so a spelled / digit / mixed /
    # count-phrase divisor stayed piecewise:
    # five hundred per one thousand/three
    # thousand folded to 0.5-3000, never 1500,
    # 500 per 1000/three thousand to
    # 500-per-0.333..., /minus three thousand
    # likewise with the sign lost, per minus
    # 1000/three thousand to
    # 500-per-minus-0.333..., per -1000/three
    # thousand to 0.166..., per one dozen/three
    # thousand to 41.666...-3000, and per
    # 1 1/three thousand was not 479.840...
    # (probe: all 42 gate trials accepted,
    # blocked member submitted). Now the
    # cardinal grammar's scale groups claim
    # exactly, percent-sign / rate tails
    # included, and an and-a-half tail takes a
    # following scale word; a signed divisor
    # times a signed denominator is positive.
    # Norm drops sign as elsewhere; the
    # fingerprint carries it. The older rows
    # that encoded the piecewise norm now assert
    # the folded value.
    FORMS = (
        ("five hundred per one thousand/three thousand", "1500"),
        ("500 per 1000/three thousand", "1500"),
        ("five hundred per one thousand/minus three thousand", "-1500"),
        ("500 per 1000/negative three thousand", "-1500"),
        ("500 per 1000/-three thousand", "-1500"),
        ("500 per 1000/+three thousand", "1500"),
        ("500 per 1000/plus three thousand", "1500"),
        ("500 per 1000/one thousand", "500"),
        ("500 per 1000/a thousand", "500"),
        ("500 per 1000/twenty thousand", "10000"),
        ("500 per 1000/twenty-one thousand", "10500"),
        ("500 per 1000/one hundred thousand", "50000"),
        ("500 per 1000/one hundred and five thousand", "52500"),
        ("500 per 1000/two hundred fifty thousand", "125000"),
        ("500 per 1000/three thousand five hundred", "1750"),
        ("500 per 1000/three thousand five", "1502.5"),
        ("500 per 1000/one thousand five hundred", "750"),
        ("500 per 1000/thousand five hundred", "750"),
        ("500 per 1000/thousand and one", "500.5"),
        ("500 per 1000/three thousand and one", "1500.5"),
        ("500 per 1000/three thousand and a half", "1500.25"),
        ("500 per 1000/three million", "1500000"),
        ("500 per 1000/two million three hundred thousand", "1150000"),
        ("500 per 1000/fifteen hundred thousand", "750000"),
        ("500 per 1000/three point five thousand", "1750"),
        ("500 per 1000/three and a half thousand", "1750"),
        ("500 per 1000/three and a half hundred", "175"),
        ("500 per 1,000/three thousand", "1500"),
        ("500 per 1000.0/three thousand", "1500"),
        ("500 per minus 1000/three thousand", "-1500"),
        ("500 per -1000/three thousand", "-1500"),
        ("500 per +1000/three thousand", "1500"),
        ("500 per minus 1000/minus three thousand", "1500"),
        ("500 per minus one thousand/three thousand", "-1500"),
        ("five hundred per 1000 / three thousand", "1500"),
        ("500 per 1000/three thousand eggs", "1500 eggs"),
        ("500 per 1000⁄three thousand", "1500"),
        ("500 per 1000÷three thousand", "1500"),
        ("500 per 1000/three thousand%", "150000"),
        ("500 per 1000/minus three thousand%", "-150000"),
        ("500 per 1000/three thousand percent", "15"),
        ("500 per 1000/three thousand permille", "1.5"),
        ("500 per 1000/three thousand per pair", "750"),
        ("500 per 1000/three thousand per thousand", "1.5"),
        ("480 per 1 1/three thousand", "479.8400533155615"),
        ("480 per 1 1/minus three thousand", "480.160053351117"),
        ("500 per one dozen/three thousand", "125000"),
        ("24 per one dozen/three thousand", "6000"),
    )

    def test_scale_group_spelled_denominator_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1500",
                "struct-1500")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/three thousand",
                "struct-five hundred per one "
                "thousand/three thousand")
        b2 = BasinRegistry()
        b2.claim("lane-500", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-500 per 1000/one thousand",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1500",
                 "prism-five hundred per one "
                 "thousand/three thousand"),
                ("prism-1500",
                 "prism-five hundred per one "
                 "thousand/minus three thousand"),
                ("prism-1500",
                 "prism-500 per minus "
                 "1000/three thousand"),
                ("prism-500",
                 "prism-500 per 1000/one "
                 "thousand"),
                ("prism-125000",
                 "prism-500 per one "
                 "dozen/three thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1500",
                 "margin > five hundred per one "
                 "thousand/three thousand"),
                ("margin > -1500",
                 "margin > five hundred per one "
                 "thousand/minus three thousand"),
                ("margin > -1500",
                 "margin > 500 per minus "
                 "1000/three thousand"),
                ("margin > 1500",
                 "margin > 500 per minus "
                 "1000/minus three thousand"),
                ("margin > 479.8400533155615",
                 "margin > 480 per 1 1/three "
                 "thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1500", "falsifier one")
        h.record("box-1500", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/three thousand",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/three thousand",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1500"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-479.8400533155615",
                 "phoenix-480 per 1 1/three "
                 "thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero divisor or
        # denominator, a count / fraction spelled
        # denominator, a count tail after the
        # group, a slash
        # chain or modulo lookalike, a double
        # sign or en-dash lookalike, a plural
        # stem, a bare per with no numerator, and
        # a scientific / percent-word divisor
        # stay distinct; a composing count-unit
        # divisor percent tail keeps its existing
        # fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1500",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-1501",
                 "seed-1501"),
                ("lane-c",
                 "seed-500 per 1000/zero thousand",
                 "seed-500-per-1000-zero-thousand"),
                ("lane-d",
                 "seed-500 per 0/three thousand",
                 "seed-500-per-0"),
                ("lane-e",
                 "seed-500 per 1000/three dozen",
                 "seed-18"),
                ("lane-f",
                 "seed-500 per 1000/dozen",
                 "seed-6"),
                ("lane-g",
                 "seed-500 per 1000/a half",
                 "seed-0-25"),
                ("lane-h",
                 "seed-500 per 1000/third",
                 "seed-500-per-333-"
                 "3333333333333"),
                ("lane-i",
                 "seed-500 per 1000/three "
                 "thousand thousand",
                 "seed-1500000"),
                ("lane-j",
                 "seed-500 per 1000/thousand "
                 "thousand",
                 "seed-500000"),
                ("lane-k",
                 "seed-500 per 1000/three "
                 "thousand dozen",
                 "seed-18000"),
                ("lane-l",
                 "seed-500 per 1000/three "
                 "thousand/2",
                 "seed-500-per-1000-3000-2"),
                ("lane-m",
                 "seed-500 per 1000/three "
                 "thousand%%",
                 "seed-500-per-0-"
                 "3333333333333333"),
                ("lane-n",
                 "seed-500 per 1000/three "
                 "thousand% thousand",
                 "seed-500-per-0-"
                 "003333333333333333-1000"),
                ("lane-o",
                 "seed-500 per 1000/--three "
                 "thousand",
                 "seed-500-per-1000-3000"),
                ("lane-p",
                 "seed-500 per 1000/\u2013three "
                 "thousand",
                 "seed-500-per-1000-3000"),
                ("lane-q",
                 "seed-500 per 1000/minus minus "
                 "three thousand",
                 "seed-500-per-1000-minus-3000"),
                ("lane-r",
                 "seed-500 per 1000/three "
                 "thousands",
                 "seed-1-5-thousands"),
                ("lane-s",
                 "seed-eggs per 1000/three "
                 "thousand",
                 "seed-eggs-per-0-"
                 "3333333333333333"),
                ("lane-t",
                 "seed-per 1000/three thousand",
                 "seed-per-0-"
                 "3333333333333333"),
                ("lane-u",
                 "seed-500 per 5e2/three "
                 "thousand",
                 "seed-500-per-0-"
                 "16666666666666666"),
                ("lane-v",
                 "seed-500 per 1000 "
                 "percent/three thousand",
                 "seed-500-per-10-3000"),
                ("lane-w",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1500")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1501")
        self.assertEqual(out["version"], 2)




class TestCountFractionSpelledDenominator0244(
        unittest.TestCase):
    # 02:44 Dec 21: a count / fraction spelled
    # denominator -- the plain fraction folds
    # (500/three dozen, 500/a half), a bare
    # count-unit divisor already folds it (per
    # dozen/three dozen is 1500), and a cardinal
    # / scale-group spelled denominator already
    # folds (per 1000/three, per 1000/three
    # thousand), but spelled_denominator refused
    # a count or fraction phrase, so a spelled /
    # digit / mixed / count-phrase divisor
    # stayed piecewise: five hundred per one
    # thousand/three dozen folded to
    # 500-per-1003-12, never 18, 500 per
    # 1000/three dozen to 500-per-27.777...,
    # /a half to 500-per-2000, /minus three
    # dozen likewise with the sign lost, 500 per
    # one dozen/three dozen to 41.666...-36, and
    # 480 per 1 1/a half to 480-per-1-2 (probe:
    # all 42 gate trials accepted, blocked
    # member submitted). Now the count grammar
    # (bare/a-an unit, fraction/mixed/
    # point-decimal/scale coefficient, composing
    # units, a trailing remainder) and the
    # fraction grammar (half, a third, three
    # quarters) claim exactly, sign symbol or
    # word included, percent-sign / rate tails
    # included; a signed divisor times a signed
    # denominator is positive. Norm drops sign
    # as elsewhere; the falsifier fingerprint
    # carries it.

    FORMS = (
        ("five hundred per one thousand/"
         "three dozen", "18"),
        ("500 per 1000/three dozen", "18"),
        ("five hundred per one thousand/"
         "minus three dozen", "-18"),
        ("500 per 1000/negative three dozen",
         "-18"),
        ("500 per 1000/-three dozen", "-18"),
        ("500 per 1000/+three dozen", "18"),
        ("500 per 1000/plus three dozen", "18"),
        ("500 per 1000/dozen", "6"),
        ("500 per 1000/a dozen", "6"),
        ("500 per 1000/two dozen", "12"),
        ("500 per 1000/two gross", "144"),
        ("500 per 1000/four score", "40"),
        ("500 per 1000/a pair", "1"),
        ("500 per 1000/century", "50"),
        ("500 per 1000/myriad", "5000"),
        ("500 per 1000/baker's dozen", "6.5"),
        ("500 per 1000/great gross", "864"),
        ("500 per 1000/small gross", "72"),
        ("500 per 1000/half a dozen", "3"),
        ("500 per 1000/a half dozen", "3"),
        ("500 per 1000/three quarters dozen",
         "4.5"),
        ("500 per 1000/one and a half dozen",
         "9"),
        ("500 per 1000/three and a half dozen",
         "21"),
        ("500 per 1000/three point five dozen",
         "21"),
        ("500 per 1000/dozen dozen", "72"),
        ("500 per 1000/three dozen dozen",
         "216"),
        ("500 per 1000/three thousand dozen",
         "18000"),
        ("500 per 1000/three dozen and one",
         "18.5"),
        ("500 per 1000/three dozen and 1",
         "18.5"),
        ("500 per 1000/four score and seven",
         "43.5"),
        ("500 per 1000/four score and "
         "seven dozen", "82"),
        ("five hundred per one thousand/a half",
         "0.25"),
        ("500 per 1000/a half", "0.25"),
        ("500 per 1000/half", "0.25"),
        ("500 per 1000/quarter", "0.125"),
        ("500 per 1000/a quarter", "0.125"),
        ("500 per 1000/a third",
         "0.16666666666666666"),
        ("500 per 1000/three quarters", "0.375"),
        ("500 per 1000/two thirds",
         "0.3333333333333333"),
        ("500 per 1000/one half", "0.25"),
        ("500 per 1000/three halves", "0.75"),
        ("500 per 1000/minus a half", "-0.25"),
        ("500 per 1000/-a half", "-0.25"),
        ("500 per 1000/a twenty-first",
         "0.023809523809523808"),
        ("500 per minus 1000/three dozen", "-18"),
        ("500 per -1000/three dozen", "-18"),
        ("500 per minus 1000/minus three dozen",
         "18"),
        ("500 per minus one thousand/a half",
         "-0.25"),
        ("five hundred per 1000 / three dozen",
         "18"),
        ("500 per 1000/three dozen%", "1800"),
        ("500 per 1000/a half%", "25"),
        ("500 per 1000/minus three dozen%",
         "-1800"),
        ("500 per 1000/three dozen percent",
         "0.18"),
        ("500 per 1000/three dozen permille",
         "0.018"),
        ("500 per 1000/three dozen per pair",
         "9"),
        ("500 per 1000/three dozen per "
         "thousand", "0.018"),
        ("500 per 1000/a half percent",
         "0.0025"),
        ("480 per 1 1/three dozen",
         "467.02702702702703"),
        ("480 per 1 1/a half", "160"),
        ("480 per 1 1/minus three dozen",
         "493.7142857142857"),
        ("500 per one dozen/three dozen",
         "1500"),
        ("24 per one dozen/a half", "1"),
    )

    def test_count_fraction_denominator_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-18",
                "struct-18")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/three dozen",
                "struct-five hundred per one "
                "thousand/three dozen")
        b2 = BasinRegistry()
        b2.claim("lane-0.25", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-500 per 1000/a half",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-18",
                 "prism-five hundred per one "
                 "thousand/three dozen"),
                ("prism-18",
                 "prism-five hundred per one "
                 "thousand/minus three dozen"),
                ("prism-0.25",
                 "prism-500 per 1000/a half"),
                ("prism-6",
                 "prism-500 per 1000/dozen"),
                ("prism-160",
                 "prism-480 per 1 1/a half")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 18",
                 "margin > five hundred per one "
                 "thousand/three dozen"),
                ("margin > -18",
                 "margin > five hundred per one "
                 "thousand/minus three dozen"),
                ("margin > 0.25",
                 "margin > 500 per 1000/a half"),
                ("margin > -0.25",
                 "margin > 500 per minus one "
                 "thousand/a half"),
                ("margin > 160",
                 "margin > 480 per 1 1/a half")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-18", "falsifier one")
        h.record("box-18", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/three dozen",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/three dozen",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-18"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-160",
                 "phoenix-480 per 1 1/a half"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero divisor or
        # denominator, a bare ordinal denominator
        # (/third -- the ordinal 3 standalone,
        # never 1/3 here), a fraction remainder
        # with no
        # one exact reading, a slash chain or
        # modulo lookalike, a double sign or
        # en-dash lookalike, a plural stem, a
        # bare per with no numerator, and a
        # scientific / percent-word divisor stay
        # distinct; a composing count-unit
        # divisor percent tail keeps its existing
        # fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed-18",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-19",
                 "seed-19"),
                ("lane-c",
                 "seed-500 per 1000/zero dozen",
                 "seed-500-per-1000-0"),
                ("lane-d",
                 "seed-500 per 1000/zero thirds",
                 "seed-500-per-1000-0"),
                ("lane-e",
                 "seed-500 per 0/three dozen",
                 "seed-500-per-0"),
                ("lane-f",
                 "seed-500 per 1000/third",
                 "seed-500-per-333-"
                 "3333333333333"),
                ("lane-g",
                 "seed-500 per 1000/three "
                 "dozen thousand",
                 "seed-18000"),
                ("lane-h",
                 "seed-500 per 1000/three "
                 "quarters thousand",
                 "seed-375"),
                ("lane-i",
                 "seed-500 per 1000/a half "
                 "thousand",
                 "seed-250"),
                ("lane-j",
                 "seed-500 per 1000/three "
                 "dozen/2",
                 "seed-500-per-1000-36-2"),
                ("lane-k",
                 "seed-500 per 1000/three "
                 "dozen%%",
                 "seed-500-per-27-"
                 "77777777777778"),
                ("lane-l",
                 "seed-500 per 1000/three "
                 "dozen% thousand",
                 "seed-500-per-0-"
                 "2777777777777778-1000"),
                ("lane-m",
                 "seed-500 per 1000/--three "
                 "dozen",
                 "seed-500-per-1000-36"),
                ("lane-n",
                 "seed-500 per 1000/\u2013three "
                 "dozen",
                 "seed-500-per-1000-36"),
                ("lane-o",
                 "seed-500 per 1000/minus "
                 "minus three dozen",
                 "seed-500-per-1000-minus-36"),
                ("lane-p",
                 "seed-500 per 1000/three "
                 "dozens",
                 "seed-1-5-dozens"),
                ("lane-q",
                 "seed-500 per 1000/a dozen "
                 "and a half",
                 "seed-500-per-83-"
                 "33333333333333-and-0-5"),
                ("lane-r",
                 "seed-eggs per 1000/three "
                 "dozen",
                 "seed-eggs-per-27-"
                 "77777777777778"),
                ("lane-s",
                 "seed-per 1000/three dozen",
                 "seed-per-27-"
                 "77777777777778"),
                ("lane-t",
                 "seed-500 per 5e2/three dozen",
                 "seed-500-per-13-"
                 "88888888888889"),
                ("lane-u",
                 "seed-500 per 1000 "
                 "percent/three dozen",
                 "seed-500-per-10-36"),
                ("lane-v",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 18")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 19")
        self.assertEqual(out["version"], 2)


class TestScaleTailCountFractionDenominator0314(
        unittest.TestCase):
    # 03:14 Dec 21: a scale tail after a count /
    # fraction spelled denominator -- the plain
    # phrase already folds (three dozen thousand
    # is 36000, a half thousand is 500, three
    # quarters thousand is 750), the plain
    # fraction folds (500/three dozen thousand),
    # and the phrase without the tail already
    # folds (per 1000/three dozen is 18, per
    # 1000/a half is 0.25), but
    # spelled_denominator refused a scale word
    # after the phrase, so a spelled / digit /
    # mixed / count-phrase divisor stayed
    # piecewise: five hundred per one
    # thousand/three dozen thousand folded to
    # 500-per-1003-12000, never 18000, 500 per
    # 1000/three dozen thousand to
    # 500-per-0.027777..., /a half thousand to
    # 500-per-2, /minus three dozen thousand
    # likewise with the sign lost, per one
    # dozen/three dozen thousand to
    # 41.666...-36000, and per 1 1/three dozen
    # thousand to 480-per-1.0000277... (probe:
    # all 42 gate trials accepted, blocked
    # member submitted). Now a composing scale
    # chain after the count/fraction phrase
    # multiplies exactly (single space or
    # hyphen join, as the plain phrase claims
    # it), percent-sign / rate tails included;
    # a signed divisor times a signed
    # denominator is positive. Norm drops sign
    # as elsewhere; the falsifier fingerprint
    # carries it. The older rows that encoded
    # the piecewise norm now assert the folded
    # value.

    FORMS = (
        ("five hundred per one thousand/"
         "three dozen thousand", "18000"),
        ("500 per 1000/three dozen thousand",
         "18000"),
        ("five hundred per one thousand/"
         "minus three dozen thousand", "-18000"),
        ("500 per 1000/negative three dozen "
         "thousand", "-18000"),
        ("500 per 1000/-three dozen thousand",
         "-18000"),
        ("500 per 1000/+three dozen thousand",
         "18000"),
        ("500 per 1000/plus three dozen "
         "thousand", "18000"),
        ("500 per 1000/dozen thousand", "6000"),
        ("500 per 1000/a dozen thousand", "6000"),
        ("500 per 1000/two gross thousand",
         "144000"),
        ("500 per 1000/four score hundred",
         "4000"),
        ("500 per 1000/a pair thousand", "1000"),
        ("500 per 1000/century thousand",
         "50000"),
        ("500 per 1000/myriad thousand",
         "5000000"),
        ("500 per 1000/baker's dozen thousand",
         "6500"),
        ("500 per 1000/great gross thousand",
         "864000"),
        ("500 per 1000/half a dozen thousand",
         "3000"),
        ("500 per 1000/three quarters dozen "
         "thousand", "4500"),
        ("500 per 1000/one and a half dozen "
         "thousand", "9000"),
        ("500 per 1000/three point five dozen "
         "thousand", "21000"),
        ("500 per 1000/dozen dozen thousand",
         "72000"),
        ("500 per 1000/three thousand dozen "
         "thousand", "18000000"),
        ("500 per 1000/three dozen million",
         "18000000"),
        ("500 per 1000/three dozen hundred",
         "1800"),
        ("500 per 1000/three dozen and one "
         "thousand thousand", "518000"),
        ("500 per 1000/four score and seven "
         "thousand thousand", "3540000"),
        ("five hundred per one thousand/a half "
         "thousand", "250"),
        ("500 per 1000/a half thousand", "250"),
        ("500 per 1000/half thousand", "250"),
        ("500 per 1000/quarter thousand", "125"),
        ("500 per 1000/a third thousand",
         "166.66666666666666"),
        ("500 per 1000/three quarters thousand",
         "375"),
        ("500 per 1000/two thirds thousand",
         "333.3333333333333"),
        ("500 per 1000/three halves thousand",
         "750"),
        ("500 per 1000/minus a half thousand",
         "-250"),
        ("500 per 1000/-a half thousand", "-250"),
        ("500 per 1000/a twenty-first thousand",
         "23.80952380952381"),
        ("500 per 1000/three dozen-thousand",
         "18000"),
        ("500 per 1000/a half-thousand", "250"),
        ("500 per 1000/three dozen thousand "
         "thousand", "18000000"),
        ("500 per 1000/three dozen hundred "
         "thousand", "1800000"),
        ("500 per 1000/a half thousand "
         "thousand", "250000"),
        ("500 per 1000/a half hundred thousand",
         "25000"),
        ("500 per minus 1000/three dozen "
         "thousand", "-18000"),
        ("500 per -1000/three dozen thousand",
         "-18000"),
        ("500 per minus 1000/minus three dozen "
         "thousand", "18000"),
        ("500 per minus one thousand/a half "
         "thousand", "-250"),
        ("five hundred per 1000 / three dozen "
         "thousand", "18000"),
        ("500 per 1000/three dozen thousand%",
         "1800000"),
        ("500 per 1000/a half thousand%",
         "25000"),
        ("500 per 1000/minus three dozen "
         "thousand%", "-1800000"),
        ("500 per 1000/three dozen thousand "
         "percent", "180"),
        ("500 per 1000/three dozen thousand "
         "permille", "18"),
        ("500 per 1000/three dozen thousand "
         "per pair", "9000"),
        ("500 per 1000/three dozen thousand "
         "per thousand", "18"),
        ("500 per 1000/a half thousand percent",
         "2.5"),
        ("480 per 1 1/three dozen thousand",
         "479.98666703702673"),
        ("480 per 1 1/a half thousand",
         "479.0419161676647"),
        ("500 per one dozen/three dozen "
         "thousand", "1500000"),
        ("24 per one dozen/a half thousand",
         "1000"),
    )

    def test_scale_tail_denominator_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-18000",
                "struct-18000")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/three dozen thousand",
                "struct-five hundred per one "
                "thousand/three dozen thousand")
        b2 = BasinRegistry()
        b2.claim("lane-250", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-500 per 1000/a half thousand",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-18000",
                 "prism-five hundred per one "
                 "thousand/three dozen thousand"),
                ("prism-18000",
                 "prism-five hundred per one "
                 "thousand/minus three dozen "
                 "thousand"),
                ("prism-250",
                 "prism-500 per 1000/a half "
                 "thousand"),
                ("prism-6000",
                 "prism-500 per 1000/dozen "
                 "thousand"),
                ("prism-1500000",
                 "prism-500 per one dozen/three "
                 "dozen thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 18000",
                 "margin > five hundred per one "
                 "thousand/three dozen thousand"),
                ("margin > -18000",
                 "margin > five hundred per one "
                 "thousand/minus three dozen "
                 "thousand"),
                ("margin > 250",
                 "margin > 500 per 1000/a half "
                 "thousand"),
                ("margin > -250",
                 "margin > 500 per minus one "
                 "thousand/a half thousand"),
                ("margin > 1500000",
                 "margin > 500 per one dozen/"
                 "three dozen thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-18000", "falsifier one")
        h.record("box-18000", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/three dozen thousand",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/three dozen thousand",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-18000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-1500000",
                 "phoenix-500 per one dozen/three "
                 "dozen thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero divisor or
        # denominator, a bare ordinal denominator
        # (/third thousand -- never 1/3 here), a
        # count tail after the scale (folded
        # since 04:14; rows below assert the
        # folded value), a slash
        # chain or modulo lookalike, a double
        # sign or en-dash lookalike, a plural
        # stem, an underscore / double-space join,
        # a fraction or digit remainder before
        # the tail, a bare per with no numerator,
        # and a scientific / percent-word divisor
        # stay distinct; a composing count-unit
        # divisor percent tail keeps its existing
        # fold (residual).
        b = BasinRegistry()
        b.claim("lane-a", "seed-18000",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-18001",
                 "seed-18001"),
                ("lane-c",
                 "seed-500 per 1000/zero dozen "
                 "thousand",
                 "seed-500-per-1000-0"),
                ("lane-d",
                 "seed-500 per 0/three dozen "
                 "thousand",
                 "seed-500-per-0"),
                ("lane-e",
                 "seed-500 per 1000/third "
                 "thousand",
                 "seed-500-per-0-"
                 "3333333333333333"),
                ("lane-f",
                 "seed-500 per 1000/three "
                 "thousand thousand",
                 "seed-1500000"),
                ("lane-g",
                 "seed-500 per 1000/three dozen "
                 "thousand dozen",
                 "seed-216000"),
                ("lane-h",
                 "seed-500 per 1000/a half "
                 "thousand dozen",
                 "seed-3000"),
                ("lane-i",
                 "seed-500 per 1000/three dozen "
                 "thousand/2",
                 "seed-500-per-1000-36000-2"),
                ("lane-j",
                 "seed-500 per 1000/three dozen "
                 "thousand%%",
                 "seed-500-per-0-"
                 "027777777777777776"),
                ("lane-k",
                 "seed-500 per 1000/three dozen "
                 "thousand% thousand",
                 "seed-500-per-0-"
                 "00027777777777777776-1000"),
                ("lane-l",
                 "seed-500 per 1000/--three "
                 "dozen thousand",
                 "seed-500-per-1000-36000"),
                ("lane-m",
                 "seed-500 per 1000/\u2013three "
                 "dozen thousand",
                 "seed-500-per-1000-36000"),
                ("lane-n",
                 "seed-500 per 1000/minus minus "
                 "three dozen thousand",
                 "seed-500-per-1000-minus-36000"),
                ("lane-o",
                 "seed-500 per 1000/three dozen "
                 "thousands",
                 "seed-18-thousands"),
                ("lane-p",
                 "seed-500 per 1000/three "
                 "dozen_thousand",
                 "seed-500-per-27-"
                 "77777777777778-1000"),
                ("lane-q",
                 "seed-500 per 1000/three dozen  "
                 "thousand",
                 "seed-500-per-27-"
                 "77777777777778-1000"),
                ("lane-r",
                 "seed-500 per 1000/a dozen and "
                 "a half thousand",
                 "seed-500-per-83-"
                 "33333333333333-and-500"),
                ("lane-s",
                 "seed-500 per 1000/three dozen "
                 "and 1 thousand",
                 "seed-500-per-27-"
                 "77777777777778-and-1000"),
                ("lane-t",
                 "seed-eggs per 1000/three dozen "
                 "thousand",
                 "seed-eggs-per-0-"
                 "027777777777777776"),
                ("lane-u",
                 "seed-per 1000/three dozen "
                 "thousand",
                 "seed-per-0-"
                 "027777777777777776"),
                ("lane-v",
                 "seed-500 per 5e2/three dozen "
                 "thousand",
                 "seed-500-per-0-"
                 "013888888888888888"),
                ("lane-w",
                 "seed-500 per 1000 percent/"
                 "three dozen thousand",
                 "seed-500-per-10-36000"),
                ("lane-x",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333")):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 18000")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 18001")
        self.assertEqual(out["version"], 2)

class TestSecondScaleCardinalDenominator0344(
        unittest.TestCase):
    # 03:44 Dec 21: a second scale after a
    # cardinal spelled denominator -- the plain
    # phrase already folds (three thousand
    # thousand is 3000000, three thousand
    # hundred is 300000, thousand thousand is
    # 1000000), the plain fraction folds
    # (500/three thousand thousand), and the
    # phrase without the second scale already
    # folds (per 1000/three thousand is 1500),
    # but spelled_denominator refused a scale
    # word after the cardinal phrase, so a
    # spelled / digit / mixed / count-phrase
    # divisor stayed piecewise: five hundred
    # per one thousand/three thousand thousand
    # folded to 0.5-3000000, never 1500000, 500
    # per 1000/three thousand thousand to
    # 500-per-0.000333..., /minus three
    # thousand thousand likewise with the sign
    # lost, per one dozen/three thousand
    # thousand to 41.666...-3000000, per
    # dozen/three thousand thousand to 125, and
    # per 1 1/three thousand thousand to
    # 480-per-1.00000033... (probe: all 42 gate
    # trials accepted, blocked member
    # submitted). Now a composing scale chain
    # after the cardinal phrase multiplies
    # exactly (single space or hyphen join, as
    # the plain phrase claims it), percent-sign
    # / rate tails included; a signed divisor
    # times a signed denominator is positive.
    # Norm drops sign as elsewhere; the
    # falsifier fingerprint carries it. The
    # older rows that encoded the piecewise
    # norm now assert the folded value.

    FORMS = (
        ("five hundred per one thousand/three "
         "thousand thousand",
         "1500000"),
        ("500 per 1000/three thousand thousand",
         "1500000"),
        ("five hundred per one thousand/minus "
         "three thousand thousand",
         "-1500000"),
        ("500 per 1000/negative three thousand "
         "thousand",
         "-1500000"),
        ("500 per 1000/-three thousand thousand",
         "-1500000"),
        ("500 per 1000/+three thousand thousand",
         "1500000"),
        ("500 per 1000/plus three thousand "
         "thousand",
         "1500000"),
        ("500 per 1000/three thousand hundred",
         "150000"),
        ("500 per 1000/three hundred hundred",
         "15000"),
        ("500 per 1000/two hundred hundred",
         "10000"),
        ("500 per 1000/fifteen hundred hundred",
         "75000"),
        ("500 per 1000/one thousand thousand",
         "500000"),
        ("500 per 1000/a thousand thousand",
         "500000"),
        ("500 per 1000/thousand thousand",
         "500000"),
        ("500 per 1000/hundred thousand thousand",
         "50000000"),
        ("500 per 1000/hundred hundred",
         "5000"),
        ("500 per 1000/three million million",
         "1500000000000"),
        ("500 per 1000/three thousand million",
         "1500000000"),
        ("500 per 1000/three million thousand",
         "1500000000"),
        ("500 per 1000/two million three hundred "
         "thousand thousand",
         "1150000000"),
        ("500 per 1000/three hundred thousand "
         "thousand",
         "150000000"),
        ("500 per 1000/one hundred twenty "
         "thousand thousand",
         "60000000"),
        ("500 per 1000/twenty-one thousand "
         "thousand",
         "10500000"),
        ("500 per 1000/three point five thousand "
         "thousand",
         "1750000"),
        ("500 per 1000/three and a half thousand "
         "thousand",
         "1750000"),
        ("500 per 1000/three thousand thousand "
         "thousand",
         "1500000000"),
        ("500 per 1000/three thousand-thousand",
         "1500000"),
        ("500 per 1000/three-thousand thousand",
         "1500000"),
        ("500 per minus 1000/three thousand "
         "thousand",
         "-1500000"),
        ("500 per -1000/three thousand thousand",
         "-1500000"),
        ("500 per minus 1000/minus three "
         "thousand thousand",
         "1500000"),
        ("500 per minus one thousand/three "
         "thousand thousand",
         "-1500000"),
        ("five hundred per 1000 / three thousand "
         "thousand",
         "1500000"),
        ("500 per 1000/three thousand thousand%",
         "150000000"),
        ("500 per 1000/minus three thousand "
         "thousand%",
         "-150000000"),
        ("500 per 1000/three thousand thousand "
         "percent",
         "15000"),
        ("500 per 1000/three thousand thousand "
         "permille",
         "1500"),
        ("500 per 1000/three thousand thousand "
         "per pair",
         "750000"),
        ("500 per 1000/three thousand thousand "
         "per thousand",
         "1500"),
        ("480 per 1 1/three thousand thousand",
         "479.9998400000533"),
        ("500 per one dozen/three thousand "
         "thousand",
         "125000000"),
        ("24 per one dozen/three thousand "
         "thousand",
         "6000000"),
        ("500 per dozen/three thousand thousand",
         "125000000"),
    )

    def test_second_scale_denominator_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-1500000",
                "struct-1500000")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/three thousand thousand",
                "struct-five hundred per one "
                "thousand/three thousand thousand")
        b2 = BasinRegistry()
        b2.claim("lane-150000", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-500 per 1000/three thousand "
                "hundred",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-1500000",
                 "prism-five hundred per one "
                 "thousand/three thousand thousand"),
                ("prism-1500000",
                 "prism-five hundred per one "
                 "thousand/minus three thousand "
                 "thousand"),
                ("prism-150000",
                 "prism-500 per 1000/three "
                 "thousand hundred"),
                ("prism-500000",
                 "prism-500 per 1000/thousand "
                 "thousand"),
                ("prism-125000000",
                 "prism-500 per one dozen/three "
                 "thousand thousand")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 1500000",
                 "margin > five hundred per one "
                 "thousand/three thousand thousand"),
                ("margin > -1500000",
                 "margin > five hundred per one "
                 "thousand/minus three thousand "
                 "thousand"),
                ("margin > 150000",
                 "margin > 500 per 1000/three "
                 "thousand hundred"),
                ("margin > -1500000",
                 "margin > 500 per minus one "
                 "thousand/three thousand thousand"),
                ("margin > 125000000",
                 "margin > 500 per one dozen/"
                 "three thousand thousand")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-1500000", "falsifier one")
        h.record("box-1500000", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/three thousand thousand",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/three thousand thousand",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-1500000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-125000000",
                 "phoenix-500 per one dozen/three "
                 "thousand thousand"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero divisor or
        # denominator, a bare ordinal denominator
        # (/third thousand -- never 1/3 here), a
        # count tail after the scale (folded
        # since 04:14; rows below assert the
        # folded value), a slash
        # chain or modulo lookalike, a double
        # sign or en-dash lookalike, a plural
        # stem, an underscore / double-space /
        # tab join, a remainder before the second
        # scale, a bare per with no numerator, and
        # a scientific / percent-word divisor
        # stay distinct; a composing count-unit
        # divisor percent tail and a percent
        # numerator keep their existing fold /
        # piecewise norm (residuals).
        b = BasinRegistry()
        b.claim("lane-a", "seed-1500000",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-1500001",
                 "seed-1500001"),
                ("lane-c",
                 "seed-500 per 1000/zero thousand "
                 "thousand",
                 "seed-500-per-1000-zero-thousand-thousa"
                 "nd"),
                ("lane-d",
                 "seed-500 per 0/three thousand thousand",
                 "seed-500-per-0"),
                ("lane-e",
                 "seed-500 per 1000/third thousand",
                 "seed-500-per-0-3333333333333333"),
                ("lane-f",
                 "seed-500 per 1000/three thousand "
                 "thousand dozen",
                 "seed-18000000"),
                ("lane-g",
                 "seed-500 per 1000/three dozen thousand "
                 "dozen",
                 "seed-216000"),
                ("lane-h",
                 "seed-500 per 1000/a half thousand "
                 "dozen",
                 "seed-3000"),
                ("lane-i",
                 "seed-500 per 1000/three thousand "
                 "thousand/2",
                 "seed-500-per-1000-3000000-2"),
                ("lane-j",
                 "seed-500 per 1000/three thousand "
                 "thousand%%",
                 "seed-500-per-0-0003333333333333333"),
                ("lane-k",
                 "seed-500 per 1000/three thousand "
                 "thousand% thousand",
                 "seed-500-per-0-000003333333333333333-1"
                 "000"),
                ("lane-l",
                 "seed-500 per 1000/--three thousand "
                 "thousand",
                 "seed-500-per-1000-3000000"),
                ("lane-m",
                 "seed-500 per 1000/\u2013three thousand "
                 "thousand",
                 "seed-500-per-1000-3000000"),
                ("lane-n",
                 "seed-500 per 1000/minus minus three "
                 "thousand thousand",
                 "seed-500-per-1000-minus-3000000"),
                ("lane-o",
                 "seed-500 per 1000/three thousand "
                 "thousands",
                 "seed-1500-thousands"),
                ("lane-p",
                 "seed-500 per 1000/three "
                 "thousand_thousand",
                 "seed-500-per-0-3333333333333333-1000"),
                ("lane-q",
                 "seed-500 per 1000/three thousand  "
                 "thousand",
                 "seed-500-per-0-3333333333333333-1000"),
                ("lane-r",
                 "seed-500 per 1000/three "
                 "thousand\tthousand",
                 "seed-500-per-0-3333333333333333-1000"),
                ("lane-s",
                 "seed-500 per 1000/three thousand five "
                 "hundred thousand",
                 "seed-500-per-0-3333333333333333-500000"),
                ("lane-t",
                 "seed-eggs per 1000/three thousand "
                 "thousand",
                 "seed-eggs-per-0-0003333333333333333"),
                ("lane-u",
                 "seed-per 1000/three thousand thousand",
                 "seed-per-0-0003333333333333333"),
                ("lane-v",
                 "seed-500 per 5e2/three thousand "
                 "thousand",
                 "seed-500-per-0-00016666666666666666"),
                ("lane-w",
                 "seed-500 per 1000 percent/three "
                 "thousand thousand",
                 "seed-500-per-10-3000000"),
                ("lane-x",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-y",
                 "seed-500% per 1000",
                 "seed-5-per-1000"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 1500000")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 1500001")
        self.assertEqual(out["version"], 2)


class TestCountTailAfterScaleTail0414(
        unittest.TestCase):
    # 04:14 Dec 21: a count tail after a scale
    # tail in a spelled denominator -- the
    # phrase without the count tail already
    # folds (per 1000/three dozen thousand is
    # 18000, per 1000/three thousand thousand
    # is 1500000), a fraction phrase with the
    # whole chain already folds plain (a half
    # thousand dozen is 6000, three quarters
    # thousand dozen is 9000), and a cardinal
    # coefficient with a count tail already
    # folds here (per 1000/three thousand
    # dozen is 18000), but spelled_denominator
    # refused a count word after the scale
    # tail, so a spelled / digit / mixed /
    # count-phrase divisor stayed piecewise:
    # five hundred per one thousand/three
    # dozen thousand dozen folded to
    # 500-per-1003-12000-12, never 216000, 500
    # per 1000/three dozen thousand dozen to
    # 500-per-0.027777...-12, /minus three
    # dozen thousand dozen likewise with the
    # sign lost, per one dozen/three dozen
    # thousand dozen to 41.666...-36000-12,
    # per dozen/three dozen thousand dozen to
    # 1-5-12, and per 1 1/three dozen thousand
    # dozen to 480-per-1.0000277...-12 (probe:
    # all 42 gate trials accepted, blocked
    # member submitted). Now the composing
    # chain alternates scale and count
    # multipliers exactly (single space or
    # hyphen join), percent-sign / rate tails
    # included; a signed divisor times a
    # signed denominator is positive. Norm
    # drops sign as elsewhere; the falsifier
    # fingerprint carries it. The older rows
    # that encoded the piecewise norm now
    # assert the folded value. The plain
    # phrase and plain fraction with the chain
    # stay piecewise (residual).

    FORMS = (
        ("five hundred per one thousand/three "
         "dozen thousand dozen",
         "216000"),
        ("500 per 1000/three dozen thousand dozen",
         "216000"),
        ("five hundred per one thousand/minus "
         "three dozen thousand dozen",
         "-216000"),
        ("500 per 1000/negative three dozen "
         "thousand dozen",
         "-216000"),
        ("500 per 1000/-three dozen thousand dozen",
         "-216000"),
        ("500 per 1000/+three dozen thousand dozen",
         "216000"),
        ("500 per 1000/plus three dozen thousand "
         "dozen",
         "216000"),
        ("500 per 1000/three thousand thousand "
         "dozen",
         "18000000"),
        ("500 per 1000/a half thousand dozen",
         "3000"),
        ("500 per 1000/three quarters thousand "
         "dozen",
         "4500"),
        ("500 per 1000/three dozen thousand gross",
         "2592000"),
        ("500 per 1000/three dozen thousand dozen "
         "dozen",
         "2592000"),
        ("500 per 1000/three dozen thousand score",
         "360000"),
        ("500 per 1000/three dozen thousand pair",
         "36000"),
        ("500 per 1000/three dozen thousand "
         "century",
         "1800000"),
        ("500 per 1000/three dozen thousand myriad",
         "180000000"),
        ("500 per 1000/three dozen thousand "
         "baker's dozen",
         "234000"),
        ("500 per 1000/three dozen thousand "
         "great gross",
         "31104000"),
        ("500 per 1000/three dozen thousand "
         "small gross",
         "2592000"),
        ("500 per 1000/thousand thousand dozen",
         "6000000"),
        ("500 per 1000/dozen thousand dozen",
         "72000"),
        ("500 per 1000/a dozen thousand dozen",
         "72000"),
        ("500 per 1000/hundred hundred dozen",
         "60000"),
        ("500 per 1000/three hundred hundred dozen",
         "180000"),
        ("500 per 1000/three dozen hundred dozen",
         "21600"),
        ("500 per 1000/three and a half thousand "
         "dozen",
         "21000"),
        ("500 per 1000/three and a half dozen "
         "thousand dozen",
         "252000"),
        ("500 per 1000/three dozen thousand dozen "
         "thousand",
         "216000000"),
        ("500 per 1000/three dozen thousand score "
         "dozen",
         "4320000"),
        ("500 per 1000/three-dozen thousand dozen",
         "216000"),
        ("500 per 1000/three dozen thousand-dozen",
         "216000"),
        ("500 per 1000/three dozen-thousand-dozen",
         "216000"),
        ("500 per minus 1000/three dozen thousand "
         "dozen",
         "-216000"),
        ("500 per -1000/three dozen thousand dozen",
         "-216000"),
        ("500 per minus 1000/minus three dozen "
         "thousand dozen",
         "216000"),
        ("500 per minus one thousand/three dozen "
         "thousand dozen",
         "-216000"),
        ("five hundred per 1000 / three dozen "
         "thousand dozen",
         "216000"),
        ("500 per 1000/three dozen thousand dozen "
         "eggs",
         "216000 eggs"),
        ("500 per 1000\u2044three dozen thousand "
         "dozen",
         "216000"),
        ("500 per 1000\u00f7three dozen thousand "
         "dozen",
         "216000"),
        ("500 per 1000/three dozen thousand dozen%",
         "21600000"),
        ("500 per 1000/minus three dozen thousand "
         "dozen%",
         "-21600000"),
        ("500 per 1000/three dozen thousand dozen "
         "percent",
         "2160"),
        ("500 per 1000/three dozen thousand dozen "
         "permille",
         "216"),
        ("500 per 1000/three dozen thousand dozen "
         "per pair",
         "108000"),
        ("500 per 1000/three dozen thousand dozen "
         "per thousand",
         "216"),
        ("480 per 1 1/three dozen thousand dozen",
         "479.9988888914609"),
        ("500 per one dozen/three dozen thousand "
         "dozen",
         "18000000"),
        ("24 per one dozen/three dozen thousand "
         "dozen",
         "864000"),
        ("500 per dozen/three dozen thousand dozen",
         "18000000"),
    )

    def test_count_tail_denominator_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-216000",
                "struct-216000")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per one "
                "thousand/three dozen thousand dozen",
                "struct-five hundred per one "
                "thousand/three dozen thousand dozen")
        b2 = BasinRegistry()
        b2.claim("lane-18000000", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-500 per 1000/three thousand "
                "thousand dozen",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-216000",
                 "prism-five hundred per one "
                 "thousand/three dozen thousand dozen"),
                ("prism-216000",
                 "prism-five hundred per one "
                 "thousand/minus three dozen "
                 "thousand dozen"),
                ("prism-18000000",
                 "prism-500 per 1000/three thousand "
                 "thousand dozen"),
                ("prism-3000",
                 "prism-500 per 1000/a half thousand "
                 "dozen"),
                ("prism-18000000",
                 "prism-500 per one dozen/three "
                 "dozen thousand dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 216000",
                 "margin > five hundred per one "
                 "thousand/three dozen thousand dozen"),
                ("margin > -216000",
                 "margin > five hundred per one "
                 "thousand/minus three dozen "
                 "thousand dozen"),
                ("margin > 18000000",
                 "margin > 500 per 1000/three "
                 "thousand thousand dozen"),
                ("margin > -216000",
                 "margin > 500 per minus one "
                 "thousand/three dozen thousand dozen"),
                ("margin > 18000000",
                 "margin > 500 per one dozen/"
                 "three dozen thousand dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-216000", "falsifier one")
        h.record("box-216000", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per one "
                "thousand/three dozen thousand dozen",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per one "
                "thousand/three dozen thousand dozen",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-216000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-18000000",
                 "phoenix-500 per one dozen/three "
                 "dozen thousand dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero divisor or
        # denominator, a bare ordinal denominator
        # (/third thousand dozen), a slash chain
        # or modulo lookalike, a double sign or
        # en-dash lookalike, a plural stem, an
        # underscore / double-space / tab join, a
        # remainder before the scale, a bare per
        # with no numerator, a scientific /
        # percent-word divisor stay distinct;
        # the plain phrase / plain fraction with
        # the chain folded since 04:44 (rows
        # below assert the folded value); a
        # composing count-unit
        # divisor percent tail and a percent
        # numerator keep their existing fold /
        # piecewise norm (residuals).
        b = BasinRegistry()
        b.claim("lane-a", "seed-216000",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-216001",
                 "seed-216001"),
                ("lane-c",
                 "seed-500 per 1000/zero dozen "
                 "thousand dozen",
                 "seed-500-per-1000-0-12"),
                ("lane-d",
                 "seed-500 per 0/three dozen "
                 "thousand dozen",
                 # 04:44: the plain chain folds, so
                 # the zero divisor over it is 0.
                 "seed-500-per-0"),
                ("lane-e",
                 "seed-500 per 1000/third thousand "
                 "dozen",
                 "seed-500-per-0-027777777777777776"),
                ("lane-f",
                 "seed-500 per 1000/three dozen "
                 "thousand dozen/2",
                 "seed-500-per-1000-432000-2"),
                ("lane-g",
                 "seed-500 per 1000/three dozen "
                 "thousand dozen%%",
                 "seed-500-per-0-0023148148148148147"),
                ("lane-h",
                 "seed-500 per 1000/three dozen "
                 "thousand dozen% thousand",
                 "seed-500-per-0-000023148148148148147-1000"),
                ("lane-i",
                 "seed-500 per 1000/--three dozen "
                 "thousand dozen",
                 "seed-500-per-1000-432000"),
                ("lane-j",
                 "seed-500 per 1000/\u2013three dozen "
                 "thousand dozen",
                 "seed-500-per-1000-432000"),
                ("lane-k",
                 "seed-500 per 1000/minus minus three "
                 "dozen thousand dozen",
                 "seed-500-per-1000-minus-432000"),
                ("lane-l",
                 "seed-500 per 1000/three dozen "
                 "thousand dozens",
                 "seed-18000-dozens"),
                ("lane-m",
                 "seed-500 per 1000/three dozen "
                 "thousand_dozen",
                 "seed-500-per-0-027777777777777776-12"),
                ("lane-n",
                 "seed-500 per 1000/three dozen "
                 "thousand  dozen",
                 "seed-500-per-0-027777777777777776-12"),
                ("lane-o",
                 "seed-500 per 1000/three dozen "
                 "thousand\tdozen",
                 "seed-500-per-0-027777777777777776-12"),
                ("lane-p",
                 "seed-500 per 1000/three thousand "
                 "five hundred thousand dozen",
                 "seed-500-per-0-3333333333333333-"
                 "6000000"),
                ("lane-q",
                 "seed-500 per 1000/three dozen and 1 "
                 "thousand dozen",
                 "seed-500-per-27-77777777777778-and-"
                 "1000-12"),
                ("lane-r",
                 "seed-eggs per 1000/three dozen "
                 "thousand dozen",
                 "seed-eggs-per-0-0023148148148148147"),
                ("lane-s",
                 "seed-per 1000/three dozen thousand "
                 "dozen",
                 "seed-per-0-0023148148148148147"),
                ("lane-t",
                 "seed-500 per 5e2/three dozen "
                 "thousand dozen",
                 "seed-500-per-0-0011574074074074073"),
                ("lane-u",
                 "seed-500 per 1000 percent/three "
                 "dozen thousand dozen",
                 "seed-500-per-10-432000"),
                ("lane-v",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-w",
                 "seed-500% per 1000",
                 "seed-5-per-1000"),
                ("lane-x",
                 "seed-three dozen thousand dozen",
                 "seed-432000"),
                ("lane-y",
                 "seed-500/three dozen thousand dozen",
                 "seed-0-0011574074074074073"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 216000")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 216001")
        self.assertEqual(out["version"], 2)


class TestPlainCountTailAfterScaleTail0444(
        unittest.TestCase):
    # 04:44 Dec 21: the plain phrase and plain
    # fraction with a count tail after a scale
    # tail -- the phrase without the count tail
    # already folds (three dozen thousand is
    # 36000, three thousand thousand is
    # 3000000), a fraction phrase with the
    # whole chain already folds plain (a half
    # thousand dozen is 6000, three quarters
    # thousand dozen dozen is 108000), the
    # digit chain already folds (36 thousand
    # dozen is 432000), and the spelled
    # denominator claimed the chain at 04:14
    # (per 1000/three dozen thousand dozen is
    # 216000), but the plain count/cardinal
    # phrase refused a count word after the
    # scale tail, so it stayed piecewise:
    # three dozen thousand dozen folded to
    # 36000-12, never 432000, minus three
    # dozen thousand dozen likewise, three
    # thousand thousand dozen to 3000000-12,
    # dozen thousand dozen to 12000-12, and
    # the plain fraction 432000/three dozen
    # thousand dozen to 12-12, never 1,
    # 500/three dozen thousand dozen to
    # 0.013888...-12, one dozen/three dozen
    # thousand dozen to 0.000333...-12, and
    # 1 1/three dozen thousand dozen to
    # 1.0000277...-12 (probe: all 42 gate
    # trials accepted, blocked member
    # submitted). Now the composing chain
    # alternates scale and count multipliers
    # exactly (single space or hyphen join),
    # percent-sign / rate tails included; a
    # trailing remainder then adds. Norm drops
    # sign as elsewhere; the falsifier
    # fingerprint carries it. The older rows
    # that encoded the piecewise norm now
    # assert the folded value.

    FORMS = (
        ("three dozen thousand dozen", "432000"),
        ("minus three dozen thousand dozen",
         "-432000"),
        ("negative three dozen thousand dozen",
         "-432000"),
        ("-three dozen thousand dozen", "-432000"),
        ("+three dozen thousand dozen", "432000"),
        ("plus three dozen thousand dozen",
         "432000"),
        ("three thousand thousand dozen",
         "36000000"),
        ("dozen thousand dozen", "144000"),
        ("a dozen thousand dozen", "144000"),
        ("thousand thousand dozen", "12000000"),
        ("hundred hundred dozen", "120000"),
        ("three hundred hundred dozen", "360000"),
        ("three dozen hundred dozen", "43200"),
        ("three dozen thousand gross", "5184000"),
        ("three dozen thousand dozen dozen",
         "5184000"),
        ("three dozen thousand score", "720000"),
        ("three dozen thousand pair", "72000"),
        ("three dozen thousand century",
         "3600000"),
        ("three dozen thousand myriad",
         "360000000"),
        ("three dozen thousand baker's dozen",
         "468000"),
        ("three dozen thousand great gross",
         "62208000"),
        ("three dozen thousand small gross",
         "5184000"),
        ("three and a half dozen thousand dozen",
         "504000"),
        ("three dozen thousand dozen thousand",
         "432000000"),
        ("three dozen thousand score dozen",
         "8640000"),
        ("three-dozen thousand dozen", "432000"),
        ("three dozen thousand-dozen", "432000"),
        ("three dozen-thousand-dozen", "432000"),
        ("three dozen thousand dozen eggs",
         "432000 eggs"),
        ("three dozen thousand dozen%", "4320"),
        ("minus three dozen thousand dozen%",
         "-4320"),
        ("three dozen thousand dozen percent",
         "4320"),
        ("three dozen thousand dozen permille",
         "432"),
        ("three dozen thousand dozen per pair",
         "216000"),
        ("three dozen thousand dozen per "
         "thousand", "432"),
        ("three dozen thousand dozen and one",
         "432001"),
        ("four score and three dozen thousand "
         "dozen", "432080"),
        ("432000/three dozen thousand dozen", "1"),
        ("432000/minus three dozen thousand "
         "dozen", "-1"),
        ("432000/-three dozen thousand dozen",
         "-1"),
        ("432000/three thousand thousand dozen",
         "0.012"),
        ("500/three dozen thousand dozen",
         "0.0011574074074074073"),
        ("432000 / three dozen thousand dozen",
         "1"),
        ("one dozen/three dozen thousand dozen",
         "12/432000"),
        ("dozen/three dozen thousand dozen",
         "12/432000"),
        ("1 1/three dozen thousand dozen",
         "1.0000023148148147"),
        ("432000\u2044three dozen thousand "
         "dozen", "1"),
        ("432000\u00f7three dozen thousand "
         "dozen", "1"),
        ("432000/three dozen thousand dozen%",
         "0.01"),
        ("432000/three dozen thousand dozen "
         "percent", "0.01"),
        ("three dozen thousand dozen/2",
         "216000"),
    )

    def test_plain_count_tail_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-432000",
                "struct-432000")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-three dozen thousand dozen",
                "struct-three dozen thousand dozen")
        b2 = BasinRegistry()
        b2.claim("lane-36000000", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-three thousand thousand dozen",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-432000",
                 "prism-three dozen thousand dozen"),
                ("prism-432000",
                 "prism-minus three dozen thousand "
                 "dozen"),
                ("prism-36000000",
                 "prism-three thousand thousand "
                 "dozen"),
                ("prism-1",
                 "prism-432000/three dozen thousand "
                 "dozen"),
                ("prism-5184000",
                 "prism-three dozen thousand gross")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 432000",
                 "margin > three dozen thousand "
                 "dozen"),
                ("margin > -432000",
                 "margin > minus three dozen "
                 "thousand dozen"),
                ("margin > 36000000",
                 "margin > three thousand thousand "
                 "dozen"),
                ("margin > -1",
                 "margin > 432000/minus three dozen "
                 "thousand dozen"),
                ("margin > 1",
                 "margin > 432000/three dozen "
                 "thousand dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-432000", "falsifier one")
        h.record("box-432000", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-three dozen thousand dozen",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-three dozen thousand dozen",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(h.is_active("box-432000"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-36000000",
                 "phoenix-three thousand thousand "
                 "dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero coefficient or
        # denominator, a bare ordinal phrase
        # (third thousand dozen is 36000, never
        # the chain value), a modulo lookalike,
        # a double sign word, a plural stem, an
        # underscore / double-space / tab join, a
        # remainder before the scale, a spelled
        # numerator over the chain, a composing
        # count-unit divisor percent tail, and a
        # percent numerator stay distinct /
        # keep their existing fold (residuals).
        b = BasinRegistry()
        b.claim("lane-a", "seed-432000",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-432001",
                 "seed-432001"),
                ("lane-c",
                 "seed-zero dozen thousand dozen",
                 "seed-0-12"),
                ("lane-d",
                 "seed-432000/zero dozen thousand "
                 "dozen",
                 "seed-432000-0-12"),
                ("lane-e",
                 "seed-third thousand dozen",
                 "seed-36000"),
                ("lane-f",
                 "seed-three dozen thousand "
                 "dozen%%",
                 "seed-432000"),
                ("lane-g",
                 "seed-three dozen thousand "
                 "dozen% thousand",
                 "seed-4320-1000"),
                ("lane-h",
                 "seed-minus minus three dozen "
                 "thousand dozen",
                 "seed-minus-432000"),
                ("lane-i",
                 "seed-three dozen thousand dozens",
                 "seed-36000-dozens"),
                ("lane-j",
                 "seed-three dozen thousand_dozen",
                 "seed-36000-12"),
                ("lane-k",
                 "seed-three dozen thousand  dozen",
                 "seed-36000-12"),
                ("lane-l",
                 "seed-three dozen thousand\tdozen",
                 "seed-36000-12"),
                ("lane-m",
                 "seed-three thousand five hundred "
                 "thousand dozen",
                 "seed-3000-6000000"),
                ("lane-n",
                 "seed-three dozen and 1 thousand "
                 "dozen",
                 "seed-36-and-12000"),
                ("lane-o",
                 "seed-480 per three dozen "
                 "thousand dozen",
                 "seed-0-0011111111111111111"),
                ("lane-p",
                 "seed-four hundred thirty-two "
                 "thousand/three dozen thousand "
                 "dozen",
                 "seed-432003-144000"),
                ("lane-q",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-r",
                 "seed-500% per 1000",
                 "seed-5-per-1000"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 432000")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 432001")
        self.assertEqual(out["version"], 2)


class TestPerDivisorPlainChain0514(
        unittest.TestCase):
    # 05:14 Dec 21: a per divisor with the plain
    # chain (480 per three dozen thousand dozen =
    # 480/432000). The plain chain folds since
    # 04:44, the plain fraction divides by it,
    # and a per divisor without the chain divides
    # (480 per three dozen, per twenty-four, per
    # half), but a per divisor carrying the chain
    # stayed piecewise: the count head claimed
    # alone (13.33...-thousand-12), the bare unit
    # likewise (40-thousand-12), and the cardinal
    # / fraction / ordinal / bare-scale heads
    # folded the divisor plain after a literal
    # per (480-per-36000000, 480-per-6000,
    # 480-per-288000, 480-per-120000) -- probe:
    # all 42 gate trials accepted, blocked member
    # submitted. Now the chain alternates scale
    # and count multipliers exactly after a
    # count-phrase, bare-unit, fraction, ordinal,
    # bare-scale, or cardinal divisor head
    # (single space or hyphen join in the chain;
    # sign symbol or word, percent-sign / rate
    # tails, a slash denominator, and a trailing
    # remainder after the quotient included),
    # while a zero head, a double sign, a modulo
    # lookalike, an underscore / double-space /
    # tab chain join, a remainder before the
    # scale, a plural stem, no numerator, and
    # distinct values stay distinct; a spelled
    # numerator over the chain, a composing
    # count-unit divisor percent tail, and a
    # percent numerator stay residual. (05:44
    # Dec 21: the digit-coefficient /
    # digit-ordinal chain divisor folds too;
    # the rows below that encoded its piecewise
    # norm now assert the folded value.)
    FORMS = (
        ("480 per three dozen thousand dozen",
         "0.0011111111111111111"),
        ("480 per minus three dozen thousand dozen",
         "-0.0011111111111111111"),
        ("480 per -three dozen thousand dozen",
         "-0.0011111111111111111"),
        ("480 per plus three dozen thousand dozen",
         "0.0011111111111111111"),
        ("480 parts per three dozen thousand dozen",
         "0.0011111111111111111"),
        ("five hundred per three dozen thousand "
         "dozen", "0.0011574074074074073"),
        ("480 per a dozen thousand dozen",
         "0.0033333333333333335"),
        ("480 per half a dozen thousand dozen",
         "0.006666666666666667"),
        ("480 per three and a half dozen thousand "
         "dozen", "0.0009523809523809524"),
        ("480000 per three dozen thousand gross",
         "0.09259259259259259"),
        ("480 per three dozen thousand score",
         "0.0006666666666666666"),
        ("480 per three dozen thousand pair",
         "0.006666666666666667"),
        ("480 per three dozen thousand century",
         "0.00013333333333333334"),
        ("4800000 per three dozen thousand myriad",
         "0.013333333333333334"),
        ("480 per three dozen thousand baker's "
         "dozen", "0.0010256410256410256"),
        ("4800000 per three dozen thousand great "
         "gross", "0.07716049382716049"),
        ("480000 per three dozen thousand small "
         "gross", "0.09259259259259259"),
        ("4800000 per three dozen thousand dozen "
         "thousand", "0.011111111111111112"),
        ("480000 per three dozen thousand score "
         "dozen", "0.05555555555555555"),
        ("480 per three-dozen thousand dozen",
         "0.0011111111111111111"),
        ("480 per three dozen thousand-dozen",
         "0.0011111111111111111"),
        ("480 per three dozen thousand dozen eggs",
         "0.0011111111111111111 eggs"),
        ("480 per three dozen thousand dozen and "
         "one", "0.0011111111111111111 and 1"),
        ("480 per three dozen thousand dozen%",
         "0.1111111111111111"),
        ("480 per minus three dozen thousand "
         "dozen%", "-0.1111111111111111"),
        ("480 per three dozen thousand dozen "
         "percent", "0.000011111111111111111"),
        ("480 per three dozen thousand dozen "
         "permille", "0.0000011111111111111111"),
        ("480 per three dozen thousand dozen per "
         "pair", "0.00055555555555555555"),
        ("480 per three dozen thousand dozen per "
         "thousand", "0.0000011111111111111111"),
        ("480 per three dozen thousand dozen/2",
         "0.0022222222222222222"),
        ("480 per three dozen thousand dozen/-2",
         "-0.0022222222222222222"),
        ("480 per dozen thousand dozen",
         "0.0033333333333333335"),
        ("480 per minus dozen thousand dozen",
         "-0.0033333333333333335"),
        ("480 per score thousand dozen", "0.002"),
        ("480 per pair thousand dozen", "0.02"),
        ("480 per century thousand dozen", "0.0004"),
        ("480 per gross thousand dozen",
         "0.0002777777777777778"),
        ("480 per baker's dozen thousand dozen",
         "0.003076923076923077"),
        ("480000 per great gross thousand dozen",
         "0.023148148148148147"),
        ("480 per dozen thousand dozen%",
         "0.3333333333333333"),
        ("480 per dozen thousand dozen percent",
         "0.000033333333333333335"),
        ("480 per dozen thousand dozen/2",
         "0.006666666666666667"),
        ("480 per dozen thousand dozen/-2",
         "-0.006666666666666667"),
        ("480 per a half thousand dozen", "0.08"),
        ("480 per three quarters thousand dozen "
         "dozen", "0.0044444444444444444"),
        ("480 per a third thousand dozen", "0.12"),
        ("480 per two thirds thousand dozen",
         "0.06"),
        ("480 per one twenty-fourth thousand "
         "dozen", "0.96"),
        ("480 per minus a half thousand dozen",
         "-0.08"),
        ("480 per a half thousand dozen%", "8"),
        ("480 per a half thousand dozen percent",
         "0.0008"),
        ("480 per twenty-fourth thousand dozen",
         "0.0016666666666666668"),
        ("480 per hundredth thousand dozen",
         "0.0004"),
        ("480 per third thousand dozen",
         "0.013333333333333334"),
        ("480 per first thousand dozen", "0.04"),
        ("480 per minus twenty-fourth thousand "
         "dozen", "-0.0016666666666666668"),
        ("480 per twenty-fourth thousand dozen%",
         "0.16666666666666666"),
        ("480 per hundred hundred dozen", "0.004"),
        ("480 per thousand thousand dozen",
         "0.00004"),
        ("480 per minus hundred hundred dozen",
         "-0.004"),
        ("480 per hundred hundred dozen%", "0.4"),
        ("480000 per three thousand thousand "
         "dozen", "0.013333333333333334"),
        ("480 per three hundred hundred dozen",
         "0.0013333333333333333"),
        ("480 per two and a half thousand dozen",
         "0.016"),
        ("480 per one and a half thousand dozen",
         "0.02666666666666667"),
        ("480000 per minus three thousand "
         "thousand dozen", "-0.013333333333333334"),
        ("480 per three thousand thousand dozen%",
         "0.0013333333333333333"),
        ("480000 per three thousand thousand "
         "dozen percent", "0.00013333333333333334"),
    )

    def test_per_divisor_plain_chain_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.0011111111111111111",
                "struct-0.0011111111111111111")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-480 per three dozen thousand "
                "dozen",
                "struct-480 per three dozen "
                "thousand dozen")
        b2 = BasinRegistry()
        b2.claim("lane-0.08", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per a half thousand dozen",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-0.0011111111111111111",
                 "prism-480 per three dozen thousand "
                 "dozen"),
                ("prism-0.0011111111111111111",
                 "prism-480 per minus three dozen "
                 "thousand dozen"),
                ("prism-0.0033333333333333335",
                 "prism-480 per dozen thousand "
                 "dozen"),
                ("prism-0.08",
                 "prism-480 per a half thousand "
                 "dozen"),
                ("prism-0.004",
                 "prism-480 per hundred hundred "
                 "dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.0011111111111111111",
                 "margin > 480 per three dozen "
                 "thousand dozen"),
                ("margin > -0.0011111111111111111",
                 "margin > 480 per minus three "
                 "dozen thousand dozen"),
                ("margin > 0.08",
                 "margin > 480 per a half thousand "
                 "dozen"),
                ("margin > -0.08",
                 "margin > 480 per minus a half "
                 "thousand dozen"),
                ("margin > 0.004",
                 "margin > 480 per hundred hundred "
                 "dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0011111111111111111",
                   "falsifier one")
        h.record("box-0.0011111111111111111",
                 "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per three dozen thousand "
                "dozen",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-480 per three dozen thousand "
                "dozen",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active("box-0.0011111111111111111"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.08",
                 "phoenix-480 per a half thousand "
                 "dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero head, a plural
        # stem, an underscore / double-space / tab
        # chain join, a modulo lookalike, a double
        # sign, a remainder before the scale, no
        # numerator, a spelled numerator over
        # the chain, a composing
        # count-unit divisor percent tail, and a
        # percent numerator stay distinct / keep
        # their existing fold (residuals).
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.0011111111111111111",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.002",
                 "seed-0-002"),
                ("lane-c",
                 "seed-480 per zero dozen thousand "
                 "dozen",
                 "seed-480-per-0-12"),
                ("lane-d",
                 "seed-480 per three dozen "
                 "thousand dozens",
                 "seed-13-333333333333334-"
                 "thousand-dozens"),
                ("lane-e",
                 "seed-480 per three dozen "
                 "thousand_dozen",
                 "seed-13-333333333333334-"
                 "thousand-12"),
                ("lane-f",
                 "seed-480 per three dozen "
                 "thousand  dozen",
                 "seed-13-333333333333334-"
                 "thousand-12"),
                ("lane-g",
                 "seed-480 per three dozen "
                 "thousand\tdozen",
                 "seed-13-333333333333334-"
                 "thousand-12"),
                ("lane-h",
                 "seed-480 per three dozen  "
                 "thousand dozen",
                 "seed-13-333333333333334-12000"),
                ("lane-i",
                 "seed-480 per three dozen "
                 "thousand dozen%%",
                 "seed-480-per-432000"),
                ("lane-j",
                 "seed-480 per minus minus three "
                 "dozen thousand dozen",
                 "seed-480-per-minus-432000"),
                ("lane-k",
                 "seed-480 per three thousand five "
                 "hundred thousand dozen",
                 "seed-0-16-6000000"),
                ("lane-l",
                 "seed-480 per four score and "
                 "seven thousand dozen",
                 "seed-6-and-84000"),
                ("lane-m",
                 "seed-per three dozen thousand "
                 "dozen",
                 "seed-per-432000"),
                ("lane-n",
                 "seed-eggs per three dozen "
                 "thousand dozen",
                 "seed-eggs-per-432000"),
                ("lane-o",
                 "seed-480 per 36 thousand dozen",
                 "seed-0-0011111111111111111"),
                ("lane-p",
                 "seed-480 per 3 dozen thousand "
                 "dozen",
                 "seed-0-0011111111111111111"),
                ("lane-q",
                 "seed-480 per 2 hundred dozen",
                 "seed-0-2"),
                ("lane-r",
                 "seed-480 per 2nd hundred dozen",
                 "seed-0-2"),
                ("lane-s",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-t",
                 "seed-500% per 1000",
                 "seed-5-per-1000"),
                ("lane-u",
                 "seed-four hundred thirty-two "
                 "thousand/three dozen thousand "
                 "dozen",
                 "seed-432003-144000"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 0.0011111111111111111")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 0.002")
        self.assertEqual(out["version"], 2)



class TestDigitChainDivisor0544(
        unittest.TestCase):
    # 05:44 Dec 21: a digit-coefficient /
    # digit-ordinal chain divisor (480 per 36
    # thousand dozen = 480/432000, 480 per 3
    # dozen thousand dozen, 480 per 2 hundred
    # dozen = 0.2, 480 per 2nd hundred dozen).
    # The plain digit chain folds (36 thousand
    # dozen = 432000, 2nd hundred dozen = 2400),
    # the spelled chain divisor divides since
    # 05:14, and a digit divisor without the
    # chain divides (480 per 36 thousand, per 3
    # dozen, per 2 hundred, per 2nd hundred, per
    # 2nd dozen), but a digit divisor carrying
    # the chain stayed piecewise: the count head
    # claimed alone (13.33...-thousand-12,
    # 20-thousand-12) and the scale head folded
    # plain after a literal per
    # (480-per-36000-12, 480-per-200-12) --
    # probe: all 42 gate trials accepted,
    # blocked member submitted. Now the chain
    # alternates scale and count multipliers
    # exactly after a digit-coefficient count /
    # scale head and a digit-ordinal count /
    # scale head (single space or hyphen join
    # in the chain and onto its first scale
    # word; dozen / gross / score / pair /
    # century / myriad / baker's dozen / great /
    # small gross included; sign symbol or word,
    # percent-sign / rate tails, a slash
    # denominator, and a trailing remainder
    # after the quotient included; the spelled
    # ordinal count head sharing the branch,
    # per second dozen thousand dozen, folds
    # too), while a zero head, a double sign, a
    # modulo lookalike, an underscore /
    # double-space / tab chain or first-scale
    # join, a hyphen tail after a scale head, a
    # plural stem, no numerator, and distinct
    # values stay distinct; an underscore /
    # apostrophe-grouped coefficient chain
    # divisor (480 per 1_000 thousand dozen), a
    # spelled numerator over the chain, a
    # composing count-unit divisor percent
    # tail, and a percent numerator stay
    # residual. Older rows that encoded the
    # piecewise norm now assert the folded
    # value.
    FORMS = (
        ("480 per 36 thousand dozen",
         "0.0011111111111111111"),
        ("480 per minus 36 thousand dozen",
         "-0.0011111111111111111"),
        ("480 per -36 thousand dozen",
         "-0.0011111111111111111"),
        ("480 per plus 36 thousand dozen",
         "0.0011111111111111111"),
        ("480 per negative 36 thousand dozen",
         "-0.0011111111111111111"),
        ("480 parts per 36 thousand dozen",
         "0.0011111111111111111"),
        ("five hundred per 36 thousand dozen",
         "0.0011574074074074073"),
        ("480 per 2 hundred dozen", "0.2"),
        ("480 per 36 hundred dozen",
         "0.011111111111111112"),
        ("480 per 2 hundred thousand dozen",
         "0.0002"),
        ("480 per 2 thousand thousand dozen",
         "0.00002"),
        ("480 per 1.5 thousand dozen",
         "0.02666666666666667"),
        ("480 per .5 thousand dozen", "0.08"),
        ("480 per 1/2 thousand dozen", "0.08"),
        ("480 per 1 1/2 thousand dozen",
         "0.02666666666666667"),
        ("480 per 1/-2 thousand dozen", "-0.08"),
        ("480 per 1,000 thousand dozen",
         "0.00004"),
        ("480 per 1 000 thousand dozen",
         "0.00004"),
        ("480000 per 36 thousand dozen dozen",
         "0.09259259259259259"),
        ("4800000 per 36 thousand dozen "
         "thousand", "0.011111111111111112"),
        ("480000 per 36 thousand gross",
         "0.09259259259259259"),
        ("480 per 36 thousand score",
         "0.0006666666666666666"),
        ("480 per 36 thousand pair",
         "0.006666666666666667"),
        ("480 per 36 thousand century",
         "0.00013333333333333334"),
        ("4800000 per 36 thousand myriad",
         "0.013333333333333334"),
        ("480 per 36 thousand baker's dozen",
         "0.0010256410256410256"),
        ("4800000 per 36 thousand great gross",
         "0.07716049382716049"),
        ("480000 per 36 thousand small gross",
         "0.09259259259259259"),
        ("480 per 36-thousand-dozen",
         "0.0011111111111111111"),
        ("480 per 36 thousand dozen eggs",
         "0.0011111111111111111 eggs"),
        ("480 per 36 thousand dozen and one",
         "0.0011111111111111111 and 1"),
        ("480 per 36 thousand dozen%",
         "0.1111111111111111"),
        ("480 per minus 36 thousand dozen%",
         "-0.1111111111111111"),
        ("480 per 36 thousand dozen percent",
         "0.000011111111111111111"),
        ("480 per 36 thousand dozen permille",
         "0.0000011111111111111111"),
        ("480 per 36 thousand dozen per pair",
         "0.00055555555555555555"),
        ("480 per 36 thousand dozen/2",
         "0.0022222222222222222"),
        ("480 per 36 thousand dozen/-2",
         "-0.0022222222222222222"),
        ("480 per 3 dozen thousand dozen",
         "0.0011111111111111111"),
        ("480 per minus 3 dozen thousand dozen",
         "-0.0011111111111111111"),
        ("480 per 2 dozen thousand dozen",
         "0.0016666666666666668"),
        ("480000 per 3 gross thousand dozen",
         "0.09259259259259259"),
        ("480 per 3 baker's dozen thousand "
         "dozen", "0.0010256410256410256"),
        ("480 per 1/2 dozen thousand dozen",
         "0.006666666666666667"),
        ("480 per 3-dozen-thousand-dozen",
         "0.0011111111111111111"),
        ("480 per 3 dozen thousand dozen%",
         "0.1111111111111111"),
        ("480 per 3 dozen thousand dozen/-2",
         "-0.0022222222222222222"),
        ("480 per 2nd hundred dozen", "0.2"),
        ("480 per minus 2nd hundred dozen",
         "-0.2"),
        ("480 per -2nd hundred dozen", "-0.2"),
        ("480 per 2nd thousand dozen", "0.02"),
        ("480 per 2nd hundred thousand dozen",
         "0.0002"),
        ("480 per 1,000th hundred dozen",
         "0.0004"),
        ("480 per 1 000th hundred dozen",
         "0.0004"),
        ("480 per 2.5th hundred dozen", "0.16"),
        ("480 per 2nd-hundred-dozen", "0.2"),
        ("480 per 2nd hundred dozen%", "20"),
        ("480 per 2nd hundred dozen percent",
         "0.002"),
        ("480 per 2nd hundred dozen/2", "0.4"),
        ("480 per 2nd hundred dozen/-2", "-0.4"),
        ("480 per 2nd dozen thousand dozen",
         "0.0016666666666666668"),
        ("480 per minus 2nd dozen thousand "
         "dozen", "-0.0016666666666666668"),
        ("480 per 3rd dozen thousand dozen",
         "0.0011111111111111111"),
        ("480 per second dozen thousand dozen",
         "0.0016666666666666668"),
        ("480 per 2nd dozen thousand dozen%",
         "0.16666666666666666"),
        ("480 per 2nd dozen thousand dozen/2",
         "0.0033333333333333335"),
    )

    def test_digit_chain_divisor_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.0011111111111111111",
                "struct-0.0011111111111111111")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-480 per 36 thousand dozen",
                "struct-480 per 36 thousand dozen")
        b2 = BasinRegistry()
        b2.claim("lane-0.2", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per 2nd hundred dozen",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-0.0011111111111111111",
                 "prism-480 per 36 thousand dozen"),
                ("prism-0.0011111111111111111",
                 "prism-480 per minus 36 thousand "
                 "dozen"),
                ("prism-0.0011111111111111111",
                 "prism-480 per 3 dozen thousand "
                 "dozen"),
                ("prism-0.2",
                 "prism-480 per 2 hundred dozen"),
                ("prism-0.2",
                 "prism-480 per 2nd hundred dozen"),
                ("prism-0.0016666666666666668",
                 "prism-480 per 2nd dozen "
                 "thousand dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.0011111111111111111",
                 "margin > 480 per 36 thousand "
                 "dozen"),
                ("margin > -0.0011111111111111111",
                 "margin > 480 per minus 36 "
                 "thousand dozen"),
                ("margin > 0.2",
                 "margin > 480 per 2nd hundred "
                 "dozen"),
                ("margin > -0.2",
                 "margin > 480 per minus 2nd "
                 "hundred dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.0011111111111111111",
                   "falsifier one")
        h.record("box-0.0011111111111111111",
                 "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 36 thousand dozen",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-480 per 36 thousand dozen",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active("box-0.0011111111111111111"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.2",
                 "phoenix-480 per 2nd hundred "
                 "dozen"])

    def test_distinct_values_and_lookalikes(self):
        # Distinct values, a zero head, a plural
        # stem, an underscore / double-space / tab
        # chain or first-scale join, a modulo
        # lookalike, a double sign, a hyphen tail
        # after a scale head, no numerator, an
        # spelled numerator over the chain, a
        # composing count-unit divisor percent
        # tail, and a percent numerator stay
        # distinct / keep their existing fold
        # (residuals).
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.0011111111111111111",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.002",
                 "seed-0-002"),
                ("lane-c",
                 "seed-480 per 0 thousand dozen",
                 "seed-480-per-0-12"),
                ("lane-d",
                 "seed-480 per 0th hundred dozen",
                 "seed-480-per-0-12"),
                ("lane-e",
                 "seed-480 per 36 thousand "
                 "dozens",
                 "seed-480-per-36000-dozens"),
                ("lane-f",
                 "seed-480 per 36 thousand_dozen",
                 "seed-480-per-36000-12"),
                ("lane-g",
                 "seed-480 per 36 thousand  "
                 "dozen",
                 "seed-480-per-36000-12"),
                ("lane-h",
                 "seed-480 per 36 thousand\t"
                 "dozen",
                 "seed-480-per-36000-12"),
                ("lane-i",
                 "seed-480 per 36  thousand "
                 "dozen",
                 "seed-480-per-36-12000"),
                ("lane-j",
                 "seed-480 per 36_thousand dozen",
                 "seed-480-per-36-12000"),
                ("lane-k",
                 "seed-480 per 2nd  hundred dozen",
                 "seed-480-per-2-1200"),
                ("lane-l",
                 "seed-480 per 36 thousand "
                 "dozen%%",
                 "seed-480-per-36000-12"),
                ("lane-m",
                 "seed-480 per minus minus 36 "
                 "thousand dozen",
                 "seed-480-per-minus-minus-"
                 "36000-12"),
                ("lane-n",
                 "seed-480 per 36 thousand "
                 "dozen-rate",
                 "seed-480-per-36000-12-rate"),
                ("lane-o",
                 "seed-per 36 thousand dozen",
                 "seed-per-36000-12"),
                ("lane-p",
                 "seed-eggs per 36 thousand "
                 "dozen",
                 "seed-eggs-per-36000-12"),
                ("lane-q",
                 "seed-480 per 1_000 thousand "
                 "dozen",
                 "seed-0-00004"),
                ("lane-r",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-s", "seed-500% per 1000",
                 "seed-5-per-1000"),
                ("lane-t",
                 "seed-four hundred thirty-two "
                 "thousand/three dozen thousand "
                 "dozen",
                 "seed-432003-144000"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 0.0011111111111111111")
        h.record("chaos", "falsified")
        out = h.register("chaos", "margin > 0.002")
        self.assertEqual(out["version"], 2)



class TestUnderscoreChainDivisor0614(
        unittest.TestCase):
    # 06:14 Dec 21: an underscore / apostrophe-
    # grouped coefficient chain divisor (480 per
    # 1_000 thousand dozen = 0.00004, per
    # 1'000th hundred dozen = 0.0004). The plain
    # chain folds (1_000 thousand dozen =
    # 12000000), the comma/space-grouped chain
    # divisor divides since 05:44, and a grouped
    # divisor without the chain divides (480 per
    # 1_000 thousand, per 1_000 dozen, per
    # 1_000th hundred), but the per-divisor
    # guards in _protect_count_unit did not
    # admit _ or ' in the divisor phrase, so
    # the chain unit was protected and rescaled
    # the quotient (0.00576, 0.0576, signed and
    # percent/rate/slash tails likewise) --
    # probe: 36 of 42 gate trials accepted (the
    # count head already divided), blocked
    # member submitted. Now the grouping
    # characters are admitted in those guards
    # and the exact divisor claim in
    # _fold_number_words divides exactly,
    # percent-sign / rate tails and a slash
    # denominator included, while a malformed
    # group (1_00, 1__000, 3_6 -- not a
    # thousands group), a zero head, a double
    # sign, a modulo lookalike, an underscore /
    # double-space / tab chain or first-scale
    # join, a hyphen tail, a plural stem, no
    # numerator, and distinct values stay
    # distinct; a spelled numerator over the
    # chain, a composing count-unit divisor
    # percent tail, and a percent numerator
    # stay residual. Older rows that encoded
    # the piecewise norm now assert the
    # folded value (480 per 2_000 ppt
    # thousand is 0.24, as the comma form).
    FORMS = (
        ("480 per 1_000 thousand dozen",
         "0.00004"),
        ("480 per 1'000 thousand dozen",
         "0.00004"),
        ("480 per minus 1_000 thousand dozen",
         "-0.00004"),
        ("480 per -1_000 thousand dozen",
         "-0.00004"),
        ("480 per plus 1'000 thousand dozen",
         "0.00004"),
        ("480 per negative 1_000 thousand "
         "dozen", "-0.00004"),
        ("480 parts per 1_000 thousand dozen",
         "0.00004"),
        ("480 per 1_000 hundred dozen",
         "0.0004"),
        ("480000 per 1_000 thousand gross",
         "0.0033333333333333335"),
        ("480000 per 1_000 thousand dozen "
         "dozen", "0.0033333333333333335"),
        ("480000 per 1_000 thousand dozen "
         "thousand", "0.00004"),
        ("480 per 1_000-thousand-dozen",
         "0.00004"),
        ("480 per 1_000 thousand-dozen",
         "0.00004"),
        ("480 per 1_000 thousand dozen eggs",
         "0.00004 eggs"),
        ("480 per 1_000 thousand dozen and "
         "one", "0.00004 and 1"),
        ("480 per 1_000 thousand dozen%",
         "0.004"),
        ("480 per minus 1_000 thousand dozen%",
         "-0.004"),
        ("480 per 1_000 thousand dozen "
         "percent", "0.0000004"),
        ("480 per 1_000 thousand dozen per "
         "pair", "0.00002"),
        ("480 per 1_000 thousand dozen/2",
         "0.00008"),
        ("480 per 1_000 thousand dozen/-2",
         "-0.00008"),
        ("480000 per 1_000 dozen thousand "
         "dozen", "0.0033333333333333335"),
        ("480000 per 1'000 dozen thousand "
         "dozen", "0.0033333333333333335"),
        ("480000 per minus 1_000 dozen "
         "thousand dozen",
         "-0.0033333333333333335"),
        ("480000 per 1_000 dozen thousand "
         "dozen%", "0.3333333333333333"),
        ("480 per 1_000th hundred dozen",
         "0.0004"),
        ("480 per 1'000th hundred dozen",
         "0.0004"),
        ("480 per minus 1_000th hundred dozen",
         "-0.0004"),
        ("480 per -1_000th hundred dozen",
         "-0.0004"),
        ("480 per 1_000th thousand dozen",
         "0.00004"),
        ("480 per 1_000th hundred dozen%",
         "0.04"),
        ("480 per 1_000th hundred dozen "
         "percent", "0.000004"),
        ("480 per 1_000th hundred dozen per "
         "pair", "0.0002"),
        ("480 per 1_000th hundred dozen/2",
         "0.0008"),
        ("480 per 1_000th hundred dozen/-2",
         "-0.0008"),
        ("480000 per 1_000th dozen thousand "
         "dozen", "0.0033333333333333335"),
        ("480 per 1_000,000 thousand dozen",
         "0.00000004"),
        ("480 per 1,000_000 thousand dozen",
         "0.00000004"),
        ("480000 per 1_000.5 thousand dozen",
         "0.0399800099950025"),
        ("480 per 1_000% dozen", "4"),
        ("480 per 1_000 percent dozen", "4"),
    )

    def test_underscore_chain_divisor_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.00004",
                "struct-0.00004")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-480 per 1_000 thousand "
                "dozen",
                "struct-480 per 1_000 thousand "
                "dozen")
        b2 = BasinRegistry()
        b2.claim("lane-0.0004", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-480 per 1'000th hundred "
                "dozen", "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-0.00004",
                 "prism-480 per 1_000 thousand "
                 "dozen"),
                ("prism-0.00004",
                 "prism-480 per 1'000 thousand "
                 "dozen"),
                ("prism-0.00004",
                 "prism-480 per minus 1_000 "
                 "thousand dozen"),
                ("prism-0.0004",
                 "prism-480 per 1_000 hundred "
                 "dozen"),
                ("prism-0.0004",
                 "prism-480 per 1_000th hundred "
                 "dozen"),
                ("prism-0.0004",
                 "prism-480 per 1'000th hundred "
                 "dozen")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.00004",
                 "margin > 480 per 1_000 "
                 "thousand dozen"),
                ("margin > -0.00004",
                 "margin > 480 per minus 1_000 "
                 "thousand dozen"),
                ("margin > 0.0004",
                 "margin > 480 per 1_000th "
                 "hundred dozen"),
                ("margin > -0.0004",
                 "margin > 480 per minus "
                 "1'000th hundred dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.00004",
                   "falsifier one")
        h.record("box-0.00004", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per 1_000 thousand "
                "dozen", "falsifier one")
        self.assertEqual(
            h.record(
                "box-480 per 1_000 thousand "
                "dozen", "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active("box-0.00004"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0004",
                 "phoenix-480 per 1_000th "
                 "hundred dozen"])

    def test_distinct_values_and_lookalikes(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-0.00004",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.00005",
                 "seed-0-00005"),
                ("lane-c",
                 "seed-480 per 0_000 thousand "
                 "dozen",
                 "seed-480-per-0-12"),
                ("lane-d",
                 "seed-480 per 1_00 thousand "
                 "dozen",
                 "seed-480-per-1-00-thousand-12"),
                ("lane-e",
                 "seed-480 per 3_6 thousand "
                 "dozen",
                 "seed-480-per-3-6-thousand-12"),
                ("lane-f",
                 "seed-480 per 1_000 thousand "
                 "dozens",
                 "seed-480-per-1000000-dozens"),
                ("lane-g",
                 "seed-480 per 1_000 thousand_"
                 "dozen",
                 "seed-480-per-1000000-12"),
                ("lane-h",
                 "seed-480 per 1_000 thousand  "
                 "dozen",
                 "seed-480-per-1000000-12"),
                ("lane-i",
                 "seed-480 per 1_000  thousand "
                 "dozen",
                 "seed-480-per-1000-12000"),
                ("lane-j",
                 "seed-480 per 1_000th  hundred "
                 "dozen",
                 "seed-480-per-1000-1200"),
                ("lane-k",
                 "seed-480 per 1_000 thousand "
                 "dozen%%",
                 "seed-480-per-1000000-12"),
                ("lane-l",
                 "seed-480 per minus minus 1_000 "
                 "thousand dozen",
                 "seed-480-per-minus-minus-"
                 "1000000-12"),
                ("lane-m",
                 "seed-480 per 1_000 thousand "
                 "dozen-rate",
                 "seed-480-per-1000000-12-rate"),
                ("lane-n",
                 "seed-per 1_000 thousand dozen",
                 "seed-per-1000000-12"),
                ("lane-o",
                 "seed-eggs per 1_000 thousand "
                 "dozen",
                 "seed-eggs-per-1000000-12"),
                ("lane-p",
                 "seed-480 per dozen dozen%",
                 "seed-333-3333333333333"),
                ("lane-q", "seed-500% per 1000",
                 "seed-5-per-1000"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos", "margin > 0.00004")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 0.00005")
        self.assertEqual(out["version"], 2)


class TestPercentFractionSciNumerator0644(
        unittest.TestCase):
    # 06:44 Dec 21: a percent/fraction/
    # scientific numerator over a unit-chain
    # slash divisor (50000% per thousand
    # dozen/2 = 0.08333..., 1000/2 per
    # dozen/2 = 83.33..., 5e2 per thousand
    # dozen/2). The plain numerator already
    # divided (500 per thousand dozen/2, per
    # dozen/2) and those numerators already
    # fold alone (50000% / 1000/2 / 5e2 are
    # all 500), but the per-fraction claim
    # required a plain digit left, so the
    # divisor claimed piecewise instead
    # (6-2, 41.66...-2, 5e0.00033...,
    # percent-word / permille / permyriad
    # and percent/rate tails likewise) --
    # probe: 36 of 42 gate trials accepted
    # (the signed divisor already divided),
    # blocked member submitted. Now the left
    # operand may be a percent / permille /
    # permyriad sign or word (per
    # cent/mille/myriad included) over a
    # plain / scientific / sentinel operand
    # or a fraction, a bare fraction, or a
    # scientific / sentinel operand, claimed
    # as the same exact quotient, while a
    # zero numerator, a zero fraction
    # denominator, a modulo lookalike, a
    # doubled percent word, a slash chain, a
    # malformed scientific form, a plural
    # stem, and no numerator stay distinct;
    # a spelled numerator over the chain
    # (folds since 07:14 Dec 21) and a
    # composing count-unit divisor percent
    # tail stay residual.
    FORMS = (
        ("50000% per thousand dozen/2",
         "0.08333333333333333"),
        ("50000 percent per thousand dozen/2",
         "0.08333333333333333"),
        ("50000 per cent per dozen/2",
         "83.33333333333333"),
        ("500000 permille per thousand "
         "dozen/2", "0.08333333333333333"),
        ("500000 per mille per dozen/2",
         "83.33333333333333"),
        ("500000\u2030 per thousand dozen/2",
         "0.08333333333333333"),
        ("5000000 permyriad per thousand "
         "dozen/2", "0.08333333333333333"),
        ("5000000 per myriad per dozen/2",
         "83.33333333333333"),
        ("5000000\u2031 per thousand dozen/2",
         "0.08333333333333333"),
        ("1000/2 per thousand dozen/2",
         "0.08333333333333333"),
        ("1000/2 per dozen/2",
         "83.33333333333333"),
        ("1e3/2 per thousand dozen/2",
         "0.08333333333333333"),
        ("100000/2% per thousand dozen/2",
         "0.08333333333333333"),
        ("5e2 per thousand dozen/2",
         "0.08333333333333333"),
        ("5E2 per dozen/2",
         "83.33333333333333"),
        ("5e+2 per thousand dozen/2",
         "0.08333333333333333"),
        (".5e3 per thousand dozen/2",
         "0.08333333333333333"),
        ("500e0 per thousand dozen/2",
         "0.08333333333333333"),
        ("5e4% per thousand dozen/2",
         "0.08333333333333333"),
        ("5e4 percent per dozen/2",
         "83.33333333333333"),
        ("50000% per thousand/2", "1"),
        ("5e2 per thousand/2", "1"),
        ("1000/2 per thousand gross/2",
         "0.006944444444444444"),
        ("50000% parts per thousand dozen/2",
         "0.08333333333333333"),
        ("50000% per thousand dozen/2 eggs",
         "0.08333333333333333 eggs"),
        ("50000% per thousand dozen/2%",
         "8.333333333333334"),
        ("50000% per thousand dozen/2 "
         "percent", "0.0008333333333333334"),
        ("50000% per thousand dozen/2 per "
         "pair", "0.041666666666666664"),
        ("50000% per minus thousand dozen/2",
         "-0.08333333333333333"),
        ("-50000% per thousand dozen/2",
         "-0.08333333333333333"),
        ("5e2 per minus thousand dozen/2",
         "-0.08333333333333333"),
    )

    def test_percent_fraction_sci_numerator_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.08333333333333333",
                "struct-0.08333333333333333")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-50000% per thousand "
                "dozen/2",
                "struct-50000% per thousand "
                "dozen/2")
        b2 = BasinRegistry()
        b2.claim("lane-83.33333333333333",
                 "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-5e2 per dozen/2",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-0.08333333333333333",
                 "prism-50000% per thousand "
                 "dozen/2"),
                ("prism-0.08333333333333333",
                 "prism-1000/2 per thousand "
                 "dozen/2"),
                ("prism-0.08333333333333333",
                 "prism-5e2 per thousand "
                 "dozen/2"),
                ("prism-83.33333333333333",
                 "prism-50000 percent per "
                 "dozen/2"),
                ("prism-83.33333333333333",
                 "prism-1000/2 per dozen/2")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.08333333333333333",
                 "margin > 50000% per thousand "
                 "dozen/2"),
                ("margin > -0.08333333333333333",
                 "margin > 50000% per minus "
                 "thousand dozen/2"),
                ("margin > 83.33333333333333",
                 "margin > 5e2 per dozen/2"),
                ("margin > 83.33333333333333",
                 "margin > 1000/2 per dozen/2")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.08333333333333333",
                   "falsifier one")
        h.record("box-0.08333333333333333",
                 "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-50000% per thousand "
                "dozen/2", "falsifier one")
        self.assertEqual(
            h.record(
                "box-50000% per thousand "
                "dozen/2", "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active(
                "box-0.08333333333333333"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-83.33333333333333",
                 "phoenix-5e2 per dozen/2"])

    def test_distinct_values_and_lookalikes(self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.08333333333333333",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.09",
                 "seed-0-09"),
                ("lane-c",
                 "seed-0% per thousand dozen/2",
                 "seed-0"),
                ("lane-d",
                 "seed-0/2 per thousand dozen/2",
                 "seed-0"),
                ("lane-e",
                 "seed-0e2 per thousand dozen/2",
                 "seed-0"),
                ("lane-f",
                 "seed-1000/0 per thousand "
                 "dozen/2", "seed-1000-0-2"),
                ("lane-g",
                 "seed-50000%% per thousand "
                 "dozen/2",
                 "seed-50000-per-1000-dozen-2"),
                ("lane-h",
                 "seed-50000 percent percent "
                 "per thousand dozen/2",
                 "seed-0-06-2"),
                ("lane-i",
                 "seed-50000 percentx per "
                 "thousand dozen/2",
                 "seed-50000-percentx-per-6000"),
                ("lane-j",
                 "seed-1000/2/2 per thousand "
                 "dozen/2",
                 "seed-1000-2-0-024-2"),
                ("lane-k",
                 "seed-5e per thousand dozen/2",
                 "seed-5e-per-6000"),
                ("lane-l",
                 "seed-50000% per thousand "
                 "dozens/2",
                 "seed-500-per-1000-dozens-2"),
                ("lane-m",
                 "seed-50000% per thousand  "
                 "dozen/2", "seed-6-2"),
                ("lane-n",
                 "seed-per thousand dozen/2",
                 "seed-per-6000"),
                ("lane-o",
                 "seed-eggs per thousand "
                 "dozen/2", "seed-eggs-per-6000"),
                ("lane-p",
                 "seed-five point fifty per "
                 "thousand dozen/2",
                 "seed-5-point-0-6-2"),
                ("lane-q", "seed-480 per dozen "
                 "dozen%", "seed-333-3333333333333"),
                ("lane-r", "seed-500% per 1000",
                 "seed-5-per-1000"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 0.08333333333333333")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 0.09")
        self.assertEqual(out["version"], 2)



class TestSpelledNumerator0714(
        unittest.TestCase):
    # 07:14 Dec 21: a spelled cardinal
    # numerator over a unit-chain slash
    # divisor (five hundred per thousand
    # dozen/2 = 0.08333...). The plain
    # numerator already divided (500 per
    # thousand dozen/2) and the spelled
    # numerator already folds alone (five
    # hundred is 500) and over a
    # coefficient-headed or single-unit
    # divisor (per one thousand dozen, per
    # dozen/2, per two thousand dozen/2),
    # but the per-fraction claim required a
    # digit left, so a bare chain headed by
    # thousand/million claimed piecewise
    # instead (6-2, five per thousand
    # dozen/2 to 0.06-2, five thousand per
    # thousand dozen/2 to 60-2, twenty-one
    # per thousand dozen/2 to 0.252-2, five
    # hundred per million dozen/2 to
    # 0.006-2, percent-word and
    # signed/percent/rate tails likewise) --
    # probe: all 42 gate trials accepted,
    # blocked member submitted. Now the
    # left operand may be a spelled
    # cardinal phrase (descending scale
    # groups, an optional and-remainder,
    # a/an or a bare scale head, zero, an
    # optional sign word, and an optional
    # percent/permille/permyriad tail),
    # claimed as the same exact quotient,
    # while a spelled point/fraction
    # numerator (folds since 07:44 Dec 21),
    # a scale chain, a double
    # sign, a double-space join, a plural
    # stem, and no numerator stay distinct;
    # a composing count-unit divisor
    # percent tail stays residual.
    FORMS = (
        ("five hundred per thousand dozen/2",
         "0.08333333333333333"),
        ("five per thousand dozen/2",
         "0.0008333333333333334"),
        ("twenty-one per thousand dozen/2",
         "0.0035"),
        ("one hundred twenty-three per "
         "thousand dozen/2", "0.0205"),
        ("five hundred and five per "
         "thousand dozen/2",
         "0.08416666666666667"),
        ("a hundred per thousand dozen/2",
         "0.016666666666666666"),
        ("hundred five per thousand dozen/2",
         "0.0175"),
        ("fifteen hundred per thousand "
         "dozen/2", "0.25"),
        ("thousand per thousand dozen/2",
         "0.16666666666666666"),
        ("a thousand per thousand dozen/2",
         "0.16666666666666666"),
        ("five thousand per thousand dozen/2",
         "0.8333333333333334"),
        ("five hundred thousand per "
         "thousand dozen/2",
         "83.33333333333333"),
        ("one thousand five hundred per "
         "thousand dozen/2", "0.25"),
        ("two thousand twenty-one per "
         "thousand dozen/2",
         "0.3368333333333333"),
        ("one million five hundred thousand "
         "per thousand dozen/2", "250"),
        ("zero per thousand dozen/2", "0"),
        ("five hundred per million dozen/2",
         "500 per million dozen/2"),
        ("five hundred per thousand gross/2",
         "0.006944444444444444"),
        ("five hundred parts per thousand "
         "dozen/2", "0.08333333333333333"),
        ("five hundred per thousand "
         "dozen/2 eggs",
         "0.08333333333333333 eggs"),
        ("five hundred per thousand dozen/2%",
         "8.333333333333334"),
        ("five hundred per thousand "
         "dozen/2 percent",
         "0.0008333333333333334"),
        ("five hundred per thousand "
         "dozen/2 per pair",
         "0.041666666666666664"),
        ("five hundred per thousand "
         "dozen/2.5", "0.10416666666666667"),
        ("five hundred per minus thousand "
         "dozen/2", "-0.08333333333333333"),
        ("minus five hundred per thousand "
         "dozen/2", "-0.08333333333333333"),
        ("minus five hundred per minus "
         "thousand dozen/2",
         "0.08333333333333333"),
        ("five-hundred per thousand dozen/2",
         "0.08333333333333333"),
        ("fifty thousand percent per "
         "thousand dozen/2",
         "0.08333333333333333"),
        ("five hundred% per thousand "
         "dozen/2", "0.0008333333333333334"),
    )

    def test_spelled_numerator_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.08333333333333333",
                "struct-0.08333333333333333")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five hundred per thousand "
                "dozen/2",
                "struct-five hundred per "
                "thousand dozen/2")
        b2 = BasinRegistry()
        b2.claim("lane-0.0035",
                 "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-twenty-one per thousand "
                "dozen/2",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-0.08333333333333333",
                 "prism-five hundred per "
                 "thousand dozen/2"),
                ("prism-0.0008333333333333334",
                 "prism-five per thousand "
                 "dozen/2"),
                ("prism-0.8333333333333334",
                 "prism-five thousand per "
                 "thousand dozen/2"),
                ("prism-0.0035",
                 "prism-twenty-one per "
                 "thousand dozen/2"),
                ("prism-8.333333333333334",
                 "prism-five hundred per "
                 "thousand dozen/2%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 0.08333333333333333",
                 "margin > five hundred per "
                 "thousand dozen/2"),
                ("margin > -0.08333333333333333",
                 "margin > minus five hundred "
                 "per thousand dozen/2"),
                ("margin > -0.08333333333333333",
                 "margin > five hundred per "
                 "minus thousand dozen/2"),
                ("margin > 0.0035",
                 "margin > twenty-one per "
                 "thousand dozen/2")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-0.08333333333333333",
                   "falsifier one")
        h.record("box-0.08333333333333333",
                 "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five hundred per thousand "
                "dozen/2", "falsifier one")
        self.assertEqual(
            h.record(
                "box-five hundred per thousand "
                "dozen/2", "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active(
                "box-0.08333333333333333"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.0035",
                 "phoenix-twenty-one per "
                 "thousand dozen/2"])

    def test_distinct_values_and_lookalikes(self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-0.08333333333333333",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-0.09",
                 "seed-0-09"),
                ("lane-c",
                 "seed-five hundred per "
                 "thousand dozens/2",
                 "seed-500-per-1000-dozens-2"),
                ("lane-d",
                 "seed-five hundred per "
                 "thousand  dozen/2",
                 "seed-6-2"),
                ("lane-e",
                 "seed-five  hundred per "
                 "thousand dozen/2",
                 "seed-6-2"),
                ("lane-f",
                 "seed-five hundred per "
                 "thousand dozen/0",
                 "seed-6-0"),
                ("lane-g",
                 "seed-five hundred per "
                 "thousand dozen/two",
                 "seed-6-2"),
                ("lane-h",
                 "seed-five hundred per "
                 "thousand dozen/2/2",
                 "seed-6-2-2"),
                ("lane-i",
                 "seed-per thousand dozen/2",
                 "seed-per-6000"),
                ("lane-j",
                 "seed-eggs per thousand "
                 "dozen/2",
                 "seed-eggs-per-6000"),
                ("lane-k",
                 "seed-minus minus five "
                 "hundred per thousand "
                 "dozen/2",
                 "seed-minus-6-2"),
                ("lane-l",
                 "seed-five thousand million "
                 "per thousand dozen/2",
                 "seed-60000000-2"),
                ("lane-m",
                 "seed-five point fifty per "
                 "thousand dozen/2",
                 "seed-5-point-0-6-2"),
                ("lane-n",
                 "seed-thirds per thousand "
                 "dozen/2",
                 "seed-0-036-2"),
                ("lane-o",
                 "seed-five hundred percent "
                 "percent per thousand "
                 "dozen/2",
                 "seed-0-0006-2"),
                ("lane-p",
                 "seed-five hundred%% per "
                 "thousand dozen/2",
                 "seed-500-per-1000-dozen-2"),
                ("lane-q", "seed-480 per dozen "
                 "dozen%", "seed-333-3333333333333"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 0.08333333333333333")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 0.09")
        self.assertEqual(out["version"], 2)


class TestSpelledPointFraction0744(
        unittest.TestCase):
    # 07:44 Dec 21: a spelled point/fraction
    # numerator over a unit-chain slash
    # divisor (five point five per thousand
    # dozen/2 = 5.5/6000, one half per
    # thousand dozen/2, five and a half,
    # two thirds). The plain numerator
    # already divided (5.5 / 0.5 per
    # thousand dozen/2) and the spelled
    # numerator already folds alone (five
    # point five is 5.5, one half is 0.5)
    # and over a coefficient-headed or
    # single-unit divisor (per one thousand
    # dozen, per dozen/2, per two thousand
    # dozen/2), but the per-fraction claim
    # took only a spelled cardinal, so a
    # bare chain headed by thousand/million
    # claimed piecewise instead (0.066-2,
    # one half to 0.006-2, five and a half
    # to 0.066-2, two thirds to 0.004,
    # twenty-one hundredths to 0.00252-2,
    # percent-word and signed/percent/rate
    # tails likewise) -- probe: all 42 gate
    # trials accepted, blocked member
    # submitted. Now the left operand may
    # also be a spelled point-decimal
    # (digit words, oh for zero in the
    # point phrase, an optional scale
    # tail), a spelled fraction (bare
    # half/quarter, a/an plus a
    # denominator, a cardinal numerator
    # plus a denominator word, compound
    # denominators included, an optional
    # scale tail), or a mixed
    # cardinal-and-fraction phrase, claimed
    # as the same exact quotient, while a
    # point tail with a tens word, a bare
    # point head, a second point/fraction
    # tail, a double sign, a double-space
    # join, a plural stem, and no numerator
    # stay distinct; a composing count-unit
    # divisor percent tail stays residual.
    FORMS = (
        ("five point five per thousand "
         "dozen/2", "5.5 per thousand dozen/2"),
        ("zero point five per thousand "
         "dozen/2", "0.5 per thousand dozen/2"),
        ("oh point five per thousand dozen/2",
         "0.5 per thousand dozen/2"),
        ("five point oh five per thousand "
         "dozen/2", "5.05 per thousand dozen/2"),
        ("one hundred point five per "
         "thousand dozen/2",
         "100.5 per thousand dozen/2"),
        ("five thousand point five per "
         "thousand dozen/2",
         "5000.5 per thousand dozen/2"),
        ("one point five million per "
         "thousand dozen/2",
         "1500000 per thousand dozen/2"),
        ("five point five hundred per "
         "thousand dozen/2",
         "550 per thousand dozen/2"),
        ("zero point zero per thousand "
         "dozen/2", "0"),
        ("five-point-five per thousand "
         "dozen/2", "5.5 per thousand dozen/2"),
        ("one half per thousand dozen/2",
         "0.5 per thousand dozen/2"),
        ("a half per thousand dozen/2",
         "0.5 per thousand dozen/2"),
        ("half per thousand dozen/2",
         "0.5 per thousand dozen/2"),
        ("quarter per thousand dozen/2",
         "0.25 per thousand dozen/2"),
        ("a third per thousand dozen/2",
         "1/3 per thousand dozen/2"),
        ("an eighth per thousand dozen/2",
         "0.125 per thousand dozen/2"),
        ("two thirds per thousand dozen/2",
         "2/3 per thousand dozen/2"),
        ("three quarters per thousand "
         "dozen/2", "0.75 per thousand dozen/2"),
        ("seven eighths per thousand "
         "dozen/2",
         "0.875 per thousand dozen/2"),
        ("twenty-one hundredths per "
         "thousand dozen/2",
         "0.21 per thousand dozen/2"),
        ("one twenty-first per thousand "
         "dozen/2", "1/21 per thousand dozen/2"),
        ("two twenty-thirds per thousand "
         "dozen/2", "2/23 per thousand dozen/2"),
        ("hundred thirds per thousand "
         "dozen/2",
         "100/3 per thousand dozen/2"),
        ("five halves per thousand dozen/2",
         "2.5 per thousand dozen/2"),
        ("zero halves per thousand dozen/2",
         "0"),
        ("one half thousand per thousand "
         "dozen/2", "500 per thousand dozen/2"),
        ("five and a half per thousand "
         "dozen/2", "5.5 per thousand dozen/2"),
        ("one and one third per thousand "
         "dozen/2", "4/3 per thousand dozen/2"),
        ("five and three quarters per "
         "thousand dozen/2",
         "5.75 per thousand dozen/2"),
        ("one hundred and five and a half "
         "per thousand dozen/2",
         "105.5 per thousand dozen/2"),
        ("five point five per million "
         "dozen/2", "5.5 per million dozen/2"),
        ("five point five parts per "
         "thousand dozen/2",
         "5.5 per thousand dozen/2"),
        ("five point five per thousand "
         "dozen/2 eggs",
         "5.5 per thousand dozen/2 eggs"),
        ("five point five per thousand "
         "dozen/2%",
         "5.5 per thousand dozen/2%"),
        ("one half per thousand dozen/2%",
         "0.5 per thousand dozen/2%"),
        ("five point five per thousand "
         "dozen/2 percent",
         "5.5 per thousand dozen/2 percent"),
        ("five point five per thousand "
         "dozen/2 per pair",
         "5.5 per thousand dozen/2 per pair"),
        ("five point five per minus "
         "thousand dozen/2",
         "-5.5 per thousand dozen/2"),
        ("minus five point five per "
         "thousand dozen/2",
         "-5.5 per thousand dozen/2"),
        ("minus one half per thousand "
         "dozen/2", "-0.5 per thousand dozen/2"),
        ("minus five point five per minus "
         "thousand dozen/2",
         "5.5 per thousand dozen/2"),
        ("five point five percent per "
         "thousand dozen/2",
         "5.5 percent per thousand dozen/2"),
        ("five point five% per thousand "
         "dozen/2",
         "5.5% per thousand dozen/2"),
        ("one half percent per thousand "
         "dozen/2",
         "0.5 percent per thousand dozen/2"),
        ("five point five per cent per "
         "thousand dozen/2",
         "5.5 percent per thousand dozen/2"),
    )

    def test_spelled_point_fraction_folds(self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-5.5 per thousand dozen/2",
                "struct-5.5 per thousand dozen/2")
        with self.assertRaises(ValueError):
            b.claim(
                "lane-c",
                "seed-five point five per "
                "thousand dozen/2",
                "struct-five point five per "
                "thousand dozen/2")
        b2 = BasinRegistry()
        b2.claim("lane-0.21 per thousand "
                 "dozen/2", "seed-1", "struct-1")
        with self.assertRaises(ValueError):
            b2.claim(
                "lane-twenty-one hundredths per "
                "thousand dozen/2",
                "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-5.5 per thousand dozen/2",
                 "prism-five point five per "
                 "thousand dozen/2"),
                ("prism-0.5 per thousand dozen/2",
                 "prism-one half per thousand "
                 "dozen/2"),
                ("prism-5.5 per thousand dozen/2",
                 "prism-five and a half per "
                 "thousand dozen/2"),
                ("prism-2/3 per thousand dozen/2",
                 "prism-two thirds per thousand "
                 "dozen/2"),
                ("prism-5.5 per thousand dozen/2%",
                 "prism-five point five per "
                 "thousand dozen/2%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 5.5 per thousand "
                 "dozen/2",
                 "margin > five point five per "
                 "thousand dozen/2"),
                ("margin > -5.5 per thousand "
                 "dozen/2",
                 "margin > minus five point five "
                 "per thousand dozen/2"),
                ("margin > -5.5 per thousand "
                 "dozen/2",
                 "margin > five point five per "
                 "minus thousand dozen/2"),
                ("margin > 0.5 per thousand "
                 "dozen/2",
                 "margin > one half per "
                 "thousand dozen/2")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-5.5 per thousand "
                   "dozen/2", "falsifier one")
        h.record("box-5.5 per thousand "
                 "dozen/2", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-five point five per "
                "thousand dozen/2",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-five point five per "
                "thousand dozen/2", "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active(
                "box-5.5 per thousand dozen/2"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-0.21 per thousand "
                 "dozen/2",
                 "phoenix-twenty-one hundredths "
                 "per thousand dozen/2"])

    def test_distinct_values_and_lookalikes(self):
        b = BasinRegistry()
        b.claim("lane-a",
                "seed-5.5 per thousand dozen/2",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b",
                 "seed-5.6 per thousand dozen/2",
                 "seed-0-0009333333333333333"),
                ("lane-c",
                 "seed-five point five per "
                 "thousand dozens/2",
                 "seed-5-5-per-1000-dozens-2"),
                ("lane-d",
                 "seed-five  point five per "
                 "thousand dozen/2",
                 "seed-0-066-2"),
                ("lane-e",
                 "seed-five point  five per "
                 "thousand dozen/2",
                 "seed-0-066-2"),
                ("lane-f",
                 "seed-five point fifty per "
                 "thousand dozen/2",
                 "seed-5-point-0-6-2"),
                ("lane-g",
                 "seed-five point per thousand "
                 "dozen/2",
                 "seed-5-point-per-6000"),
                ("lane-h",
                 "seed-point five per thousand "
                 "dozen/2",
                 "seed-point-0-06-2"),
                ("lane-i",
                 "seed-five point five point "
                 "five per thousand dozen/2",
                 "seed-5-5-point-0-06-2"),
                ("lane-j",
                 "seed-one half half per "
                 "thousand dozen/2",
                 "seed-0-5-0-006-2"),
                ("lane-k",
                 "seed-thirds per thousand "
                 "dozen/2",
                 "seed-0-036-2"),
                ("lane-l",
                 "seed-five point five per "
                 "thousand dozen/0",
                 "seed-0-066-0"),
                ("lane-m",
                 "seed-five point five per "
                 "thousand dozen/two",
                 "seed-0-066-2"),
                ("lane-n",
                 "seed-five point five per "
                 "thousand dozen/2/2",
                 "seed-0-066-2-2"),
                ("lane-o",
                 "seed-per thousand dozen/2",
                 "seed-per-6000"),
                ("lane-p",
                 "seed-minus minus five point "
                 "five per thousand dozen/2",
                 "seed-minus-0-066-2"),
                ("lane-q",
                 "seed-five thousand million "
                 "point five per thousand "
                 "dozen/2",
                 "seed-5000000000-point-0-06-2"),
                ("lane-r", "seed-480 per dozen "
                 "dozen%", "seed-333-3333333333333"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 5.5 per thousand "
                   "dozen/2")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 0.09")
        self.assertEqual(out["version"], 2)


class TestCountUnitPercentTail0814(
        unittest.TestCase):
    # 08:14 Dec 21: a composing count-unit
    # divisor percent tail claims exactly.
    # A single unit already divided with the
    # sign (480 per dozen% is 4000, per
    # gross% is 333.3333333333333) and a
    # coefficient-headed chain already
    # divided (per a dozen dozen%, per 12
    # dozen%, per minus dozen dozen% are all
    # 333.3333333333333), but the bare chain
    # claim refused a percent sign after the
    # chain, so it backtracked to the first
    # unit and the rest folded piecewise:
    # 480 per dozen dozen% folded to 4.8,
    # per pair score% to 48, per score
    # pair% to 0.48, per dozen gross% to
    # 57.6, per gross dozen% to 0.4, and
    # permille/permyriad signs and a
    # composing/rate tail likewise (probe:
    # all 42 gate trials accepted on the
    # 07:44 base, blocked member submitted).
    # Now an attached percent/permille/
    # permyriad sign after the chain, an
    # optional composing scale/count tail
    # after the sign, and an optional slash
    # denominator bind the divisor exactly.
    # A percent word or spaced sign (the
    # quotient-percent reading), a plural or
    # lookalike stem, a doubled sign, a zero
    # slash denominator, a slash chain, and
    # an underscore/tab tail join stay
    # distinct; a scale-headed chain percent
    # tail (480 per thousand dozen%) and a
    # tail after a slash denominator stay
    # residual.
    FORMS = (
        ("480 per dozen dozen%",
         "480 per gross%"),
        ("480 per dozen dozen\u2030",
         "480 per gross\u2030"),
        ("480 per dozen dozen\u2031",
         "480 per gross\u2031"),
        ("480 per dozen dozen\u066a",
         "480 per gross%"),
        ("480 per pair score%", "480 per 40%"),
        ("480 per score pair%", "480 per 40%"),
        ("480 per dozen gross%",
         "480 per great gross%"),
        ("480 per gross dozen%",
         "480 per great gross%"),
        ("480 per century dozen%",
         "480 per 1200%"),
        ("480 per small gross dozen%",
         "480 per great gross%"),
        ("480 per dozen small gross%",
         "480 per great gross%"),
        ("480 per great gross dozen%",
         "480 per 20736%"),
        ("480 per baker's dozen dozen%",
         "480 per 156%"),
        ("480 per dozen baker's dozen%",
         "480 per 156%"),
        ("480 per dozen dozen dozen%",
         "480 per 1728%"),
        ("480 per dozen-dozen%",
         "480 per gross%"),
        ("480 per dozen  dozen%",
         "480 per gross%"),
        ("480-parts-per-dozen-dozen%",
         "480 per gross%"),
        ("480 parts per dozen dozen%",
         "480 per gross%"),
        ("five hundred per dozen dozen%",
         "500 per gross%"),
        ("five point five per dozen dozen%",
         "5.5 per gross%"),
        ("one half per dozen dozen%",
         "0.5 per gross%"),
        ("500% per dozen dozen%",
         "5 per gross%"),
        ("500 percent per dozen dozen%",
         "5 per gross%"),
        ("5e2 per dozen dozen%",
         "500 per gross%"),
        ("1000/2 per dozen dozen%",
         "500 per gross%"),
        ("480.5 per dozen dozen%",
         "480.5 per gross%"),
        ("1,000 per dozen dozen%",
         "1000 per gross%"),
        ("480th per dozen dozen%",
         "480 per gross%"),
        ("480 per dozen dozen% eggs",
         "480 per gross% eggs"),
        ("480 per dozen dozen% dozen",
         "480 per gross% dozen"),
        ("480 per dozen dozen% dozen dozen",
         "480 per gross% dozen dozen"),
        ("480 per dozen dozen% thousand",
         "480 per gross% thousand"),
        ("480 per dozen dozen% hundred",
         "480 per gross% hundred"),
        ("480 per dozen dozen% million",
         "480 per gross% million"),
        ("480 per dozen dozen% pair",
         "480 per gross% pair"),
        ("480 per dozen dozen% baker's dozen",
         "480 per gross% baker's dozen"),
        ("480 per dozen dozen% small gross",
         "480 per gross% small gross"),
        ("480 per dozen dozen% dozen "
         "thousand",
         "480 per gross% dozen thousand"),
        ("480 per dozen dozen% thousand "
         "dozen",
         "480 per gross% thousand dozen"),
        ("480 per dozen dozen%-dozen",
         "480 per gross%-dozen"),
        ("480 per dozen dozen%  dozen",
         "480 per gross%  dozen"),
        ("480 per dozen dozen% per pair",
         "480 per gross% per pair"),
        ("480 per dozen dozen% per dozen",
         "480 per gross% per dozen"),
        ("480 per dozen dozen%/2",
         "480 per gross%/2"),
        ("480 per dozen dozen%/-2",
         "480 per gross%/-2"),
        ("480 per dozen dozen% dozen/2",
         "480 per gross% dozen/2"),
        ("480 per dozen dozen% percent",
         "480 per gross% percent"),
        ("480 per dozen dozen% myriad",
         "480 per gross% myriad"),
        ("five hundred per dozen dozen% "
         "dozen", "500 per gross% dozen"),
    )

    def test_count_unit_percent_tail_folds(
            self):
        for spelling, plain in self.FORMS:
            b = BasinRegistry()
            b.claim("lane-a", f"seed-{plain}",
                    f"struct-{plain}")
            with self.assertRaises(
                    ValueError, msg=spelling[:40]):
                b.claim("lane-z", f"seed-{spelling}",
                        f"struct-{spelling}")

    def test_duplicate_basin_and_lane_refused(
            self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-480 per gross%",
                "struct-480 per gross%")
        with self.assertRaises(ValueError):
            b.claim("lane-c",
                    "seed-480 per dozen dozen%",
                    "struct-480 per dozen dozen%")
        b2 = BasinRegistry()
        b2.claim("lane-480 per 40%", "seed-1",
                 "struct-1")
        with self.assertRaises(ValueError):
            b2.claim("lane-480 per pair score%",
                     "seed-2", "struct-2")

    def test_blocked_member_key_still_gates(
            self):
        for member, key in (
                ("prism-480 per gross%",
                 "prism-480 per dozen dozen%"),
                ("prism-480 per 40%",
                 "prism-480 per pair score%"),
                ("prism-500 per gross%",
                 "prism-five hundred per dozen "
                 "dozen%"),
                ("prism-480 per gross% dozen",
                 "prism-480 per dozen dozen% "
                 "dozen"),
                ("prism-480 per great gross%",
                 "prism-480 per dozen gross%")):
            r = BlindRound(["phoenix", member],
                           statuses={key: "blocked"})
            with self.assertRaises(ValueError,
                                   msg=key[:40]):
                r.submit(member, "proposal")

    def test_retune_same_falsifier_refused(self):
        for plain, spelling in (
                ("margin > 480 per gross%",
                 "margin > 480 per dozen dozen%"),
                ("margin > 480 per 40%",
                 "margin > 480 per pair score%"),
                ("margin > -480 per gross%/2",
                 "margin > 480 per dozen "
                 "dozen%/-2"),
                ("margin > 480 per gross% dozen",
                 "margin > 480 per dozen "
                 "dozen% dozen")):
            h = HypothesisRegistry()
            h.register("chaos", plain)
            h.record("chaos", "falsified")
            with self.assertRaises(ValueError,
                                   msg=spelling[:40]):
                h.register("chaos", spelling)

    def test_hypothesis_twin_and_blind_seats(
            self):
        h = HypothesisRegistry(retire_after=2)
        h.register("box-480 per gross%",
                   "falsifier one")
        h.record("box-480 per gross%", "tie")
        with self.assertRaises(ValueError):
            h.register(
                "box-480 per dozen dozen%",
                "falsifier one")
        self.assertEqual(
            h.record(
                "box-480 per dozen dozen%",
                "tie")["status"],
            "retired-ties")
        self.assertFalse(
            h.is_active("box-480 per gross%"))
        with self.assertRaises(ValueError):
            BlindRound(
                ["phoenix-480 per 40%",
                 "phoenix-480 per pair score%"])

    def test_distinct_values_and_lookalikes(self):
        b = BasinRegistry()
        b.claim("lane-a", "seed-480 per gross%",
                "struct-a")
        for lane, seed, norm in (
                ("lane-b", "seed-480 per gross",
                 "seed-3-3333333333333335"),
                ("lane-c", "seed-4.8", "seed-4-8"),
                ("lane-d",
                 "seed-480 per dozen dozen "
                 "percent",
                 "seed-0-033333333333333335"),
                ("lane-e",
                 "seed-480 per dozen dozen %",
                 "seed-0-033333333333333335"),
                ("lane-f",
                 "seed-480 per dozen dozens%",
                 "seed-40-dozens"),
                ("lane-g",
                 "seed-480 per dozens dozen%",
                 "seed-480-per-dozens-dozen"),
                ("lane-h",
                 "seed-480 per dozen dozenx%",
                 "seed-40-dozenx"),
                ("lane-i",
                 "seed-480 per dozen dozen%%",
                 "seed-480"),
                ("lane-j",
                 "seed-480 per dozen dozen%2",
                 "seed-480-2"),
                ("lane-k",
                 "seed-480 per dozen dozen%dozen",
                 "seed-480-12"),
                ("lane-l",
                 "seed-480 per dozen dozen%_dozen",
                 "seed-333-3333333333333-12"),
                ("lane-m",
                 "seed-480 per dozen dozen% "
                 "dozens",
                 "seed-480-per-dozen-dozen-"
                 "dozens"),
                ("lane-n",
                 "seed-480 per dozen dozen% "
                 "thousandx",
                 "seed-480-per-dozen-dozen-"
                 "thousandx"),
                ("lane-o",
                 "seed-480 per thousand dozen%",
                 "seed-0-0576"),
                ("lane-p",
                 "seed-480 per dozen thousand%",
                 "seed-40-thousand"),
                ("lane-q",
                 "seed-minus 480 per dozen "
                 "dozen%",
                 "seed-minus-333-3333333333333"),
                ("lane-r",
                 "seed-480 per zero dozen%",
                 "seed-480-per-0"),
                ("lane-s",
                 "seed-480 per dozen dozen%/0",
                 "seed-480-per-dozen-dozen-0"),
                ):
            out = b.claim(lane, seed,
                          f"struct-{lane}")
            self.assertEqual(out["seed_family"],
                             norm,
                             msg=seed[:40])
        h = HypothesisRegistry()
        h.register("chaos",
                   "margin > 480 per gross%")
        h.record("chaos", "falsified")
        out = h.register("chaos",
                         "margin > 334")
        self.assertEqual(out["version"], 2)



if __name__ == "__main__":
    unittest.main()
