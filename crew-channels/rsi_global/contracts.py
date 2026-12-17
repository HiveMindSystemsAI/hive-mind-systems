"""Public-safe contracts for the Hive Mind / Grove crew channel (stdlib only)."""
import hashlib, json, re

VALID_TIERS = frozenset({"T1_in_silico_proxy", "T2_exact_verified", "T3_ray_approved"})
FORBIDDEN_KEYS = ("api_key", "password", "secret", "token", "private_key", "vault", "credential")
_SECRET_VALUE = re.compile(r"(ghp_|github_pat_|sk-[A-Za-z0-9]|AKIA[0-9A-Z]{16}|-----BEGIN)")

def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def assert_public_safe(obj):
    s = json.dumps(obj).lower()
    if any(k in s for k in FORBIDDEN_KEYS) or _SECRET_VALUE.search(json.dumps(obj)):
        raise ValueError("not public safe")
    return True

def normalize_seed_record(rec):
    if not isinstance(rec, dict):
        raise ValueError("seed must be dict")
    target = rec.get("target", rec.get("value", 0))
    return {"target": float(target), "tier": rec.get("tier", "T1_in_silico_proxy")}
