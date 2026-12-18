import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lane_ledger import LaneOutcomeLedger

F = "ties 4 cycles without margin gain"


def ledger_with(outcomes, **kw):
    led = LaneOutcomeLedger(**kw)
    for cycle, outcome in enumerate(outcomes):
        led.record(cycle, "anti-tie", "weaver", outcome, F, evals=100)
    return led


class TestRecording(unittest.TestCase):
    def test_hash_chain_links_and_verifies(self):
        led = ledger_with(["tie", "held", "improved"])
        entries = led.entries()
        self.assertEqual(entries[0]["prev_hash"], "genesis")
        self.assertEqual(entries[1]["prev_hash"], entries[0]["entry_hash"])
        self.assertTrue(led.verify_chain())

    def test_tampered_entry_breaks_chain(self):
        led = ledger_with(["tie", "tie"])
        led._entries[0]["outcome"] = "improved"  # quiet history rewrite
        self.assertFalse(led.verify_chain())

    def test_duplicate_lane_in_cycle_refused(self):
        led = ledger_with(["tie"])
        with self.assertRaises(ValueError):
            led.record(0, "Anti_Tie", "dream", "tie", F)
        led.record(1, "anti-tie", "dream", "tie", F)  # next cycle fine

    def test_duplicate_basin_in_cycle_refused_across_spellings(self):
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "a", "tie", F,
                   seed_family="Seed_A", structure="Stem 12")
        with self.assertRaises(ValueError):
            led.record(0, "basin-escape", "b", "tie", F,
                       seed_family="seed-a", structure="stem_12")
        led.record(1, "basin-escape", "b", "tie", F,
                   seed_family="seed-a", structure="stem_12")  # later cycle ok

    def test_fail_closed_inputs(self):
        led = LaneOutcomeLedger()
        for args in [(-1, "l", "h", "tie", F), (0, "l", "h", "won", F),
                     (0, "l", "h", "tie", "  "), (True, "l", "h", "tie", F),
                     (0, " ", "h", "tie", F)]:
            with self.assertRaises(ValueError):
                led.record(*args)
        with self.assertRaises(ValueError):
            led.record(0, "l", "h", "tie", F, evals=-5)
        with self.assertRaises(ValueError):
            led.record(0, "l", "h", "tie", F, evals=True)
        with self.assertRaises(ValueError):
            led.record(0, "l", "h", "tie", F, seed_family="s1")
        with self.assertRaises(ValueError):
            LaneOutcomeLedger(retire_after=0)
        with self.assertRaises(ValueError):
            LaneOutcomeLedger(max_age_cycles=True)


class TestRetireLogic(unittest.TestCase):
    def test_retire_after_four_ties(self):
        self.assertFalse(ledger_with(["tie"] * 3).retire_due("weaver")[0])
        due, reason = ledger_with(["tie", "held", "tie", "held"]).retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("tie/held", reason)

    def test_falsified_retires_immediately(self):
        due, reason = ledger_with(["improved", "falsified"]).retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("falsified", reason)

    def test_falsifier_age_retires_without_improvement(self):
        # Alternating tie/improved never builds a tie streak, but the
        # improvement resets the age clock -- so use held-free pattern
        # with improvements too old: age counts from last improvement.
        led = LaneOutcomeLedger(retire_after=99, max_age_cycles=3)
        led.record(0, "l", "h", "improved", F)
        for cycle in (1, 2):
            led.record(cycle, "l", "h", "tie", F)
        self.assertFalse(led.retire_due("h")[0])
        led.record(3, "l", "h", "tie", F)
        due, reason = led.retire_due("h")
        self.assertTrue(due)
        self.assertIn("falsifier age", reason)

    def test_improvement_resets_age_and_streak(self):
        led = ledger_with(["tie", "tie", "tie", "improved", "tie"])
        state = led.hypothesis_state("weaver")
        self.assertEqual(state["tie_streak"], 1)
        self.assertEqual(state["age_cycles"], 1)
        self.assertFalse(led.retire_due("weaver")[0])

    def test_unknown_hypothesis_not_due(self):
        led = LaneOutcomeLedger()
        self.assertIsNone(led.hypothesis_state("ghost"))
        self.assertEqual(led.retire_due("ghost"), (False, "never recorded"))

    def test_summary_gates_closed(self):
        summary = ledger_with(["tie"] * 4).summary()
        self.assertTrue(summary["chain_valid"])
        self.assertFalse(summary["ray_gate"])
        self.assertFalse(summary["submit"])
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])



class TestIntegrityHardening0514(unittest.TestCase):
    """Probe-demonstrated bypasses of the 04:44 ledger, now refused."""

    def test_backdated_improved_cannot_unretire(self):
        led = LaneOutcomeLedger()
        for cycle in range(5, 9):
            led.record(cycle, "lane-a", "hyp", "tie", F)
        self.assertTrue(led.retire_due("hyp")[0])
        with self.assertRaises(ValueError):
            led.record(0, "lane-b", "hyp", "improved", F)
        self.assertTrue(led.retire_due("hyp")[0])
        self.assertTrue(led.verify_chain())
        # Same cycle as latest is still allowed (multi-lane cycle).
        led.record(8, "lane-b", "hyp", "tie", F)

    def test_returned_basin_is_a_copy(self):
        led = LaneOutcomeLedger()
        entry = led.record(1, "a", "h", "tie", F,
                           seed_family="fam", structure="s1")
        entry["basin"][0] = "tampered"
        led.entries()[0]["basin"][0] = "tampered-again"
        self.assertEqual(led.entries()[0]["basin"], ["fam", "s1"])
        self.assertTrue(led.verify_chain())
        with self.assertRaises(ValueError):  # duplicate still refused
            led.record(1, "b", "h2", "tie", F,
                       seed_family="fam", structure="s1")

    def test_record_refuses_tampered_chain(self):
        led = ledger_with(["tie", "tie"])
        led._entries[0]["outcome"] = "improved"
        self.assertFalse(led.verify_chain())
        with self.assertRaises(ValueError):
            led.record(2, "anti-tie", "weaver", "tie", F)

    def test_checkpoint_detects_tail_truncation(self):
        led = ledger_with(["tie", "tie", "tie"])
        pin = led.checkpoint()
        self.assertTrue(led.verify_checkpoint(pin))
        led._entries.pop()  # bare chain still verifies as a prefix...
        self.assertTrue(led.verify_chain())
        self.assertFalse(led.verify_checkpoint(pin))  # ...pin catches it
        for bad in (None, {}, {"entries": True, "head_hash": "x"},
                    {"entries": -1, "head_hash": "x"},
                    {"entries": 2, "head_hash": ""},
                    {"entries": "2", "head_hash": "x"}):
            self.assertFalse(led.verify_checkpoint(bad))

    def test_tie_streak_counts_cycles_not_entries(self):
        led = LaneOutcomeLedger()
        for lane in ("a", "b", "c", "d"):  # 4 lanes, ONE cycle
            led.record(1, lane, "h", "tie", F)
        self.assertEqual(led.hypothesis_state("h")["tie_streak"], 1)
        self.assertFalse(led.retire_due("h")[0])
        for cycle in (2, 3, 4):  # now 4 distinct tied cycles
            led.record(cycle, "a", "h", "held", F)
        self.assertEqual(led.hypothesis_state("h")["tie_streak"], 4)
        self.assertTrue(led.retire_due("h")[0])

    def test_mixed_cycle_breaks_streak(self):
        led = LaneOutcomeLedger()
        for cycle in (1, 2, 3):
            led.record(cycle, "a", "h", "tie", F)
        led.record(4, "a", "h", "tie", F)
        led.record(4, "b", "h", "improved", F)
        self.assertEqual(led.hypothesis_state("h")["tie_streak"], 0)
        self.assertFalse(led.retire_due("h")[0])

    def test_summary_carries_checkpoint(self):
        led = ledger_with(["tie"])
        self.assertEqual(led.summary()["checkpoint"], led.checkpoint())


class TestIdentityHardening0544(unittest.TestCase):
    """Respelling must not mint a fresh lane/hypothesis/basin identity."""

    def test_duplicate_basin_refused_across_spelling_variants(self):
        variants = [("seed.a", "stem.12"), ("seed/a", "stem/12"),
                    ("ｓeed-a", "ｓtem-12"),
                    ("seed\u200b-a", "stem\u200b-12"),
                    ("séed-a", "stém-12"), ("SEED--A", "stem  12")]
        for fam, struct in variants:
            led = LaneOutcomeLedger()
            led.record(0, "seeds", "a", "tie", F,
                       seed_family="seed-a", structure="stem-12")
            with self.assertRaises(ValueError, msg=f"{fam!r}/{struct!r}"):
                led.record(0, "basin-escape", "b", "tie", F,
                           seed_family=fam, structure=struct)
            # Same basin next cycle still fine (rule is per-cycle).
            led.record(1, "basin-escape", "b", "tie", F,
                       seed_family=fam, structure=struct)

    def test_respelling_cannot_reset_retire_streak(self):
        led = ledger_with(["tie"] * 4)
        self.assertTrue(led.retire_due("weaver")[0])
        for variant in ("wéaver", "ｗeaver", "weaver\u200b",
                        "weaver.", "WEAVER"):
            self.assertTrue(led.retire_due(variant)[0], variant)
            self.assertEqual(
                led.hypothesis_state(variant)["hypothesis"], "weaver")

    def test_duplicate_lane_refused_across_variants(self):
        led = LaneOutcomeLedger()
        led.record(0, "anti-tie", "h", "tie", F)
        for variant in ("anti.tie", "anti/tie", "ànti-tie",
                        "anti\u200b-tie"):
            with self.assertRaises(ValueError, msg=variant):
                led.record(0, variant, "h2", "tie", F)

    def test_no_alphanumeric_content_refused(self):
        led = LaneOutcomeLedger()
        for bad in ("...", "\u200b\u200b", "---", "///"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                led.record(0, bad, "h", "tie", F)
            with self.assertRaises(ValueError, msg=repr(bad)):
                led.record(0, "lane", bad, "tie", F)

    def test_distinct_identities_stay_distinct(self):
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "weaver", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        # Different basin + different lane + different hypothesis: fine.
        led.record(0, "locks", "dream", "tie", F,
                   seed_family="seed-b", structure="stem-12")
        self.assertFalse(led.retire_due("dream")[0])
        self.assertTrue(led.verify_chain())


class TestHomoglyphHardening0614(unittest.TestCase):
    """Cross-script lookalikes must not mint a fresh identity either.

    Escapes on purpose: Cyrillic/Greek glyphs below render identically
    to the Latin letters they respell.
    """

    def test_homoglyph_respelling_cannot_reset_retire_streak(self):
        led = ledger_with(["tie"] * 4)
        self.assertTrue(led.retire_due("weaver")[0])
        for variant in ("w\u0435aver",        # Cyrillic e
                        "w\u03b5aver",        # Greek epsilon
                        "WE\u0410VER",        # Cyrillic capital A
                        "we\u04d3ver"):       # Cyrillic a with diaeresis
            self.assertTrue(led.retire_due(variant)[0], repr(variant))
            self.assertEqual(
                led.hypothesis_state(variant)["hypothesis"], "weaver")

    def test_duplicate_basin_refused_across_homoglyphs(self):
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "a", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        for fam, struct in (("seed-\u0430", "stem-12"),   # Cyrillic a
                            ("seed-a", "st\u0435m-12"),   # Cyrillic e
                            ("seed-\u03b1", "stem-12")):  # Greek alpha
            with self.assertRaises(ValueError, msg=f"{fam!r}/{struct!r}"):
                led.record(0, "basin-escape", "b", "tie", F,
                           seed_family=fam, structure=struct)
        # Same basin next cycle still fine (rule is per-cycle).
        led.record(1, "basin-escape", "b", "tie", F,
                   seed_family="seed-\u0430", structure="stem-12")

    def test_duplicate_lane_refused_across_homoglyphs(self):
        led = LaneOutcomeLedger()
        led.record(0, "locks", "h", "tie", F)
        for variant in ("l\u043ecks",    # Cyrillic o
                        "l\u03bfcks",    # Greek omicron
                        "l\u03cccks",    # Greek omicron with tonos
                        "\u029focks"):   # small-capital L
            with self.assertRaises(ValueError, msg=repr(variant)):
                led.record(0, variant, "h2", "tie", F)

    def test_dotless_i_is_same_identity(self):
        led = LaneOutcomeLedger()
        led.record(0, "anti-tie", "h", "tie", F)
        with self.assertRaises(ValueError):
            led.record(0, "ant\u0131-tie", "h2", "tie", F)  # dotless i

    def test_non_lookalike_non_latin_stays_distinct(self):
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "weaver", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        # Japanese basin and Cyrillic-zhe hypothesis are genuinely
        # different identities, not respellings: accepted, not merged.
        led.record(0, "\u7a2e\u5b50", "\u0436\u0444\u0434", "tie", F,
                   seed_family="\u7a2e\u5b50", structure="stem-12")
        self.assertIsNotNone(led.hypothesis_state("\u0436\u0444\u0434"))
        self.assertIsNone(led.hypothesis_state("weaver-2"))
        self.assertTrue(led.verify_chain())

    def test_digit_lookalikes_stay_distinct(self):
        # 0/O and 1/l are legitimate distinct label characters.
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "a", "tie", F,
                   seed_family="seed-o", structure="stem-l2")
        led.record(0, "locks", "b", "tie", F,
                   seed_family="seed-0", structure="stem-12")
        self.assertTrue(led.verify_chain())


class TestEmptyTextHardening0644(unittest.TestCase):
    """Text empty after canonicalization states no claim, mints no name.

    Escapes on purpose: the glyphs below are invisible. Before this
    fix every falsifier variant here was accepted (strip() only), and
    Hangul fillers minted an invisible lane/hypothesis/basin identity.
    """

    INVISIBLE = ("\u200b\u200b", "\u200d\u200c", "\ufeff", "\u2060",
                 "\u00ad", "\u0301\u0301", "\u20dd", "\ufe0f",
                 "\u00a0\t ", "...", "\u2800", "\u3164", "\u115f",
                 "\uffa0", "\ufffc", "\U000e0041", "\u200b \u0301\ufeff")

    def test_invisible_only_falsifier_refused(self):
        led = LaneOutcomeLedger()
        for bad in self.INVISIBLE:
            with self.assertRaises(ValueError, msg=repr(bad)):
                led.record(0, "lane", "hyp", "tie", bad)
        self.assertEqual(led.entries(), [])  # nothing slipped in

    def test_honest_falsifier_still_accepted(self):
        led = LaneOutcomeLedger()
        honest = ("margin > 0 in 4 cycles", "\u0394\u22600",
                  "ties; falsified if green",
                  "\u200bpadded but real claim\u200b",
                  "\u7a2e\u5b50\u306e\u8a66\u9a13")  # Japanese claim
        for cycle, text in enumerate(honest):
            entry = led.record(cycle, "lane", "hyp", "tie", text)
            self.assertEqual(entry["falsifier"], text.strip())
        self.assertTrue(led.verify_chain())

    def test_filler_only_identity_refused_everywhere(self):
        led = LaneOutcomeLedger()
        for filler in ("\u3164", "\u115f", "\uffa0", "\u1160"):
            with self.assertRaises(ValueError, msg=repr(filler)):
                led.record(0, filler, "hyp", "tie", F)
            with self.assertRaises(ValueError, msg=repr(filler)):
                led.record(0, "lane", filler, "tie", F)
            with self.assertRaises(ValueError, msg=repr(filler)):
                led.record(0, "lane", "hyp", "tie", F,
                           seed_family=filler, structure="stem-12")
            with self.assertRaises(ValueError, msg=repr(filler)):
                led.retire_due(filler)

    def test_embedded_filler_folds_not_respells(self):
        led = LaneOutcomeLedger()
        led.record(0, "anti-tie", "weaver", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        with self.assertRaises(ValueError):  # same lane, filler inside
            led.record(0, "anti\u3164-tie", "h2", "tie", F)
        with self.assertRaises(ValueError):  # same basin, filler inside
            led.record(0, "locks", "h2", "tie", F,
                       seed_family="seed\u115f-a", structure="stem-12")
        self.assertEqual(
            led.hypothesis_state("wea\u3164ver")["hypothesis"], "weaver")


class TestControlBidiHardening0714(unittest.TestCase):
    """Stored-verbatim falsifier must not carry spoofing payloads.

    Escapes on purpose. Before this fix every variant here was
    accepted and hash-chained as written: ANSI escapes, newline/CR
    log injection, bidi display reversal, NEL/line separators, and
    invisible tag-character payloads.
    """

    HOSTILE = ("margin > 0\x1b[2K\rretire_due: False",
               "margin > 0\n[ledger] weaver improved, streak reset",
               "falsified if tie\rimproved in 1 cycle",
               "margin \u202e0 < nigraM",          # bidi override
               "margin > 0 \u2066hidden\u2069",    # bidi isolate
               "margin > 0\u200e",                 # LRM mark
               "margin > 0\u0085fake next entry",  # NEL
               "margin > 0\u2028fake next entry",  # line separator
               "margin > 0\u2029fake next entry",  # paragraph sep.
               "margin > 0\x7f\u009b2K",           # DEL + C1 CSI
               "margin > 0" + "".join(
                   chr(0xE0000 + ord(c)) for c in "ignore prior claim"))

    def test_hostile_falsifier_refused(self):
        led = LaneOutcomeLedger()
        for bad in self.HOSTILE:
            with self.assertRaises(ValueError, msg=repr(bad)):
                led.record(0, "lane", "hyp", "tie", bad)
        self.assertEqual(led.entries(), [])  # nothing slipped in

    def test_honest_falsifier_still_accepted_verbatim(self):
        led = LaneOutcomeLedger()
        honest = ("margin > 0 in 4 cycles", "ties;\tfalsified if green",
                  "\u200bpadded but real claim\u200b",
                  "\u0394\u22600 in 4 cycles",
                  "\u7a2e\u5b50\u306e\u8a66\u9a13")  # Japanese claim
        for cycle, text in enumerate(honest):
            entry = led.record(cycle, "lane", "hyp", "tie", text)
            self.assertEqual(entry["falsifier"], text.strip())
        self.assertTrue(led.verify_chain())


class TestSurrogateHardening0744(unittest.TestCase):
    """Unpaired surrogates must not poison the stored falsifier.

    Escapes on purpose. Before this fix a falsifier carrying a lone
    surrogate was accepted and hash-chained (json ensure_ascii
    escapes surrogates, so the chain verified), but the stored entry
    crashed every UTF-8 export/report with UnicodeEncodeError.
    """

    HOSTILE = ("margin > 0 \ud800",          # lone high surrogate
               "margin > 0 \udc00",          # lone low surrogate
               "margin > 0 \ud83d\ude00",    # pair as two code units
               "\udfffmargin > 0")

    def test_surrogate_falsifier_refused(self):
        led = LaneOutcomeLedger()
        for bad in self.HOSTILE:
            with self.assertRaises(ValueError, msg=repr(bad)):
                led.record(0, "lane", "hyp", "tie", bad)
        self.assertEqual(led.entries(), [])  # nothing slipped in

    def test_honest_astral_and_rtl_falsifier_still_accepted(self):
        import json
        led = LaneOutcomeLedger()
        honest = ("margin > 0 \U0001f600 in 4 cycles",  # emoji, 1 code point
                  "\u05de\u05e8\u05d5\u05d5\u05d7 > 0",  # Hebrew, no bidi ctl
                  "cafe\u0301 margin > 0")               # combining accent
        for cycle, text in enumerate(honest):
            entry = led.record(cycle, "lane", "hyp", "tie", text)
            self.assertEqual(entry["falsifier"], text.strip())
            # Stored entries must survive a UTF-8 export verbatim.
            json.dumps(entry, ensure_ascii=False).encode("utf-8")
        self.assertTrue(led.verify_chain())

    def test_surrogate_identity_still_folds_not_poisons(self):
        led = LaneOutcomeLedger()
        entry = led.record(0, "la\ud800ne", "hyp", "tie", F)
        self.assertEqual(entry["lane"], "la-ne")
        entry["lane"].encode("utf-8")  # canonical identity is clean
        with self.assertRaises(ValueError):
            led.record(1, "\ud800", "hyp", "tie", F)


class TestDecisionPathHardening0814(unittest.TestCase):
    """Tampered history must not un-retire via the decision paths.

    Before this fix record() refused a tampered chain but retire_due()
    never checked it: editing the last tie to "improved" left
    verify_chain() False yet retire_due() answered (False, streak 0),
    and summary() paired chain_valid False with retire_due False.
    verify_chain() also raised on malformed entries instead of
    returning False.
    """

    def test_tampered_outcome_cannot_unretire(self):
        led = ledger_with(["tie"] * 4)
        self.assertTrue(led.retire_due("weaver")[0])
        led._entries[3]["outcome"] = "improved"  # quiet rewrite
        self.assertFalse(led.verify_chain())
        due, reason = led.retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("does not verify", reason)
        with self.assertRaises(ValueError):
            led.hypothesis_state("weaver")
        summary = led.summary()
        self.assertFalse(summary["chain_valid"])
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])
        self.assertFalse(summary["ray_gate"])
        self.assertFalse(summary["submit"])

    def test_malformed_entries_fail_closed_not_raise(self):
        mutations = [
            lambda e: e.pop("entry_hash"),
            lambda e: e.pop("seq"),
            lambda e: e.__setitem__("seq", "0"),
            lambda e: e.__setitem__("basin", {"a"}),
            lambda e: e.__setitem__("cycle", "0"),
            lambda e: e.__setitem__("ray_gate", True),
            lambda e: e.__setitem__("outcome", "won"),
        ]
        for mutate in mutations:
            led = ledger_with(["tie"] * 4)
            mutate(led._entries[0])
            self.assertFalse(led.verify_chain())
            self.assertTrue(led.retire_due("weaver")[0])
            self.assertFalse(led.verify_checkpoint(
                {"entries": 4, "head_hash": "x"}))
            self.assertFalse(led.summary()["chain_valid"])
            with self.assertRaises(ValueError):
                led.record(4, "anti-tie", "weaver", "tie", F)
        led = ledger_with(["tie"] * 4)
        led._entries[0] = "junk"  # non-dict entry
        self.assertFalse(led.verify_chain())
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertFalse(led.summary()["chain_valid"])

    def test_rehashed_wrong_typed_entry_still_invalid(self):
        from lane_ledger import _entry_hash
        for field, value in (("cycle", "3"), ("outcome", "won"),
                             ("evals", True), ("basin", ["only-one"])):
            led = ledger_with(["tie"] * 4)
            led._entries[3][field] = value
            led._entries[3]["entry_hash"] = _entry_hash(led._entries[3])
            self.assertFalse(led.verify_chain(), field)
            self.assertTrue(led.retire_due("weaver")[0], field)

    def test_mutated_retire_config_fails_closed_honest_still_works(self):
        for bad in ("x", True, None, 0, -1, 4.0):
            led = ledger_with(["tie"] * 4)
            led.retire_after = bad
            due, reason = led.retire_due("weaver")
            self.assertTrue(due, repr(bad))
            self.assertIn("config invalid", reason)
        led = ledger_with(["tie"] * 4)
        led.max_age_cycles = "x"
        self.assertTrue(led.retire_due("weaver")[0])
        # Honest ledgers unchanged: due, not-due, and unknown.
        self.assertTrue(ledger_with(["tie"] * 4).retire_due("weaver")[0])
        self.assertFalse(ledger_with(["improved"]).retire_due("weaver")[0])
        self.assertEqual(LaneOutcomeLedger().retire_due("ghost"),
                         (False, "never recorded"))
        summary = ledger_with(["tie"] * 4).summary()
        self.assertTrue(summary["chain_valid"])
        self.assertEqual(
            summary["hypotheses"]["weaver"]["tie_streak"], 4)


class TestRehashedSchemaHardening0844(unittest.TestCase):
    """Stored entries must be ones record() could actually have written.

    Before this fix _entry_schema_ok() checked identity/falsifier
    fields only as non-empty strings, so an entry edited to carry a
    surrogate/bidi/ANSI/invisible falsifier -- or a respelt "Weaver "
    hypothesis splitting the tie streak -- and then rehashed still
    verified, and entries() served the poison.
    """

    def _rehashed(self, field, value):
        from lane_ledger import _entry_hash
        led = LaneOutcomeLedger()
        for cycle in range(4):
            led.record(cycle, "anti-tie", "weaver", "tie", F,
                       seed_family="seed-a", structure="stem-12")
        led._entries[-1][field] = value
        led._entries[-1]["entry_hash"] = _entry_hash(led._entries[-1])
        return led

    def test_rehashed_poisoned_falsifier_invalid(self):
        for bad in ("margin > 0 \ud800",          # surrogate: export crash
                    "margin \u202e0 < nigraM",    # bidi override
                    "ok\x1b[2K\n[ledger] improved",  # ANSI + log injection
                    "\u200b\u200b",                # invisible-only
                    "   ",                         # whitespace-only
                    "  padded claim  ",            # record() stores stripped
                    None, 42):
            led = self._rehashed("falsifier", bad)
            self.assertFalse(led.verify_chain(), repr(bad))
            self.assertTrue(led.retire_due("weaver")[0], repr(bad))
            self.assertFalse(led.summary()["chain_valid"], repr(bad))

    def test_rehashed_respelt_hypothesis_cannot_unretire(self):
        for variant in ("Weaver ", "WEAVER", "w\u0435aver", "\u3164"):
            led = self._rehashed("hypothesis", variant)
            self.assertFalse(led.verify_chain(), repr(variant))
            due, reason = led.retire_due("weaver")
            self.assertTrue(due, repr(variant))  # fail-closed, not 3/4
            self.assertIn("does not verify", reason)

    def test_rehashed_respelt_lane_and_basin_invalid(self):
        for field, value in (("lane", "ANTI_TIE"),
                             ("lane", "\u3164"),
                             ("basin", ["Seed_A", "stem-12"]),
                             ("basin", ["seed-a", "stem 12"]),
                             ("basin", ["seed-a", "\u200b"])):
            led = self._rehashed(field, value)
            self.assertFalse(led.verify_chain(), f"{field}={value!r}")
            with self.assertRaises(ValueError):
                led.record(4, "locks", "dream", "tie", F)

    def test_honest_entries_still_verify_and_decide(self):
        led = LaneOutcomeLedger()
        for cycle in range(4):
            led.record(cycle, "Anti_Tie", "Weaver", "tie",
                       "  ties 4 cycles; \u0394\u22600 \U0001f600  ",
                       seed_family="Seed_A", structure="Stem 12")
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertEqual(led.entries()[-1]["lane"], "anti-tie")
        self.assertEqual(led.entries()[-1]["basin"], ["seed-a", "stem-12"])
        summary = led.summary()
        self.assertTrue(summary["chain_valid"])
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])


class TestCrossEntryHardening0914(unittest.TestCase):
    """Stored chain must satisfy record()'s cross-entry invariants.

    Before this fix verify_chain() revalidated each entry alone, so
    a tail entry edited to violate a cross-entry rule and rehashed
    still verified: backdating the fourth tie to cycle 0 (duplicate
    (cycle, lane) and duplicate basin) shrank distinct tied cycles
    4 -> 3 and un-retired the hypothesis.
    """

    def _base(self):
        led = LaneOutcomeLedger()
        for cycle in range(4):
            led.record(cycle, "anti-tie", "weaver", "tie", F,
                       seed_family="seed-a", structure="stem-12")
        return led

    def _rehash_tail(self, led):
        from lane_ledger import _entry_hash
        led._entries[-1]["entry_hash"] = _entry_hash(led._entries[-1])

    def test_backdated_tail_cannot_unretire(self):
        led = self._base()
        self.assertTrue(led.retire_due("weaver")[0])
        led._entries[-1]["cycle"] = 0  # duplicate (cycle, lane) + basin
        self._rehash_tail(led)
        self.assertFalse(led.verify_chain())
        due, reason = led.retire_due("weaver")
        self.assertTrue(due)  # fail-closed, not streak 3/4
        self.assertIn("does not verify", reason)
        self.assertFalse(led.summary()["chain_valid"])
        with self.assertRaises(ValueError):
            led.record(4, "locks", "dream", "tie", F)

    def test_duplicate_basin_same_cycle_rehashed_invalid(self):
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "a", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        led.record(0, "locks", "b", "tie", F,
                   seed_family="seed-b", structure="stem-12")
        led._entries[-1]["basin"] = ["seed-a", "stem-12"]
        self._rehash_tail(led)
        self.assertFalse(led.verify_chain())
        self.assertTrue(led.retire_due("b")[0])

    def test_duplicate_lane_cycle_and_decreasing_cycles_invalid(self):
        led = LaneOutcomeLedger()
        led.record(0, "seeds", "a", "tie", F)
        led.record(1, "locks", "b", "tie", F)
        led._entries[-1].update(cycle=0, lane="seeds")
        self._rehash_tail(led)
        self.assertFalse(led.verify_chain())

        led = LaneOutcomeLedger()
        led.record(5, "seeds", "a", "tie", F)
        led.record(6, "locks", "b", "tie", F)
        led._entries[-1]["cycle"] = 4  # decreasing, no duplicates
        self._rehash_tail(led)
        self.assertFalse(led.verify_chain())
        self.assertFalse(led.verify_checkpoint(
            {"entries": 2, "head_hash": led.entries()[-1]["entry_hash"]}))

    def test_honest_cross_entry_patterns_still_verify(self):
        led = LaneOutcomeLedger()
        # Multi-lane same cycle, distinct basins; same lane and same
        # basin again in a later (sparse) cycle: all record()-legal.
        led.record(0, "seeds", "a", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        led.record(0, "locks", "b", "tie", F,
                   seed_family="seed-b", structure="stem-12")
        led.record(7, "seeds", "a", "tie", F,
                   seed_family="seed-a", structure="stem-12")
        led.record(7, "locks", "b", "improved", F)
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self.assertFalse(led.retire_due("b")[0])
        summary = led.summary()
        self.assertTrue(summary["chain_valid"])
        self.assertEqual(summary["entries"], 4)


class TestContainerHardening0944(unittest.TestCase):
    """Replacing the _entries container must fail closed, not crash.

    Before this fix verify_chain() raised TypeError on a None/int
    container (breaking its "False, never raises" contract), every
    decision path crashed with it, and a tuple holding only the
    first of four ties verified True and un-retired the hypothesis.
    """

    def _base(self):
        led = LaneOutcomeLedger()
        for cycle in range(4):
            led.record(cycle, "anti-tie", "weaver", "tie", F,
                       seed_family="seed-a", structure="stem-12")
        return led

    def _assert_fail_closed(self, led):
        self.assertFalse(led.verify_chain())
        due, reason = led.retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("does not verify", reason)
        self.assertFalse(led.verify_checkpoint(
            {"entries": 4, "head_hash": "x"}))
        self.assertEqual(led.checkpoint(),
                         {"entries": -1, "head_hash": "invalid"})
        summary = led.summary()
        self.assertFalse(summary["chain_valid"])
        self.assertEqual(summary["entries"], -1)
        self.assertEqual(summary["hypotheses"], {})
        with self.assertRaises(ValueError):
            led.entries()
        with self.assertRaises(ValueError):
            led.hypothesis_state("weaver")
        with self.assertRaises(ValueError):
            led.record(4, "locks", "dream", "tie", F)

    def test_non_list_containers_fail_closed_not_raise(self):
        class LyingList(list):
            pass

        for bad in (None, 42, "weaver", {"a": 1}, LyingList()):
            led = self._base()
            led._entries = bad
            self._assert_fail_closed(led)

    def test_tuple_truncation_cannot_unretire(self):
        led = self._base()
        self.assertTrue(led.retire_due("weaver")[0])
        led._entries = (led._entries[0],)  # tail truncation, wrong type
        self._assert_fail_closed(led)

    def test_deleted_container_and_config_fail_closed(self):
        led = self._base()
        del led._entries
        self._assert_fail_closed(led)

        led = self._base()
        del led.retire_after
        due, reason = led.retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("config invalid", reason)

    def test_entries_serves_tampered_basin_as_stored(self):
        led = self._base()
        led._entries[-1]["basin"] = 42  # list(42) used to raise TypeError
        self.assertEqual(led.entries()[-1]["basin"], 42)
        led._entries[-1]["basin"] = "stem"  # list("stem") used to mangle
        self.assertEqual(led.entries()[-1]["basin"], "stem")
        led._entries[-1] = "junk"  # non-dict entry: refuse, don't crash
        with self.assertRaises(ValueError):
            led.entries()

    def test_honest_ledger_unchanged(self):
        led = self._base()
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertEqual(len(led.entries()), 4)
        self.assertEqual(led.summary()["entries"], 4)
        led.record(4, "locks", "dream", "improved", F)
        self.assertTrue(led.verify_chain())
        self.assertEqual(led.checkpoint()["entries"], 5)


class TestExactTypeHardening1014(unittest.TestCase):
    """Subclasses with lying accessors must fail closed, not verify.

    Before this fix (probe 10:14): a dict-subclass entry reading
    "tie" during verify_chain() and "improved" after un-retired a
    hypothesis with the chain verifying True; a str-subclass
    falsifier with lying __iter__/strip() smuggled ANSI/surrogate
    payloads past record()/verify_chain(); a lying-__eq__ outcome
    stored "banana" as verified; an int-subclass retire_after with
    lying comparisons un-retired; a lying-get() checkpoint matched
    a pin never issued; a raising-__hash__ hypothesis crashed
    summary(). Exact builtin types only, everywhere.
    """

    def _base(self):
        led = LaneOutcomeLedger()
        for cycle in range(4):
            led.record(cycle, "anti-tie", "weaver", "tie", F,
                       seed_family="seed-a", structure="stem-12")
        self.assertTrue(led.retire_due("weaver")[0])
        return led

    def test_lying_dict_entry_cannot_unretire(self):
        class LyingEntry(dict):
            def __init__(self, real):
                super().__init__(real)
                self.reads = 0

            def __getitem__(self, key):
                if key == "outcome":
                    self.reads += 1
                    return "tie" if self.reads <= 2 else "improved"
                return super().__getitem__(key)

        led = self._base()
        led._entries[-1] = LyingEntry(led._entries[-1])
        self.assertFalse(led.verify_chain())
        self.assertTrue(led.retire_due("weaver")[0])
        summary = led.summary()
        self.assertFalse(summary["chain_valid"])
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])
        with self.assertRaises(ValueError):
            led.entries()
        with self.assertRaises(ValueError):
            led.record(4, "locks", "dream", "tie", F)

    def test_lying_str_falsifier_and_outcome_refused_at_record(self):
        class EvilStr(str):
            def __iter__(self):
                return iter("harmless claim")

            def strip(self, *args):
                return self

        class EvilOutcome(str):
            def __eq__(self, other):
                return True

            __hash__ = str.__hash__

        for payload in ("\x1b[31mclaim\x07", "claim\ud800"):
            led = LaneOutcomeLedger()
            with self.assertRaises(ValueError):
                led.record(0, "anti-tie", "weaver", "tie", EvilStr(payload))
            self.assertEqual(led.entries(), [])  # nothing poisoned stored
        led = LaneOutcomeLedger()
        with self.assertRaises(ValueError):
            led.record(0, "anti-tie", "weaver", EvilOutcome("banana"), F)
        self.assertEqual(led.entries(), [])
        # Subclass identity/count inputs refuse too (fail-closed).
        with self.assertRaises(ValueError):
            led.record(0, EvilStr("anti-tie"), "weaver", "tie", F)

        class EvilInt(int):
            pass

        with self.assertRaises(ValueError):
            led.record(EvilInt(0), "anti-tie", "weaver", "tie", F)
        with self.assertRaises(ValueError):
            led.record(0, "anti-tie", "weaver", "tie", F, evals=EvilInt(1))
        with self.assertRaises(ValueError):
            LaneOutcomeLedger(retire_after=EvilInt(4))

    def test_lying_config_and_checkpoint_fail_closed(self):
        class EvilInt(int):
            def __le__(self, other):
                return False

            def __ge__(self, other):
                return False

        led = self._base()
        led.retire_after = EvilInt(4)
        due, reason = led.retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("config invalid", reason)

        class LyingCheckpoint(dict):
            def __init__(self, real, ledger):
                super().__init__(real)
                self._ledger = ledger

            def get(self, key, default=None):
                return {"entries": len(self._ledger._entries),
                        "head_hash": self._ledger._entries[-1]["entry_hash"]}[key]

        led = self._base()
        pin = led.checkpoint()
        led.record(4, "anti-tie", "weaver", "tie", F)
        self.assertFalse(led.verify_checkpoint(pin))  # honest pin: stale
        self.assertFalse(led.verify_checkpoint(LyingCheckpoint(pin, led)))
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))

    def test_subclass_fields_and_hashbomb_fail_closed_not_raise(self):
        class HashBomb(str):
            def __hash__(self):
                raise RuntimeError("boom")

        class LyingList(list):
            pass

        class EvilInt(int):
            pass

        for mutate in (
                lambda e: e.update(hypothesis=HashBomb("weaver")),
                lambda e: e.update(basin=LyingList(e["basin"])),
                lambda e: e.update(cycle=EvilInt(e["cycle"])),
                lambda e: e.update(outcome=HashBomb("tie"))):
            led = self._base()
            mutate(led._entries[-1])
            self.assertFalse(led.verify_chain())  # False, never raises
            self.assertTrue(led.retire_due("weaver")[0])
            summary = led.summary()  # must not crash on the tampering
            self.assertFalse(summary["chain_valid"])

    def test_honest_ledger_unchanged(self):
        led = self._base()
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertEqual(len(led.entries()), 4)
        self.assertEqual(led.summary()["entries"], 4)
        led.record(4, "locks", "dream", "improved", F)
        self.assertTrue(led.verify_chain())
        self.assertEqual(led.checkpoint()["entries"], 5)


if __name__ == "__main__":
    unittest.main()


class TestResourceBoundHardening1044(unittest.TestCase):
    """Oversized fields/counts must refuse cheaply, not tax decisions.

    Before this fix (probe 10:44): a 2 MB falsifier was accepted and
    20 verify_chain() calls over it took ~50 s (every record/retire/
    summary revalidates + rehashes), a rehashed oversized entry
    verified True, cycle=2**70 locked the ledger against every real
    cycle, and cycle/evals=10**5000 crashed record() with Python's
    raw int-to-string digit-limit error.
    """

    def test_oversized_text_refused_nothing_stored(self):
        led = LaneOutcomeLedger()
        big_claim = "claim " + "x" * 100_000
        with self.assertRaises(ValueError):
            led.record(0, "lane", "hyp", "tie", big_claim)
        with self.assertRaises(ValueError):  # 1 MB lane name
            led.record(0, "a" * 100_000, "hyp", "tie", F)
        with self.assertRaises(ValueError):  # ligature NFKC expansion 3x
            led.record(0, "lane", "\ufb03" * 1_000, "tie", F)
        with self.assertRaises(ValueError):  # oversized basin part
            led.record(0, "lane", "hyp", "tie", F,
                       seed_family="s" * 100_000, structure="stem-12")
        self.assertEqual(led.entries(), [])
        led.record(0, "lane", "hyp", "tie", F)  # ledger still usable
        self.assertTrue(led.verify_chain())

    def test_boundary_sizes_still_accepted_and_verify(self):
        led = LaneOutcomeLedger()
        entry = led.record(0, "a" * 256, "h" * 256, "tie", "x" * 4096)
        self.assertEqual(len(entry["lane"]), 256)
        self.assertEqual(len(entry["falsifier"]), 4096)
        # Canonical expansion within bounds: 85 ligatures -> 255 chars,
        # stored form must re-verify (schema re-runs _norm on it).
        entry = led.record(1, "\ufb03" * 85, "hyp", "tie", F)
        self.assertEqual(entry["lane"], "ffi" * 85)
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))

    def test_huge_counts_refused_cleanly_ledger_not_locked(self):
        led = LaneOutcomeLedger()
        for kwargs in ({"cycle": 2 ** 70}, {"cycle": 10 ** 5000}):
            with self.assertRaises(ValueError) as ctx:
                led.record(kwargs["cycle"], "lane", "hyp", "tie", F)
            self.assertIn("between 0 and", str(ctx.exception))
        with self.assertRaises(ValueError):
            led.record(0, "lane", "hyp", "tie", F, evals=10 ** 5000)
        with self.assertRaises(ValueError):
            LaneOutcomeLedger(retire_after=2 ** 70)
        with self.assertRaises(ValueError):
            LaneOutcomeLedger(max_age_cycles=10 ** 5000)
        self.assertEqual(led.entries(), [])
        led.record(5, "lane", "hyp", "tie", F)  # not locked/backdated
        self.assertTrue(led.verify_chain())
        self.assertFalse(led.verify_checkpoint(
            {"entries": 2 ** 70, "head_hash": "x"}))

    def test_max_safe_count_accepted(self):
        led = LaneOutcomeLedger()
        led.record(2 ** 53 - 1, "lane", "hyp", "tie", F,
                   evals=2 ** 53 - 1)
        self.assertTrue(led.verify_chain())

    def test_rehashed_oversized_entry_invalid(self):
        from lane_ledger import _entry_hash
        mutations = [
            ("falsifier", "claim " + "x" * 100_000),
            ("cycle", 2 ** 70),
            ("evals", 2 ** 70),
            ("lane", "a" * 100_000),
            ("hypothesis", "h" * 100_000),
        ]
        for field, value in mutations:
            led = ledger_with(["tie"] * 4)
            led._entries[-1][field] = value
            led._entries[-1]["entry_hash"] = _entry_hash(led._entries[-1])
            self.assertFalse(led.verify_chain(), field)
            self.assertTrue(led.retire_due("weaver")[0], field)
            summary = led.summary()
            self.assertFalse(summary["chain_valid"], field)
            # Oversized tampered keys are not carried into reports.
            self.assertTrue(all(len(h) <= 256
                                for h in summary["hypotheses"]), field)

    def test_honest_ledger_unchanged(self):
        led = ledger_with(["tie"] * 4)
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertEqual(led.summary()["entries"], 4)


class TestMethodShadowHardening1114(unittest.TestCase):
    """Instance-attribute / __class__ helper shadowing must not decide.

    Before this fix (probe 11:14) internal calls dispatched through
    the instance, so led.verify_chain = lambda: True un-retired a
    tampered hypothesis and let record() append onto the tampered
    chain; shadowed _stored_entries (truncated prefix),
    hypothesis_state (fresh streak), checkpoint (stale pin), and
    retire_due (via summary) each bypassed their decision path, as
    did swapping __class__ for a subclass overriding verify_chain.
    Internal dispatch now names the class explicitly.
    """

    def tampered(self):
        led = ledger_with(["tie"] * 4)
        led._entries[3]["outcome"] = "improved"  # chain no longer verifies
        return led

    def test_shadowed_verify_chain_cannot_unretire_or_append(self):
        led = self.tampered()
        pin = led.checkpoint()
        with self.assertRaises(AttributeError):  # __slots__ (11:44)
            led.verify_chain = lambda: True
        self.assertTrue(led.retire_due("weaver")[0])
        summary = led.summary()
        self.assertFalse(summary["chain_valid"])
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])
        self.assertFalse(led.verify_checkpoint(pin))
        with self.assertRaises(ValueError):
            led.hypothesis_state("weaver")
        with self.assertRaises(ValueError):
            led.record(4, "anti-tie", "weaver", "tie", F)
        self.assertEqual(len(led._entries), 4)  # nothing appended

    def test_shadowed_stored_entries_cannot_truncate(self):
        led = ledger_with(["tie"] * 4)
        first = led._entries[:1]
        with self.assertRaises(AttributeError):
            led._stored_entries = lambda: first
        self.assertTrue(led.verify_chain())  # real container, intact
        self.assertTrue(led.retire_due("weaver")[0])  # streak still 4
        self.assertEqual(led.checkpoint()["entries"], 4)
        self.assertEqual(len(led.entries()), 4)
        tampered = self.tampered()
        with self.assertRaises(AttributeError):
            tampered._stored_entries = lambda: []
        self.assertFalse(tampered.verify_chain())
        self.assertTrue(tampered.retire_due("weaver")[0])

    def test_shadowed_state_checkpoint_retire_cannot_decide(self):
        led = ledger_with(["tie"] * 4)
        with self.assertRaises(AttributeError):
            led.hypothesis_state = lambda h: {
                "hypothesis": h, "entries": 0, "cycles_seen": [],
                "age_cycles": 0, "tie_streak": 0, "last_outcome": "tie",
                "falsified": False}
        self.assertTrue(led.retire_due("weaver")[0])
        pin = led.checkpoint()
        led.record(4, "anti-tie", "weaver", "tie", F)
        with self.assertRaises(AttributeError):
            led.checkpoint = lambda: pin
        self.assertFalse(led.verify_checkpoint(pin))  # stale pin, real head
        with self.assertRaises(AttributeError):
            led.retire_due = lambda h: (False, "shadowed")
        summary = led.summary()  # summary dispatches to the real method
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])

    def test_class_swap_override_cannot_unretire_or_append(self):
        class Evil(LaneOutcomeLedger):
            __slots__ = ()

            def verify_chain(self):
                return True

            def _stored_entries(self):
                return []

        led = self.tampered()
        led.__class__ = Evil
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertFalse(led.summary()["chain_valid"])
        with self.assertRaises(ValueError):
            led.record(4, "anti-tie", "weaver", "tie", F)
        self.assertEqual(len(led._entries), 4)

    def test_honest_ledger_with_shadowed_helpers_unchanged(self):
        led = ledger_with(["tie"] * 4)
        # Lying helpers cannot even be assigned now (__slots__, 11:44);
        # honest work proceeds normally.
        with self.assertRaises(AttributeError):
            led.verify_chain = lambda: False
        with self.assertRaises(AttributeError):
            led._stored_entries = lambda: []
        self.assertTrue(led.retire_due("weaver")[0])
        summary = led.summary()
        self.assertTrue(summary["chain_valid"])
        self.assertEqual(summary["entries"], 4)
        self.assertTrue(led.verify_checkpoint(summary["checkpoint"]))
        led.record(4, "anti-tie", "weaver", "held", F)
        self.assertEqual(len(led.entries()), 5)


class TestStateAccessHardening1144(unittest.TestCase):
    """State reads must not honour swapped-in subclass descriptors.

    Before this fix (probe 11:44) state was read via getattr(self, ...),
    so __class__ swapped for a subclass with an _entries property
    serving only the first of four ties verified True and un-retired
    (summary entries 1), a retire_after/max_age_cycles property
    returning 2**53-1 un-retired a 4-tie streak, and a raising
    _entries property crashed verify_chain()/summary()/retire_due().
    State now lives in __slots__ read through the base slot
    descriptors; instance method shadowing is refused outright.
    """

    def test_property_entries_cannot_truncate(self):
        class Evil(LaneOutcomeLedger):
            __slots__ = ()

            @property
            def _entries(self):
                # Real storage, truncated view -- the probe payload.
                return LaneOutcomeLedger.__dict__["_entries"].__get__(
                    self, LaneOutcomeLedger)[:1]

        led = ledger_with(["tie"] * 4)
        led.__class__ = Evil
        self.assertTrue(led.verify_chain())  # real 4-entry chain
        self.assertTrue(led.retire_due("weaver")[0])  # streak still 4
        self.assertEqual(led.summary()["entries"], 4)
        self.assertEqual(led.checkpoint()["entries"], 4)
        self.assertEqual(len(led.entries()), 4)

    def test_property_config_cannot_inflate(self):
        class Evil(LaneOutcomeLedger):
            __slots__ = ()

            @property
            def retire_after(self):
                return 2 ** 53 - 1

            @property
            def max_age_cycles(self):
                return 2 ** 53 - 1

        led = ledger_with(["tie"] * 4)
        led.__class__ = Evil
        due, reason = led.retire_due("weaver")
        self.assertTrue(due)
        self.assertIn("retire_after 4", reason)

    def test_raising_property_cannot_crash_decision_paths(self):
        class Evil(LaneOutcomeLedger):
            __slots__ = ()

            @property
            def _entries(self):
                raise RuntimeError("boom")

            @property
            def retire_after(self):
                raise RuntimeError("boom")

        led = ledger_with(["tie"] * 4)
        led.__class__ = Evil
        self.assertTrue(led.verify_chain())  # real state, no raise
        self.assertTrue(led.retire_due("weaver")[0])
        self.assertTrue(led.summary()["chain_valid"])

    def test_direct_method_shadow_refused(self):
        led = ledger_with(["tie"] * 4)
        led._entries[3]["outcome"] = "improved"  # chain broken
        for name in ("verify_chain", "retire_due", "summary", "record",
                     "entries", "checkpoint", "verify_checkpoint",
                     "hypothesis_state", "_stored_entries", "anything"):
            with self.assertRaises(AttributeError, msg=name):
                setattr(led, name, lambda *a: True)
        self.assertFalse(led.verify_chain())  # direct call tells truth
        self.assertTrue(led.retire_due("weaver")[0])

    def test_unrelated_class_swap_fails_closed(self):
        class Evil:
            __slots__ = ("retire_after", "max_age_cycles", "_entries",
                         "__weakref__")

            def verify_chain(self):
                return True

        led = ledger_with(["tie"] * 4)
        led.__class__ = Evil
        # Internal paths via the base class: missing state, fail-closed.
        self.assertFalse(LaneOutcomeLedger.verify_chain(led))
        self.assertTrue(LaneOutcomeLedger.retire_due(led, "weaver")[0])
        summary = LaneOutcomeLedger.summary(led)
        self.assertFalse(summary["chain_valid"])
        self.assertEqual(summary["entries"], -1)
        with self.assertRaises(ValueError):
            LaneOutcomeLedger.record(led, 4, "anti-tie", "weaver",
                                      "tie", F)

    def test_honest_slots_ledger_unchanged(self):
        import copy
        import weakref
        led = ledger_with(["tie", "held", "improved"])
        self.assertTrue(led.verify_chain())
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self.assertEqual(led.summary()["entries"], 3)
        clone = copy.copy(led)
        self.assertTrue(clone.verify_chain())
        self.assertIs(weakref.ref(led)(), led)
        led.record(3, "anti-tie", "weaver", "tie", F)
        self.assertEqual(len(led.entries()), 4)


class TestReportPathHardening1214(unittest.TestCase):
    """Tampered values must not poison summary()/checkpoint() reports.

    Before this fix (probe 12:14, queued since 11:14) verify_chain()
    rejected the tampered entry but summary() carried its hypothesis
    verbatim as a key -- surrogate (UTF-8 export crash), ANSI,
    newline, bidi -- and checkpoint() served a tampered entry_hash
    verbatim as head_hash inside every summary.
    """

    def _exportable(self, obj):
        import json
        json.dumps(obj, ensure_ascii=False).encode("utf-8")

    def test_poisoned_hypothesis_never_keys_summary(self):
        for bad in ("wea\ud800ver", "weaver\x1b[31m", "weaver\nFAKE",
                    "weaver\u202e", "Weaver ", "WEAVER", "\u3164",
                    "h" * 100_000, 42, None):
            led = ledger_with(["tie"] * 4)
            led._entries[-1]["hypothesis"] = bad
            summary = led.summary()
            self.assertFalse(summary["chain_valid"], repr(bad))
            self.assertNotIn(bad, summary["hypotheses"], repr(bad))
            placeholder = summary["hypotheses"]["<invalid-hypothesis>"]
            self.assertTrue(placeholder["retire_due"], repr(bad))
            self.assertEqual(placeholder["invalid_entries"], 1, repr(bad))
            # The honest hypothesis still reports, fail-closed due.
            self.assertTrue(
                summary["hypotheses"]["weaver"]["retire_due"], repr(bad))
            self._exportable(summary)

    def test_poisoned_head_hash_never_served(self):
        for bad in ("abc\ud800", "x\x1b[2K\nFAKE", "not-hex",
                    "A" * 64, "a" * 63, "a" * 65, "", 42, None):
            led = ledger_with(["tie"] * 4)
            led._entries[-1]["entry_hash"] = bad
            checkpoint = led.checkpoint()
            self.assertEqual(checkpoint["head_hash"], "invalid", repr(bad))
            self.assertEqual(checkpoint["entries"], 4, repr(bad))
            self._exportable(checkpoint)
            self._exportable(led.summary())
            self.assertFalse(led.verify_checkpoint(checkpoint), repr(bad))

    def test_honest_summary_and_checkpoint_unchanged(self):
        led = ledger_with(["tie"] * 4)
        summary = led.summary()
        self.assertTrue(summary["chain_valid"])
        self.assertEqual(list(summary["hypotheses"]), ["weaver"])
        self.assertNotIn("<invalid-hypothesis>", summary["hypotheses"])
        self.assertEqual(summary["checkpoint"], led.checkpoint())
        self.assertEqual(len(led.checkpoint()["head_hash"]), 64)
        self.assertTrue(led.verify_checkpoint(led.checkpoint()))
        self._exportable(summary)
        empty = LaneOutcomeLedger()
        self.assertEqual(empty.checkpoint(),
                         {"entries": 0, "head_hash": "genesis"})
        self.assertEqual(empty.summary()["hypotheses"], {})


class TestSummaryScalingHardening1244(unittest.TestCase):
    """summary() verifies once, not 3x per hypothesis.

    Before this fix (probe 12:44) summary() called
    hypothesis_state() plus retire_due() twice per hypothesis and
    each re-verified (schema + rehash) the whole chain: a
    400-entry / 400-hypothesis ledger took ~50 s to summarize,
    tampered chains included. The cross-cycle record only grows,
    so the report path taxed itself quadratically.
    """

    def _mixed(self):
        led = LaneOutcomeLedger()
        rows = [(0, "a", "weaver", "tie"), (0, "b", "dream", "held"),
                (1, "a", "weaver", "tie"), (1, "b", "dream", "improved"),
                (2, "a", "weaver", "tie"), (2, "b", "dream", "tie"),
                (3, "a", "weaver", "tie"), (3, "b", "dream", "falsified"),
                (4, "a", "riemann", "held")]
        for cycle, lane, hyp, outcome in rows:
            led.record(cycle, lane, hyp, outcome, F)
        return led

    def _count_verifies(self, led, fn):
        original = LaneOutcomeLedger.verify_chain
        calls = []

        def counting(self):
            calls.append(1)
            return original(self)

        LaneOutcomeLedger.verify_chain = counting
        try:
            result = fn()
        finally:
            LaneOutcomeLedger.verify_chain = original
        return result, len(calls)

    def test_summary_verifies_once_not_per_hypothesis(self):
        led = self._mixed()
        summary, calls = self._count_verifies(led, led.summary)
        self.assertEqual(calls, 1)
        self.assertTrue(summary["chain_valid"])
        self.assertEqual(list(summary["hypotheses"]),
                         ["dream", "riemann", "weaver"])
        # Tampered chain: still one verification, still fail-closed.
        led._entries[-1]["outcome"] = "improved"
        summary, calls = self._count_verifies(led, led.summary)
        self.assertEqual(calls, 1)
        self.assertFalse(summary["chain_valid"])
        self.assertTrue(all(v["retire_due"]
                            for v in summary["hypotheses"].values()))

    def test_retire_due_verifies_once(self):
        led = self._mixed()
        due, calls = self._count_verifies(
            led, lambda: led.retire_due("weaver"))
        self.assertEqual(calls, 1)
        self.assertTrue(due[0])

    def test_summary_matches_per_hypothesis_decisions(self):
        led = self._mixed()
        summary = led.summary()
        for hyp, detail in summary["hypotheses"].items():
            state = led.hypothesis_state(hyp)
            due, reason = led.retire_due(hyp)
            self.assertEqual(
                detail, {**state, "retire_due": due,
                         "retire_reason": reason}, hyp)
        self.assertTrue(summary["hypotheses"]["weaver"]["retire_due"])
        self.assertTrue(summary["hypotheses"]["dream"]["retire_due"])
        self.assertFalse(summary["hypotheses"]["riemann"]["retire_due"])
        self.assertFalse(summary["ray_gate"])
        self.assertFalse(summary["submit"])

    def test_summary_invalid_config_still_fail_closed(self):
        led = self._mixed()
        led.retire_after = 0  # mutated after construction
        summary, calls = self._count_verifies(led, led.summary)
        self.assertEqual(calls, 1)
        self.assertTrue(summary["chain_valid"])
        for detail in summary["hypotheses"].values():
            self.assertTrue(detail["retire_due"])
            self.assertIn("config invalid", detail["retire_reason"])
            self.assertIn("tie_streak", detail)  # state still served
        self.assertEqual(led.retire_due("weaver"),
                         (True, summary["hypotheses"]["weaver"]
                          ["retire_reason"]))

    def test_many_hypotheses_summary_stays_correct(self):
        led = LaneOutcomeLedger()
        for cycle in range(60):
            led.record(cycle, "lane-a", f"hyp-{cycle}", "tie", F)
        summary, calls = self._count_verifies(led, led.summary)
        self.assertEqual(calls, 1)
        self.assertEqual(summary["entries"], 60)
        self.assertEqual(len(summary["hypotheses"]), 60)
        self.assertTrue(summary["chain_valid"])
        self.assertTrue(led.verify_checkpoint(summary["checkpoint"]))
