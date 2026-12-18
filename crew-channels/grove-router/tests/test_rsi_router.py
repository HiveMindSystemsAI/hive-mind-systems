import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grove_router import GroveRouter
from rsi_router import (BASE, EventLog, Ledger, Proposal, RouterConfig,
                        balance_score, benchmark, blind_first_order,
                        canary_evaluate, diversity_check, lane_entropy,
                        replay, route_with, synthetic_tasks, variant_grid)

class TestRSI(unittest.TestCase):
    def test_config_validation(self):
        for kw in ({"w_cap": float("nan")}, {"w_cap": True},
                   {"diversity_floor": 2}, {"canary_margin": -1}):
            with self.assertRaises(ValueError): RouterConfig(**kw)
    def test_route_with_gates_and_prism(self):
        r = GroveRouter()
        self.assertEqual(route_with(r, "publish this", BASE)[0], "Ray")
        for p in ("code bug", "research sources", "general help"):
            self.assertIn(route_with(r, p, BASE)[0], ("Phoenix", "Lisa", "Helix"))
    def test_ledger_chain_and_tamper(self):
        led = Ledger(); led.append("a", {"x": 1}); led.append("b", {"y": 2})
        self.assertTrue(led.verify())
        led.entries[0]["payload"]["x"] = 99
        self.assertFalse(led.verify())
    def test_entropy_and_diversity_floor(self):
        self.assertEqual(lane_entropy(["Phoenix"] * 5), 0.0)
        self.assertGreater(lane_entropy(["Phoenix", "Lisa", "Helix"] * 3), 0.9)
        self.assertTrue(diversity_check(["Phoenix"] * 5)["reinject"])
        self.assertFalse(diversity_check(["Phoenix", "Lisa", "Helix"] * 3)["reinject"])
    def test_balance_gates_absolute(self):
        self.assertLess(balance_score(10, 10, 0, 1, 1.0), 0)
        with self.assertRaises(ValueError): balance_score(1, 1, 0, 0, float("nan"))
    def test_blind_first_seal_and_order(self):
        props = variant_grid()[::-1]
        ordered = blind_first_order(props)
        self.assertEqual([p.seniority for p in ordered], sorted(p.seniority for p in ordered))
        bad = Proposal("bad", RouterConfig(), seniority=-1); bad.seal()
        object.__setattr__(bad, "cfg", RouterConfig(w_cap=9))
        self.assertNotIn(bad, blind_first_order([bad]))
    def test_canary_shadow_no_live_effect(self):
        tasks = synthetic_tasks(70, seed=1)
        res = canary_evaluate(tasks, RouterConfig(w_cap=0.7, w_post=0.2, w_explore=0.1))
        self.assertIsInstance(res.promoted, bool)
        self.assertTrue(res.reason)
    def test_durable_replay(self):
        log = EventLog()
        log.record_route("code bug", "Helix", "code")
        log.record_observe("Helix", "code", True)
        log.record_observe("Lisa", "tally", False)
        r1 = replay(EventLog.from_json(log.to_json()))
        self.assertEqual(r1.total_pulls, 2)
        self.assertGreater(next(l for l in r1.lanes if l.name == "Helix").posterior_mean("code"), 0.5)
    def test_benchmark_synthetic_honest(self):
        r = benchmark(n=210, seed=42)
        self.assertTrue(r["synthetic"]); self.assertTrue(r["ledger_verified"])
        for k in ("phoenix_always", "base_router", "rsi_tuned"):
            self.assertEqual(r[k]["trials"], 210)
            self.assertNotIn("Prism", r[k]["lane_mix"])

if __name__ == "__main__":
    unittest.main()
