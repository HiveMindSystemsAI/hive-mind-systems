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


if __name__ == "__main__":
    unittest.main()
