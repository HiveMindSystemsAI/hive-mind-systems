"""Strict typed models, causal/quorum rules, reversal nodes, and domain exceptions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


class GroveError(Exception):
    """Base error for Grove Memory operations."""


class TamperDetectedError(GroveError):
    """Raised when serialized checkpoint bytes, hashes, Merkle roots, or signatures fail verification."""

    def __init__(
        self,
        reason_code: str,
        detail: str,
        affected_ids: Optional[List[str]] = None,
    ) -> None:
        self.reason_code = reason_code
        self.detail = detail
        self.affected_ids = affected_ids or []
        super().__init__(f"[{reason_code}] {detail}")


class FeedbackLoopError(GroveError):
    """Raised when a causal cycle, echo-chamber self-bootstrap, or tainted-ancestor loop is detected."""

    def __init__(self, reason_code: str, detail: str, cycle_path: Optional[List[str]] = None) -> None:
        self.reason_code = reason_code
        self.detail = detail
        self.cycle_path = cycle_path or []
        super().__init__(f"[{reason_code}] {detail}")


class DecryptionError(GroveError):
    """Raised when encrypted source matrix or GRV2 decryption fails or actor lacks access."""

    def __init__(self, reason_code: str, detail: str) -> None:
        self.reason_code = reason_code
        self.detail = detail
        super().__init__(f"[{reason_code}] {detail}")


class AuthorizationError(GroveError):
    """Raised when an actor attempts a disallowed role or self-approval action."""


class QuorumNotMetError(GroveError):
    """Raised when attempting to promote a memory that has not achieved community quorum."""


class BridgeTransportError(GroveError):
    """Raised when a Meko bridge transport call fails."""


VALID_PARTICIPANT_KINDS = ("human", "agent")
VALID_PARTICIPANT_ROLES = ("contributor", "verifier", "steward")
VALID_ENTRY_STATUSES = (
    "PROPOSED",
    "CANONICAL",
    "CONTESTED",
    "SUPERSEDED",
    "TAINTED",
    "RETRACTED",
)
VALID_DECISIONS = ("APPROVE", "CHALLENGE", "WITHDRAW_CHALLENGE")
VALID_REVERSAL_KINDS = ("RETRACT", "QUARANTINE_CASCADE", "ROLLBACK_RESTORE")


@dataclass(frozen=True)
class Participant:
    participant_id: str
    kind: str
    display_name: str
    role: str
    public_key_hex: str
    x25519_public_key_hex: str = ""
    meko_account_id: str = ""

    def __post_init__(self) -> None:
        if not self.participant_id:
            raise ValueError("participant_id cannot be empty")
        if self.kind not in VALID_PARTICIPANT_KINDS:
            raise ValueError(f"Invalid participant kind: {self.kind}")
        if self.role not in VALID_PARTICIPANT_ROLES:
            raise ValueError(f"Invalid participant role: {self.role}")
        if len(bytes.fromhex(self.public_key_hex)) != 32:
            raise ValueError("public_key_hex must decode to 32 bytes")
        if self.x25519_public_key_hex and len(bytes.fromhex(self.x25519_public_key_hex)) != 32:
            raise ValueError("x25519_public_key_hex must decode to 32 bytes")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "participant_id": self.participant_id,
            "kind": self.kind,
            "display_name": self.display_name,
            "role": self.role,
            "public_key_hex": self.public_key_hex,
            "x25519_public_key_hex": self.x25519_public_key_hex,
            "meko_account_id": self.meko_account_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Participant":
        return cls(
            participant_id=str(data["participant_id"]),
            kind=str(data["kind"]),
            display_name=str(data["display_name"]),
            role=str(data["role"]),
            public_key_hex=str(data["public_key_hex"]),
            x25519_public_key_hex=str(data.get("x25519_public_key_hex", "")),
            meko_account_id=str(data.get("meko_account_id", "")),
        )


@dataclass(frozen=True)
class QuorumPolicy:
    min_approvals: int = 2
    require_human_co_sign: bool = True
    allow_self_approval: bool = False
    active_challenge_blocks: bool = True
    require_canonical_dependencies: bool = True

    def __post_init__(self) -> None:
        if self.min_approvals < 1:
            raise ValueError("min_approvals must be >= 1")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "min_approvals": int(self.min_approvals),
            "require_human_co_sign": bool(self.require_human_co_sign),
            "allow_self_approval": bool(self.allow_self_approval),
            "active_challenge_blocks": bool(self.active_challenge_blocks),
            "require_canonical_dependencies": bool(self.require_canonical_dependencies),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "QuorumPolicy":
        return cls(
            min_approvals=int(data["min_approvals"]),
            require_human_co_sign=bool(data["require_human_co_sign"]),
            allow_self_approval=bool(data["allow_self_approval"]),
            active_challenge_blocks=bool(data["active_challenge_blocks"]),
            require_canonical_dependencies=bool(data.get("require_canonical_dependencies", True)),
        )


@dataclass
class MemoryEntry:
    entry_id: str
    revision: int
    topic_key: str
    content: str
    scope: str
    author_id: str
    evidence_refs: Tuple[str, ...]
    supersedes_entry_id: Optional[str]
    created_at_utc: str
    derived_from_entry_ids: Tuple[str, ...] = ()
    epoch: int = 1
    status: str = "PROPOSED"
    author_signature_hex: str = ""
    meko_memory_id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.status not in VALID_ENTRY_STATUSES:
            raise ValueError(f"Invalid status: {self.status}")
        if self.revision < 1:
            raise ValueError("revision must be >= 1")
        if self.epoch < 1:
            raise ValueError("epoch must be >= 1")

    def signing_body(self) -> Dict[str, Any]:
        return {
            "type": "GROVE_MEMORY_PROPOSAL_V2",
            "entry_id": self.entry_id,
            "revision": int(self.revision),
            "topic_key": self.topic_key,
            "content": self.content,
            "scope": self.scope,
            "author_id": self.author_id,
            "evidence_refs": list(self.evidence_refs),
            "supersedes_entry_id": self.supersedes_entry_id,
            "derived_from_entry_ids": list(self.derived_from_entry_ids),
            "epoch": int(self.epoch),
            "created_at_utc": self.created_at_utc,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "revision": int(self.revision),
            "topic_key": self.topic_key,
            "content": self.content,
            "scope": self.scope,
            "author_id": self.author_id,
            "evidence_refs": list(self.evidence_refs),
            "supersedes_entry_id": self.supersedes_entry_id,
            "derived_from_entry_ids": list(self.derived_from_entry_ids),
            "epoch": int(self.epoch),
            "created_at_utc": self.created_at_utc,
            "status": self.status,
            "author_signature_hex": self.author_signature_hex,
            "meko_memory_id": self.meko_memory_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            revision=int(data["revision"]),
            topic_key=str(data["topic_key"]),
            content=str(data["content"]),
            scope=str(data["scope"]),
            author_id=str(data["author_id"]),
            evidence_refs=tuple(str(x) for x in data.get("evidence_refs", [])),
            supersedes_entry_id=(
                str(data["supersedes_entry_id"])
                if data.get("supersedes_entry_id") is not None
                else None
            ),
            derived_from_entry_ids=tuple(str(x) for x in data.get("derived_from_entry_ids", [])),
            epoch=int(data.get("epoch", 1)),
            created_at_utc=str(data["created_at_utc"]),
            status=str(data["status"]),
            author_signature_hex=str(data["author_signature_hex"]),
            meko_memory_id=(
                str(data["meko_memory_id"])
                if data.get("meko_memory_id") is not None
                else None
            ),
        )


@dataclass(frozen=True)
class Attestation:
    attestation_id: str
    entry_id: str
    actor_id: str
    actor_kind: str
    decision: str
    note: str
    created_at_utc: str
    target_challenge_id: Optional[str] = None
    signature_hex: str = ""

    def __post_init__(self) -> None:
        if self.actor_kind not in VALID_PARTICIPANT_KINDS:
            raise ValueError(f"Invalid actor_kind: {self.actor_kind}")
        if self.decision not in VALID_DECISIONS:
            raise ValueError(f"Invalid decision: {self.decision}")

    def signing_body(self) -> Dict[str, Any]:
        return {
            "type": "GROVE_ATTESTATION_V1",
            "attestation_id": self.attestation_id,
            "entry_id": self.entry_id,
            "actor_id": self.actor_id,
            "actor_kind": self.actor_kind,
            "decision": self.decision,
            "note": self.note,
            "created_at_utc": self.created_at_utc,
            "target_challenge_id": self.target_challenge_id,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "attestation_id": self.attestation_id,
            "entry_id": self.entry_id,
            "actor_id": self.actor_id,
            "actor_kind": self.actor_kind,
            "decision": self.decision,
            "note": self.note,
            "created_at_utc": self.created_at_utc,
            "target_challenge_id": self.target_challenge_id,
            "signature_hex": self.signature_hex,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Attestation":
        return cls(
            attestation_id=str(data["attestation_id"]),
            entry_id=str(data["entry_id"]),
            actor_id=str(data["actor_id"]),
            actor_kind=str(data["actor_kind"]),
            decision=str(data["decision"]),
            note=str(data["note"]),
            created_at_utc=str(data["created_at_utc"]),
            target_challenge_id=(
                str(data["target_challenge_id"])
                if data.get("target_challenge_id") is not None
                else None
            ),
            signature_hex=str(data["signature_hex"]),
        )


@dataclass(frozen=True)
class ReversalNode:
    """First-class non-destructive reversal / retraction node in the causal memory DAG."""

    reversal_id: str
    target_entry_id: str
    reversal_kind: str
    reason: str
    initiator_id: str
    initiator_kind: str
    created_at_utc: str
    affected_downstream_ids: Tuple[str, ...] = ()
    target_checkpoint_sha256: Optional[str] = None
    co_signer_id: Optional[str] = None
    co_signer_kind: Optional[str] = None
    initiator_signature_hex: str = ""
    co_signer_signature_hex: Optional[str] = None

    def __post_init__(self) -> None:
        if self.reversal_kind not in VALID_REVERSAL_KINDS:
            raise ValueError(f"Invalid reversal_kind: {self.reversal_kind}")
        if self.initiator_kind not in VALID_PARTICIPANT_KINDS:
            raise ValueError(f"Invalid initiator_kind: {self.initiator_kind}")
        if self.co_signer_kind is not None and self.co_signer_kind not in VALID_PARTICIPANT_KINDS:
            raise ValueError(f"Invalid co_signer_kind: {self.co_signer_kind}")

    def initiator_signing_body(self) -> Dict[str, Any]:
        return {
            "type": "GROVE_REVERSAL_NODE_V1",
            "reversal_id": self.reversal_id,
            "target_entry_id": self.target_entry_id,
            "reversal_kind": self.reversal_kind,
            "reason": self.reason,
            "initiator_id": self.initiator_id,
            "initiator_kind": self.initiator_kind,
            "target_checkpoint_sha256": self.target_checkpoint_sha256,
            "created_at_utc": self.created_at_utc,
        }

    def co_signer_signing_body(self) -> Dict[str, Any]:
        return {
            "type": "GROVE_REVERSAL_COSIGN_V1",
            "reversal_core": self.initiator_signing_body(),
            "initiator_signature_hex": self.initiator_signature_hex,
            "co_signer_id": self.co_signer_id,
            "co_signer_kind": self.co_signer_kind,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reversal_id": self.reversal_id,
            "target_entry_id": self.target_entry_id,
            "reversal_kind": self.reversal_kind,
            "reason": self.reason,
            "initiator_id": self.initiator_id,
            "initiator_kind": self.initiator_kind,
            "created_at_utc": self.created_at_utc,
            "affected_downstream_ids": list(self.affected_downstream_ids),
            "target_checkpoint_sha256": self.target_checkpoint_sha256,
            "co_signer_id": self.co_signer_id,
            "co_signer_kind": self.co_signer_kind,
            "initiator_signature_hex": self.initiator_signature_hex,
            "co_signer_signature_hex": self.co_signer_signature_hex,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReversalNode":
        return cls(
            reversal_id=str(data["reversal_id"]),
            target_entry_id=str(data["target_entry_id"]),
            reversal_kind=str(data["reversal_kind"]),
            reason=str(data["reason"]),
            initiator_id=str(data["initiator_id"]),
            initiator_kind=str(data["initiator_kind"]),
            created_at_utc=str(data["created_at_utc"]),
            affected_downstream_ids=tuple(str(x) for x in data.get("affected_downstream_ids", [])),
            target_checkpoint_sha256=(
                str(data["target_checkpoint_sha256"])
                if data.get("target_checkpoint_sha256") is not None
                else None
            ),
            co_signer_id=(
                str(data["co_signer_id"]) if data.get("co_signer_id") is not None else None
            ),
            co_signer_kind=(
                str(data["co_signer_kind"]) if data.get("co_signer_kind") is not None else None
            ),
            initiator_signature_hex=str(data["initiator_signature_hex"]),
            co_signer_signature_hex=(
                str(data["co_signer_signature_hex"])
                if data.get("co_signer_signature_hex") is not None
                else None
            ),
        )


@dataclass(frozen=True)
class CheckpointHeader:
    format_version: int
    checkpoint_id: str
    sequence: int
    parent_checkpoint_sha256: str
    created_at_utc: str
    payload_sha256: str
    merkle_root: str
    entry_count: int
    attestation_count: int
    steward_id: str
    reversal_count: int = 0
    encrypted_scope: Optional[str] = None
    encrypted_epoch: Optional[int] = None
    steward_signature_hex: str = ""

    def signing_body(self) -> Dict[str, Any]:
        return {
            "type": "GROVE_CHECKPOINT_HEADER_V2",
            "format_version": int(self.format_version),
            "checkpoint_id": self.checkpoint_id,
            "sequence": int(self.sequence),
            "parent_checkpoint_sha256": self.parent_checkpoint_sha256,
            "created_at_utc": self.created_at_utc,
            "payload_sha256": self.payload_sha256,
            "merkle_root": self.merkle_root,
            "entry_count": int(self.entry_count),
            "attestation_count": int(self.attestation_count),
            "reversal_count": int(self.reversal_count),
            "encrypted_scope": self.encrypted_scope,
            "encrypted_epoch": self.encrypted_epoch,
            "steward_id": self.steward_id,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "format_version": int(self.format_version),
            "checkpoint_id": self.checkpoint_id,
            "sequence": int(self.sequence),
            "parent_checkpoint_sha256": self.parent_checkpoint_sha256,
            "created_at_utc": self.created_at_utc,
            "payload_sha256": self.payload_sha256,
            "merkle_root": self.merkle_root,
            "entry_count": int(self.entry_count),
            "attestation_count": int(self.attestation_count),
            "reversal_count": int(self.reversal_count),
            "encrypted_scope": self.encrypted_scope,
            "encrypted_epoch": self.encrypted_epoch,
            "steward_id": self.steward_id,
            "steward_signature_hex": self.steward_signature_hex,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CheckpointHeader":
        return cls(
            format_version=int(data["format_version"]),
            checkpoint_id=str(data["checkpoint_id"]),
            sequence=int(data["sequence"]),
            parent_checkpoint_sha256=str(data["parent_checkpoint_sha256"]),
            created_at_utc=str(data["created_at_utc"]),
            payload_sha256=str(data["payload_sha256"]),
            merkle_root=str(data["merkle_root"]),
            entry_count=int(data["entry_count"]),
            attestation_count=int(data["attestation_count"]),
            reversal_count=int(data.get("reversal_count", 0)),
            encrypted_scope=(
                str(data["encrypted_scope"])
                if data.get("encrypted_scope") is not None
                else None
            ),
            encrypted_epoch=(
                int(data["encrypted_epoch"])
                if data.get("encrypted_epoch") is not None
                else None
            ),
            steward_id=str(data["steward_id"]),
            steward_signature_hex=str(data["steward_signature_hex"]),
        )


@dataclass
class GroveState:
    grove_id: str
    policy: QuorumPolicy
    participants: Dict[str, Participant] = field(default_factory=dict)
    entries: Dict[str, MemoryEntry] = field(default_factory=dict)
    attestations: List[Attestation] = field(default_factory=list)
    reversals: List[ReversalNode] = field(default_factory=list)

    def to_canonical_payload_dict(self) -> Dict[str, Any]:
        sorted_participants = [
            self.participants[pid].to_dict() for pid in sorted(self.participants.keys())
        ]
        sorted_entries = [
            self.entries[eid].to_dict() for eid in sorted(self.entries.keys())
        ]
        sorted_attestations = [
            att.to_dict()
            for att in sorted(
                self.attestations, key=lambda a: (a.created_at_utc, a.attestation_id)
            )
        ]
        sorted_reversals = [
            rev.to_dict()
            for rev in sorted(
                self.reversals, key=lambda r: (r.created_at_utc, r.reversal_id)
            )
        ]
        return {
            "schema": "grove.state.v2",
            "grove_id": self.grove_id,
            "policy": self.policy.to_dict(),
            "participants": sorted_participants,
            "entries": sorted_entries,
            "attestations": sorted_attestations,
            "reversals": sorted_reversals,
        }

    @classmethod
    def from_payload_dict(cls, data: Dict[str, Any]) -> "GroveState":
        if data.get("schema") not in ("grove.state.v1", "grove.state.v2"):
            raise ValueError(f"Unsupported GroveState schema: {data.get('schema')}")

        participants: Dict[str, Participant] = {}
        for p_raw in data["participants"]:
            p = Participant.from_dict(p_raw)
            if p.participant_id in participants:
                raise ValueError(f"Duplicate participant_id in payload: {p.participant_id!r}")
            participants[p.participant_id] = p

        entries: Dict[str, MemoryEntry] = {}
        for e_raw in data["entries"]:
            e = MemoryEntry.from_dict(e_raw)
            if e.entry_id in entries:
                raise ValueError(f"Duplicate entry_id in payload: {e.entry_id!r}")
            entries[e.entry_id] = e

        attestations: List[Attestation] = []
        seen_att_ids = set()
        for a_raw in data["attestations"]:
            a = Attestation.from_dict(a_raw)
            if a.attestation_id in seen_att_ids:
                raise ValueError(f"Duplicate attestation_id in payload: {a.attestation_id!r}")
            seen_att_ids.add(a.attestation_id)
            attestations.append(a)

        reversals: List[ReversalNode] = []
        seen_rev_ids = set()
        for r_raw in data.get("reversals", []):
            r = ReversalNode.from_dict(r_raw)
            if r.reversal_id in seen_rev_ids:
                raise ValueError(f"Duplicate reversal_id in payload: {r.reversal_id!r}")
            seen_rev_ids.add(r.reversal_id)
            reversals.append(r)

        return cls(
            grove_id=str(data["grove_id"]),
            policy=QuorumPolicy.from_dict(data["policy"]),
            participants=participants,
            entries=entries,
            attestations=attestations,
            reversals=reversals,
        )


def evaluate_entry_quorum(
    entry: MemoryEntry,
    attestations: List[Attestation],
    participants: Dict[str, Participant],
    policy: QuorumPolicy,
    entries: Optional[Dict[str, MemoryEntry]] = None,
    reversals: Optional[List[ReversalNode]] = None,
) -> Dict[str, Any]:
    """Deterministic quorum + reversal + dependency-untwist evaluation."""
    relevant = [a for a in attestations if a.entry_id == entry.entry_id]

    active_challenges: Dict[str, Attestation] = {}
    withdrawn_ids = set()
    for att in sorted(relevant, key=lambda a: (a.created_at_utc, a.attestation_id)):
        if att.decision == "CHALLENGE":
            active_challenges[att.attestation_id] = att
        elif att.decision == "WITHDRAW_CHALLENGE":
            target = att.target_challenge_id
            if (
                target
                and target in active_challenges
                and active_challenges[target].actor_id == att.actor_id
            ):
                del active_challenges[target]
                withdrawn_ids.add(target)

    unique_approvers: Dict[str, Participant] = {}
    rejected_self_approvals: List[str] = []
    for att in relevant:
        if att.decision != "APPROVE":
            continue
        if (not policy.allow_self_approval) and (att.actor_id == entry.author_id):
            rejected_self_approvals.append(att.actor_id)
            continue
        participant = participants.get(att.actor_id)
        if participant is None:
            continue
        unique_approvers[att.actor_id] = participant

    human_approvers = sorted(
        pid for pid, p in unique_approvers.items() if p.kind == "human"
    )
    agent_approvers = sorted(
        pid for pid, p in unique_approvers.items() if p.kind == "agent"
    )

    retracted_by = [
        r.reversal_id
        for r in (reversals or [])
        if r.target_entry_id == entry.entry_id
    ]
    non_canonical_deps: List[str] = []
    tainted_deps: List[str] = []
    if entries is not None and policy.require_canonical_dependencies:
        for dep_id in entry.derived_from_entry_ids:
            dep = entries.get(dep_id)
            if dep is None:
                non_canonical_deps.append(dep_id)
            elif dep.status in ("RETRACTED", "CONTESTED", "TAINTED"):
                tainted_deps.append(dep_id)
            elif dep.status not in ("CANONICAL", "SUPERSEDED"):
                non_canonical_deps.append(dep_id)

    blocked_by_challenge = bool(policy.active_challenge_blocks and active_challenges)
    blocked_by_reversal = bool(retracted_by)
    blocked_by_dependencies = bool(non_canonical_deps or tainted_deps)
    enough_approvals = len(unique_approvers) >= policy.min_approvals
    human_satisfied = (not policy.require_human_co_sign) or (len(human_approvers) >= 1)
    quorum_met = (
        (not blocked_by_challenge)
        and (not blocked_by_reversal)
        and (not blocked_by_dependencies)
        and enough_approvals
        and human_satisfied
    )

    return {
        "entry_id": entry.entry_id,
        "quorum_met": quorum_met,
        "approval_count": len(unique_approvers),
        "required_approvals": policy.min_approvals,
        "approver_ids": sorted(unique_approvers.keys()),
        "human_approver_ids": human_approvers,
        "agent_approver_ids": agent_approvers,
        "require_human_co_sign": policy.require_human_co_sign,
        "human_co_sign_satisfied": human_satisfied,
        "active_challenge_ids": sorted(active_challenges.keys()),
        "withdrawn_challenge_ids": sorted(withdrawn_ids),
        "blocked_by_challenge": blocked_by_challenge,
        "retracted_by": retracted_by,
        "non_canonical_dependencies": sorted(non_canonical_deps),
        "tainted_dependencies": sorted(tainted_deps),
        "blocked_by_dependencies": blocked_by_dependencies,
        "rejected_self_approvals": rejected_self_approvals,
    }
