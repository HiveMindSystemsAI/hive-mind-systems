"""Compat shim: v1 names re-exported from evolved modules."""
from .contracts import VALID_TIERS, assert_public_safe, canonical_hash, normalize_seed_record
from .rsi_loop import BlindProposal, FalsificationLedger, run_shadow_canary
from .crew_channel import CrewChannelBus, VALID_MESSAGE_TYPES, run_crew_evolution_round, export_bulletins
from .global_search import SearchConfig
def public_safe(obj):
    try: return assert_public_safe(obj)
    except ValueError: return False
LANES = {'local_sandbox','google_colab_free','kaggle_free','ai_studio_free','crew_proposal'}
def build_dispatch_packet(lane, payload):
    if lane not in LANES: raise ValueError('lane not allowed')
    assert_public_safe(payload)
    pkt = {'lane': lane, 'payload': payload, 'ray_gate_approved': False, 'clinical_claim': False}
    pkt['manifest_hash'] = canonical_hash(pkt); return pkt
def verify_return_packet(pkt):
    if not isinstance(pkt, dict) or pkt.get('lane') not in LANES: return False
    if pkt.get('ray_gate_approved') is not False: return False
    c = dict(pkt); h = c.pop('manifest_hash', None)
    return h == canonical_hash(c) and public_safe(pkt)
