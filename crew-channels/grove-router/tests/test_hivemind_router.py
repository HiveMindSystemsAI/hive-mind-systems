import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grove_router import GroveRouter
from rsi_router import BASE, RouterConfig
from hivemind_router import (HiveMindRouter, LaneHealth, benchmark_v2,
    dream_variants, emit_sync_packet, expand_abbrev, matrix_score,
    motif_modifier, recombine_configs, riemann_explore, verify_sync_packet,
    weave_plan)

class V2(unittest.TestCase):
    def test_abbrev(self): self.assertIn("weaver", expand_abbrev("WVR LET"))
    def test_matrix(self): self.assertGreater(matrix_score("Lisa","tally"), matrix_score("Helix","tally"))
    def test_weave(self):
        w=weave_plan(GroveRouter(),"code"); self.assertEqual(w["primary"],"Helix"); self.assertFalse(w["ray_gate"])
    def test_dream_validated(self):
        c=recombine_configs(BASE, RouterConfig(w_cap=.9), seed=3)
        self.assertIsInstance(c, RouterConfig); self.assertEqual(len(dream_variants([BASE,c])),2)
    def test_riemann_bounded(self):
        for s in range(100): self.assertTrue(0.8<=riemann_explore(s)<=1.3)
        with self.assertRaises(ValueError): riemann_explore(-1)
        with self.assertRaises(ValueError): riemann_explore(True)
    def test_motifs(self):
        self.assertEqual(motif_modifier("gate",0,0.5),0.0)
        with self.assertRaises(ValueError): motif_modifier("nope",0,0.5)
        with self.assertRaises(ValueError): motif_modifier("branch",0,float("nan"))
    def test_health(self):
        h=LaneHealth(); h.ingest({"lane":"Lisa","ok":True,"latency":1})
        self.assertGreater(h.scores["Lisa"],0.8)
        with self.assertRaises(ValueError): h.ingest({"lane":"Lisa","ok":"yes"})
        with self.assertRaises(ValueError): h.ingest({"lane":"Lisa","ok":True,"latency":float("inf")})
    def test_sync(self):
        p=emit_sync_packet([{"lane":"Lisa"}],0); self.assertTrue(verify_sync_packet(p))
        self.assertFalse(p["ray_gate_approved"]); self.assertFalse(p["submit"])
        with self.assertRaises(ValueError): emit_sync_packet([{"x":"password"}],1)
        p2=dict(p); p2["submit"]=True; self.assertFalse(verify_sync_packet(p2))
    def test_gate_and_prism_never(self):
        hm=HiveMindRouter()
        self.assertTrue(hm.route("publish this")["ray_gate"])
        for _ in range(30):
            self.assertNotIn(hm.route("fix python code bug")["lane"],("Prism","Gemini","Marlow"))
    def test_route_support_cluster(self):
        d=HiveMindRouter().route("tally ledger deadline")
        self.assertEqual((d["lane"],d["cluster"]),("Lisa","records")); self.assertIsNotNone(d["support"])
    def test_observe_health_replay(self):
        hm=HiveMindRouter(); hm.route("fix python bug"); hm.observe("Helix","code",True)
        self.assertIn("Helix",hm.health.scores)
        self.assertEqual(hm.replay_state().total_pulls,1)
        self.assertTrue(hm.ledger.verify()); self.assertTrue(verify_sync_packet(hm.sync_packet()))
    def test_benchmark(self):
        r=benchmark_v2(140,42); self.assertTrue(r["synthetic"])
        self.assertEqual(r["gate_violations"],0); self.assertTrue(r["sync_verified"])
        self.assertTrue(r["ledger_verified"])

if __name__=="__main__": unittest.main()
