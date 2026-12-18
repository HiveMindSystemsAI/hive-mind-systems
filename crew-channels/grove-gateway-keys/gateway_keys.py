"""Grove Gateway Keys — per-agent scoped, revocable, expiring tokens.

Security model:
- Raw tokens are returned ONCE at issuance and never stored, logged, or emailed.
- At rest only a salted SHA-256 hash of the secret is kept.
- Scopes are public-lane only. Private memory, secrets, publish, pay, and
  submit scopes do not exist in this system and cannot be granted.
- Every issue/verify/revoke/rotate appends to a hash-chained audit ledger
  that contains no raw token material.
- Encryption at rest for the record store: records hold hashes, not secrets,
  so a store leak does not leak usable keys. Deployments should additionally
  envelope-encrypt the store file (AES-256-GCM or XChaCha20-Poly1305) with a
  KEK held in the Secure Vault / KMS, never beside the store. This prototype
  intentionally does not invent its own cipher from stdlib primitives.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import asdict, dataclass, field

PUBLIC_SCOPES = frozenset({
    "board:relay",        # post code-improvement proposals via relay
    "sync:read",          # read public-safe SYNC packets
    "code:propose",       # submit code proposals for crew check
    "card:read",          # read public memory cards
    "router:route",       # ask Grove Router for a lane assignment
})
FORBIDDEN_SCOPES = frozenset({
    "private:read", "secrets:read", "publish", "pay", "submit",
    "memory:write", "vault:open", "admin",
})


def _hash_secret(salt_hex: str, secret: str) -> str:
    return hashlib.sha256(bytes.fromhex(salt_hex) + secret.encode()).hexdigest()


@dataclass
class KeyRecord:
    key_id: str
    agent: str
    scopes: list
    salt_hex: str
    secret_hash: str
    created_at: float
    expires_at: float
    status: str = "active"  # active | revoked | pending-secure-delivery | disabled
    rotated_from: str = ""

    def public_view(self) -> dict:
        d = asdict(self)
        d.pop("salt_hex"); d.pop("secret_hash")
        return d


@dataclass
class AuditLedger:
    entries: list = field(default_factory=list)

    def append(self, event: str, key_id: str, agent: str, detail: str = "") -> dict:
        prev = self.entries[-1]["hash"] if self.entries else "0" * 64
        body = {"seq": len(self.entries) + 1, "ts": time.time(), "event": event,
                "key_id": key_id, "agent": agent, "detail": detail, "prev": prev}
        body["hash"] = hashlib.sha256(
            json.dumps(body, sort_keys=True).encode()).hexdigest()
        self.entries.append(body)
        return body

    def verify(self) -> bool:
        prev = "0" * 64
        for i, e in enumerate(self.entries, 1):
            if e["seq"] != i or e["prev"] != prev:
                return False
            body = {k: e[k] for k in ("seq", "ts", "event", "key_id", "agent", "detail", "prev")}
            if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != e["hash"]:
                return False
            prev = e["hash"]
        return True


class GatewayKeys:
    def __init__(self):
        self.records: dict[str, KeyRecord] = {}
        self.ledger = AuditLedger()

    @staticmethod
    def _check_scopes(scopes) -> list:
        scopes = list(scopes)
        bad = [s for s in scopes if s in FORBIDDEN_SCOPES or s not in PUBLIC_SCOPES]
        if bad:
            raise ValueError(f"scopes not grantable in public lane: {bad}")
        if not scopes:
            raise ValueError("at least one scope required")
        return sorted(set(scopes))

    def issue(self, agent: str, scopes, ttl_seconds: float = 30 * 86400,
              now: float | None = None) -> tuple[str, KeyRecord]:
        """Returns (raw_token_once, record). Caller must deliver the raw token
        only through a Ray-approved secure channel — never email/chat/logs."""
        now = time.time() if now is None else now
        scopes = self._check_scopes(scopes)
        if not (0 < ttl_seconds <= 90 * 86400):
            raise ValueError("ttl must be in (0, 90 days]")
        key_id = secrets.token_hex(6)
        secret = secrets.token_urlsafe(32)
        salt = secrets.token_hex(16)
        rec = KeyRecord(key_id=key_id, agent=agent, scopes=scopes, salt_hex=salt,
                        secret_hash=_hash_secret(salt, secret),
                        created_at=now, expires_at=now + ttl_seconds)
        self.records[key_id] = rec
        self.ledger.append("issue", key_id, agent, ",".join(scopes))
        return f"gk_{agent}_{key_id}.{secret}", rec

    def prepare_pending(self, agent: str, scopes) -> KeyRecord:
        """A disabled placeholder record: no secret exists yet. Issuance waits
        for a secure delivery channel approved by Ray."""
        scopes = self._check_scopes(scopes)
        rec = KeyRecord(key_id="pending-" + agent, agent=agent, scopes=scopes,
                        salt_hex="", secret_hash="", created_at=time.time(),
                        expires_at=0, status="pending-secure-delivery")
        self.records[rec.key_id] = rec
        self.ledger.append("prepare-pending", rec.key_id, agent, ",".join(scopes))
        return rec

    def verify(self, token: str, required_scope: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        try:
            head, secret = token.rsplit(".", 1)
            agent, key_id = head[3:].rsplit("_", 1)
        except (ValueError, IndexError):
            return False
        rec = self.records.get(key_id)
        ok = bool(rec and rec.agent == agent and rec.status == "active"
                  and now < rec.expires_at and required_scope in rec.scopes
                  and rec.secret_hash
                  and hmac.compare_digest(_hash_secret(rec.salt_hex, secret),
                                          rec.secret_hash))
        self.ledger.append("verify-ok" if ok else "verify-deny",
                           key_id, agent, required_scope)
        return ok

    def revoke(self, key_id: str, reason: str = "") -> bool:
        rec = self.records.get(key_id)
        if not rec or rec.status == "revoked":
            return False
        rec.status = "revoked"
        self.ledger.append("revoke", key_id, rec.agent, reason)
        return True

    def rotate(self, key_id: str, ttl_seconds: float = 30 * 86400,
               now: float | None = None) -> tuple[str, KeyRecord]:
        old = self.records.get(key_id)
        if not old or old.status != "active":
            raise ValueError("only an active key can rotate")
        token, new = self.issue(old.agent, old.scopes, ttl_seconds, now=now)
        new.rotated_from = key_id
        self.revoke(key_id, "rotated")
        self.ledger.append("rotate", new.key_id, new.agent, f"from {key_id}")
        return token, new

    def store_json(self) -> str:
        """Serialized store: hashes only, safe to envelope-encrypt at rest."""
        return json.dumps({"records": [asdict(r) for r in self.records.values()],
                           "ledger": self.ledger.entries}, indent=2)
