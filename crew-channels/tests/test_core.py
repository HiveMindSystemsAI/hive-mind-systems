import unittest,sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from rsi_global.core import *
class T(unittest.TestCase):
 def test_blind(self): self.assertTrue(BlindProposal('h','k',{},{'x':1}).sealed_hash)
 def test_canary(self): self.assertEqual(run_shadow_canary({'x':0},{'x':.5},[{'target':.5}])['status'],'confirmed')
 def test_ledger(self):
  l=FalsificationLedger(); l.append({'status':'confirmed'}); self.assertTrue(l.verify())
 def test_pending_rejected(self):
  with self.assertRaises(ValueError): FalsificationLedger().append({'status':'pending'})
 def test_packet(self):
  p=build_dispatch_packet('local_sandbox',{'a':1}); self.assertTrue(verify_return_packet(p))
 def test_packet_tamper(self):
  p=build_dispatch_packet('local_sandbox',{'a':1}); p['payload']['a']=2; self.assertFalse(verify_return_packet(p))
 def test_secret_rejected(self):
  with self.assertRaises(ValueError): build_dispatch_packet('local_sandbox',{'api_key':'x'})
 def test_bus(self):
  b=CrewChannelBus(); m=b.propose(BlindProposal('h','k',{},{'x':1})); self.assertEqual(m['bridge_mode'],'proposal_only'); self.assertFalse(m['ray_gate_approved'])
 def test_round(self):
  r=run_crew_evolution_round(); self.assertTrue(r['ledger_valid']); self.assertEqual(len(r['results']),7)
if __name__=='__main__': unittest.main()
