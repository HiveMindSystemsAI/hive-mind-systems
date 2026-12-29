"""Verification & adversarial suite for Grove Memory Template v3:
- RFC 8032 Ed25519, RFC 7748 X25519, RFC 8439 ChaCha20-Poly1305
- Causal Feedback-Loop Untwister (cycle detection, echo guard, indirect cycles)
- Code Reversal Nodes & Deterministic Taint Cascade + Checkpoint Policy Enforcement
- Encrypted Source Matrix (epoch rotation / revocation / AAD isolation) & GRV2 Checkpoints
- Mixed GRV1 + GRV2 Chain Verification, Subprocess Cold Boot & Tamper Detection
- Meko Bridge (Quorum gate, Reversal status overlay, file_path artifacts, HTTP/SSE + isError)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grove_community import (
    AgentMemorySession,
    GroveCommunityKernel,
    LocalCheckpointStore,
    ParticipantWallet,
)
from grove_crypto import (
    aead_chacha20_poly1305_open,
    aead_chacha20_poly1305_seal,
    build_merkle_inclusion_proof,
    canonical_json_bytes,
    ed25519_public_key,
    ed25519_sign,
    ed25519_verify,
    merkle_root_hex,
    sha256_bytes,
    sha256_hex,
    verify_merkle_inclusion_proof,
    x25519,
)
from grove_meko_bridge import (
    MekoBridgeAdapter,
    MekoBridgeConfig,
    SimulatedMekoTransport,
    StreamableHttpMekoTransport,
)
from grove_models import (
    AuthorizationError,
    BridgeTransportError,
    CheckpointHeader,
    DecryptionError,
    FeedbackLoopError,
    GroveState,
    MemoryEntry,
    QuorumNotMetError,
    QuorumPolicy,
    TamperDetectedError,
)
from grove_serialization import (
    GRV_MAGIC_V1,
    GRV_VERSION_1,
    _LEN_STRUCT,
    _PREFIX_STRUCT,
    compute_state_merkle_leaves,
    save_checkpoint_file,
    verify_and_deserialize_checkpoint,
)
from grove_source_matrix import EncryptedSourceMatrix, SealedMatrixCell


def _unpack_grv1(raw: bytes):
    magic, version, hlen = _PREFIX_STRUCT.unpack_from(raw, 0)
    hstart = _PREFIX_STRUCT.size
    hend = hstart + hlen
    (plen,) = _LEN_STRUCT.unpack_from(raw, hend)
    pstart = hend + _LEN_STRUCT.size
    pend = pstart + plen
    header_dict = json.loads(raw[hstart:hend].decode("utf-8"))
    payload_dict = json.loads(raw[pstart:pend].decode("utf-8"))
    return magic, version, header_dict, payload_dict


def _repack_grv1(header_dict: dict, payload_dict: dict) -> bytes:
    hbytes = canonical_json_bytes(header_dict)
    pbytes = canonical_json_bytes(payload_dict)
    body = (
        _PREFIX_STRUCT.pack(GRV_MAGIC_V1, GRV_VERSION_1, len(hbytes))
        + hbytes
        + _LEN_STRUCT.pack(len(pbytes))
        + pbytes
    )
    return body + sha256_bytes(body)


class GroveV3Tests(unittest.TestCase):
    def _build_community(self):
        policy = QuorumPolicy(
            min_approvals=2,
            require_human_co_sign=True,
            allow_self_approval=False,
            active_challenge_blocks=True,
            require_canonical_dependencies=True,
        )
        kernel = GroveCommunityKernel(grove_id="synthetic-v3-commons", policy=policy)
        steward = ParticipantWallet.create(
            "human_steward_1", "human", "Steward Human", role="steward", seed_label="v3-steward"
        )
        reviewer = ParticipantWallet.create(
            "human_reviewer_2", "human", "Reviewer Human", role="verifier", seed_label="v3-reviewer"
        )
        scribe = ParticipantWallet.create(
            "agent_scribe_1", "agent", "Scribe Agent", role="contributor", seed_label="v3-scribe"
        )
        auditor = ParticipantWallet.create(
            "agent_auditor_2", "agent", "Auditor Agent", role="verifier", seed_label="v3-auditor"
        )
        outsider = ParticipantWallet.create(
            "agent_outsider_9", "agent", "Outsider Agent", role="contributor", seed_label="v3-outsider"
        )
        for w in (steward, reviewer, scribe, auditor):
            kernel.register_participant(w.participant)
        return kernel, steward, reviewer, scribe, auditor, outsider

    def _approve_canonical(self, kernel, entry_id, verifier_agent, verifier_human, suffix):
        kernel.submit_attestation(
            verifier_agent.sign_attestation(
                f"att_a_{suffix}", entry_id, "APPROVE", "Agent verified.",
                created_at_utc=f"2026-12-10T10:0{suffix}:00Z",
            )
        )
        kernel.submit_attestation(
            verifier_human.sign_attestation(
                f"att_h_{suffix}", entry_id, "APPROVE", "Human co-signed.",
                created_at_utc=f"2026-12-10T10:1{suffix}:00Z",
            )
        )

    def test_rfc_crypto_primitives(self):
        sk1 = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        pk1 = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        sig1 = bytes.fromhex(
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        )
        self.assertEqual(ed25519_public_key(sk1), pk1)
        self.assertEqual(ed25519_sign(b"", sk1), sig1)
        self.assertTrue(ed25519_verify(sig1, b"", pk1))

        alice_sk = bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
        alice_pk = bytes.fromhex("8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a")
        bob_sk = bytes.fromhex("5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb")
        bob_pk = bytes.fromhex("de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f")
        expected_shared = bytes.fromhex("4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742")
        self.assertEqual(x25519(alice_sk, bytes.fromhex("09" + "00" * 31)), alice_pk)
        self.assertEqual(x25519(bob_sk, bytes.fromhex("09" + "00" * 31)), bob_pk)
        self.assertEqual(x25519(alice_sk, bob_pk), expected_shared)
        self.assertEqual(x25519(bob_sk, alice_pk), expected_shared)

        key = bytes.fromhex(
            "808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f"
        )
        nonce = bytes.fromhex("070000004041424344454647")
        aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
        pt = (
            b"Ladies and Gentlemen of the class of '99: "
            b"If I could offer you only one tip for the future, sunscreen would be it."
        )
        expected_ct = bytes.fromhex(
            "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d6"
            "3dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b36"
            "92ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc"
            "3ff4def08e4b7a9de576d26586cec64b6116"
        )
        expected_tag = bytes.fromhex("1ae10b594f09e26a7e902ecbd0600691")
        ct, tag = aead_chacha20_poly1305_seal(key, nonce, pt, aad=aad)
        self.assertEqual(ct, expected_ct)
        self.assertEqual(tag, expected_tag)
        self.assertEqual(aead_chacha20_poly1305_open(key, nonce, ct, tag, aad=aad), pt)
        self.assertIsNone(aead_chacha20_poly1305_open(key, nonce, ct, tag, aad=b"wrong"))

    def test_feedback_loop_untwist_and_code_reversal_cascade(self):
        kernel, steward, reviewer, scribe, auditor, _ = self._build_community()

        self_ref = scribe.sign_proposal(
            "e_self", "loop.test", "Self-referential claim", derived_from_entry_ids=("e_self",),
            created_at_utc="2026-12-10T10:00:00Z",
        )
        with self.assertRaises(FeedbackLoopError) as ctx_self:
            kernel.submit_proposal(self_ref)
        self.assertEqual(ctx_self.exception.reason_code, "SELF_REFERENCE_LOOP")

        e_root = scribe.sign_proposal(
            "e_root", "coolant.spec", "Synthetic Coolant Mix B rated to -20C.",
            created_at_utc="2026-12-10T10:00:00Z",
        )
        kernel.submit_proposal(e_root)

        e_premature = auditor.sign_proposal(
            "e_premature", "pump.schedule", "Run pump at -18C using Mix B.",
            derived_from_entry_ids=("e_root",),
            created_at_utc="2026-12-10T10:01:00Z",
        )
        with self.assertRaises(FeedbackLoopError) as ctx_echo:
            kernel.submit_proposal(e_premature)
        self.assertEqual(ctx_echo.exception.reason_code, "UNVERIFIED_DEPENDENCY_ECHO_GUARD")

        self._approve_canonical(kernel, "e_root", auditor, reviewer, 1)
        e_child = scribe.sign_proposal(
            "e_child", "pump.schedule", "Winter pump cutover uses Mix B (-20C spec).",
            derived_from_entry_ids=("e_root",),
            created_at_utc="2026-12-10T10:02:00Z",
        )
        kernel.submit_proposal(e_child)
        self._approve_canonical(kernel, "e_child", auditor, reviewer, 2)

        e_grand = auditor.sign_proposal(
            "e_grand", "valve.alert", "Alert threshold set from pump.schedule (-20C).",
            derived_from_entry_ids=("e_child",),
            created_at_utc="2026-12-10T10:03:00Z",
        )
        kernel.submit_proposal(e_grand)
        self._approve_canonical(kernel, "e_grand", scribe, reviewer, 3)

        # Solo reversal and self-co-signed reversal both blocked
        rev_single = scribe.sign_reversal(
            "rev_1", "e_root", "RETRACT", "Lab re-test failed at -15C.",
            created_at_utc="2026-12-10T10:04:00Z",
        )
        with self.assertRaises(AuthorizationError):
            scribe.co_sign_reversal(rev_single)
        with self.assertRaises(AuthorizationError):
            kernel.apply_reversal(rev_single)

        rev_dual = reviewer.co_sign_reversal(rev_single)
        applied = kernel.apply_reversal(rev_dual)
        self.assertEqual(applied.affected_downstream_ids, ("e_child", "e_grand"))
        self.assertEqual(kernel.state.entries["e_root"].status, "RETRACTED")
        self.assertEqual(kernel.state.entries["e_child"].status, "TAINTED")
        self.assertEqual(kernel.state.entries["e_grand"].status, "TAINTED")

        lineage = kernel.explain_lineage("e_grand")
        self.assertEqual(lineage["transitive_ancestors"], ["e_child", "e_root"])
        self.assertEqual(lineage["linked_reversal_ids"], ["rev_1"])

        e_bad_dep = scribe.sign_proposal(
            "e_bad_dep", "alert.note", "Reuse tainted valve threshold.",
            derived_from_entry_ids=("e_grand",),
            created_at_utc="2026-12-10T10:05:00Z",
        )
        with self.assertRaises(FeedbackLoopError) as ctx_taint:
            kernel.submit_proposal(e_bad_dep)
        self.assertEqual(ctx_taint.exception.reason_code, "TAINTED_UPSTREAM_DEPENDENCY")

        cp = kernel.cut_checkpoint(steward, created_at_utc="2026-12-10T10:06:00Z")
        trusted = kernel.get_trusted_steward_pks()
        restored, res = GroveCommunityKernel.restore_from_bytes(cp.raw_bytes, trusted_steward_pks=trusted)
        self.assertTrue(res.round_trip_byte_parity)
        self.assertEqual(restored.state.entries["e_child"].status, "TAINTED")

        # Tamper reversal cascade list -> REVERSAL_CASCADE_MISMATCH
        _, _, hdr, pld = _unpack_grv1(cp.raw_bytes)
        pld_bad = json.loads(json.dumps(pld))
        pld_bad["reversals"][0]["affected_downstream_ids"] = []
        leaves, _ = compute_state_merkle_leaves(pld_bad)
        hdr_bad = dict(hdr)
        hdr_bad["payload_sha256"] = sha256_hex(canonical_json_bytes(pld_bad))
        hdr_bad["merkle_root"] = merkle_root_hex(leaves)
        hdr_bad["steward_signature_hex"] = ed25519_sign(
            canonical_json_bytes(CheckpointHeader.from_dict(hdr_bad).signing_body()),
            steward.private_seed,
        ).hex()
        with self.assertRaises(TamperDetectedError) as ctx_cas:
            verify_and_deserialize_checkpoint(_repack_grv1(hdr_bad, pld_bad), trusted_steward_pks=trusted)
        self.assertEqual(ctx_cas.exception.reason_code, "REVERSAL_CASCADE_MISMATCH")

        # Rogue steward strips co-signer from canonical entry reversal -> UNAUTHORIZED_REVERSAL_IN_CHECKPOINT
        pld_solo = json.loads(json.dumps(pld))
        pld_solo["reversals"][0]["co_signer_id"] = None
        pld_solo["reversals"][0]["co_signer_kind"] = None
        pld_solo["reversals"][0]["co_signer_signature_hex"] = None
        leaves_s, _ = compute_state_merkle_leaves(pld_solo)
        hdr_s = dict(hdr)
        hdr_s["payload_sha256"] = sha256_hex(canonical_json_bytes(pld_solo))
        hdr_s["merkle_root"] = merkle_root_hex(leaves_s)
        hdr_s["steward_signature_hex"] = ed25519_sign(
            canonical_json_bytes(CheckpointHeader.from_dict(hdr_s).signing_body()),
            steward.private_seed,
        ).hex()
        with self.assertRaises(TamperDetectedError) as ctx_unauth_rev:
            verify_and_deserialize_checkpoint(_repack_grv1(hdr_s, pld_solo), trusted_steward_pks=trusted)
        self.assertEqual(ctx_unauth_rev.exception.reason_code, "UNAUTHORIZED_REVERSAL_IN_CHECKPOINT")

    def test_encrypted_source_matrix_and_grv2_checkpoints(self):
        kernel, steward, reviewer, scribe, auditor, outsider = self._build_community()

        secret_phrase = "Synthetic Access Matrix Secret Code SYNTH-442"
        e_sec = scribe.sign_proposal(
            "e_secret_1", "vault.procedure", secret_phrase,
            scope="steward-vault", epoch=1, created_at_utc="2026-12-10T11:00:00Z",
        )
        kernel.submit_proposal(e_sec)
        self._approve_canonical(kernel, "e_secret_1", auditor, reviewer, 1)

        matrix = EncryptedSourceMatrix("synthetic-v3-commons")
        _, dek1 = matrix.mint_scope_epoch(
            "steward-vault", 1,
            [steward.participant, reviewer.participant, auditor.participant],
            steward.participant.participant_id, steward.private_seed,
        )
        matrix.seal_cell_with_dek("steward-vault", 1, "cell_1", b"epoch-1-secret", dek1)
        trusted = kernel.get_trusted_steward_pks()
        self.assertEqual(
            matrix.open_cell_for_participant(
                "cell_1", "human_reviewer_2", reviewer.x25519_private, reviewer.x25519_public, trusted
            ),
            b"epoch-1-secret",
        )
        with self.assertRaises(DecryptionError) as ctx_out:
            matrix.open_cell_for_participant(
                "cell_1", "agent_outsider_9", outsider.x25519_private, outsider.x25519_public, trusted
            )
        self.assertEqual(ctx_out.exception.reason_code, "NOT_AUTHORIZED_FOR_SCOPE_EPOCH")

        _, dek2 = matrix.mint_scope_epoch(
            "steward-vault", 2,
            [steward.participant, reviewer.participant],
            steward.participant.participant_id, steward.private_seed,
        )
        matrix.seal_cell_with_dek("steward-vault", 2, "cell_2", b"epoch-2-revoked-auditor", dek2)
        with self.assertRaises(DecryptionError):
            matrix.open_cell_for_participant(
                "cell_2", "agent_auditor_2", auditor.x25519_private, auditor.x25519_public, trusted
            )
        self.assertEqual(
            matrix.open_cell_for_participant(
                "cell_2", "human_steward_1", steward.x25519_private, steward.x25519_public, trusted
            ),
            b"epoch-2-revoked-auditor",
        )

        cp2 = kernel.cut_encrypted_checkpoint_v2(
            steward_wallet=steward,
            scope="steward-vault",
            epoch=1,
            authorized_participants=[steward.participant, reviewer.participant, auditor.participant],
            created_at_utc="2026-12-10T11:05:00Z",
        )
        self.assertEqual(cp2.raw_bytes[:4], b"GRV2")
        self.assertNotIn(b"SYNTH-442", cp2.raw_bytes)
        # Marlow fix (Dec 10, 2026): GRV2 must not retain plaintext.
        self.assertEqual(cp2.payload_bytes, b"")
        self.assertNotIn(b"SYNTH-442", cp2.payload_bytes)

        sim = SimulatedMekoTransport(owner_accounts=["human_steward_1"])
        bridge = MekoBridgeAdapter(
            sim, MekoBridgeConfig("dp-enc-1", "conv-enc-1", "grove-bridge")
        )
        put_res = bridge.push_checkpoint_artifact("human_steward_1", "secret.grv2", cp2.raw_bytes)

        restored_k, vr, _ = bridge.pull_and_decrypt_checkpoint_v2(
            "human_reviewer_2", put_res["content_hash"], reviewer, trusted_steward_pks=trusted
        )
        self.assertTrue(vr.encrypted)
        self.assertTrue(vr.round_trip_byte_parity)
        sess = AgentMemorySession(reviewer, restored_k, vr)
        facts = sess.read_verified_canonical_facts()
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0].content, secret_phrase)

        with self.assertRaises(DecryptionError) as ctx_unauth:
            bridge.pull_and_decrypt_checkpoint_v2(
                "agent_outsider_9", put_res["content_hash"], outsider, trusted_steward_pks=trusted
            )
        self.assertEqual(ctx_unauth.exception.reason_code, "NOT_AUTHORIZED_FOR_SCOPE_EPOCH")

        bad_grv2 = bytearray(cp2.raw_bytes)
        bad_grv2[len(bad_grv2) // 2] ^= 0x01
        with self.assertRaises(TamperDetectedError) as ctx_flip:
            GroveCommunityKernel.restore_encrypted_v2_from_bytes(
                bytes(bad_grv2), reviewer, trusted_steward_pks=trusted
            )
        self.assertEqual(ctx_flip.exception.reason_code, "ENVELOPE_HASH_MISMATCH")

    def test_wrong_key_rejected_for_authorized_participant(self):
        # Marlow fix (Dec 10, 2026): the old suite only tested an outsider
        # with NO authorized envelope (NOT_AUTHORIZED_FOR_SCOPE_EPOCH). This
        # tests the real wrong-key case: an AUTHORIZED participant ID whose
        # X25519 private key is wrong. The DEK unwrap must fail with
        # KEY_UNWRAP_AUTH_FAILED, both at the matrix level and at the full
        # GRV2 checkpoint-restore level.
        kernel, steward, reviewer, scribe, auditor, outsider = self._build_community()

        matrix = EncryptedSourceMatrix("synthetic-v3-commons")
        _, dek1 = matrix.mint_scope_epoch(
            "steward-vault", 1,
            [steward.participant, reviewer.participant, auditor.participant],
            steward.participant.participant_id, steward.private_seed,
        )
        matrix.seal_cell_with_dek("steward-vault", 1, "cell_1", b"epoch-1-secret", dek1)
        trusted = kernel.get_trusted_steward_pks()

        # Sanity: the real reviewer key opens the cell.
        self.assertEqual(
            matrix.open_cell_for_participant(
                "cell_1", "human_reviewer_2", reviewer.x25519_private, reviewer.x25519_public, trusted
            ),
            b"epoch-1-secret",
        )

        # Wrong private key, same authorized participant ID, same public key:
        # a decoy wallet's X25519 private key under the reviewer's identity.
        decoy = ParticipantWallet.create(
            "human_reviewer_2", "human", "Reviewer Human",
            role="verifier", seed_label="v3-reviewer-WRONG-KEY",
        )
        wrong_key_wallet = ParticipantWallet(
            participant=reviewer.participant,
            private_seed=decoy.private_seed,
            x25519_private=decoy.x25519_private,
            x25519_public=reviewer.x25519_public,
        )
        self.assertNotEqual(wrong_key_wallet.x25519_private, reviewer.x25519_private)
        with self.assertRaises(DecryptionError) as ctx_wrong_key:
            matrix.open_cell_for_participant(
                "cell_1", "human_reviewer_2",
                wrong_key_wallet.x25519_private, wrong_key_wallet.x25519_public, trusted,
            )
        self.assertEqual(ctx_wrong_key.exception.reason_code, "KEY_UNWRAP_AUTH_FAILED")

        # Same wrong key at the full GRV2 checkpoint-restore level: cut a
        # real v2 checkpoint and try to restore it with the wrong key.
        secret_phrase = "Synthetic Wrong Key Secret Code SYNTH-777"
        e_sec = scribe.sign_proposal(
            "e_secret_wk", "vault.procedure", secret_phrase,
            scope="steward-vault", epoch=1, created_at_utc="2026-12-10T11:00:00Z",
        )
        kernel.submit_proposal(e_sec)
        self._approve_canonical(kernel, "e_secret_wk", auditor, reviewer, 1)
        cp2 = kernel.cut_encrypted_checkpoint_v2(
            steward_wallet=steward,
            scope="steward-vault",
            epoch=1,
            authorized_participants=[steward.participant, reviewer.participant, auditor.participant],
            created_at_utc="2026-12-10T11:05:00Z",
        )
        # Sanity: the real reviewer restores it.
        _, vr = GroveCommunityKernel.restore_encrypted_v2_from_bytes(
            cp2.raw_bytes, reviewer, trusted_steward_pks=trusted
        )
        self.assertTrue(vr.encrypted)
        # Wrong key: restore must fail with KEY_UNWRAP_AUTH_FAILED.
        with self.assertRaises(DecryptionError) as ctx_wrong_key_cp:
            GroveCommunityKernel.restore_encrypted_v2_from_bytes(
                cp2.raw_bytes, wrong_key_wallet, trusted_steward_pks=trusted
            )
        self.assertEqual(ctx_wrong_key_cp.exception.reason_code, "KEY_UNWRAP_AUTH_FAILED")

    def test_meko_reversal_status_overlay_and_subprocess_cold_boot(self):
        kernel, steward, reviewer, scribe, auditor, _ = self._build_community()
        sim = SimulatedMekoTransport(owner_accounts=["human_steward_1"])
        bridge = MekoBridgeAdapter(sim, MekoBridgeConfig("dp-rev", "conv-rev"))
        bridge.ensure_datapack("human_steward_1", description="Synthetic reversal test")
        bridge.ensure_conversation("human_steward_1")

        e1 = scribe.sign_proposal(
            "e_promo_1", "bridge.limit", "Bridge load limit is 500kg.",
            created_at_utc="2026-12-10T12:00:00Z",
        )
        kernel.submit_proposal(e1)
        bridge.publish_proposal("agent_scribe_1", e1)

        with self.assertRaises(QuorumNotMetError):
            bridge.promote_verified_entry("human_steward_1", e1, kernel.get_quorum_report("e_promo_1"))

        self._approve_canonical(kernel, "e_promo_1", auditor, reviewer, 1)
        bridge.promote_verified_entry("human_steward_1", e1, kernel.get_quorum_report("e_promo_1"))
        self.assertEqual(len(bridge.search_shared_knowledge("agent_auditor_2", "500kg")["knowledge_base"]), 1)

        rev = reviewer.co_sign_reversal(
            scribe.sign_reversal("rev_bridge", "e_promo_1", "RETRACT", "Rotten beam found.")
        )
        finalized_rev = kernel.apply_reversal(rev)
        bridge.record_reversal_trace("human_reviewer_2", finalized_rev)

        ctx = bridge.search_community_context("agent_auditor_2", "500kg", verified_kernel=kernel)
        self.assertEqual(ctx["knowledge_base"][0]["grove_verified_status"], "RETRACTED")
        self.assertFalse(ctx["knowledge_base"][0]["grove_trusted"])

        cp = kernel.cut_checkpoint(steward, created_at_utc="2026-12-10T12:20:00Z")
        with tempfile.TemporaryDirectory() as tmpdir:
            cp_path = Path(tmpdir) / "rev.grv1"
            save_checkpoint_file(cp.raw_bytes, cp_path)
            code_dir = str(Path(__file__).resolve().parent)
            child = (
                f"import sys, json; sys.path.insert(0, {code_dir!r}); "
                "from grove_community import AgentMemorySession, ParticipantWallet; "
                "w = ParticipantWallet.create('child_a', 'agent', 'Child', seed_label='c'); "
                f"s = AgentMemorySession.cold_boot_from_file(w, {str(cp_path)!r}, "
                f"trusted_steward_pks={{'human_steward_1': {steward.participant.public_key_hex!r}}}); "
                "print(json.dumps({'canon': [x.entry_id for x in s.read_verified_canonical_facts()], "
                "'tainted_or_retracted': [x.entry_id for x in s.read_tainted_or_retracted_items()], "
                "'parity': s.restore_verification.round_trip_byte_parity}))"
            )
            proc = subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, check=True)
            data = json.loads(proc.stdout.strip())
            self.assertTrue(data["parity"])
            self.assertEqual(data["canon"], [])
            self.assertEqual(data["tainted_or_retracted"], ["e_promo_1"])

    def test_merkle_inclusion_proofs_and_mixed_grv1_grv2_chain_store(self):
        for n in (1, 2, 3, 5, 8, 11):
            leaves = [f"item-{i}".encode("utf-8") for i in range(n)]
            root = merkle_root_hex(leaves)
            for idx in range(n):
                proof = build_merkle_inclusion_proof(leaves, idx)
                self.assertTrue(verify_merkle_inclusion_proof(leaves[idx], proof, root))
                self.assertFalse(verify_merkle_inclusion_proof(b"bad", proof, root))

        kernel, steward, reviewer, scribe, auditor, _ = self._build_community()
        e1 = scribe.sign_proposal("e1", "k1", "v1", created_at_utc="2026-12-10T13:00:00Z")
        kernel.submit_proposal(e1)
        self._approve_canonical(kernel, "e1", auditor, reviewer, 1)

        with tempfile.TemporaryDirectory() as tmpdir:
            store = LocalCheckpointStore(tmpdir)
            # Link 1: plaintext GRV1
            store.save(kernel.cut_checkpoint(steward, created_at_utc="2026-12-10T13:05:00Z"))
            # Link 2: encrypted GRV2 chained cleanly onto Link 1
            e2 = scribe.sign_proposal(
                "e2", "k1", "v2", revision=2, supersedes_entry_id="e1", created_at_utc="2026-12-10T13:06:00Z"
            )
            kernel.submit_proposal(e2)
            self._approve_canonical(kernel, "e2", auditor, reviewer, 2)
            store.save(
                kernel.cut_encrypted_checkpoint_v2(
                    steward, "mixed-scope", 1, [steward.participant, reviewer.participant],
                    created_at_utc="2026-12-10T13:09:00Z",
                )
            )

            restored, results = store.verify_full_chain_and_restore_latest(
                kernel.get_trusted_steward_pks(), reader_wallet=reviewer
            )
            self.assertEqual(len(results), 2)
            self.assertFalse(results[0].encrypted)
            self.assertTrue(results[1].encrypted)
            self.assertEqual(restored.state.entries["e1"].status, "SUPERSEDED")
            self.assertEqual(restored.state.entries["e2"].status, "CANONICAL")

    def test_indirect_cycle_challenge_taint_withdraw_and_matrix_tamper(self):
        kernel, steward, reviewer, scribe, auditor, _ = self._build_community()

        e_root = scribe.sign_proposal("e_r", "spec.a", "Root A", created_at_utc="2026-12-10T14:00:00Z")
        kernel.submit_proposal(e_root)
        self._approve_canonical(kernel, "e_r", auditor, reviewer, 1)
        e_child = scribe.sign_proposal(
            "e_c", "spec.b", "Child B", derived_from_entry_ids=("e_r",), created_at_utc="2026-12-10T14:02:00Z"
        )
        kernel.submit_proposal(e_child)
        self._approve_canonical(kernel, "e_c", auditor, reviewer, 2)

        kernel.submit_attestation(
            steward.sign_attestation("att_ch", "e_r", "CHALLENGE", "Need recalibration", created_at_utc="2026-12-10T14:03:00Z")
        )
        self.assertEqual(kernel.state.entries["e_r"].status, "CONTESTED")
        self.assertEqual(kernel.state.entries["e_c"].status, "TAINTED")

        kernel.submit_attestation(
            steward.sign_attestation(
                "att_wd", "e_r", "WITHDRAW_CHALLENGE", "Calibration confirmed OK",
                target_challenge_id="att_ch", created_at_utc="2026-12-10T14:04:00Z",
            )
        )
        self.assertEqual(kernel.state.entries["e_r"].status, "CANONICAL")
        self.assertEqual(kernel.state.entries["e_c"].status, "CANONICAL")

        # Tamper GRV1 checkpoint payload to inject 2-node causal cycle (e_r <-> e_c)
        cp = kernel.cut_checkpoint(steward, created_at_utc="2026-12-10T14:05:00Z")
        _, _, hdr, pld = _unpack_grv1(cp.raw_bytes)
        pld_cyc = json.loads(json.dumps(pld))
        for ent in pld_cyc["entries"]:
            if ent["entry_id"] == "e_r":
                ent["derived_from_entry_ids"] = ["e_c"]
                forged_e = MemoryEntry.from_dict(ent)
                ent["author_signature_hex"] = ed25519_sign(
                    canonical_json_bytes(forged_e.signing_body()), scribe.private_seed
                ).hex()
        leaves, _ = compute_state_merkle_leaves(pld_cyc)
        hdr_cyc = dict(hdr)
        hdr_cyc["payload_sha256"] = sha256_hex(canonical_json_bytes(pld_cyc))
        hdr_cyc["merkle_root"] = merkle_root_hex(leaves)
        hdr_cyc["steward_signature_hex"] = ed25519_sign(
            canonical_json_bytes(CheckpointHeader.from_dict(hdr_cyc).signing_body()),
            steward.private_seed,
        ).hex()
        with self.assertRaises(TamperDetectedError) as ctx_cyc:
            verify_and_deserialize_checkpoint(
                _repack_grv1(hdr_cyc, pld_cyc), trusted_steward_pks=kernel.get_trusted_steward_pks()
            )
        self.assertEqual(ctx_cyc.exception.reason_code, "CAUSAL_CYCLE_DETECTED")

        # Duplicate entry ID in raw JSON payload rejected
        pld_dup = json.loads(json.dumps(pld))
        pld_dup["entries"].append(pld_dup["entries"][0])
        with self.assertRaises(ValueError):
            GroveState.from_payload_dict(pld_dup)

        # Matrix AAD tamper
        matrix = EncryptedSourceMatrix("g1")
        _, dek = matrix.mint_scope_epoch(
            "scope-a", 1, [steward.participant], steward.participant.participant_id, steward.private_seed
        )
        cell = matrix.seal_cell_with_dek("scope-a", 1, "c1", b"hello", dek)
        swapped = SealedMatrixCell(
            grove_id=cell.grove_id,
            scope="scope-b",
            epoch=cell.epoch,
            cell_id=cell.cell_id,
            nonce_hex=cell.nonce_hex,
            ciphertext_hex=cell.ciphertext_hex,
            tag_hex=cell.tag_hex,
        )
        with self.assertRaises(DecryptionError) as ctx_aad:
            matrix.open_cell_with_dek(swapped, dek)
        self.assertEqual(ctx_aad.exception.reason_code, "AEAD_AUTH_FAILED")

    def test_streamable_http_loopback_sse_and_is_error_and_file_path_artifact(self):
        received = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                received.append((dict(self.headers), body))
                m = body.get("method")
                if m == "initialize":
                    raw = json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {"protocolVersion": "2025-03-26"}}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Mcp-Session-Id", "sess-v3-1")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                elif m == "notifications/initialized":
                    self.send_response(202)
                    self.end_headers()
                elif m == "tools/call":
                    tool_name = body["params"]["name"]
                    if tool_name == "fail_tool":
                        resp = {
                            "jsonrpc": "2.0",
                            "id": body["id"],
                            "result": {
                                "isError": True,
                                "content": [{"type": "text", "text": "simulated mcp tool failure"}],
                            },
                        }
                    else:
                        resp = {
                            "jsonrpc": "2.0",
                            "id": body["id"],
                            "result": {"structuredContent": {"ok": True, "args": body["params"]["arguments"]}},
                        }
                    raw = f"event: message\ndata: {json.dumps(resp)}\n\ndata: [DONE]\n\n".encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            tr = StreamableHttpMekoTransport(f"http://127.0.0.1:{srv.server_address[1]}/mcp", bearer_token="tok-v3")
            out = tr.call_tool("context_search", {"query": "q", "datapack_id": "dp1", "scope": "retired"})
            self.assertTrue(out["ok"])
            self.assertNotIn("scope", out["args"])
            self.assertEqual(received[-1][0].get("Mcp-Session-Id"), "sess-v3-1")
            with self.assertRaises(BridgeTransportError):
                tr.call_tool("fail_tool", {"datapack_id": "dp1"})
        finally:
            srv.shutdown()
            srv.server_close()

        # Also test >=1MB file_path artifact_get branch
        kernel, steward, reviewer, scribe, auditor, _ = self._build_community()
        e1 = scribe.sign_proposal("ef", "k", "file artifact test", created_at_utc="2026-12-10T15:00:00Z")
        kernel.submit_proposal(e1)
        self._approve_canonical(kernel, "ef", auditor, reviewer, 1)
        cp = kernel.cut_checkpoint(steward, created_at_utc="2026-12-10T15:05:00Z")

        with tempfile.TemporaryDirectory() as tmpdir:
            fpath = Path(tmpdir) / "large_cp.grv1"
            fpath.write_bytes(cp.raw_bytes)

            class FilePathTransport:
                transport_mode = "SIMULATED_FILE_PATH"
                def call_tool(self, tool_name, arguments, actor_account="default"):
                    assert tool_name == "artifact_get"
                    return {"file_path": str(fpath), "content_hash": cp.checkpoint_sha256}

            bridge = MekoBridgeAdapter(FilePathTransport(), MekoBridgeConfig("dp", "conv"))
            rk, vr, _ = bridge.pull_and_restore_checkpoint(
                "human_reviewer_2", cp.checkpoint_sha256, kernel.get_trusted_steward_pks()
            )
            self.assertTrue(vr.round_trip_byte_parity)
            self.assertEqual(rk.state.entries["ef"].status, "CANONICAL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
