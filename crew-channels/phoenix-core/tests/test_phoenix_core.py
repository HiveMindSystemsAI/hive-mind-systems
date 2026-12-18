import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from phoenix_core import (plain, plain_status, validate_design, DESIGN,
                          route, check_improvement, plain_memory_summary)

class TestPlain(unittest.TestCase):
    def test_expands(self):
        out = plain("RSI LET")
        self.assertIn("improvement loop", out)
        self.assertIn("Learn, Earn, Teach", out)
    def test_unknown_passthrough_and_type(self):
        self.assertEqual(plain("hello world"), "hello world")
        with self.assertRaises(ValueError):
            plain(3)
    def test_status(self):
        self.assertIn("fuel", plain_status("quota_out"))
        with self.assertRaises(ValueError):
            plain_status("great")

class TestDesign(unittest.TestCase):
    def test_registry_valid(self):
        r = validate_design()
        self.assertTrue(r["ok"], r["problems"])
        self.assertFalse(r["submit"]); self.assertFalse(r["ray_gate"])
    def test_live_needs_evidence(self):
        bad = {"x": {"plain": "p", "status": "live", "evidence": "",
                     "falsifier": "f", "let": "learn"}}
        self.assertFalse(validate_design(bad)["ok"])
    def test_every_piece_has_falsifier(self):
        for p in DESIGN.values():
            self.assertTrue(p["falsifier"].strip())

class TestRoute(unittest.TestCase):
    def test_load_passes_quota_out(self):
        # marlow healthy evaluate comes before helix in registry order;
        # force helix-first lanes to prove passing
        lanes = {"helix": ("quota_out", ("evaluate",)),
                 "marlow": ("live", ("evaluate",)),
                 "prism": ("blocked", ("evaluate",))}
        r = route("evaluate", lanes)
        self.assertEqual(r["lane"], "marlow")
        self.assertEqual(r["passed_from"], ["helix"])
        self.assertIn("fuel", r["why"])
    def test_blocked_never_selected(self):
        lanes = {"prism": ("blocked", ("code",))}
        self.assertEqual(route("code", lanes)["lane"], "phoenix")
    def test_gated_goes_to_ray(self):
        for w in ("publish", "pay", "submit", "send"):
            self.assertEqual(route(w)["lane"], "ray")
    def test_pending_never_selected(self):
        lanes = {"gemini": ("pending", ("strategy",))}
        self.assertEqual(route("strategy", lanes)["lane"], "phoenix")

class TestLedgerMemory(unittest.TestCase):
    def test_good_entry_accepted(self):
        r = check_improvement({"name": "x", "plain_purpose": "p",
            "test_result": "3/3", "falsifier": "if no beat, retire",
            "let": "teach"})
        self.assertTrue(r["accepted"], r["problems"])
    def test_missing_falsifier_refused(self):
        r = check_improvement({"name": "x", "plain_purpose": "p",
            "test_result": "3/3", "falsifier": "", "let": "learn"})
        self.assertFalse(r["accepted"])
    def test_forbidden_claims_refused(self):
        r = check_improvement({"name": "x", "plain_purpose": "conscious now",
            "test_result": "3/3", "falsifier": "f", "let": "learn"})
        self.assertFalse(r["accepted"])
    def test_memory_summary_plain_and_safe(self):
        s = plain_memory_summary({"seq": 7, "note": "SYNC LET",
            "ray_gate_approved": False, "submit": False})
        self.assertIn("number 7", s); self.assertIn("stayed home", s)
    def test_memory_private_and_gate_refused(self):
        with self.assertRaises(ValueError):
            plain_memory_summary({"seq": 1, "note": "password inside"})
        with self.assertRaises(ValueError):
            plain_memory_summary({"seq": 1, "note": "ok", "submit": True})

if __name__ == "__main__":
    unittest.main()
