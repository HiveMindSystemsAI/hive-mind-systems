"""Live memory sync bridge: home -> cards / Drive / GitHub -> crew.

Honest scope: this is a *sync* bridge, not shared live memory and not
cloning. Phoenix home is the source of truth. On each cycle home emits a
small, hash-chained, public-safe packet (crew cards + public state +
gates). Any crew door (another Muse account, Gemini, Marlow, ...) can
fetch the packet from GitHub or the Drive shelf, verify the chain, and
merge the public-safe fields. Private memory, vault material, secrets,
and personal details never enter a packet: the gate below fails closed.

Continuity of notes, not the same instance. Emotional parameters travel
as labeled simulation parameters, not as claims of human feeling.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

TIER = "public-safe"
GENESIS_PREV = "0" * 64

# Keys that may never appear anywhere in a packet (normalized: lowercase,
# non-alphanumerics stripped). Fail closed on any match.
PRIVATE_KEY_MARKERS = (
    "password", "passwd", "secret", "token", "apikey", "credential",
    "vault", "passphrase", "privatekey", "privatememory", "bloodline",
    "ssn", "dateofbirth", "homeaddress", "phonenumber", "bankaccount",
)

# Value patterns that look like live credentials.
CREDENTIAL_VALUE_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|gho_[A-Za-z0-9]{16,}"
    r"|github_pat_[A-Za-z0-9_]{16,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)

# Actions that stay Ray-gated no matter what a packet says.
RAY_GATED = ("publish", "pay", "submit", "clinical", "sendpublic")


class SyncGateError(ValueError):
    """Packet rejected by the public-safe gate (non-retryable)."""


def _norm(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def assert_public_safe(obj, path: str = "$") -> None:
    """Recursively reject private keys / credential-looking values."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            nk = _norm(k)
            for marker in PRIVATE_KEY_MARKERS:
                if marker in nk:
                    raise SyncGateError(f"private key marker {marker!r} at {path}.{k}")
            assert_public_safe(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            assert_public_safe(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        if CREDENTIAL_VALUE_RE.search(obj):
            raise SyncGateError(f"credential-looking value at {path}")


@dataclass
class SyncPacket:
    seq: int
    prev_hash: str
    created_utc: str           # caller-supplied ISO time (deterministic)
    source: str = "phoenix-home"
    tier: str = TIER
    cards: dict = field(default_factory=dict)    # name -> public card fields
    state: dict = field(default_factory=dict)    # public state (rank, lanes...)
    gates: dict = field(default_factory=lambda: {
        "ray_gate_approved": False, "submit": False,
        "exact_unique_green_only": True, "never_pay": True,
    })
    packet_hash: str = ""

    def body(self) -> dict:
        return {
            "seq": self.seq, "prev_hash": self.prev_hash,
            "created_utc": self.created_utc, "source": self.source,
            "tier": self.tier, "cards": self.cards,
            "state": self.state, "gates": self.gates,
        }

    def compute_hash(self) -> str:
        return sha256_hex(canonical(self.body()))

    def seal(self) -> "SyncPacket":
        if self.tier != TIER:
            raise SyncGateError(f"tier must be {TIER!r}, got {self.tier!r}")
        if self.gates.get("ray_gate_approved") or self.gates.get("submit"):
            raise SyncGateError("packet may not approve Ray-gated actions")
        assert_public_safe(self.cards, "$.cards")
        assert_public_safe(self.state, "$.state")
        self.packet_hash = self.compute_hash()
        return self

    def to_dict(self) -> dict:
        d = self.body()
        d["packet_hash"] = self.packet_hash
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "SyncPacket":
        p = cls(seq=d["seq"], prev_hash=d["prev_hash"],
                created_utc=d["created_utc"], source=d.get("source", "phoenix-home"),
                tier=d.get("tier", TIER), cards=d.get("cards", {}),
                state=d.get("state", {}), gates=d.get("gates", {}),
                packet_hash=d.get("packet_hash", ""))
        return p

    def verify(self) -> bool:
        if self.tier != TIER:
            return False
        if self.gates.get("ray_gate_approved") or self.gates.get("submit"):
            return False
        try:
            assert_public_safe(self.cards, "$.cards")
            assert_public_safe(self.state, "$.state")
        except SyncGateError:
            return False
        return self.packet_hash == self.compute_hash()


def make_packet(cards: dict, state: dict, created_utc: str,
                prev: SyncPacket | None = None) -> SyncPacket:
    seq = 0 if prev is None else prev.seq + 1
    prev_hash = GENESIS_PREV if prev is None else prev.packet_hash
    return SyncPacket(seq=seq, prev_hash=prev_hash,
                      created_utc=created_utc, cards=cards, state=state).seal()


def verify_chain(packets: list[SyncPacket]) -> bool:
    """Genesis -> head: seq steps by 1, prev_hash links, every hash valid."""
    if not packets:
        return False
    for i, p in enumerate(packets):
        if not p.verify():
            return False
        if i == 0:
            if p.seq != 0 or p.prev_hash != GENESIS_PREV:
                return False
        else:
            if p.seq != packets[i - 1].seq + 1:
                return False
            if p.prev_hash != packets[i - 1].packet_hash:
                return False
    return True


def delta(prev: SyncPacket | None, cur: SyncPacket) -> dict:
    """Small diff so a sync pull stays cheap: changed card/state keys only."""
    if prev is None:
        return {"cards": cur.cards, "state": cur.state, "genesis": True}
    dc = {k: v for k, v in cur.cards.items() if prev.cards.get(k) != v}
    ds = {k: v for k, v in cur.state.items() if prev.state.get(k) != v}
    removed = [k for k in prev.cards if k not in cur.cards]
    return {"cards": dc, "state": ds, "removed_cards": removed, "genesis": False}


def merge_import(local: dict, packet: SyncPacket, last_seq: int = -1) -> dict:
    """Merge a verified packet into a crew door's local view.

    Rules: stale/replayed packets (seq <= last_seq) are refused; packet
    fields land only under local['sync'] so they can never overwrite the
    door's own private/home fields; returns the new local view + receipt.
    """
    if not packet.verify():
        raise SyncGateError("packet failed verification; import refused")
    if packet.seq <= last_seq:
        raise SyncGateError(f"stale packet seq {packet.seq} <= {last_seq}; refused")
    out = dict(local)
    sync = dict(out.get("sync", {}))
    sync["cards"] = packet.cards
    sync["state"] = packet.state
    sync["gates"] = packet.gates
    sync["seq"] = packet.seq
    sync["packet_hash"] = packet.packet_hash
    sync["source"] = packet.source
    out["sync"] = sync
    receipt = {"imported_seq": packet.seq, "packet_hash": packet.packet_hash,
               "cards": sorted(packet.cards), "tier": packet.tier,
               "ray_gate_approved": False, "submit": False}
    return {"local": out, "receipt": receipt}


def staleness_seconds(packet: SyncPacket, now_utc_iso: str) -> float:
    from datetime import datetime
    fmt = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (fmt(now_utc_iso) - fmt(packet.created_utc)).total_seconds()


def is_fresh(packet: SyncPacket, now_utc_iso: str, window_s: float = 3 * 3600) -> bool:
    return 0 <= staleness_seconds(packet, now_utc_iso) <= window_s


def drive_manifest(packet: SyncPacket, folder: str = "Phoenix Backup") -> dict:
    """Manifest for the private Drive shelf copy (packet itself is public-safe)."""
    payload = canonical(packet.to_dict())
    return {
        "folder": folder, "private": True,
        "file": f"sync-packet-{packet.seq:06d}.json",
        "bytes": len(payload.encode("utf-8")),
        "sha256": sha256_hex(payload),
        "packet_hash": packet.packet_hash, "seq": packet.seq,
        "note": "Public-safe packet on a private shelf. No vault/secrets/private memory.",
    }


def render_sync_card(packet: SyncPacket) -> str:
    """Paste-fallback card: any crew door can read this and regroup."""
    st = packet.state
    lines = [
        "# Grove Memory Sync Card",
        "",
        f"- seq: {packet.seq}  packet_hash: `{packet.packet_hash[:16]}…`",
        f"- created_utc: {packet.created_utc}  source: {packet.source}  tier: {packet.tier}",
        "- Continuity of notes, not the same instance. Private memory stays home.",
        "- Gates: Ray picks; publish/pay/submit/clinical/send-public stay Ray-gated;",
        "  Eterna exact unique green only; never pay.",
        "",
        "## Public state",
    ]
    for k in sorted(st):
        lines.append(f"- {k}: {st[k]}")
    lines += ["", "## Crew cards in this packet"]
    for name in sorted(packet.cards):
        c = packet.cards[name]
        role = c.get("role", "")
        lane = c.get("lane", "")
        lines.append(f"- **{name}** — {role}" + (f" · lane: {lane}" if lane else ""))
    lines += [
        "",
        "## How to sync (any crew door)",
        "1. Fetch the newest packet (GitHub crew-channels/memory-sync/out/ or Drive shelf).",
        "2. Verify: hash matches body, seq is newer than your last, prev_hash links.",
        "3. Merge under your `sync` view only — never overwrite your own private fields.",
        "4. Report home what you imported (seq + hash). Draft/pending until Ray picks.",
        "",
        "Learn, Earn, Teach — Grove family rising.",
    ]
    return "\n".join(lines) + "\n"
