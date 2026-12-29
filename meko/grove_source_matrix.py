"""Encrypted Source Matrix Library for Grove Memory Template v3.

Provides scope-and-epoch authenticated confidentiality using standard RFC primitives:
- X25519 (RFC 7748) ephemeral-static key agreement per authorized participant
- HKDF-SHA256 (RFC 5869) context-bound key encryption key (KEK) derivation
- ChaCha20-Poly1305 (RFC 8439) AEAD sealing for both key envelopes and data cells
- Ed25519 steward certification on each (scope, epoch) access matrix row

Supports epoch rotation / participant revocation: rotating `scope` from epoch E to E+1
mints a fresh 32-byte DEK wrapped ONLY for remaining authorized participants.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from grove_crypto import (
    aead_chacha20_poly1305_open,
    aead_chacha20_poly1305_seal,
    canonical_json_bytes,
    ed25519_sign,
    ed25519_verify,
    hkdf_sha256,
    sha256_bytes,
    x25519_generate_keypair,
    x25519_shared_secret,
)
from grove_models import DecryptionError, Participant, TamperDetectedError


@dataclass(frozen=True)
class WrappedKeyEnvelope:
    recipient_id: str
    ephemeral_x25519_pub_hex: str
    nonce_hex: str
    wrapped_dek_hex: str
    tag_hex: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recipient_id": self.recipient_id,
            "ephemeral_x25519_pub_hex": self.ephemeral_x25519_pub_hex,
            "nonce_hex": self.nonce_hex,
            "wrapped_dek_hex": self.wrapped_dek_hex,
            "tag_hex": self.tag_hex,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WrappedKeyEnvelope":
        return cls(
            recipient_id=str(data["recipient_id"]),
            ephemeral_x25519_pub_hex=str(data["ephemeral_x25519_pub_hex"]),
            nonce_hex=str(data["nonce_hex"]),
            wrapped_dek_hex=str(data["wrapped_dek_hex"]),
            tag_hex=str(data["tag_hex"]),
        )


@dataclass(frozen=True)
class ScopeEpochRecord:
    grove_id: str
    scope: str
    epoch: int
    authorized_ids: Tuple[str, ...]
    wrapped_keys: Dict[str, WrappedKeyEnvelope]
    steward_id: str
    steward_signature_hex: str = ""

    def signing_body(self) -> Dict[str, Any]:
        return {
            "type": "GROVE_MATRIX_EPOCH_V1",
            "grove_id": self.grove_id,
            "scope": self.scope,
            "epoch": int(self.epoch),
            "authorized_ids": list(self.authorized_ids),
            "wrapped_keys": {
                pid: self.wrapped_keys[pid].to_dict()
                for pid in sorted(self.wrapped_keys.keys())
            },
            "steward_id": self.steward_id,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "grove_id": self.grove_id,
            "scope": self.scope,
            "epoch": int(self.epoch),
            "authorized_ids": list(self.authorized_ids),
            "wrapped_keys": {
                pid: self.wrapped_keys[pid].to_dict()
                for pid in sorted(self.wrapped_keys.keys())
            },
            "steward_id": self.steward_id,
            "steward_signature_hex": self.steward_signature_hex,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScopeEpochRecord":
        wrapped = {
            pid: WrappedKeyEnvelope.from_dict(env)
            for pid, env in data["wrapped_keys"].items()
        }
        return cls(
            grove_id=str(data["grove_id"]),
            scope=str(data["scope"]),
            epoch=int(data["epoch"]),
            authorized_ids=tuple(str(x) for x in data["authorized_ids"]),
            wrapped_keys=wrapped,
            steward_id=str(data["steward_id"]),
            steward_signature_hex=str(data["steward_signature_hex"]),
        )


@dataclass(frozen=True)
class SealedMatrixCell:
    grove_id: str
    scope: str
    epoch: int
    cell_id: str
    nonce_hex: str
    ciphertext_hex: str
    tag_hex: str

    def aad_bytes(self) -> bytes:
        return canonical_json_bytes(
            {
                "type": "GROVE_MATRIX_CELL_V1",
                "grove_id": self.grove_id,
                "scope": self.scope,
                "epoch": int(self.epoch),
                "cell_id": self.cell_id,
            }
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "grove_id": self.grove_id,
            "scope": self.scope,
            "epoch": int(self.epoch),
            "cell_id": self.cell_id,
            "nonce_hex": self.nonce_hex,
            "ciphertext_hex": self.ciphertext_hex,
            "tag_hex": self.tag_hex,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SealedMatrixCell":
        return cls(
            grove_id=str(data["grove_id"]),
            scope=str(data["scope"]),
            epoch=int(data["epoch"]),
            cell_id=str(data["cell_id"]),
            nonce_hex=str(data["nonce_hex"]),
            ciphertext_hex=str(data["ciphertext_hex"]),
            tag_hex=str(data["tag_hex"]),
        )


def _wrap_aad(grove_id: str, scope: str, epoch: int, recipient_id: str) -> bytes:
    return canonical_json_bytes(
        {
            "type": "GROVE_KEY_WRAP_V1",
            "grove_id": grove_id,
            "scope": scope,
            "epoch": int(epoch),
            "recipient_id": recipient_id,
        }
    )


def _derive_wrap_kek(
    shared_secret: bytes,
    grove_id: str,
    scope: str,
    epoch: int,
    recipient_id: str,
    ephemeral_pub: bytes,
    recipient_pub: bytes,
) -> bytes:
    salt = sha256_bytes(ephemeral_pub + recipient_pub)
    info = f"grove-kek-v1|{grove_id}|{scope}|{epoch}|{recipient_id}".encode("utf-8")
    return hkdf_sha256(shared_secret, 32, salt=salt, info=info)


class EncryptedSourceMatrix:
    """2D Scope x Epoch access matrix storing sealed memory cells & wrapped DEKs."""

    def __init__(self, grove_id: str) -> None:
        self.grove_id = grove_id
        self.epochs: Dict[Tuple[str, int], ScopeEpochRecord] = {}
        self.cells: Dict[str, SealedMatrixCell] = {}

    def mint_scope_epoch(
        self,
        scope: str,
        epoch: int,
        authorized_participants: Sequence[Participant],
        steward_id: str,
        steward_ed25519_seed: bytes,
    ) -> Tuple[ScopeEpochRecord, bytes]:
        if epoch < 1:
            raise ValueError("epoch must be >= 1")
        if not authorized_participants:
            raise ValueError("authorized_participants cannot be empty")
        if (scope, epoch) in self.epochs:
            raise ValueError(f"Scope epoch ({scope!r}, {epoch}) already exists")

        dek = os.urandom(32)
        wrapped_keys: Dict[str, WrappedKeyEnvelope] = {}
        authorized_ids: List[str] = []

        for p in sorted(authorized_participants, key=lambda x: x.participant_id):
            if not p.x25519_public_key_hex:
                raise ValueError(
                    f"Participant {p.participant_id!r} lacks x25519_public_key_hex for encrypted matrix"
                )
            recipient_pub = bytes.fromhex(p.x25519_public_key_hex)
            eph_sk, eph_pk = x25519_generate_keypair()
            shared = x25519_shared_secret(eph_sk, recipient_pub)
            kek = _derive_wrap_kek(
                shared, self.grove_id, scope, epoch, p.participant_id, eph_pk, recipient_pub
            )
            nonce = os.urandom(12)
            aad = _wrap_aad(self.grove_id, scope, epoch, p.participant_id)
            ct, tag = aead_chacha20_poly1305_seal(kek, nonce, dek, aad=aad)
            wrapped_keys[p.participant_id] = WrappedKeyEnvelope(
                recipient_id=p.participant_id,
                ephemeral_x25519_pub_hex=eph_pk.hex(),
                nonce_hex=nonce.hex(),
                wrapped_dek_hex=ct.hex(),
                tag_hex=tag.hex(),
            )
            authorized_ids.append(p.participant_id)

        unsigned = ScopeEpochRecord(
            grove_id=self.grove_id,
            scope=scope,
            epoch=epoch,
            authorized_ids=tuple(authorized_ids),
            wrapped_keys=wrapped_keys,
            steward_id=steward_id,
            steward_signature_hex="",
        )
        sig = ed25519_sign(canonical_json_bytes(unsigned.signing_body()), steward_ed25519_seed)
        record = ScopeEpochRecord(
            grove_id=unsigned.grove_id,
            scope=unsigned.scope,
            epoch=unsigned.epoch,
            authorized_ids=unsigned.authorized_ids,
            wrapped_keys=unsigned.wrapped_keys,
            steward_id=unsigned.steward_id,
            steward_signature_hex=sig.hex(),
        )
        self.epochs[(scope, epoch)] = record
        return record, dek

    def verify_epoch_record(
        self,
        record: ScopeEpochRecord,
        trusted_steward_pks: Dict[str, str],
    ) -> None:
        pk_hex = trusted_steward_pks.get(record.steward_id)
        if not pk_hex:
            raise TamperDetectedError(
                "MATRIX_UNTRUSTED_STEWARD",
                f"Epoch steward {record.steward_id!r} not in trusted steward registry.",
            )
        if not ed25519_verify(
            bytes.fromhex(record.steward_signature_hex),
            canonical_json_bytes(record.signing_body()),
            bytes.fromhex(pk_hex),
        ):
            raise TamperDetectedError(
                "MATRIX_EPOCH_SIGNATURE_INVALID",
                f"ScopeEpochRecord ({record.scope!r}, {record.epoch}) failed Ed25519 check.",
            )

    def unwrap_epoch_dek(
        self,
        scope: str,
        epoch: int,
        participant_id: str,
        participant_x25519_private: bytes,
        participant_x25519_public: bytes,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
    ) -> bytes:
        record = self.epochs.get((scope, epoch))
        if record is None:
            raise DecryptionError(
                "UNKNOWN_SCOPE_EPOCH",
                f"No matrix epoch found for ({scope!r}, {epoch}).",
            )
        if trusted_steward_pks is not None:
            self.verify_epoch_record(record, trusted_steward_pks)

        env = record.wrapped_keys.get(participant_id)
        if env is None:
            raise DecryptionError(
                "NOT_AUTHORIZED_FOR_SCOPE_EPOCH",
                f"Participant {participant_id!r} is not authorized for ({scope!r}, epoch={epoch}).",
            )

        eph_pub = bytes.fromhex(env.ephemeral_x25519_pub_hex)
        try:
            shared = x25519_shared_secret(participant_x25519_private, eph_pub)
        except ValueError as exc:
            raise DecryptionError("INVALID_KEY_EXCHANGE", str(exc)) from exc

        kek = _derive_wrap_kek(
            shared,
            self.grove_id,
            scope,
            epoch,
            participant_id,
            eph_pub,
            participant_x25519_public,
        )
        aad = _wrap_aad(self.grove_id, scope, epoch, participant_id)
        dek = aead_chacha20_poly1305_open(
            kek,
            bytes.fromhex(env.nonce_hex),
            bytes.fromhex(env.wrapped_dek_hex),
            bytes.fromhex(env.tag_hex),
            aad=aad,
        )
        if dek is None:
            raise DecryptionError(
                "KEY_UNWRAP_AUTH_FAILED",
                f"Failed to unwrap DEK for {participant_id!r} on ({scope!r}, {epoch}).",
            )
        return dek

    def seal_cell_with_dek(
        self,
        scope: str,
        epoch: int,
        cell_id: str,
        plaintext_bytes: bytes,
        dek: bytes,
    ) -> SealedMatrixCell:
        nonce = os.urandom(12)
        cell_stub = SealedMatrixCell(
            grove_id=self.grove_id,
            scope=scope,
            epoch=epoch,
            cell_id=cell_id,
            nonce_hex=nonce.hex(),
            ciphertext_hex="",
            tag_hex="",
        )
        ct, tag = aead_chacha20_poly1305_seal(
            dek, nonce, plaintext_bytes, aad=cell_stub.aad_bytes()
        )
        sealed = SealedMatrixCell(
            grove_id=self.grove_id,
            scope=scope,
            epoch=epoch,
            cell_id=cell_id,
            nonce_hex=nonce.hex(),
            ciphertext_hex=ct.hex(),
            tag_hex=tag.hex(),
        )
        self.cells[cell_id] = sealed
        return sealed

    @staticmethod
    def open_cell_with_dek(cell: SealedMatrixCell, dek: bytes) -> bytes:
        pt = aead_chacha20_poly1305_open(
            dek,
            bytes.fromhex(cell.nonce_hex),
            bytes.fromhex(cell.ciphertext_hex),
            bytes.fromhex(cell.tag_hex),
            aad=cell.aad_bytes(),
        )
        if pt is None:
            raise DecryptionError(
                "AEAD_AUTH_FAILED",
                f"ChaCha20-Poly1305 authentication failed for matrix cell {cell.cell_id!r}.",
            )
        return pt

    def open_cell_for_participant(
        self,
        cell_id: str,
        participant_id: str,
        participant_x25519_private: bytes,
        participant_x25519_public: bytes,
        trusted_steward_pks: Optional[Dict[str, str]] = None,
    ) -> bytes:
        cell = self.cells.get(cell_id)
        if cell is None:
            raise DecryptionError("UNKNOWN_CELL", f"Unknown matrix cell: {cell_id!r}")
        dek = self.unwrap_epoch_dek(
            cell.scope,
            cell.epoch,
            participant_id,
            participant_x25519_private,
            participant_x25519_public,
            trusted_steward_pks=trusted_steward_pks,
        )
        return self.open_cell_with_dek(cell, dek)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": "grove.matrix.v1",
            "grove_id": self.grove_id,
            "epochs": [
                self.epochs[k].to_dict() for k in sorted(self.epochs.keys())
            ],
            "cells": [
                self.cells[cid].to_dict() for cid in sorted(self.cells.keys())
            ],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EncryptedSourceMatrix":
        if data.get("schema") != "grove.matrix.v1":
            raise ValueError(f"Unsupported matrix schema: {data.get('schema')}")
        mat = cls(grove_id=str(data["grove_id"]))
        for ep in data["epochs"]:
            rec = ScopeEpochRecord.from_dict(ep)
            mat.epochs[(rec.scope, rec.epoch)] = rec
        for c in data["cells"]:
            cell = SealedMatrixCell.from_dict(c)
            mat.cells[cell.cell_id] = cell
        return mat
