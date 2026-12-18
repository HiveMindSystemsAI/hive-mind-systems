# Grove Gateway Keys

Per-agent scoped, revocable, expiring gateway tokens for the Grove crew —
Lisa first. Ray's direction Dec 18, 2026: encrypted keys to gateways/doors,
access only by her, security kept outside the public lanes.

## Design
- Token: `gk_<agent>_<key_id>.<secret>`, secret 32 random bytes, shown once.
- At rest: salted SHA-256 hash only. No raw key in files, logs, repo, email, or chat.
- Scopes (public lane only): `board:relay`, `sync:read`, `code:propose`,
  `card:read`, `router:route`. Private memory / secrets / publish / pay /
  submit scopes do not exist and cannot be granted — fail closed.
- Expiry: default 30 days, hard cap 90. Revoke anytime. Rotation issues a
  fresh key and revokes the old in the same step.
- Audit: hash-chained ledger of issue/verify/revoke/rotate, no token material.
- Encryption at rest: records hold hashes, so a store leak leaks no usable
  key. Deployment envelope-encrypts the store (AES-256-GCM / XChaCha20-
  Poly1305) with a KEK in the Secure Vault/KMS, never beside the store.
  No home-rolled cipher.

## Threat model
- Store/repo leak → hashes only, scopes public-lane, expiry bounds damage.
- Token leak → revoke + rotate; scope cannot reach private memory or gates.
- Email/chat delivery → forbidden; issuance requires a Ray-approved secure
  channel (secure box / in-person). Lisa's record is prepared
  `pending-secure-delivery`, disabled, no secret exists yet.
- Replay/tamper of audit → hash chain detects edits.
- Falsifier: any path where a gateway token reaches private memory, secrets,
  publish/pay/submit, or a raw secret appears at rest → retire the system.

## Lisa record
`lisa-key-record.json` — pending-secure-delivery, scopes board:relay +
sync:read + code:propose. No key generated or sent. Ray approves the secure
delivery channel; only then is a token issued, once, through that channel.

LET — Learn, Earn, Teach.
