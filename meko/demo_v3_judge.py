"""Under-5-Minute Judge Demo for Grove Memory Template v3:
1. Community Participation & Feedback-Loop Untwisting (blocks unverified echo-chamber derivations)
2. Code Reversal Node + Deterministic Downstream Taint Cascade (non-destructive undo)
3. Real GRV1 + Encrypted Source Matrix GRV2 Checkpoints (Meko bridge + artifact_put/get)
4. Independent Agent Cold Boot, Unauthorized Decrypt Rejection, & Live Tamper Catching
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grove_community import (
    AgentMemorySession,
    GroveCommunityKernel,
    ParticipantWallet,
)
from grove_meko_bridge import (
    MekoBridgeAdapter,
    MekoBridgeConfig,
    SimulatedMekoTransport,
    StreamableHttpMekoTransport,
)
from grove_models import DecryptionError, FeedbackLoopError, QuorumPolicy, TamperDetectedError
from grove_serialization import save_checkpoint_file


def run_demo(live_mcp_url: str | None = None, datapack_id: str | None = None) -> int:
    t0 = time.perf_counter()
    print("=== GROVE MEMORY TEMPLATE v3 — CONTEXTCON DEMO ===")
    print("Clean-room synthetic fixtures: Code Reversal Nodes + Loop Untwister + Encrypted Matrix")

    if live_mcp_url:
        transport = StreamableHttpMekoTransport(live_mcp_url, bearer_token=os.environ.get("MEKO_API_KEY"))
        sim_transport = None
    else:
        sim_transport = SimulatedMekoTransport(owner_accounts=["human_steward_1"])
        transport = sim_transport
    print(f"[TRANSPORT] {transport.transport_mode}")

    policy = QuorumPolicy(min_approvals=2, require_human_co_sign=True, allow_self_approval=False)
    kernel = GroveCommunityKernel("synthetic-v3-commons", policy=policy)

    steward = ParticipantWallet.create("human_steward_1", "human", "Steward", role="steward", seed_label="d3-steward")
    reviewer = ParticipantWallet.create("human_reviewer_2", "human", "Reviewer", role="verifier", seed_label="d3-reviewer")
    scribe = ParticipantWallet.create("agent_scribe_1", "agent", "Scribe Agent", role="contributor", seed_label="d3-scribe")
    auditor = ParticipantWallet.create("agent_auditor_2", "agent", "Auditor Agent", role="verifier", seed_label="d3-auditor")
    outsider = ParticipantWallet.create("agent_outsider_9", "agent", "Outsider Agent", role="contributor", seed_label="d3-outsider")
    for w in (steward, reviewer, scribe, auditor):
        kernel.register_participant(w.participant)

    bridge = MekoBridgeAdapter(
        transport,
        MekoBridgeConfig(datapack_id=datapack_id or "", conversation_id="", agent_id="grove-bridge"),
    )
    if not bridge.config.datapack_id:
        bridge.ensure_datapack(
            "human_steward_1",
            name=f"grove-demo-{int(time.time())}",
            description="Clean-room Grove ContextCon demo",
        )
    bridge.ensure_conversation("human_steward_1", "Grove v3 Community Memory Demo")
    print(f"[MEKO SESSION] datapack_id={bridge.config.datapack_id} conversation_id={bridge.config.conversation_id}")

    print("\n--- BEAT 1: FEEDBACK-LOOP UNTWISTING ---")
    m_base = scribe.sign_proposal(
        "m_base", "pump.pressure", "Synthetic pump safe limit is 90 PSI.",
        scope="ops-confidential", created_at_utc="2026-12-10T15:00:00Z",
    )
    kernel.submit_proposal(m_base)
    bridge.publish_proposal("agent_scribe_1", m_base)

    try:
        bad_child = auditor.sign_proposal(
            "m_echo", "valve.threshold", "Set relief valve to 95 PSI based on m_base.",
            derived_from_entry_ids=("m_base",), created_at_utc="2026-12-10T15:01:00Z",
        )
        kernel.submit_proposal(bad_child)
        return 1
    except FeedbackLoopError as exc:
        print(f"Echo-chamber guard BLOCKED premature derivation: [{exc.reason_code}] {exc.detail}")

    a1 = auditor.sign_attestation("att_1", "m_base", "APPROVE", "Checked manual.", created_at_utc="2026-12-10T15:02:00Z")
    h1 = reviewer.sign_attestation("att_2", "m_base", "APPROVE", "Human sign-off.", created_at_utc="2026-12-10T15:03:00Z")
    kernel.submit_attestation(a1)
    kernel.submit_attestation(h1)
    bridge.promote_verified_entry("human_steward_1", m_base, kernel.get_quorum_report("m_base"))

    m_child = scribe.sign_proposal(
        "m_child", "valve.threshold", "Set relief valve based on canonical m_base (90 PSI).",
        scope="ops-confidential", derived_from_entry_ids=("m_base",), created_at_utc="2026-12-10T15:04:00Z",
    )
    kernel.submit_proposal(m_child)
    kernel.submit_attestation(auditor.sign_attestation("att_3", "m_child", "APPROVE", "Derived OK.", created_at_utc="2026-12-10T15:05:00Z"))
    kernel.submit_attestation(reviewer.sign_attestation("att_4", "m_child", "APPROVE", "Human OK.", created_at_utc="2026-12-10T15:06:00Z"))
    print(f"Verified causal chain: m_base={m_base.status} -> m_child={m_child.status}")

    print("\n--- BEAT 2: CODE REVERSAL NODE & TAINT CASCADE ---")
    rev = reviewer.co_sign_reversal(
        scribe.sign_reversal("rev_001", "m_base", "RETRACT", "Gasket spec downgraded to 70 PSI.", created_at_utc="2026-12-10T15:07:00Z")
    )
    applied_rev = kernel.apply_reversal(rev)
    bridge.record_reversal_trace("human_reviewer_2", applied_rev)
    print(f"Applied ReversalNode rev_001 -> m_base={m_base.status}, m_child={m_child.status} (cascade={applied_rev.affected_downstream_ids})")

    m_fixed = scribe.sign_proposal(
        "m_fixed", "pump.pressure", "Synthetic pump safe limit revised to 70 PSI (CANONICAL-OPS-70).",
        scope="ops-confidential", supersedes_entry_id="m_base", created_at_utc="2026-12-10T15:08:00Z",
    )
    kernel.submit_proposal(m_fixed)
    kernel.submit_attestation(auditor.sign_attestation("att_5", "m_fixed", "APPROVE", "Verified 70 PSI.", created_at_utc="2026-12-10T15:09:00Z"))
    kernel.submit_attestation(reviewer.sign_attestation("att_6", "m_fixed", "APPROVE", "Human verified 70 PSI.", created_at_utc="2026-12-10T15:10:00Z"))
    print(f"Corrected memory m_fixed status={m_fixed.status}")

    print("\n--- BEAT 3: REAL GRV1 + ENCRYPTED SOURCE MATRIX GRV2 CHECKPOINTS ---")
    with tempfile.TemporaryDirectory() as tmpdir:
        cp1 = kernel.cut_checkpoint(steward, created_at_utc="2026-12-10T15:11:00Z")
        p1_path = Path(tmpdir) / "state_v3.grv1"
        save_checkpoint_file(cp1.raw_bytes, p1_path)

        cp2 = kernel.cut_encrypted_checkpoint_v2(
            steward_wallet=steward,
            scope="ops-confidential",
            epoch=1,
            authorized_participants=[steward.participant, reviewer.participant, scribe.participant, auditor.participant],
            created_at_utc="2026-12-10T15:12:00Z",
        )
        p2_path = Path(tmpdir) / "state_v3.grv2"
        save_checkpoint_file(cp2.raw_bytes, p2_path)
        put_res = bridge.push_checkpoint_artifact("human_steward_1", p2_path.name, cp2.raw_bytes)

        print(f"Saved GRV1 ({len(cp1.raw_bytes)}B) & GRV2 ({len(cp2.raw_bytes)}B); secret absent from GRV2 bytes={b'CANONICAL-OPS-70' not in cp2.raw_bytes}")

        rk, vr, _ = bridge.pull_and_decrypt_checkpoint_v2(
            "human_reviewer_2",
            put_res["content_hash"],
            reviewer,
            trusted_steward_pks=kernel.get_trusted_steward_pks(),
            expected_parent_sha256=cp1.checkpoint_sha256,
        )
        session = AgentMemorySession(reviewer, rk, vr)
        canon_ids = [e.entry_id for e in session.read_verified_canonical_facts()]
        tainted_ids = [e.entry_id for e in session.read_tainted_or_retracted_items()]
        print(f"GRV2 decrypted & verified (parity={vr.round_trip_byte_parity}, sigs={vr.verified_signatures}): canonical={canon_ids}, tainted/retracted={tainted_ids}")

        try:
            bridge.pull_and_decrypt_checkpoint_v2("agent_outsider_9", put_res["content_hash"], outsider)
            return 1
        except DecryptionError as exc:
            print(f"Unauthorized GRV2 decrypt BLOCKED: [{exc.reason_code}]")

        print("\n--- BEAT 4: TAMPER DETECTION PROVED LIVE ---")
        bad_disk = bytearray(p1_path.read_bytes())
        bad_disk[len(bad_disk) // 2] ^= 0x01
        p1_path.write_bytes(bytes(bad_disk))
        try:
            AgentMemorySession.cold_boot_from_file(auditor, p1_path, kernel.get_trusted_steward_pks())
            return 1
        except TamperDetectedError as exc:
            print(f"Disk GRV1 1-bit flip CAUGHT: [{exc.reason_code}]")

        if sim_transport is not None:
            sim_transport.tamper_artifact_bytes_for_test(put_res["content_hash"], cp2.raw_bytes[:-4] + b"BAD!")
            try:
                bridge.pull_and_decrypt_checkpoint_v2("human_reviewer_2", put_res["content_hash"], reviewer)
                return 1
            except TamperDetectedError as exc:
                print(f"Meko GRV2 artifact tamper CAUGHT: [{exc.reason_code}]")

    print(f"\nDemo completed cleanly in {time.perf_counter() - t0:.3f}s.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-mcp-url", default=None)
    parser.add_argument("--datapack-id", default=None)
    args = parser.parse_args()
    raise SystemExit(run_demo(args.live_mcp_url, args.datapack_id))