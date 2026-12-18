import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grove_router import GroveRouter, Lane, classify, gated, default_lanes

class TestRouter(unittest.TestCase):
    def test_classify_code(self):
        self.assertEqual(classify("fix python bug tests")[0], "code")
    def test_classify_eterna(self):
        self.assertEqual(classify("eterna rna fold puzzle")[0], "eterna")
    def test_empty_prompt_rejected(self):
        with self.assertRaises(ValueError): classify("  ")
    def test_gated_publish(self):
        self.assertTrue(gated("publish this publicly"))
        d = GroveRouter().route("publish this song")
        self.assertEqual(d.lane, "Ray"); self.assertTrue(d.ray_gate)
    def test_gated_pay_submit_clinical(self):
        for p in ("pay for credits", "submit the lab", "clinical advice"):
            self.assertTrue(GroveRouter().route(p).ray_gate, p)
    def test_prism_never_selected(self):
        r = GroveRouter()
        for p in ("code bug", "research sources", "general help", "eterna puzzle"):
            self.assertNotEqual(r.route(p).lane, "Prism")
    def test_pending_not_selected(self):
        r = GroveRouter()
        for p in ("design image emblem", "code refactor", "song music mix"):
            self.assertIn(r.route(p).lane, ("Phoenix", "Lisa", "Helix"))
    def test_tally_routes_lisa_or_phoenix(self):
        self.assertIn(GroveRouter().route("tally ledger deadlines vote").lane,
                      ("Lisa", "Phoenix"))
    def test_observe_updates_posterior(self):
        r = GroveRouter(); before = r.lanes[0].posterior_mean("code")
        r.observe("Phoenix", "code", True)
        self.assertGreater(r.lanes[0].posterior_mean("code"), before)
    def test_observe_rejects_nonbool(self):
        with self.assertRaises(ValueError): GroveRouter().observe("Phoenix", "code", "yes")
    def test_lane_validation(self):
        with self.assertRaises(ValueError): Lane("X", {"code": float("nan")})
        with self.assertRaises(ValueError): Lane("X", {"code": True})
        with self.assertRaises(ValueError): Lane("X", {"code": 2})
    def test_no_free_lane_fails_closed(self):
        r = GroveRouter([l for l in default_lanes() if l.status != "available"])
        d = r.route("code bug"); self.assertEqual(d.lane, "Ray"); self.assertTrue(d.ray_gate)

if __name__ == "__main__":
    unittest.main()
