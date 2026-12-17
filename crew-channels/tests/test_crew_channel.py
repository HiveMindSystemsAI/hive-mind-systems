import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rsi_global.core import *
from rsi_global.crew_channel import VALID_MESSAGE_TYPES, export_bulletins

class T(unittest.TestCase):
    def test_types(self):
        self.assertEqual(VALID_MESSAGE_TYPES,
            frozenset({"proposal","review","canary_result","intel","status","vote"}))
    def test_blind(self): self.assertTrue(BlindProposal("h","k",{},{"x":1}).sealed_hash)
    def test_canary(self):
        self.assertEqual(run_shadow_canary({"x":0},{"x":.5},[{"target":.5}])["status"],"confirmed")
    def test_ledger(self):
        l=FalsificationLedger(); l.append({"status":"confirmed"}); self.assertTrue(l.verify())
    def test_pending_rejected(self):
        with self.assertRaises(ValueError): FalsificationLedger().append({"status":"pending"})
    def test_packet(self):
        p=build_dispatch_packet("local_sandbox",{"a":1}); self.assertTrue(verify_return_packet(p))
    def test_packet_tamper(self):
        p=build_dispatch_packet("local_sandbox",{"a":1}); p["payload"]["a"]=2
        self.assertFalse(verify_return_packet(p))
    def test_secret_rejected(self):
        with self.assertRaises(ValueError): build_dispatch_packet("local_sandbox",{"api_key":"x"})
    def test_roster_gate(self):
        with self.assertRaises(ValueError): CrewChannelBus().status("Stranger","hi")
    def test_bad_type(self):
        with self.assertRaises(ValueError): CrewChannelBus().post("command","Phoenix",{})
    def test_vote_tally(self):
        b=CrewChannelBus(); m=b.propose(BlindProposal("h","k",{},{"x":1},author="Helix"))
        b.vote("Phoenix",m["envelope_hash"],"yes"); b.vote("Gemini",m["envelope_hash"],"yes")
        self.assertEqual(b.tally(m["envelope_hash"])["yes"],2)
    def test_intel_tier_gate(self):
        with self.assertRaises(ValueError): CrewChannelBus().intel("Helix","x",tier="T9")
    def test_round_and_export(self):
        r=run_crew_evolution_round()
        self.assertTrue(r["ledger_valid"]); self.assertEqual(len(r["results"]),7)
        self.assertFalse(r["ray_gate_approved"])
        with tempfile.TemporaryDirectory() as d:
            files=export_bulletins(r,d)
            names={os.path.basename(f) for f in files}
            self.assertTrue({"channel_feed.json","CHANNEL_FEED.md",
                             "github_issue_draft.md","channel_ledger.jsonl"} <= names)
if __name__=="__main__": unittest.main()
