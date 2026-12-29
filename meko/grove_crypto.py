"""Clean-room cryptographic, canonical serialization, AEAD, X25519, and Merkle primitives.

Uses Python 3 standard library only (zero external dependencies):
- Ed25519 (RFC 8032) digital signatures
- X25519 (RFC 7748) Diffie-Hellman key agreement
- HKDF-SHA256 (RFC 5869) key derivation
- ChaCha20-Poly1305 (RFC 8439) AEAD authenticated encryption
- Domain-separated SHA-256 Merkle tree (RFC 6962 style) with O(log N) inclusion proofs

Note: Pure-Python primitives are used for zero-dependency portability; swap for
an audited C-backed library (cryptography/libsodium) or HSM in production.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import struct
from dataclasses import dataclass
from typing import Any, List, Sequence, Tuple

# ==============================================================================
# 1. Ed25519 Digital Signatures (RFC 8032)
# ==============================================================================
_B = 256
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493


def _sha512(msg: bytes) -> bytes:
    return hashlib.sha512(msg).digest()


def _inv(x: int) -> int:
    return pow(x, _Q - 2, _Q)


_D = (-121665 * _inv(121666)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * _inv(_D * y * y + 1) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * _inv(5)) % _Q
_BX = _xrecover(_BY)
_BASE_POINT = (_BX % _Q, _BY % _Q, 1, (_BX * _BY) % _Q)
_IDENTITY = (0, 1, 1, 0)


def _edwards_add(
    p: Tuple[int, int, int, int], q_pt: Tuple[int, int, int, int]
) -> Tuple[int, int, int, int]:
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q_pt
    a = ((y1 - x1) * (y2 - x2)) % _Q
    b_ = ((y1 + x1) * (y2 + x2)) % _Q
    c = (2 * _D * t1 * t2) % _Q
    d = (2 * z1 * z2) % _Q
    e = b_ - a
    f = d - c
    g = d + c
    h = b_ + a
    return ((e * f) % _Q, (g * h) % _Q, (f * g) % _Q, (e * h) % _Q)


def _scalarmult(p: Tuple[int, int, int, int], e: int) -> Tuple[int, int, int, int]:
    q_pt = _IDENTITY
    while e > 0:
        if e & 1:
            q_pt = _edwards_add(q_pt, p)
        p = _edwards_add(p, p)
        e >>= 1
    return q_pt


def _encodepoint(p: Tuple[int, int, int, int]) -> bytes:
    x, y, z, _ = p
    zi = _inv(z)
    x = (x * zi) % _Q
    y = (y * zi) % _Q
    bits = bytearray(y.to_bytes(32, "little"))
    bits[31] |= (x & 1) << 7
    return bytes(bits)


def _decodepoint(s: bytes) -> Tuple[int, int, int, int]:
    if len(s) != 32:
        raise ValueError("Ed25519 point must be 32 bytes")
    y = int.from_bytes(s, "little") & ((1 << 255) - 1)
    if y >= _Q:
        raise ValueError("Ed25519 y-coordinate out of range")
    sign = (s[31] >> 7) & 1
    x = _xrecover(y)
    if (x & 1) != sign:
        x = _Q - x
    pt = (x, y, 1, (x * y) % _Q)
    if (-x * x + y * y - 1 - _D * x * x * y * y) % _Q != 0:
        raise ValueError("Point not on Ed25519 curve")
    return pt


def _hint(msg: bytes) -> int:
    return int.from_bytes(_sha512(msg), "little")


def _clamp_scalar(digest_prefix: bytes) -> int:
    a = 2 ** (_B - 2)
    for i in range(3, _B - 2):
        if (digest_prefix[i // 8] >> (i % 8)) & 1:
            a += 2**i
    return a


def ed25519_generate_keypair(seed: bytes | None = None) -> Tuple[bytes, bytes]:
    sk = seed if seed is not None else os.urandom(32)
    if len(sk) != 32:
        raise ValueError("Ed25519 private seed must be exactly 32 bytes")
    return sk, ed25519_public_key(sk)


def ed25519_public_key(private_seed: bytes) -> bytes:
    if len(private_seed) != 32:
        raise ValueError("Ed25519 private seed must be exactly 32 bytes")
    h = _sha512(private_seed)
    a = _clamp_scalar(h[:32])
    return _encodepoint(_scalarmult(_BASE_POINT, a))


def ed25519_sign(message: bytes, private_seed: bytes) -> bytes:
    if len(private_seed) != 32:
        raise ValueError("Ed25519 private seed must be exactly 32 bytes")
    h = _sha512(private_seed)
    a = _clamp_scalar(h[:32])
    pk = _encodepoint(_scalarmult(_BASE_POINT, a))
    r = _hint(h[32:64] + message)
    r_pt = _encodepoint(_scalarmult(_BASE_POINT, r))
    s = (r + _hint(r_pt + pk + message) * a) % _L
    return r_pt + s.to_bytes(32, "little")


def ed25519_verify(signature: bytes, message: bytes, public_key: bytes) -> bool:
    if len(signature) != 64 or len(public_key) != 32:
        return False
    try:
        r_pt = _decodepoint(signature[:32])
        a_pt = _decodepoint(public_key)
    except ValueError:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    k = _hint(signature[:32] + public_key + message)
    lhs = _scalarmult(_BASE_POINT, s)
    rhs = _edwards_add(r_pt, _scalarmult(a_pt, k))
    x1, y1, z1, _ = lhs
    x2, y2, z2, _ = rhs
    return ((x1 * z2 - x2 * z1) % _Q == 0) and ((y1 * z2 - y2 * z1) % _Q == 0)


# ==============================================================================
# 2. X25519 Key Agreement (RFC 7748) & HKDF-SHA256 (RFC 5869)
# ==============================================================================
_X25519_A24 = 121665
_X25519_BASEPOINT = b"\x09" + b"\x00" * 31


def _clamp_x25519_scalar(k: bytes) -> int:
    b = bytearray(k)
    b[0] &= 248
    b[31] &= 127
    b[31] |= 64
    return int.from_bytes(b, "little")


def _decode_u_coord(u: bytes) -> int:
    b = bytearray(u)
    b[31] &= 127
    return int.from_bytes(b, "little")


def x25519(scalar: bytes, u_point: bytes) -> bytes:
    if len(scalar) != 32 or len(u_point) != 32:
        raise ValueError("X25519 inputs must be 32 bytes")
    k_int = _clamp_x25519_scalar(scalar)
    u_int = _decode_u_coord(u_point)
    x_1 = u_int
    x_2, z_2 = 1, 0
    x_3, z_3 = u_int, 1
    swap = 0
    for t in range(254, -1, -1):
        k_t = (k_int >> t) & 1
        swap ^= k_t
        if swap:
            x_2, x_3 = x_3, x_2
            z_2, z_3 = z_3, z_2
        swap = k_t
        a_val = (x_2 + z_2) % _Q
        aa = (a_val * a_val) % _Q
        b_val = (x_2 - z_2) % _Q
        bb = (b_val * b_val) % _Q
        e_val = (aa - bb) % _Q
        c_val = (x_3 + z_3) % _Q
        d_val = (x_3 - z_3) % _Q
        da = (d_val * a_val) % _Q
        cb = (c_val * b_val) % _Q
        x_3 = pow((da + cb) % _Q, 2, _Q)
        z_3 = (x_1 * pow((da - cb) % _Q, 2, _Q)) % _Q
        x_2 = (aa * bb) % _Q
        z_2 = (e_val * (aa + _X25519_A24 * e_val)) % _Q
    if swap:
        x_2, x_3 = x_3, x_2
        z_2, z_3 = z_3, z_2
    res = (x_2 * pow(z_2, _Q - 2, _Q)) % _Q
    return res.to_bytes(32, "little")


def x25519_generate_keypair(seed: bytes | None = None) -> Tuple[bytes, bytes]:
    sk = seed if seed is not None else os.urandom(32)
    if len(sk) != 32:
        raise ValueError("X25519 private seed must be 32 bytes")
    pk = x25519(sk, _X25519_BASEPOINT)
    return sk, pk


def x25519_shared_secret(private_key: bytes, peer_public_key: bytes) -> bytes:
    secret = x25519(private_key, peer_public_key)
    if secret == b"\x00" * 32:
        raise ValueError("Rejecting all-zero X25519 shared secret (low-order point)")
    return secret


def hkdf_sha256(ikm: bytes, length: int, salt: bytes = b"", info: bytes = b"") -> bytes:
    if not salt:
        salt = b"\x00" * 32
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    okm = bytearray()
    prev = b""
    counter = 1
    while len(okm) < length:
        prev = hmac.new(prk, prev + info + bytes([counter]), hashlib.sha256).digest()
        okm.extend(prev)
        counter += 1
    return bytes(okm[:length])


# ==============================================================================
# 3. ChaCha20-Poly1305 AEAD (RFC 8439)
# ==============================================================================
def _rotl32(v: int, c: int) -> int:
    return ((v << c) & 0xFFFFFFFF) | (v >> (32 - c))


def _quarter_round(st: List[int], a: int, b: int, c: int, d: int) -> None:
    st[a] = (st[a] + st[b]) & 0xFFFFFFFF
    st[d] = _rotl32(st[d] ^ st[a], 16)
    st[c] = (st[c] + st[d]) & 0xFFFFFFFF
    st[b] = _rotl32(st[b] ^ st[c], 12)
    st[a] = (st[a] + st[b]) & 0xFFFFFFFF
    st[d] = _rotl32(st[d] ^ st[a], 8)
    st[c] = (st[c] + st[d]) & 0xFFFFFFFF
    st[b] = _rotl32(st[b] ^ st[c], 7)


def chacha20_block(key: bytes, counter: int, nonce: bytes) -> bytes:
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("ChaCha20 requires 32-byte key and 12-byte nonce")
    consts = (0x61707865, 0x3320646E, 0x79622D32, 0x6B206574)
    k_words = struct.unpack("<8I", key)
    n_words = struct.unpack("<3I", nonce)
    init = list(consts + k_words + (counter & 0xFFFFFFFF,) + n_words)
    ws = list(init)
    for _ in range(10):
        _quarter_round(ws, 0, 4, 8, 12)
        _quarter_round(ws, 1, 5, 9, 13)
        _quarter_round(ws, 2, 6, 10, 14)
        _quarter_round(ws, 3, 7, 11, 15)
        _quarter_round(ws, 0, 5, 10, 15)
        _quarter_round(ws, 1, 6, 11, 12)
        _quarter_round(ws, 2, 7, 8, 13)
        _quarter_round(ws, 3, 4, 9, 14)
    out = [(ws[i] + init[i]) & 0xFFFFFFFF for i in range(16)]
    return struct.pack("<16I", *out)


def chacha20_encrypt(key: bytes, counter: int, nonce: bytes, data: bytes) -> bytes:
    out = bytearray()
    for block_idx in range((len(data) + 63) // 64):
        ks = chacha20_block(key, counter + block_idx, nonce)
        chunk = data[block_idx * 64 : (block_idx + 1) * 64]
        out.extend(bytes(a ^ b for a, b in zip(chunk, ks)))
    return bytes(out)


def poly1305_mac(msg: bytes, one_time_key: bytes) -> bytes:
    if len(one_time_key) != 32:
        raise ValueError("Poly1305 one-time key must be 32 bytes")
    r = int.from_bytes(one_time_key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(one_time_key[16:32], "little")
    p = (1 << 130) - 5
    acc = 0
    for i in range(0, len(msg), 16):
        block = msg[i : i + 16]
        n = int.from_bytes(block + b"\x01", "little")
        acc = ((acc + n) * r) % p
    tag = (acc + s) % (1 << 128)
    return tag.to_bytes(16, "little")


def _pad16(data: bytes) -> bytes:
    rem = len(data) % 16
    return b"" if rem == 0 else b"\x00" * (16 - rem)


def aead_chacha20_poly1305_seal(
    key: bytes, nonce: bytes, plaintext: bytes, aad: bytes = b""
) -> Tuple[bytes, bytes]:
    otk = chacha20_block(key, 0, nonce)[:32]
    ciphertext = chacha20_encrypt(key, 1, nonce, plaintext)
    mac_data = (
        aad
        + _pad16(aad)
        + ciphertext
        + _pad16(ciphertext)
        + struct.pack("<QQ", len(aad), len(ciphertext))
    )
    tag = poly1305_mac(mac_data, otk)
    return ciphertext, tag


def aead_chacha20_poly1305_open(
    key: bytes, nonce: bytes, ciphertext: bytes, tag: bytes, aad: bytes = b""
) -> bytes | None:
    """Verify Poly1305 tag in constant time before decrypting; return None if invalid."""
    if len(tag) != 16:
        return None
    otk = chacha20_block(key, 0, nonce)[:32]
    mac_data = (
        aad
        + _pad16(aad)
        + ciphertext
        + _pad16(ciphertext)
        + struct.pack("<QQ", len(aad), len(ciphertext))
    )
    expected_tag = poly1305_mac(mac_data, otk)
    if not hmac.compare_digest(expected_tag, tag):
        return None
    return chacha20_encrypt(key, 1, nonce, ciphertext)


# ==============================================================================
# 4. Canonical JSON, Hashing & Domain-Separated Merkle Tree
# ==============================================================================
def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def constant_time_equal(a: bytes, b: bytes) -> bool:
    return hmac.compare_digest(a, b)


_EMPTY_TREE_HASH = hashlib.sha256(b"GROVE_EMPTY_MERKLE_TREE_V1").digest()


def merkle_leaf_hash(leaf_bytes: bytes) -> bytes:
    return hashlib.sha256(b"\x00" + leaf_bytes).digest()


def _merkle_parent_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def merkle_root_bytes(leaves: Sequence[bytes]) -> bytes:
    if not leaves:
        return _EMPTY_TREE_HASH
    level: List[bytes] = [merkle_leaf_hash(item) for item in leaves]
    while len(level) > 1:
        next_level: List[bytes] = []
        for idx in range(0, len(level), 2):
            left = level[idx]
            right = level[idx + 1] if idx + 1 < len(level) else left
            next_level.append(_merkle_parent_hash(left, right))
        level = next_level
    return level[0]


def merkle_root_hex(leaves: Sequence[bytes]) -> str:
    return merkle_root_bytes(leaves).hex()


@dataclass(frozen=True)
class MerkleProofStep:
    position: str
    sibling_hash_hex: str


@dataclass(frozen=True)
class MerkleInclusionProof:
    leaf_index: int
    total_leaves: int
    leaf_hash_hex: str
    root_hash_hex: str
    steps: Tuple[MerkleProofStep, ...]


def build_merkle_inclusion_proof(
    leaves: Sequence[bytes], leaf_index: int
) -> MerkleInclusionProof:
    if not leaves:
        raise ValueError("Cannot build Merkle proof for an empty tree")
    if leaf_index < 0 or leaf_index >= len(leaves):
        raise IndexError(f"leaf_index {leaf_index} out of range for {len(leaves)} leaves")

    level: List[bytes] = [merkle_leaf_hash(item) for item in leaves]
    leaf_h = level[leaf_index]
    idx = leaf_index
    steps: List[MerkleProofStep] = []

    while len(level) > 1:
        if idx % 2 == 0:
            sibling_idx = idx + 1 if idx + 1 < len(level) else idx
            steps.append(
                MerkleProofStep(position="right", sibling_hash_hex=level[sibling_idx].hex())
            )
        else:
            sibling_idx = idx - 1
            steps.append(
                MerkleProofStep(position="left", sibling_hash_hex=level[sibling_idx].hex())
            )

        next_level: List[bytes] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            next_level.append(_merkle_parent_hash(left, right))
        level = next_level
        idx //= 2

    return MerkleInclusionProof(
        leaf_index=leaf_index,
        total_leaves=len(leaves),
        leaf_hash_hex=leaf_h.hex(),
        root_hash_hex=level[0].hex(),
        steps=tuple(steps),
    )


def verify_merkle_inclusion_proof(
    leaf_bytes: bytes, proof: MerkleInclusionProof, expected_root_hex: str
) -> bool:
    if proof.total_leaves < 1 or proof.leaf_index < 0 or proof.leaf_index >= proof.total_leaves:
        return False
    current = merkle_leaf_hash(leaf_bytes)
    if current.hex() != proof.leaf_hash_hex:
        return False
    for step in proof.steps:
        try:
            sibling = bytes.fromhex(step.sibling_hash_hex)
        except ValueError:
            return False
        if len(sibling) != 32:
            return False
        if step.position == "right":
            current = _merkle_parent_hash(current, sibling)
        elif step.position == "left":
            current = _merkle_parent_hash(sibling, current)
        else:
            return False
    return constant_time_equal(
        current.hex().encode("ascii"),
        expected_root_hex.encode("ascii"),
    )
