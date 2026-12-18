import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grove_router import GroveRouter
from rsi_router import RouterConfig
from task_log import (TaskLog, falsifier_check, ingest, real_canary,
                      seed, seed_entries, validate_entry)

def entry(**kw):
    base = dict(task_id="t-1", ts="2026-12-18T03:00:00-08:00",
                task_type="code", lane="Helix", outcome="success",
                tokens_est=100, time_est_min=2, estimate_label="estimate",
                gate_decision="routed", source="real", note_code="ok-task")
    base.update(kw); return base

class TestTaskLog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "real_tasks.jsonl"
        self.log = TaskLog(self.path)
    def tearDown(self): self.tmp.cleanup()

    def test_append_chain_verify_and_duplicate(self):
        self.log.append(entry())
        self.log.append(entry(task_id="t-2", outcome="fail"))
        self.assertTrue(self.log.verify())
        self.assertEqual(len(self.log.read()), 2)
        with self.assertRaises(ValueError): self.log.append(entry())

    def test_tamper_breaks_chain(self):
        self.log.append(entry())
        row = json.loads(self.path.read_text())
        row["outcome"] = "fail"
        self.path.write_text(json.dumps(row) + "\n")
        self.assertFalse(self.log.verify())

    def test_validation_fail_closed(self):
        for kw in ({"task_type": "nope"}, {"lane": "Nobody"},
                   {"outcome": "maybe"}, {"tokens_est": float("nan")},
                   {"tokens_est": True}, {"time_est_min": -1},
                   {"note_code": "free text here"}, {"ts": "yesterday"},
                   {"estimate_label": "exact"}, {"source": "synthetic"},
                   {"gate_decision": "ray_gate"},  # success behind gate
                   {"lane": "Prism"},              # Prism success impossible
                   {"note_code": "api-key-123"}):  # credential-looking
            with self.assertRaises(ValueError, msg=str(kw)):
                validate_entry(entry(**kw))
        bad = entry(); bad["prompt"] = "private words"
        with self.assertRaises(ValueError): validate_entry(bad)
        bad = entry(); del bad["lane"]
        with self.assertRaises(ValueError): validate_entry(bad)

    def test_ingest_posteriors_and_ledger(self):
        rows = [self.log.append(entry()),
                self.log.append(entry(task_id="t-2", outcome="fail")),
                self.log.append(entry(task_id="t-3", lane="Prism",
                                      outcome="blocked",
                                      gate_decision="blocked_lane")),
                self.log.append(entry(task_id="t-4", lane="Lisa",
                                      outcome="pending", task_type="tally"))]
        res = ingest(rows)
        self.assertTrue(res["ledger_verified"])
        self.assertEqual(res["counts"]["posterior_updates"], 2)
        helix = next(l for l in res["router"].lanes if l.name == "Helix")
        self.assertEqual(helix.pulls, 2)
        self.assertAlmostEqual(helix.posterior_mean("code"), 0.5)
        prism = next(l for l in res["router"].lanes if l.name == "Prism")
        self.assertEqual(prism.pulls, 0)

    def test_seed_honest_and_idempotent(self):
        self.assertEqual(seed(self.path), len(seed_entries()))
        self.assertEqual(seed(self.path), 0)
        rows = self.log.read()
        self.assertTrue(self.log.verify())
        self.assertTrue(all(r["source"] == "seed-real" for r in rows))
        self.assertTrue(all(r["estimate_label"] == "estimate" for r in rows))
        outcomes = {r["note_code"]: r["outcome"] for r in rows}
        self.assertEqual(outcomes["prism-zero-balance-never-pay"], "blocked")
        self.assertEqual(outcomes["lisa-code-check-awaiting-reply"], "pending")
        self.assertEqual(outcomes["helix-reasoning-check-guard-order"], "success")

    def test_falsifier_proxy_and_min_trials(self):
        rows = [entry(task_id=f"p-{i}", lane="Phoenix",
                      outcome="success" if i < 18 else "fail")
                for i in range(20)]
        rows += [entry(task_id=f"h-{i}", lane="Helix", outcome="fail")
                 for i in range(20)]
        check = falsifier_check(rows)
        self.assertTrue(check["enough_data"])
        self.assertTrue(check["retire_or_retune"])  # routed <= phoenix proxy
        small = falsifier_check(rows[:5])
        self.assertFalse(small["enough_data"])
        self.assertFalse(small["retire_or_retune"])

    def test_real_canary_coverage_honest(self):
        seed(self.path)
        res = real_canary(self.log.read(),
                          RouterConfig(w_cap=0.7, w_post=0.2, w_explore=0.1))
        self.assertIn("coverage", res["baseline"])
        self.assertIn("unknown", res["counterfactual"])
        if res["candidate"]["coverage"] < 5:
            self.assertFalse(res["promoted"])

if __name__ == "__main__":
    unittest.main()
