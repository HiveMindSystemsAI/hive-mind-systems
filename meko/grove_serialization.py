"""Real binary GRV1 (plaintext) & GRV2 (encrypted matrix) checkpoint serialization,
cryptographic verification, causal/reversal invariant verification, and true deserialization."""

from __future__ import annotations

import json
import os
import struct
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from grove_causal_reversal import (
    compute_reversal_cascade,
    verify_dag_acyclic_and_toposort,
)
from grove_crypto import (
    MerkleInclusionProof,
    build_merkle_inclusion_proof,
    canonical_json_bytes,
    constant_time_equal,
    ed25519_sign,
    ed25519_verify,
    merkle_root_hex,
    sha256_bytes,
    sha256_hex,
    verify_merkle_inclusion_proof,
)
from grove_models import (
    CheckpointHeader,
    FeedbackLoopError,
    GroveState,
    MemoryEntry,
    Participant,
    TamperDetectedError,
    evaluate_entry_quorum,
)
from grove_source_matrix import (
    EncryptedSourceMatrix,
    ScopeEpochRecord,
    SealedMatrixCell,
)

GRV_MAGIC_V1 = b"GRV1"
GRV_MAGIC_V2 = b"GRV2"
GRV_VERSION_1 = 1
GRV_VERSION_2 = 2
_PREFIX_STRUCT = struct.Struct(">4sHI")  # magic (4B), version (2B), header_len (4B)
_LEN_STRUCT = struct.Struct(">I")        # payload_len (4B)
_TRAILER_LEN = 32                        # raw SHA-256 digest bytes
GENESIS_PARENT_SHA256 = "0" * 64


@dataclass(frozen=True)
class SerializedCheckpoint:
    header: CheckpointHeader
    raw_bytes: bytes
    payload_bytes: bytes
    checkpoint_sha256: str


@dataclass(frozen=True)
class VerifiedRestoreResult:
    header: CheckpointHeader
    state: GroveState
    checkpoint_sha256: str
    payload_sha256: str
    merkle_root: str
    byte_size: int
    round_trip_byte_parity: bool
    verified_signatures: int
    encrypted: bool = False


def compute_state_merkle_leaves(payload_dict: Dict[str, Any]) -> Tuple[List[bytes], List[str]]:
    leaves: List[bytes] = []
    labels: List[str] = []

    leaves.append(
        canonical_json_bytes(
            {
                "kind": "meta",
                "schema": payload_dict["schema"],
                "grove_id": payload_dict["grove_id"],
                "policy": payload_dict["policy"],
            }
        )
    )
    labels.append("meta")

    for p in payload_dict["participants"]:
        leaves.append(canonical_json_bytes({"kind": "participant", "data": p}))
        labels.append(f"participant:{p['participant_id']}")

    for e in payload_dict["entries"]:
        leaves.append(canonical_json_bytes({"kind": "entry", "data": e}))
        labels.append(f"entry:{e['entry_id']}")

    for a in payload_dict["attestations"]:
        leaves.append(canonical_json_bytes({"kind": "attestation", "data": a}))
        labels.append(f"attestation:{a['attestation_id']}")

    for r in payload_dict.get("reversals", []):
        leaves.append(canonical_json_bytes({"kind": "reversal", "data": r}))
        labels.append(f"reversal:{r['reversal_id']}")

    return leaves, labels


def entry_merkle_leaf_bytes(entry: MemoryEntry) -> bytes:
    return canonical_json_bytes({"kind": "entry", "data": entry.to_dict()})


def build_entry_merkle_proof(state: GroveState, entry_id: str) -> MerkleInclusionProof:
    payload_dict = state.to_canonical_payload_dict()
    leaves, labels = compute_state_merkle_leaves(payload_dict)
    target_label = f"entry:{entry_id}"
    if target_label not in labels:
        raise KeyError(f"Entry {entry_id!r} not present in state")
    idx = labels.index(target_label)
    return build_merkle_inclusion_proof(leaves, idx)


def verify_entry_against_merkle_root(
    entry: MemoryEntry, proof: MerkleInclusionProof, expected_merkle_root: str
) -> bool:
    return verify_merkle_inclusion_proof(
        entry_merkle_leaf_bytes(entry),
        proof,
        expected_merkle_root,
    )


def _compute_encrypted_envelope_merkle_root(
    epoch_record: ScopeEpochRecord, cell: SealedMatrixCell
) -> str:
    leaves = [
        canonical_json_bytes({"kind": "matrix_epoch", "data": epoch_record.to_dict()}),
        canonical_json_bytes({"kind": "matrix_cell", "data": cell.to_dict()}),
    ]
    return merkle_root_hex(leaves)


def serialize_checkpoint(
    state: GroveState,
    checkpoint_id: str,
    sequence: int,
    parent_checkpoint_sha256: str,
    created_at_utc: str,
    steward_id: str,
    steward_private_seed: bytes,
) -> SerializedCheckpoint:
    """Serialize GroveState to real GRV1 binary bytes with SHA-256, Merkle root, and Ed25519 signature."""
    if steward_id not in state.participants:
        raise ValueError(f"Unknown steward_id: {steward_id}")
    if state.participants[steward_id].role != "steward":
        raise ValueError(f"Participant {steward_id} does not hold 'steward' role")
    if sequence < 1:
        raise ValueError("sequence must be >= 1")
    if len(bytes.fromhex(parent_checkpoint_sha256)) != 32:
        raise ValueError("parent_checkpoint_sha256 must be 64 hex chars (32 bytes)")

    payload_dict = state.to_canonical_payload_dict()
    payload_bytes = canonical_json_bytes(payload_dict)
    payload_sha256 = sha256_hex(payload_bytes)
    leaves, _ = compute_state_merkle_leaves(payload_dict)
    m_root = merkle_root_hex(leaves)

    unsigned_header = CheckpointHeader(
        format_version=GRV_VERSION_1,
        checkpoint_id=checkpoint_id,
        sequence=sequence,
        parent_checkpoint_sha256=parent_checkpoint_sha256,
        created_at_utc=created_at_utc,
        payload_sha256=payload_sha256,
        merkle_root=m_root,
        entry_count=len(state.entries),
        attestation_count=len(state.attestations),
        reversal_count=len(state.reversals),
        steward_id=steward_id,
        steward_signature_hex="",
    )
    header_sig = ed25519_sign(
        canonical_json_bytes(unsigned_header.signing_body()),
        steward_private_seed,
    )
    signed_header = CheckpointHeader(
        format_version=unsigned_header.format_version,
        checkpoint_id=unsigned_header.checkpoint_id,
        sequence=unsigned_header.sequence,
        parent_checkpoint_sha256=unsigned_header.parent_checkpoint_sha256,
        created_at_utc=unsigned_header.created_at_utc,
        payload_sha256=unsigned_header.payload_sha256,
        merkle_root=unsigned_header.merkle_root,
        entry_count=unsigned_header.entry_count,
        attestation_count=unsigned_header.attestation_count,
        reversal_count=unsigned_header.reversal_count,
        steward_id=unsigned_header.steward_id,
        steward_signature_hex=header_sig.hex(),
    )
    header_bytes = canonical_json_bytes(signed_header.to_dict())

    body = (
        _PREFIX_STRUCT.pack(GRV_MAGIC_V1, GRV_VERSION_1, len(header_bytes))
        + header_bytes
        + _LEN_STRUCT.pack(len(payload_bytes))
        + payload_bytes
    )
    trailer = sha256_bytes(body)
    raw_bytes = body + trailer

    return SerializedCheckpoint(
        header=signed_header,
        raw_bytes=raw_bytes,
        payload_bytes=payload_bytes,
        checkpoint_sha256=sha256_hex(raw_bytes),
    )


def serialize_encrypted_checkpoint_v2(
    state: GroveState,
    checkpoint_id: str,
    sequence: int,
    parent_checkpoint_sha256: str,
    created_at_utc: str,
    steward_id: str,
    steward_private_seed: bytes,
    scope: str,
    epoch: int,
    authorized_participants: Sequence[Participant],
) -> SerializedCheckpoint:
    """Serialize & encrypt GroveState into GRV2 using the Encrypted Source Matrix."""
    if steward_id not in state.participants:
        raise ValueError(f"Unknown steward_id: {steward_id}")
    if state.participants[steward_id].role != "steward":
        raise ValueError(f"Participant {steward_id} does not hold 'steward' role")
    if sequence < 1:
        raise ValueError("sequence must be >= 1")
    if len(bytes.fromhex(parent_checkpoint_sha256)) != 32:
        raise ValueError("parent_checkpoint_sha256 must be 64 hex chars (32 bytes)")

    payload_dict = state.to_canonical_payload_dict()
    plaintext_payload_bytes = canonical_json_bytes(payload_dict)

    matrix = EncryptedSourceMatrix(grove_id=state.grove_id)
    epoch_record, dek = matrix.mint_scope_epoch(
        scope=scope,
        epoch=epoch,
        authorized_participants=authorized_participants,
        steward_id=steward_id,
        steward_ed25519_seed=steward_private_seed,
    )
    sealed_cell = matrix.seal_cell_with_dek(
        scope=scope,
        epoch=epoch,
        cell_id=f"checkpoint:{checkpoint_id}",
        plaintext_bytes=plaintext_payload_bytes,
        dek=dek,
    )
    envelope_bytes = canonical_json_bytes(
        {
            "schema": "grove.encrypted_envelope.v2",
            "epoch_record": epoch_record.to_dict(),
            "sealed_cell": sealed_cell.to_dict(),
        }
    )
    envelope_sha256 = sha256_hex(envelope_bytes)
    m_root = _compute_encrypted_envelope_merkle_root(epoch_record, sealed_cell)

    unsigned_header = CheckpointHeader(
        format_version=GRV_VERSION_2,
        checkpoint_id=checkpoint_id,
        sequence=sequence,
        parent_checkpoint_sha256=parent_checkpoint_sha256,
        created_at_utc=created_at_utc,
        payload_sha256=envelope_sha256,
        merkle_root=m_root,
        entry_count=len(state.entries),
        attestation_count=len(state.attestations),
        reversal_count=len(state.reversals),
        encrypted_scope=scope,
        encrypted_epoch=epoch,
        steward_id=steward_id,
        steward_signature_hex="",
    )
    header_sig = ed25519_sign(
        canonical_json_bytes(unsigned_header.signing_body()),
        steward_private_seed,
    )
    signed_header = CheckpointHeader(
        format_version=unsigned_header.format_version,
        checkpoint_id=unsigned_header.checkpoint_id,
        sequence=unsigned_header.sequence,
        parent_checkpoint_sha256=unsigned_header.parent_checkpoint_sha256,
        created_at_utc=unsigned_header.created_at_utc,
        payload_sha256=unsigned_header.payload_sha256,
        merkle_root=unsigned_header.merkle_root,
        entry_count=unsigned_header.entry_count,
        attestation_count=unsigned_header.attestation_count,
        reversal_count=unsigned_header.reversal_count,
        encrypted_scope=unsigned_header.encrypted_scope,
        encrypted_epoch=unsigned_header.encrypted_epoch,
        steward_id=unsigned_header.steward_id,
        steward_signature_hex=header_sig.hex(),
    )
    header_bytes = canonical_json_bytes(signed_header.to_dict())

    body = (
        _PREFIX_STRUCT.pack(GRV_MAGIC_V2, GRV_VERSION_2, len(header_bytes))
        + header_bytes
        + _LEN_STRUCT.pack(len(envelope_bytes))
        + envelope_bytes
    )
    trailer = sha256_bytes(body)
    raw_bytes = body + trailer

    return SerializedCheckpoint(
        header=signed_header,
        raw_bytes=raw_bytes,
        # Marlow fix (Dec 10, 2026): GRV2 is encrypted — do NOT retain the
        # plaintext payload here. Confidentiality applies to raw_bytes only;
        # a SerializedCheckpoint must never carry readable state alongside
        # the encrypted bytes. Callers that need the state must decrypt via
        # verify_and_decrypt_checkpoint_v2. (GRV1 keeps payload_bytes: it is
        # unencrypted by design.)
        payload_bytes=b"",
        checkpoint_sha256=sha256_hex(raw_bytes),
    )


def save_checkpoint_file(raw_bytes: bytes, file_path: str | Path) -> Path:
    """Atomically write exact GRV1/GRV2 checkpoint bytes to disk with fsync."""
    target = Path(file_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".grv_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw_bytes)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return target


def _unpack_and_verify_outer_frame(
    raw_bytes: bytes,
    expected_magic: bytes,
    expected_version: int,
    expected_parent_sha256: Optional[str],
    expected_sequence: Optional[int],
) -> Tuple[CheckpointHeader, bytes, str]:
    min_len = _PREFIX_STRUCT.size + _LEN_STRUCT.size + _TRAILER_LEN
    if len(raw_bytes) < min_len:
        raise TamperDetectedError(
            "TRUNCATED_FRAME",
            f"Checkpoint is too small ({len(raw_bytes)} bytes; minimum {min_len} bytes).",
        )

    magic, version, header_len = _PREFIX_STRUCT.unpack_from(raw_bytes, 0)
    if magic != expected_magic:
        raise TamperDetectedError(
            "BAD_MAGIC",
            f"Invalid magic header {magic!r}; expected {expected_magic!r}.",
        )
    if version != expected_version:
        raise TamperDetectedError(
            "UNSUPPORTED_VERSION",
            f"Unsupported format version {version}; expected {expected_version}.",
        )

    header_start = _PREFIX_STRUCT.size
    header_end = header_start + header_len
    if header_end + _LEN_STRUCT.size + _TRAILER_LEN > len(raw_bytes):
        raise TamperDetectedError(
            "CORRUPT_HEADER_LENGTH",
            f"Declared header length {header_len} exceeds checkpoint bounds.",
        )

    (payload_len,) = _LEN_STRUCT.unpack_from(raw_bytes, header_end)
    payload_start = header_end + _LEN_STRUCT.size
    payload_end = payload_start + payload_len
    expected_total_len = payload_end + _TRAILER_LEN
    if expected_total_len != len(raw_bytes):
        raise TamperDetectedError(
            "FRAME_LENGTH_MISMATCH",
            f"Frame declares {expected_total_len} bytes, actual length is {len(raw_bytes)} bytes.",
        )

    body = raw_bytes[:-_TRAILER_LEN]
    stored_trailer = raw_bytes[-_TRAILER_LEN:]
    computed_trailer = sha256_bytes(body)
    if not constant_time_equal(computed_trailer, stored_trailer):
        raise TamperDetectedError(
            "ENVELOPE_HASH_MISMATCH",
            "Envelope 32-byte SHA-256 trailer mismatch: checkpoint bytes were altered.",
        )

    header_bytes = raw_bytes[header_start:header_end]
    payload_bytes = raw_bytes[payload_start:payload_end]

    try:
        header = CheckpointHeader.from_dict(json.loads(header_bytes.decode("utf-8")))
    except Exception as exc:
        raise TamperDetectedError("INVALID_HEADER_JSON", f"Malformed checkpoint header: {exc}") from exc

    computed_payload_sha256 = sha256_hex(payload_bytes)
    if not constant_time_equal(
        computed_payload_sha256.encode("ascii"),
        header.payload_sha256.encode("ascii"),
    ):
        raise TamperDetectedError(
            "PAYLOAD_HASH_MISMATCH",
            f"Payload SHA-256 mismatch: expected {header.payload_sha256}, got {computed_payload_sha256}.",
        )

    if header.sequence < 1:
        raise TamperDetectedError("INVALID_SEQUENCE", f"Invalid checkpoint sequence {header.sequence}.")
    if expected_parent_sha256 is not None and header.parent_checkpoint_sha256 != expected_parent_sha256:
        raise TamperDetectedError(
            "PARENT_CHAIN_MISMATCH",
            f"Parent hash mismatch: expected {expected_parent_sha256}, got {header.parent_checkpoint_sha256}.",
        )
    if expected_sequence is not None and header.sequence != expected_sequence:
        raise TamperDetectedError(
            "SEQUENCE_MISMATCH",
            f"Sequence mismatch: expected {expected_sequence}, got {header.sequence}.",
        )

    return header, payload_bytes, computed_payload_sha256


def _verify_steward_header(
    header: CheckpointHeader,
    state_participants: Dict[str, Participant],
    trusted_steward_pks: Optional[Dict[str, str]],
) -> None:
    steward = state_participants.get(header.steward_id)
    if steward is None or steward.role != "steward":
        raise TamperDetectedError(
            "UNTRUSTED_STEWARD",
            f"Checkpoint signer {header.steward_id!r} is not a registered steward.",
        )
    if trusted_steward_pks is not None:
        trusted_pk = trusted_steward_pks.get(header.steward_id)
        if trusted_pk is None or trusted_pk != steward.public_key_hex:
            raise TamperDetectedError(
                "STEWARD_KEY_NOT_TRUSTED",
                f"Steward {header.steward_id!r} public key is not in trusted steward registry.",
            )
    try:
        steward_sig = bytes.fromhex(header.steward_signature_hex)
        steward_pk = bytes.fromhex(steward.public_key_hex)
    except ValueError as exc:
        raise TamperDetectedError("MALFORMED_STEWARD_SIGNATURE", str(exc)) from exc
    if not ed25519_verify(steward_sig, canonical_json_bytes(header.signing_body()), steward_pk):
        raise TamperDetectedError(
            "STEWARD_SIGNATURE_INVALID",
            f"Ed25519 signature check failed for checkpoint steward {header.steward_id!r}.",
        )


def _verify_inner_state_and_signatures(
    header: CheckpointHeader,
    state: GroveState,
    payload_bytes: bytes,
) -> int:
    if (
        len(state.entries) != header.entry_count
        or len(state.attestations) != header.attestation_count
        or len(state.reversals) != header.reversal_count
    ):
        raise TamperDetectedError(
            "HEADER_COUNT_MISMATCH",
            "Header entry/attestation/reversal counts do not match deserialized state.",
        )

    verified_sigs = 1  # steward header signature already verified

    # Verify every memory proposal signature
    for entry_id, entry in state.entries.items():
        author = state.participants.get(entry.author_id)
        if author is None:
            raise TamperDetectedError(
                "UNKNOWN_ENTRY_AUTHOR",
                f"Memory entry {entry_id!r} references unknown author {entry.author_id!r}.",
                affected_ids=[entry_id],
            )
        try:
            sig = bytes.fromhex(entry.author_signature_hex)
            pk = bytes.fromhex(author.public_key_hex)
        except ValueError as exc:
            raise TamperDetectedError("MALFORMED_ENTRY_SIGNATURE", str(exc), [entry_id]) from exc
        if not ed25519_verify(sig, canonical_json_bytes(entry.signing_body()), pk):
            raise TamperDetectedError(
                "ENTRY_SIGNATURE_INVALID",
                f"Ed25519 signature check failed for entry {entry_id!r} by {entry.author_id!r}.",
                affected_ids=[entry_id],
            )
        verified_sigs += 1

    # Verify every community attestation/challenge signature
    for att in state.attestations:
        if att.entry_id not in state.entries:
            raise TamperDetectedError(
                "DANGLING_ATTESTATION",
                f"Attestation {att.attestation_id!r} targets unknown entry {att.entry_id!r}.",
                affected_ids=[att.attestation_id],
            )
        actor = state.participants.get(att.actor_id)
        if actor is None:
            raise TamperDetectedError(
                "UNKNOWN_ATTESTATION_ACTOR",
                f"Attestation {att.attestation_id!r} references unknown actor {att.actor_id!r}.",
                affected_ids=[att.attestation_id],
            )
        if actor.kind != att.actor_kind:
            raise TamperDetectedError(
                "ACTOR_KIND_MISMATCH",
                f"Attestation {att.attestation_id!r} claims kind {att.actor_kind!r}, registry has {actor.kind!r}.",
                affected_ids=[att.attestation_id],
            )
        try:
            sig = bytes.fromhex(att.signature_hex)
            pk = bytes.fromhex(actor.public_key_hex)
        except ValueError as exc:
            raise TamperDetectedError("MALFORMED_ATTESTATION_SIGNATURE", str(exc), [att.attestation_id]) from exc
        if not ed25519_verify(sig, canonical_json_bytes(att.signing_body()), pk):
            raise TamperDetectedError(
                "ATTESTATION_SIGNATURE_INVALID",
                f"Ed25519 signature check failed for attestation {att.attestation_id!r} by {att.actor_id!r}.",
                affected_ids=[att.attestation_id],
            )
        verified_sigs += 1

    # Verify every ReversalNode signature, authorization policy, and cascade accuracy
    for rev in state.reversals:
        if rev.target_entry_id not in state.entries:
            raise TamperDetectedError(
                "DANGLING_REVERSAL",
                f"ReversalNode {rev.reversal_id!r} targets unknown entry {rev.target_entry_id!r}.",
                affected_ids=[rev.reversal_id],
            )
        target_entry = state.entries[rev.target_entry_id]
        initiator = state.participants.get(rev.initiator_id)
        if initiator is None or initiator.kind != rev.initiator_kind:
            raise TamperDetectedError(
                "UNKNOWN_REVERSAL_INITIATOR",
                f"Invalid initiator {rev.initiator_id!r} on reversal {rev.reversal_id!r}.",
                affected_ids=[rev.reversal_id],
            )
        if not ed25519_verify(
            bytes.fromhex(rev.initiator_signature_hex),
            canonical_json_bytes(rev.initiator_signing_body()),
            bytes.fromhex(initiator.public_key_hex),
        ):
            raise TamperDetectedError(
                "REVERSAL_SIGNATURE_INVALID",
                f"Initiator Ed25519 signature failed for reversal {rev.reversal_id!r}.",
                affected_ids=[rev.reversal_id],
            )
        verified_sigs += 1

        if rev.co_signer_id is not None:
            if rev.co_signer_id == rev.initiator_id:
                raise TamperDetectedError(
                    "REVERSAL_SELF_COSIGN",
                    f"Reversal {rev.reversal_id!r} has identical initiator and co-signer.",
                    affected_ids=[rev.reversal_id],
                )
            cosigner = state.participants.get(rev.co_signer_id)
            if cosigner is None or cosigner.kind != rev.co_signer_kind or not rev.co_signer_signature_hex:
                raise TamperDetectedError(
                    "INVALID_REVERSAL_COSIGNER",
                    f"Malformed co-signer on reversal {rev.reversal_id!r}.",
                    affected_ids=[rev.reversal_id],
                )
            if not ed25519_verify(
                bytes.fromhex(rev.co_signer_signature_hex),
                canonical_json_bytes(rev.co_signer_signing_body()),
                bytes.fromhex(cosigner.public_key_hex),
            ):
                raise TamperDetectedError(
                    "REVERSAL_COSIGN_SIGNATURE_INVALID",
                    f"Co-signer Ed25519 signature failed for reversal {rev.reversal_id!r}.",
                    affected_ids=[rev.reversal_id],
                )
            verified_sigs += 1
        else:
            # Verify whether target had met community quorum prior to reversals; if so, co-signer was mandatory
            pre_rev_quorum = evaluate_entry_quorum(
                entry=target_entry,
                attestations=state.attestations,
                participants=state.participants,
                policy=state.policy,
                entries=state.entries,
                reversals=[],
            )
            if pre_rev_quorum["quorum_met"]:
                raise TamperDetectedError(
                    "UNAUTHORIZED_REVERSAL_IN_CHECKPOINT",
                    f"Reversal {rev.reversal_id!r} retracts canonical entry {target_entry.entry_id!r} without required co-signer.",
                    affected_ids=[rev.reversal_id],
                )

        if rev.co_signer_id is not None and state.policy.require_human_co_sign:
            cosigner = state.participants[rev.co_signer_id]
            if initiator.kind != "human" and cosigner.kind != "human":
                raise TamperDetectedError(
                    "UNAUTHORIZED_REVERSAL_IN_CHECKPOINT",
                    f"Reversal {rev.reversal_id!r} lacks required human signer.",
                    affected_ids=[rev.reversal_id],
                )

        expected_cascade = compute_reversal_cascade(state.entries, rev.target_entry_id)
        if tuple(rev.affected_downstream_ids) != expected_cascade:
            raise TamperDetectedError(
                "REVERSAL_CASCADE_MISMATCH",
                f"Reversal {rev.reversal_id!r} cascade mismatch: stored={rev.affected_downstream_ids}, computed={expected_cascade}.",
                affected_ids=[rev.reversal_id],
            )

    # Verify causal DAG acyclicity and deterministic topological status
    try:
        topo_order = verify_dag_acyclic_and_toposort(state.entries)
    except FeedbackLoopError as exc:
        raise TamperDetectedError("CAUSAL_CYCLE_DETECTED", exc.detail, exc.cycle_path) from exc

    retracted_ids = {r.target_entry_id for r in state.reversals}
    for eid in topo_order:
        entry = state.entries[eid]
        if entry.supersedes_entry_id is not None and entry.supersedes_entry_id not in state.entries:
            raise TamperDetectedError(
                "DANGLING_SUPERSESSION",
                f"Entry {eid!r} supersedes unknown entry {entry.supersedes_entry_id!r}.",
                affected_ids=[eid],
            )
        for dep_id in entry.derived_from_entry_ids:
            if dep_id not in state.entries:
                raise TamperDetectedError(
                    "DANGLING_DEPENDENCY",
                    f"Entry {eid!r} derives from unknown entry {dep_id!r}.",
                    affected_ids=[eid],
                )

        q = evaluate_entry_quorum(
            entry=entry,
            attestations=state.attestations,
            participants=state.participants,
            policy=state.policy,
            entries=state.entries,
            reversals=state.reversals,
        )
        upstream_compromised = any(
            state.entries[dep_id].status in ("RETRACTED", "CONTESTED", "TAINTED")
            for dep_id in entry.derived_from_entry_ids
        )

        if eid in retracted_ids:
            if entry.status != "RETRACTED":
                raise TamperDetectedError(
                    "REVERSAL_STATUS_MISMATCH",
                    f"Entry {eid!r} has reversal node but status is {entry.status!r}.",
                    affected_ids=[eid],
                )
        elif q["active_challenge_ids"]:
            if entry.status != "CONTESTED":
                raise TamperDetectedError(
                    "CHALLENGE_STATUS_MISMATCH",
                    f"Entry {eid!r} has active challenges but status is {entry.status!r}.",
                    affected_ids=[eid],
                )
        elif upstream_compromised:
            if entry.status != "TAINTED":
                raise TamperDetectedError(
                    "CASCADE_TAINT_MISMATCH",
                    f"Entry {eid!r} depends on compromised upstream but status is {entry.status!r}.",
                    affected_ids=[eid],
                )
        elif q["quorum_met"]:
            if entry.status == "SUPERSEDED":
                has_successor = any(
                    other.supersedes_entry_id == eid
                    and other.status in ("CANONICAL", "SUPERSEDED", "CONTESTED", "RETRACTED")
                    for other in state.entries.values()
                )
                if not has_successor:
                    raise TamperDetectedError(
                        "INVALID_SUPERSEDED_STATE",
                        f"Entry {eid!r} marked SUPERSEDED without successor entry.",
                        affected_ids=[eid],
                    )
            elif entry.status != "CANONICAL":
                raise TamperDetectedError(
                    "QUORUM_STATUS_MISMATCH",
                    f"Entry {eid!r} satisfied quorum but has status {entry.status!r}.",
                    affected_ids=[eid],
                )
        else:
            if entry.status == "CANONICAL":
                raise TamperDetectedError(
                    "QUORUM_INVARIANT_VIOLATION",
                    f"Entry {eid!r} is marked CANONICAL without meeting community quorum: {q}",
                    affected_ids=[eid],
                )
            if entry.status != "PROPOSED":
                raise TamperDetectedError(
                    "INVALID_UNMET_STATUS",
                    f"Entry {eid!r} without quorum/challenges has unexpected status {entry.status!r}.",
                    affected_ids=[eid],
                )

    re_encoded_payload = canonical_json_bytes(state.to_canonical_payload_dict())
    if re_encoded_payload != payload_bytes:
        raise TamperDetectedError(
            "ROUND_TRIP_PARITY_FAILED",
            "Re-serialized restored GroveState does not match original payload bytes.",
        )

    return verified_sigs


def verify_and_deserialize_checkpoint(
    raw_bytes: bytes,
    trusted_steward_pks: Optional[Dict[str, str]] = None,
    expected_parent_sha256: Optional[str] = None,
    expected_sequence: Optional[int] = None,
) -> VerifiedRestoreResult:
    """Strictly verify GRV1 checkpoint bytes and deserialize fresh GroveState."""
    header, payload_bytes, computed_payload_sha256 = _unpack_and_verify_outer_frame(
        raw_bytes,
        expected_magic=GRV_MAGIC_V1,
        expected_version=GRV_VERSION_1,
        expected_parent_sha256=expected_parent_sha256,
        expected_sequence=expected_sequence,
    )

    try:
        payload_dict = json.loads(payload_bytes.decode("utf-8"))
        state = GroveState.from_payload_dict(payload_dict)
    except Exception as exc:
        raise TamperDetectedError("INVALID_PAYLOAD_JSON", f"Malformed state payload: {exc}") from exc

    leaves, _ = compute_state_merkle_leaves(payload_dict)
    computed_merkle_root = merkle_root_hex(leaves)
    if not constant_time_equal(
        computed_merkle_root.encode("ascii"),
        header.merkle_root.encode("ascii"),
    ):
        raise TamperDetectedError(
            "MERKLE_ROOT_MISMATCH",
            f"Merkle root mismatch: header={header.merkle_root}, computed={computed_merkle_root}.",
        )

    _verify_steward_header(header, state.participants, trusted_steward_pks)
    verified_sigs = _verify_inner_state_and_signatures(header, state, payload_bytes)

    return VerifiedRestoreResult(
        header=header,
        state=state,
        checkpoint_sha256=sha256_hex(raw_bytes),
        payload_sha256=computed_payload_sha256,
        merkle_root=computed_merkle_root,
        byte_size=len(raw_bytes),
        round_trip_byte_parity=True,
        verified_signatures=verified_sigs,
        encrypted=False,
    )


def verify_and_decrypt_checkpoint_v2(
    raw_bytes: bytes,
    participant_id: str,
    participant_x25519_private: bytes,
    participant_x25519_public: bytes,
    trusted_steward_pks: Optional[Dict[str, str]] = None,
    expected_parent_sha256: Optional[str] = None,
    expected_sequence: Optional[int] = None,
) -> VerifiedRestoreResult:
    """Verify outer GRV2 frame, unwrap epoch DEK via X25519, decrypt ChaCha20-Poly1305 payload,
    and run full inner cryptographic + causal + parity verification."""
    header, envelope_bytes, computed_envelope_sha256 = _unpack_and_verify_outer_frame(
        raw_bytes,
        expected_magic=GRV_MAGIC_V2,
        expected_version=GRV_VERSION_2,
        expected_parent_sha256=expected_parent_sha256,
        expected_sequence=expected_sequence,
    )

    try:
        env_dict = json.loads(envelope_bytes.decode("utf-8"))
        if env_dict.get("schema") != "grove.encrypted_envelope.v2":
            raise ValueError("Unsupported encrypted envelope schema")
        epoch_record = ScopeEpochRecord.from_dict(env_dict["epoch_record"])
        sealed_cell = SealedMatrixCell.from_dict(env_dict["sealed_cell"])
    except Exception as exc:
        raise TamperDetectedError("INVALID_ENCRYPTED_ENVELOPE", str(exc)) from exc

    # Marlow fix (Dec 10, 2026): the outer header's claimed encrypted scope/epoch
    # must agree with the envelope's epoch record AND the sealed cell. A header
    # that names one scope/epoch while the envelope carries another is a scope
    # or epoch swap, not a valid checkpoint — reject it before decrypting.
    if (
        header.encrypted_scope != epoch_record.scope
        or header.encrypted_epoch != epoch_record.epoch
        or header.encrypted_scope != sealed_cell.scope
        or header.encrypted_epoch != sealed_cell.epoch
    ):
        raise TamperDetectedError(
            "ENCRYPTED_SCOPE_EPOCH_MISMATCH",
            f"Header encrypted scope/epoch ({header.encrypted_scope!r}/{header.encrypted_epoch!r}) "
            f"does not match envelope epoch record ({epoch_record.scope!r}/{epoch_record.epoch!r}) "
            f"and sealed cell ({sealed_cell.scope!r}/{sealed_cell.epoch!r}).",
        )

    computed_merkle_root = _compute_encrypted_envelope_merkle_root(epoch_record, sealed_cell)
    if not constant_time_equal(
        computed_merkle_root.encode("ascii"),
        header.merkle_root.encode("ascii"),
    ):
        raise TamperDetectedError(
            "MERKLE_ROOT_MISMATCH",
            f"Encrypted envelope Merkle root mismatch: header={header.merkle_root}, computed={computed_merkle_root}.",
        )

    if trusted_steward_pks is not None:
        trusted_pk = trusted_steward_pks.get(header.steward_id)
        if not trusted_pk:
            raise TamperDetectedError(
                "STEWARD_KEY_NOT_TRUSTED",
                f"Steward {header.steward_id!r} not in trusted steward registry.",
            )
        if not ed25519_verify(
            bytes.fromhex(header.steward_signature_hex),
            canonical_json_bytes(header.signing_body()),
            bytes.fromhex(trusted_pk),
        ):
            raise TamperDetectedError(
                "STEWARD_SIGNATURE_INVALID",
                f"Outer GRV2 steward Ed25519 check failed for {header.steward_id!r}.",
            )

    matrix = EncryptedSourceMatrix(grove_id=epoch_record.grove_id)
    matrix.epochs[(epoch_record.scope, epoch_record.epoch)] = epoch_record
    matrix.cells[sealed_cell.cell_id] = sealed_cell

    plaintext_payload_bytes = matrix.open_cell_for_participant(
        cell_id=sealed_cell.cell_id,
        participant_id=participant_id,
        participant_x25519_private=participant_x25519_private,
        participant_x25519_public=participant_x25519_public,
        trusted_steward_pks=trusted_steward_pks,
    )

    try:
        payload_dict = json.loads(plaintext_payload_bytes.decode("utf-8"))
        state = GroveState.from_payload_dict(payload_dict)
    except Exception as exc:
        raise TamperDetectedError("INVALID_PAYLOAD_JSON", f"Malformed decrypted state payload: {exc}") from exc

    _verify_steward_header(header, state.participants, trusted_steward_pks)
    verified_sigs = _verify_inner_state_and_signatures(header, state, plaintext_payload_bytes)

    return VerifiedRestoreResult(
        header=header,
        state=state,
        checkpoint_sha256=sha256_hex(raw_bytes),
        payload_sha256=computed_envelope_sha256,
        merkle_root=computed_merkle_root,
        byte_size=len(raw_bytes),
        round_trip_byte_parity=True,
        verified_signatures=verified_sigs,
        encrypted=True,
    )


def restore_checkpoint_file(
    file_path: str | Path,
    trusted_steward_pks: Optional[Dict[str, str]] = None,
    expected_parent_sha256: Optional[str] = None,
    expected_sequence: Optional[int] = None,
    participant_id: Optional[str] = None,
    participant_x25519_private: Optional[bytes] = None,
    participant_x25519_public: Optional[bytes] = None,
) -> VerifiedRestoreResult:
    raw_bytes = Path(file_path).read_bytes()
    if raw_bytes[:4] == GRV_MAGIC_V2:
        if not (participant_id and participant_x25519_private and participant_x25519_public):
            raise ValueError("GRV2 encrypted checkpoint requires participant X25519 credentials.")
        return verify_and_decrypt_checkpoint_v2(
            raw_bytes=raw_bytes,
            participant_id=participant_id,
            participant_x25519_private=participant_x25519_private,
            participant_x25519_public=participant_x25519_public,
            trusted_steward_pks=trusted_steward_pks,
            expected_parent_sha256=expected_parent_sha256,
            expected_sequence=expected_sequence,
        )
    return verify_and_deserialize_checkpoint(
        raw_bytes=raw_bytes,
        trusted_steward_pks=trusted_steward_pks,
        expected_parent_sha256=expected_parent_sha256,
        expected_sequence=expected_sequence,
    )


def verify_checkpoint_chain(
    raw_checkpoints: Sequence[bytes],
    trusted_steward_pks: Optional[Dict[str, str]] = None,
    participant_id: Optional[str] = None,
    participant_x25519_private: Optional[bytes] = None,
    participant_x25519_public: Optional[bytes] = None,
) -> List[VerifiedRestoreResult]:
    """Verify an ordered mixed chain of GRV1 and/or GRV2 checkpoints from genesis forward."""
    if not raw_checkpoints:
        return []
    results: List[VerifiedRestoreResult] = []
    expected_parent = GENESIS_PARENT_SHA256
    for idx, cp_bytes in enumerate(raw_checkpoints, start=1):
        if cp_bytes[:4] == GRV_MAGIC_V2:
            if not (participant_id and participant_x25519_private and participant_x25519_public):
                raise ValueError(
                    "Mixed/encrypted chain contains GRV2 checkpoint; participant X25519 credentials required."
                )
            res = verify_and_decrypt_checkpoint_v2(
                raw_bytes=cp_bytes,
                participant_id=participant_id,
                participant_x25519_private=participant_x25519_private,
                participant_x25519_public=participant_x25519_public,
                trusted_steward_pks=trusted_steward_pks,
                expected_parent_sha256=expected_parent,
                expected_sequence=idx,
            )
        else:
            res = verify_and_deserialize_checkpoint(
                raw_bytes=cp_bytes,
                trusted_steward_pks=trusted_steward_pks,
                expected_parent_sha256=expected_parent,
                expected_sequence=idx,
            )
        results.append(res)
        expected_parent = res.checkpoint_sha256
    return results
