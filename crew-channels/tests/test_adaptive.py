import math, unittest
from rsi_global.adaptive import (Capability, CapabilityRegistry, Pathway,
    PathwayChooser, ChooserConfig, default_registry, default_pathways)
from rsi_global.crew_channel import CrewChannelBus

def reg():
    r = CapabilityRegistry()
    r.register(Capability("a", "x", 0.9)); r.register(Capability("b", "x", 0.5))
    r.register(Capability("future", "x", 0.2, "planned"))
    return r

class TestAdaptive(unittest.TestCase):
    def test_registry_duplicate_and_snapshot(self):
        r = reg()
        with self.assertRaises(ValueError): r.register(Capability("a", "x"))
        self.assertTrue(r.snapshot()["registry_hash"])
    def test_ev_math_transparent(self):
        p = Pathway("p", "g", ["a"], value=10, p_success=0.5, cost=0, risk=0)
        e = PathwayChooser(reg()).evaluate(p)
        # posterior prior: alpha=2.5 beta=2.5 -> p=0.5, EV=5.0
        self.assertEqual(e["posterior_p"], 0.5); self.assertEqual(e["expected_value"], 5.0)
        self.assertTrue(e["eligible"]); self.assertFalse(e["ray_gate_approved"])
    def test_ray_gated_never_recommended(self):
        pub = Pathway("pub", "g", ["a"], value=10, p_success=0.99, cost=0, risk=0, tags=["publish"])
        safe = Pathway("safe", "g", ["a"], value=5, p_success=0.5, cost=1, risk=0.1)
        choice = PathwayChooser(reg()).choose([pub, safe])
        self.assertEqual(choice["recommendation"]["pathway"], "safe")
        blocked = [e for e in choice["ranked"] if e["pathway"] == "pub"][0]
        self.assertIn("ray_gate_clear", blocked["blocked_reasons"])
    def test_hard_gates_risk_budget_missing_irreversible(self):
        c = PathwayChooser(reg(), ChooserConfig(max_risk=0.5, budget=2))
        for p, reason in [
            (Pathway("r", "g", ["a"], 5, 0.5, risk=0.9), "risk_within_limit"),
            (Pathway("c", "g", ["a"], 5, 0.5, cost=9), "within_budget"),
            (Pathway("m", "g", ["nope"], 5, 0.5), "capabilities_known"),
            (Pathway("i", "g", ["a"], 5, 0.5, risk=0.4, reversibility=0.0), "reversible_or_low_risk")]:
            self.assertIn(reason, c.evaluate(p)["blocked_reasons"])
    def test_planned_capability_penalized_not_hidden(self):
        now = Pathway("now", "g", ["a"], 6, 0.6, cost=1, risk=0.1)
        later = Pathway("later", "g", ["future"], 6, 0.6, cost=1, risk=0.1)
        ranked = PathwayChooser(reg()).rank([later, now])
        self.assertEqual(ranked[0]["pathway"], "now")
        self.assertEqual(ranked[1]["planned_capabilities"], ["future"])
    def test_adaptive_posterior_moves_ranking(self):
        a = Pathway("a1", "g", ["a"], 6, 0.6, cost=1, risk=0.1)
        b = Pathway("b1", "g", ["b"], 6, 0.6, cost=1, risk=0.1)
        for _ in range(6): a.observe(False)
        for _ in range(6): b.observe(True)
        self.assertLess(a.posterior_p, 0.3); self.assertGreater(b.posterior_p, 0.7)
        self.assertEqual(PathwayChooser(reg()).choose([a, b])["recommendation"]["pathway"], "b1")
    def test_ucb_exploration_bonus_shrinks_with_trials(self):
        c = PathwayChooser(reg()); c.total_trials = 50
        fresh = Pathway("fresh", "g", ["a"], 6, 0.6)
        tried = Pathway("tried", "g", ["a"], 6, 0.6); tried.trials = 20
        self.assertGreater(c.evaluate(fresh)["ucb_bonus"], c.evaluate(tried)["ucb_bonus"])
    def test_run_round_blind_canary_ledger_channel(self):
        bus = CrewChannelBus(); chooser = PathwayChooser(default_registry())
        result = chooser.run_round(default_pathways(), bus=bus)
        self.assertTrue(result["ledger_valid"]); self.assertFalse(result["ray_gate_approved"])
        self.assertTrue(result["proposal"]["sealed_hash"])
        types = [m["type"] for m in bus.messages]
        self.assertEqual(types, ["proposal", "canary_result", "intel", "vote"])
        self.assertNotEqual(result["recommendation"]["pathway"], "publish_crew_channels")
    def test_no_eligible_pathway_rejected_in_ledger(self):
        pub = Pathway("pub", "g", ["a"], 10, 0.9, tags=["pay"])
        result = PathwayChooser(reg()).run_round([pub])
        self.assertIsNone(result["recommendation"]); self.assertTrue(result["ledger_valid"])
    def test_public_safe_and_validation(self):
        with self.assertRaises(ValueError): Pathway("x", "g", ["a"], 5, 1.5)
        with self.assertRaises(ValueError): Capability("s", "x", 0.5, "weird")
    def test_deterministic_rank(self):
        c = PathwayChooser(default_registry())
        self.assertEqual([e["pathway"] for e in c.rank(default_pathways())],
                         [e["pathway"] for e in c.rank(default_pathways())])

    def test_sibling_validators_fail_closed(self):
        bad = [math.nan, math.inf, -math.inf, True, False, "0.5", None, -0.1, 1.1]
        for v in bad:
            with self.assertRaises(ValueError): Capability("s", "x", v)
            with self.assertRaises(ValueError): Pathway("x", "g", ["a"], 5, v)
            with self.assertRaises(ValueError): ChooserConfig(max_risk=v)
        for v in [math.nan, math.inf, True, "5", None, -1, 11]:
            with self.assertRaises(ValueError): Pathway("x", "g", ["a"], v, 0.5)
            with self.assertRaises(ValueError): Pathway("x", "g", ["a"], 5, 0.5, cost=v)
        p = Pathway("x", "g", ["a"], 5, 0.5)
        for w in [math.nan, math.inf, True, "1", None, 0, -1]:
            with self.assertRaises(ValueError): p.observe(True, weight=w)
        for kw in [dict(risk_lambda=math.nan), dict(budget=math.inf),
                   dict(ucb_c=True), dict(cost_lambda="0.3"), dict(budget=-1)]:
            with self.assertRaises(ValueError): ChooserConfig(**kw)
        # boundaries honest
        Pathway("x", "g", ["a"], 0, 0, cost=10, risk=1)
        Pathway("y", "g", ["a"], 10, 1, cost=0, risk=0)
        ChooserConfig(max_risk=0, budget=0); ChooserConfig(max_risk=1)

if __name__ == "__main__":
    unittest.main()
