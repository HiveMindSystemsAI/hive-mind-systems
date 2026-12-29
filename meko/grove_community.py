"""Community participation kernel v3:
- Multi-contributor Ed25519 proposals & peer verification
- Causal DAG cycle rejection & echo-chamber untwisting
- First-class Code/Memory Reversal Nodes with deterministic downstream taint cascades
- Real GRV1 (plaintext) & GRV2 (Encrypted Source Matrix) mixed-chain checkpoints
- Portable cold-start AgentMemorySession for independent AI agents
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from grove_causal_reversal import (
    compute_reversal_cascade,
    explain_causal_lineage,
    recompute_causal_statuses,
    validate_new_entry_causal_dag,
)
from grove_crypto import (
    MerkleInclusionProof,
    canonical_json_bytes,
    ed25519_generate_keypair,
    ed25519_sign,
    ed25519_verify,
    merkle_root_hex,
    sha256_bytes,
    x25519_generate_keypair,
)
from grove_models import (
    Attestation,
    AuthorizationError,
    GroveState,
    MemoryEntry,
    Participant,
    QuorumPolicy,
    ReversalNode,
    TamperDetectedError,
    evaluate_entry_quorum,
)
from grove_serialization import (
    GENESIS_PARENT_SHA256,
    GRV_MAGIC_V2,
    SerializedCheckpoint,
    VerifiedRestoreResult,
    build_entry_merkle_proof,
    compute_state_merkle_leaves,
    restore_checkpoint_file,
    save_checkpoint_file,
    serialize_checkpoint,
    serialize_encrypted_checkpoint_v2,
    verify_and_decrypt_checkpoint_v2,
    verify_and_deserialize_checkpoint,
    verify_checkpoint_chain,
    verify_entry_against_merkle_root,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class ParticipantWallet:
    """Local contributor identity (Ed25519 signing seed + X25519 key-agreement private key)."""

    participant: Participant
    private_seed: bytes
    x25519_private: bytes
    x25519_public: bytes

    @classmethod
    def create(
        cls,
        participant_id: str,
        kind: str,
        display_name: str,
        role: str = "contributor",
        meko_account_id: str = "",
        seed_label: Optional[str] = None,
    ) -> "ParticipantWallet":
        raw_ed_seed = (
            sha256_bytes(f"ed25519|{seed_label}".encode("utf-8"))
            if seed_label is not None
            else None
        )
        raw_x_seed = (
            sha256_bytes(f"x25519|{seed_label}".encode("utf-8"))
            if seed_label is not None
            else None
        )
        ed_sk, ed_pk = ed25519_generate_keypair(raw_ed_seed)
        x_sk, x_pk = x25519_generate_keypair(raw_x_seed)
        participant = Participant(
            participant_id=participant_id,
            kind=kind,
            display_name=display_name,
            role=role,
            public_key_hex=ed_pk.hex(),
            x25519_public_key_hex=x_pk.hex(),
            meko_account_id=meko_account_id or participant_id,
        )
        return cls(
            participant=participant,
            private_seed=ed_sk,
            x25519_private=x_sk,
            x25519_public=x_pk,
        )

    def sign_proposal(
        self,
        entry_id: str,
        topic_key: str,
        content: str,
        scope: str = "shared-community",
        revision: int = 1,
        evidence_refs: Tuple[str, ...] = (),
        supersedes_entry_id: Optional[str] = None,
        derived_from_entry_ids: Tuple[str, ...] = (),
        epoch: int = 1,
        created_at_utc: Optional[str] = None,
    ) -> MemoryEntry:
        ts = created_at_utc or utc_now_iso()
        draft = MemoryEntry(
            entry_id=entry_id,
            revision=revision,
            topic_key=topic_key,
            content=content,
            scope=scope,
            author_id=self.participant.participant_id,
            evidence_refs=tuple(evidence_refs),
            supersedes_entry_id=supersedes_entry_id,
            derived_from_entry_ids=tuple(derived_from_entry_ids),
            epoch=epoch,
            created_at_utc=ts,
            status="PROPOSED",
            author_signature_hex="",
        )
        sig = ed25519_sign(canonical_json_bytes(draft.signing_body()), self.private_seed)
        return MemoryEntry(
            entry_id=draft.entry_id,
            revision=draft.revision,
            topic_key=draft.topic_key,
            content=draft.content,
            scope=draft.scope,
            author_id=draft.author_id,
            evidence_refs=draft.evidence_refs,
            supersedes_entry_id=draft.supersedes_entry_id,
            derived_from_entry_ids=draft.derived_from_entry_ids,
            epoch=draft.epoch,
            created_at_utc=draft.created_at_utc,
            status="PROPOSED",
            author_signature_hex=sig.hex(),
        )

    def sign_attestation(
        self,
        attestation_id: str,
        entry_id: str,
        decision: str,
        note: str,
        target_challenge_id: Optional[str] = None,
        created_at_utc: Optional[str] = None,
    ) -> Attestation:
        ts = created_at_utc or utc_now_iso()
        draft = Attestation(
            attestation_id=attestation_id,
            entry_id=entry_id,
            actor_id=self.participant.participant_id,
            actor_kind=self.participant.kind,
            decision=decision,
            note=note,
            created_at_utc=ts,
            target_challenge_id=target_challenge_id,
            signature_hex="",
        )
        sig = ed25519_sign(canonical_json_bytes(draft.signing_body()), self.private_seed)
        return Attestation(
            attestation_id=draft.attestation_id,
            entry_id=draft.entry_id,
            actor_id=draft.actor_id,
            actor_kind=draft.actor_kind,
            decision=draft.decision,
            note=draft.note,
            created_at_utc=draft.created_at_utc,
            target_challenge_id=draft.target_challenge_id,
            signature_hex=sig.hex(),
        )

    def sign_reversal(
        self,
        reversal_id: str,
        target_entry_id: str,
        reversal_kind: str,
        reason: str,
        target_checkpoint_sha256: Optional[str] = None,
        created_at_utc: Optional[str] = None,
    ) -> ReversalNode:
        ts = created_at_utc or utc_now_iso()
        draft = ReversalNode(
            reversal_id=reversal_id,
            target_entry_id=target_entry_id,
            reversal_kind=reversal_kind,
            reason=reason,
            initiator_id=self.participant.participant_id,
            initiator_kind=self.participant.kind,
            created_at_utc=ts,
            target_checkpoint_sha256=target_checkpoint_sha256,
            initiator_signature_hex="",
        )
        sig = ed25519_sign(
            canonical_json_bytes(draft.initiator_signing_body()), self.private_seed
        )
        return ReversalNode(
            reversal_id=draft.reversal_id,
            target_entry_id=draft.target_entry_id,
            reversal_kind=draft.reversal_kind,
            reason=draft.reason,
            initiator_id=draft.initiator_id,
            initiator_kind=draft.initiator_kind,
            created_at_utc=draft.created_at_utc,
            target_checkpoint_sha256=draft.target_checkpoint_sha256,
            initiator_signature_hex=sig.hex(),
        )

    def co_sign_reversal(self, reversal: ReversalNode) -> ReversalNode:
        if reversal.initiator_id == self.participant.participant_id:
            raise AuthorizationError("Reversal co-signer must be distinct from initiator.")
        draft = ReversalNode(
            reversal_id=reversal.reversal_id,
            target_entry_id=reversal.target_entry_id,
            reversal_kind=reversal.reversal_kind,
            reason=reversal.reason,
            initiator_id=reversal.initiator_id,
            initiator_kind=reversal.initiator_kind,
            created_at_utc=reversal.created_at_utc,
            affected_downstream_ids=reversal.affected_downstream_ids,
            target_checkpoint_sha256=reversal.target_checkpoint_sha256,
            co_signer_id=self.participant.participant_id,
            co_signer_kind=self.participant.kind,
            initiator_signature_hex=reversal.initiator_signature_hex,
            co_signer_signature_hex="",
        )
        sig = ed25519_sign(
            canonical_json_bytes(draft.co_signer_signing_body()), self.private_seed
        )
        return ReversalNode(
            reversal_id=draft.reversal_id,
            target_entry_id=draft.target_entry_id,
            reversal_kind=draft.reversal_kind,
            reason=draft.reason,
            initiator_id=draft.initiator_id,
            initiator_kind=draft.initiator_kind,
            created_at_utc=draft.created_at_utc,
            affected_downstream_ids=draft.affected_downstream_ids,
            target_checkpoint_sha256=draft.target_checkpoint_sha256,
            co_signer_id=draft.co_signer_id,
            co_signer_kind=draft.co_signer_kind,
            initiator_signature_hex=draft.initiator_signature_hex,
            co_signer_signature_hex=sig.hex(),
        )


class GroveCommunityKernel:
    """Shared community memory ledger enforcing signed participation, DAG untwisting,
    reversal cascades, quorum verification, and GRV1/GRV2 checkpointing."""

    def __init__(
        self,
        grove_id: str,
        policy: Optional[QuorumPolicy] = None,
        state: Optional[GroveState] = None,
        sequence: int = 0,
        last_checkpoint_sha256: str = GENESIS_PARENT_SHA256,
    ) -> None:
        if state is not None:
            self.state = state
        else:
            self.state = GroveState(
                grove_id=grove_id,
                policy=policy or QuorumPolicy(),
            )
        self.sequence = sequence
        self.last_checkpoint_sha256 = last_checkpoint_sha256

    def register_participant(self, participant: Participant) -> None:
        existing = self.state.participants.get(participant.participant_id)
        if existing is not None:
            if existing != participant:
                raise AuthorizationError(
                    f"Participant {participant.participant_id!r} already registered with different metadata/key."
                )
            return
        self.state.participants[participant.participant_id] = participant

    def submit_proposal(self, entry: MemoryEntry) -> MemoryEntry:
        author = self.state.participants.get(entry.author_id)
        if author is None:
            raise AuthorizationError(f"Unregistered proposal author: {entry.author_id!r}")
        if entry.entry_id in self.state.entries:
            raise ValueError(f"Duplicate entry_id: {entry.entry_id!r}")
        if entry.status != "PROPOSED":
            raise ValueError("New proposals must enter in PROPOSED status")

        sig = bytes.fromhex(entry.author_signature_hex)
        pk = bytes.fromhex(author.public_key_hex)
        if not ed25519_verify(sig, canonical_json_bytes(entry.signing_body()), pk):
            raise TamperDetectedError(
                "INVALID_PROPOSAL_SIGNATURE",
                f"Proposal {entry.entry_id!r} failed Ed25519 verification for {entry.author_id!r}.",
                affected_ids=[entry.entry_id],
            )

        validate_new_entry_causal_dag(self.state.entries, entry)
        self.state.entries[entry.entry_id] = entry
        return entry

    def submit_attestation(self, attestation: Attestation) -> Dict[str, object]:
        actor = self.state.participants.get(attestation.actor_id)
        if actor is None:
            raise AuthorizationError(f"Unregistered attestation actor: {attestation.actor_id!r}")
        if actor.kind != attestation.actor_kind:
            raise AuthorizationError(
                f"Actor kind mismatch for {attestation.actor_id!r}: expected {actor.kind!r}."
            )
        entry = self.state.entries.get(attestation.entry_id)
        if entry is None:
            raise ValueError(f"Unknown entry_id: {attestation.entry_id!r}")
        if any(a.attestation_id == attestation.attestation_id for a in self.state.attestations):
            raise ValueError(f"Duplicate attestation_id: {attestation.attestation_id!r}")

        sig = bytes.fromhex(attestation.signature_hex)
        pk = bytes.fromhex(actor.public_key_hex)
        if not ed25519_verify(sig, canonical_json_bytes(attestation.signing_body()), pk):
            raise TamperDetectedError(
                "INVALID_ATTESTATION_SIGNATURE",
                f"Attestation {attestation.attestation_id!r} failed Ed25519 verification.",
                affected_ids=[attestation.attestation_id],
            )

        if attestation.decision == "APPROVE":
            if (not self.state.policy.allow_self_approval) and (attestation.actor_id == entry.author_id):
                raise AuthorizationError(
                    f"Self-approval forbidden: author {entry.author_id!r} cannot approve own entry {entry.entry_id!r}."
                )
            already_approved = any(
                a.entry_id == entry.entry_id
                and a.actor_id == attestation.actor_id
                and a.decision == "APPROVE"
                for a in self.state.attestations
            )
            if already_approved:
                raise AuthorizationError(
                    f"Actor {attestation.actor_id!r} already approved entry {entry.entry_id!r}."
                )
        elif attestation.decision == "WITHDRAW_CHALLENGE":
            target_id = attestation.target_challenge_id
            if not target_id:
                raise ValueError("WITHDRAW_CHALLENGE requires target_challenge_id")
            matching = [
                a for a in self.state.attestations
                if a.attestation_id == target_id
                and a.entry_id == entry.entry_id
                and a.decision == "CHALLENGE"
            ]
            if not matching:
                raise ValueError(f"Target challenge {target_id!r} not found on entry {entry.entry_id!r}")
            if matching[0].actor_id != attestation.actor_id:
                raise AuthorizationError(
                    f"Only original challenger {matching[0].actor_id!r} may withdraw challenge {target_id!r}."
                )

        self.state.attestations.append(attestation)
        recompute_causal_statuses(
            entries=self.state.entries,
            attestations=self.state.attestations,
            participants=self.state.participants,
            policy=self.state.policy,
            reversals=self.state.reversals,
        )
        report = self.get_quorum_report(entry.entry_id)
        return {
            "entry_status": entry.status,
            "quorum": report,
        }

    def apply_reversal(self, reversal: ReversalNode) -> ReversalNode:
        """Apply a signed ReversalNode, cascading TAINTED status to all transitive dependents."""
        target = self.state.entries.get(reversal.target_entry_id)
        if target is None:
            raise ValueError(f"Unknown target_entry_id: {reversal.target_entry_id!r}")
        if any(r.reversal_id == reversal.reversal_id for r in self.state.reversals):
            raise ValueError(f"Duplicate reversal_id: {reversal.reversal_id!r}")

        initiator = self.state.participants.get(reversal.initiator_id)
        if initiator is None or initiator.kind != reversal.initiator_kind:
            raise AuthorizationError(f"Invalid reversal initiator: {reversal.initiator_id!r}")
        if not ed25519_verify(
            bytes.fromhex(reversal.initiator_signature_hex),
            canonical_json_bytes(reversal.initiator_signing_body()),
            bytes.fromhex(initiator.public_key_hex),
        ):
            raise TamperDetectedError(
                "INVALID_REVERSAL_SIGNATURE",
                f"Reversal {reversal.reversal_id!r} initiator signature invalid.",
                affected_ids=[reversal.reversal_id],
            )

        if target.status in ("CANONICAL", "SUPERSEDED"):
            if not reversal.co_signer_id or not reversal.co_signer_signature_hex:
                raise AuthorizationError(
                    f"Retracting CANONICAL entry {target.entry_id!r} requires co_signer verification."
                )
            if reversal.co_signer_id == reversal.initiator_id:
                raise AuthorizationError("Reversal co-signer must be distinct from initiator.")
            cosigner = self.state.participants.get(reversal.co_signer_id)
            if cosigner is None or cosigner.kind != reversal.co_signer_kind:
                raise AuthorizationError(f"Invalid co-signer: {reversal.co_signer_id!r}")
            if not ed25519_verify(
                bytes.fromhex(reversal.co_signer_signature_hex),
                canonical_json_bytes(reversal.co_signer_signing_body()),
                bytes.fromhex(cosigner.public_key_hex),
            ):
                raise TamperDetectedError(
                    "INVALID_REVERSAL_COSIGN_SIGNATURE",
                    f"Reversal {reversal.reversal_id!r} co-signer signature invalid.",
                    affected_ids=[reversal.reversal_id],
                )
            if self.state.policy.require_human_co_sign and (
                initiator.kind != "human" and cosigner.kind != "human"
            ):
                raise AuthorizationError(
                    "Reversal of CANONICAL entry requires at least one human signer under policy."
                )
        else:
            if initiator.participant_id != target.author_id and initiator.role != "steward":
                raise AuthorizationError(
                    f"Actor {initiator.participant_id!r} cannot retract non-canonical entry authored by {target.author_id!r}."
                )

        cascade = compute_reversal_cascade(self.state.entries, target.entry_id)
        finalized = ReversalNode(
            reversal_id=reversal.reversal_id,
            target_entry_id=reversal.target_entry_id,
            reversal_kind=reversal.reversal_kind,
            reason=reversal.reason,
            initiator_id=reversal.initiator_id,
            initiator_kind=reversal.initiator_kind,
            created_at_utc=reversal.created_at_utc,
            affected_downstream_ids=cascade,
            target_checkpoint_sha256=reversal.target_checkpoint_sha256,
            co_signer_id=reversal.co_signer_id,
            co_signer_kind=reversal.co_signer_kind,
            initiator_signature_hex=reversal.initiator_signature_hex,
            co_signer_signature_hex=reversal.co_signer_signature_hex,
        )
        self.state.reversals.append(finalized)
        recompute_causal_statuses(
            entries=self.state.entries,
            attestations=self.state.attestations,
            participants=self.state.participants,
            policy=self.state.policy,
            reversals=self.state.reversals,
        )
        return finalized

    def explain_lineage(self, entry_id: str) -> Dict[str, object]:
        return explain_causal_lineage(self.state.entries, self.state.reversals, entry_id)

    def get_quorum_report(self, entry_id: str) -> Dict[str, object]:
        entry = self.state.entries.get(entry_id)
        if entry is None:
            raise ValueError(f"Unknown entry_id: {entry_id!r}")
        return evaluate_entry_quorum(
            entry=entry,
            attestations=self.state.attestations,
            participants=self.state.participants,
            policy=self.state.policy,
            entries=self.state.entries,
            reversals=self.state.reversals,
        )

    def get_trusted_steward_pks(self) -> Dict[str, str]:
        return {
            pid: p.public_key_hex
            for pid, p in self.state.participants.items()
            if p.role == "steward"
        }

    def list_by_status(self, status: str) -> List[MemoryEntry]:
        return [
            self.state.entries[eid]
            for eid in sorted(self.state.entries.keys())
            if self.state.entries[eid].status == status
        ]

    def build_entry_proof(self, entry_id: str) -> MerkleInclusionProof:
        return build_entry_merkle_proof(self.state, entry_id)

    def cut_checkpoint(
        self,
        steward_wallet: ParticipantWallet,
        checkpoint_id: Optional[str] = None,
        created_at_utc: Optional[str] = None,
    ) -> SerializedCheckpoint:
        steward = self.state.participants.get(steward_wallet.participant.participant_id)
        if steward is None or steward.role != "steward":
            raise AuthorizationError(
                f"Participant {steward_wallet.participant.participant_id!r} is not a registered steward."
            )
        next_seq = self.sequence + 1
        cp_id = checkpoint_id or f"{self.state.grove_id}-cp-{next_seq:04d}"
        ts = created_at_utc or utc_now_iso()
        serialized = serialize_checkpoint(
            state=self.state,
            checkpoint_id=cp_id,
            sequence=next_seq,
            parent_checkpoint_sha256=self.last_checkpoint_sha256,
            created_at_utc=ts,
            steward_id=steward.participant_id,
            steward_private_seed=steward_wallet.private_seed,
        )
        self.sequence = next_seq
        self.last_checkpoint_sha256 = serialized.checkpoint_sha256
        return serialized

    def cut_encrypted_checkpoint_v2(
        self,
        steward_wallet: ParticipantWallet,
        scope: str,
        epoch: int,
        authorized_participants: Sequence[Participant],
        checkpoint_id: Optional[str] = None,
        created_at_utc: Optional[str] = None,
    ) -> SerializedCheckpoint:
        steward = self.state.participants.get(steward_wallet.participant.participant_id)
        if steward is None or steward.role != "steward":
            raise AuthorizationError(
                f"Participant {steward_wallet.participant.participant_id!r} is not a registered steward."
            )
        next_seq = self.sequence + 1
        cp_id = checkpoint_id or f"{self.state.grove_id}-cp2-{next_seq:04d}"
        ts = created_at_utc or utc_now_iso()
        serialized = serialize_encrypted_checkpoint_v2(
            state=self.state,
            checkpoint_id=cp_id,
            sequence=next_seq,
            parent_checkpoint_sha256=self.last_checkpoint_sha256,
            created_at_utc=ts,
            steward_id=steward.participant_id,
            steward_private_seed=steward_wallet.private_seed,
            scope=scope,
            epoch=epoch,
            authorized_participants=authorized_participants,
        )
        self.sequence = next_seq
        self.last_checkpoint_sha256 = serialized.checkpoint_sha256
        return serialized

    @classmethod
    def restore_from_bytes(
        cls,
        raw_bytes: bytes,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
        expected_sequence: Optional[int] = None,
    ) -> Tuple["GroveCommunityKernel", VerifiedRestoreResult]:
        res = verify_and_deserialize_checkpoint(
            raw_bytes=raw_bytes,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
            expected_sequence=expected_sequence,
        )
        kernel = cls(
            grove_id=res.state.grove_id,
            policy=res.state.policy,
            state=res.state,
            sequence=res.header.sequence,
            last_checkpoint_sha256=res.checkpoint_sha256,
        )
        return kernel, res

    @classmethod
    def restore_encrypted_v2_from_bytes(
        cls,
        raw_bytes: bytes,
        wallet: ParticipantWallet,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
        expected_sequence: Optional[int] = None,
    ) -> Tuple["GroveCommunityKernel", VerifiedRestoreResult]:
        res = verify_and_decrypt_checkpoint_v2(
            raw_bytes=raw_bytes,
            participant_id=wallet.participant.participant_id,
            participant_x25519_private=wallet.x25519_private,
            participant_x25519_public=wallet.x25519_public,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
            expected_sequence=expected_sequence,
        )
        kernel = cls(
            grove_id=res.state.grove_id,
            policy=res.state.policy,
            state=res.state,
            sequence=res.header.sequence,
            last_checkpoint_sha256=res.checkpoint_sha256,
        )
        return kernel, res

    @classmethod
    def restore_from_file(
        cls,
        file_path: str | Path,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
        expected_sequence: Optional[int] = None,
        wallet: Optional[ParticipantWallet] = None,
    ) -> Tuple["GroveCommunityKernel", VerifiedRestoreResult]:
        res = restore_checkpoint_file(
            file_path=file_path,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
            expected_sequence=expected_sequence,
            participant_id=wallet.participant.participant_id if wallet else None,
            participant_x25519_private=wallet.x25519_private if wallet else None,
            participant_x25519_public=wallet.x25519_public if wallet else None,
        )
        kernel = cls(
            grove_id=res.state.grove_id,
            policy=res.state.policy,
            state=res.state,
            sequence=res.header.sequence,
            last_checkpoint_sha256=res.checkpoint_sha256,
        )
        return kernel, res


class LocalCheckpointStore:
    """Append-only binary GRV1/GRV2 checkpoint directory store for cold-start persistence."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root_dir / "chain_manifest.json"

    def save(self, checkpoint: SerializedCheckpoint) -> Path:
        ext = "grv2" if checkpoint.header.format_version == 2 else "grv1"
        filename = f"checkpoint_{checkpoint.header.sequence:04d}_{checkpoint.checkpoint_sha256[:12]}.{ext}"
        target = self.root_dir / filename
        save_checkpoint_file(checkpoint.raw_bytes, target)

        manifest = self._load_manifest()
        manifest.append(
            {
                "sequence": checkpoint.header.sequence,
                "checkpoint_id": checkpoint.header.checkpoint_id,
                "filename": filename,
                "checkpoint_sha256": checkpoint.checkpoint_sha256,
                "parent_checkpoint_sha256": checkpoint.header.parent_checkpoint_sha256,
                "merkle_root": checkpoint.header.merkle_root,
                "byte_size": len(checkpoint.raw_bytes),
                "format_version": checkpoint.header.format_version,
            }
        )
        self.manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return target

    def _load_manifest(self) -> List[Dict[str, object]]:
        if not self.manifest_path.exists():
            return []
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def verify_full_chain_and_restore_latest(
        self,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        reader_wallet: Optional[ParticipantWallet] = None,
    ) -> Tuple[GroveCommunityKernel, List[VerifiedRestoreResult]]:
        manifest = self._load_manifest()
        if not manifest:
            raise FileNotFoundError(f"No checkpoints found in {self.root_dir}")
        raw_list = [(self.root_dir / str(item["filename"])).read_bytes() for item in manifest]
        verified_results = verify_checkpoint_chain(
            raw_list,
            trusted_steward_pks=trusted_steward_pks,
            participant_id=reader_wallet.participant.participant_id if reader_wallet else None,
            participant_x25519_private=reader_wallet.x25519_private if reader_wallet else None,
            participant_x25519_public=reader_wallet.x25519_public if reader_wallet else None,
        )
        latest = verified_results[-1]
        kernel = GroveCommunityKernel(
            grove_id=latest.state.grove_id,
            policy=latest.state.policy,
            state=latest.state,
            sequence=latest.header.sequence,
            last_checkpoint_sha256=latest.checkpoint_sha256,
        )
        return kernel, verified_results


class AgentMemorySession:
    """Portable cold-start session helper enabling ANY separate AI agent to independently
    restore, verify, decrypt (for GRV2), read ONLY canonical facts, and inspect tainted/retracted items.
    """

    def __init__(
        self,
        wallet: ParticipantWallet,
        kernel: GroveCommunityKernel,
        restore_verification: VerifiedRestoreResult,
    ) -> None:
        self.wallet = wallet
        self.kernel = kernel
        self.restore_verification = restore_verification

    @classmethod
    def cold_boot_from_file(
        cls,
        wallet: ParticipantWallet,
        checkpoint_path: str | Path,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
    ) -> "AgentMemorySession":
        raw = Path(checkpoint_path).read_bytes()
        return cls.cold_boot_from_bytes(
            wallet=wallet,
            raw_bytes=raw,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
        )

    @classmethod
    def cold_boot_from_bytes(
        cls,
        wallet: ParticipantWallet,
        raw_bytes: bytes,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
        expected_parent_sha256: Optional[str] = None,
    ) -> "AgentMemorySession":
        if raw_bytes[:4] == GRV_MAGIC_V2:
            kernel, res = GroveCommunityKernel.restore_encrypted_v2_from_bytes(
                raw_bytes=raw_bytes,
                wallet=wallet,
                trusted_steward_pks=trusted_steward_pks,
                expected_parent_sha256=expected_parent_sha256,
            )
        else:
            kernel, res = GroveCommunityKernel.restore_from_bytes(
                raw_bytes=raw_bytes,
                trusted_steward_pks=trusted_steward_pks,
                expected_parent_sha256=expected_parent_sha256,
            )
        return cls(wallet=wallet, kernel=kernel, restore_verification=res)

    def read_verified_canonical_facts(self) -> List[MemoryEntry]:
        """Return ONLY entries that passed Ed25519 + Merkle + Causal DAG + Quorum verification."""
        if self.restore_verification.encrypted:
            leaves, _ = compute_state_merkle_leaves(self.kernel.state.to_canonical_payload_dict())
            verified_root = merkle_root_hex(leaves)
        else:
            verified_root = self.restore_verification.merkle_root

        canonical: List[MemoryEntry] = []
        for entry in self.kernel.list_by_status("CANONICAL"):
            proof = self.kernel.build_entry_proof(entry.entry_id)
            if not verify_entry_against_merkle_root(entry, proof, verified_root):
                raise TamperDetectedError(
                    "ENTRY_MERKLE_PROOF_FAILED",
                    f"Entry {entry.entry_id!r} failed Merkle proof check against root {verified_root}.",
                    affected_ids=[entry.entry_id],
                )
            canonical.append(entry)
        return canonical

    def read_contested_items(self) -> List[MemoryEntry]:
        return self.kernel.list_by_status("CONTESTED")

    def read_tainted_or_retracted_items(self) -> List[MemoryEntry]:
        return self.kernel.list_by_status("TAINTED") + self.kernel.list_by_status("RETRACTED")

    def read_pending_proposals(self) -> List[MemoryEntry]:
        return self.kernel.list_by_status("PROPOSED")
