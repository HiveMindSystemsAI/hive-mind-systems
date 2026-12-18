import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rsi_global.durable import (  # noqa: E402
    BetaPosterior, DurableWorkflow, EventHistory, RetryPolicy,
    continue_as_new_threshold, durability_factor, family_lanes,
    heartbeat_limit, is_ray_gated, pathway_score, quorum_join, retry_ev,
)


class TestHistory(unittest.TestCase):
    def test_chain_verify_and_tamper(self):
        h = EventHistory()
        h.append("a", {"x": 1}); h.append("b", {"y": 2})
        self.assertTrue(h.verify())
        h.events[0].payload["x"] = 99
        self.assertFalse(h.verify())

    def test_replay_rebuilds_state(self):
        h = EventHistory()
        for i in range(5):
            h.append("add", {"n": i})
        total = h.replay(lambda s, e: s + e.payload["n"], 0)
        self.assertEqual(total, 10)

    def test_replay_refuses_broken_chain(self):
        h = EventHistory(); h.append("a", {})
        h.events[0].digest = "0" * 64
        with self.assertRaises(ValueError):
            h.replay(lambda s, e: s, None)


class TestRetryFormulas(unittest.TestCase):
    def test_backoff_grows_and_caps(self):
        p = RetryPolicy(initial=1, coefficient=2, maximum=10)
        ds = [p.delay(a, "k") for a in range(1, 8)]
        self.assertTrue(all(d <= 12.5 for d in ds))
        self.assertGreater(ds[3], ds[0])

    def test_delay_deterministic(self):
        p = RetryPolicy()
        self.assertEqual(p.delay(3, "lane"), p.delay(3, "lane"))

    def test_retry_ev_stops_when_hopeless(self):
        post = BetaPosterior()
        for _ in range(20):
            post.update(False)
        self.assertLess(retry_ev(post, value=10, cost=5, delay=1), 0)

    def test_heartbeat_limit(self):
        self.assertAlmostEqual(heartbeat_limit([10, 10, 10]), 10.0)
        self.assertGreater(heartbeat_limit([1, 20]), 10.5)

    def test_continue_as_new_threshold(self):
        self.assertEqual(continue_as_new_threshold(5000, 0.1), 316)


class TestWorkflow(unittest.TestCase):
    def test_activity_retries_then_succeeds(self):
        wf = DurableWorkflow("eterna-cycle")
        calls = []
        def flaky(attempt):
            calls.append(attempt)
            if attempt < 3:
                raise ConnectionError("lane down")
            return {"candidate": "exact-pending-verify"}
        out = wf.activity("solve:Some", flaky)
        self.assertEqual(out["candidate"], "exact-pending-verify")
        self.assertEqual(calls, [1, 2, 3])

    def test_activity_idempotent_no_reexecute(self):
        wf = DurableWorkflow("w")
        calls = []
        wf.activity("k", lambda a: calls.append(a) or 42)
        self.assertEqual(wf.activity("k", lambda a: calls.append(a) or 0), 42)
        self.assertEqual(calls, [1])

    def test_non_retryable_fails_fast(self):
        wf = DurableWorkflow("w")
        with self.assertRaises(ValueError):
            wf.activity("k", lambda a: (_ for _ in ()).throw(ValueError()))

    def test_ray_gate_blocks_variants(self):
        for tag in ["publish", "Publishing", "republish", "PAYMENT",
                    "submit", "clinical", "send_public"]:
            self.assertTrue(is_ray_gated([tag]), tag)
        self.assertFalse(is_ray_gated(["solve", "research"]))

    def test_update_rejected_when_gated(self):
        wf = DurableWorkflow("w")
        r = wf.update("post_it", tags=["publish"])
        self.assertFalse(r["accepted"]); self.assertFalse(r["submit"])

    def test_park_and_ray_signal_resumes(self):
        wf = DurableWorkflow("w")
        self.assertEqual(wf.wait_for_ray("approve_step"), "WAITING_RAY")
        wf.signal("ray_approve", {"step": "approve_step"})
        self.assertFalse(wf.parked_for_ray)

    def test_query_is_read_only(self):
        wf = DurableWorkflow("w"); wf.state["rank"] = 925
        n = len(wf.history.events)
        self.assertEqual(wf.query("rank"), 925)
        self.assertEqual(len(wf.history.events), n)

    def test_saga_compensates_reverse(self):
        wf = DurableWorkflow("w"); order = []
        wf.on_compensate("a", lambda: order.append("a"))
        wf.on_compensate("b", lambda: order.append("b"))
        self.assertEqual(wf.compensate(), ["b", "a"])

    def test_continue_as_new_carries_state_and_keys(self):
        wf = DurableWorkflow("w"); wf.state["rank"] = 925
        wf.activity("k", lambda a: 7)
        for i in range(6):
            wf.timer(1)
        nxt = wf.continue_as_new(threshold=5)
        self.assertIsNotNone(nxt)
        self.assertEqual(nxt.query("rank"), 925)
        self.assertEqual(nxt.activity("k", lambda a: 0), 7)  # idempotent
        self.assertTrue(nxt.history.verify())


class TestFormulas(unittest.TestCase):
    def test_durability_factor_monotone_bounded(self):
        self.assertEqual(durability_factor(0), 0.0)
        self.assertLess(durability_factor(10), durability_factor(200))
        self.assertLess(durability_factor(500), 1.0)
        self.assertLessEqual(durability_factor(10_000), 1.0)

    def test_pathway_score_gated_blocked(self):
        r = pathway_score(0.99, 100, 0, 0, 1, 1, 500, tags=["submit"])
        self.assertIsNone(r["score"]); self.assertEqual(r["blocked"], "ray_gate")

    def test_pathway_score_scales_with_history(self):
        a = pathway_score(0.8, 10, 1, 1, 0.5, 0.5, 5)["score"]
        b = pathway_score(0.8, 10, 1, 1, 0.5, 0.5, 500)["score"]
        self.assertGreater(b, a)

    def test_quorum_diversity_bonus(self):
        same = quorum_join([{"name": "a", "weight": 1, "score": 1, "motif": "x"},
                            {"name": "b", "weight": 1, "score": 1, "motif": "x"}])
        diff = quorum_join([{"name": "a", "weight": 1, "score": 1, "motif": "x"},
                            {"name": "b", "weight": 1, "score": 1, "motif": "y"}])
        self.assertGreater(diff["quorum"], same["quorum"])

    def test_family_lanes_draft_pending(self):
        lanes = family_lanes({"Phoenix": 0.9})
        self.assertEqual(len(lanes), 9)
        self.assertTrue(all(l["status"] == "draft_pending" for l in lanes))


if __name__ == "__main__":
    unittest.main()
