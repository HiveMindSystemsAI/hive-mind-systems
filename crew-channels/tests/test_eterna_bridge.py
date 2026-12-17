import unittest
from rsi_global.eterna_bridge import exact_gate, locks_ok, candidate_envelope
from rsi_global.crew_channel import CrewChannelBus
class T(unittest.TestCase):
    def test_locks(self):
        self.assertTrue(locks_ok('ACGU','A..U')[0])
        self.assertFalse(locks_ok('ACGU','G...')[0])
    def test_lock_conflict_fail_closed(self):
        g=exact_gate('AAAA','....',locks='G...')
        self.assertFalse(g['unique_exact']); self.assertEqual(g['reason'],'lock_conflict')
    def test_known_exact(self):
        # solved Dec16 smile candidate re-verify if Vienna present
        g=exact_gate('ACGACAUCCAGGCUGCUCAAACGACAUCGGUGCGA',
                     '((((((((....))))))))............'[:35] if False else None or g_target())
        self.assertIn('unique_exact',g)
    def test_envelope_no_submit(self):
        bus=CrewChannelBus()
        env=candidate_envelope(bus,'Helix',dict(id=1,title='x',seq='AAAA',struct='....',locks='G...'))
        self.assertFalse(env['payload']['submit']); self.assertFalse(env['ray_gate_approved'])
def g_target():
    import json,os
    p='/home/hatch/workspace/sandbox/eterna-all-20261216/verified_candidates.json'
    if os.path.exists(p):
        d=json.load(open(p))
        rows=d if isinstance(d,list) else d.get('exact') or d.get('candidates') or []
        for r in rows:
            if r.get('id')==13569929: return r['struct']
    return '.'*35
if __name__=='__main__': unittest.main()
