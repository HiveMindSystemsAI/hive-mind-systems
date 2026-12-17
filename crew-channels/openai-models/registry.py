"""OpenAI model registry + bounded evaluation. Stdlib only.
Generation is BLOCKED unless provably-free quota evidence is supplied.
A listed model is visible, not free. ray_gate_approved always False.
"""
from __future__ import annotations
import hashlib, json, re
from collections import Counter

DATED = re.compile(r"-20\d\d-\d\d-\d\d$")

def classify(mid: str) -> dict:
    m = mid.lower()
    if "embedding" in m: modality, lane = "embedding", "memory_search"
    elif "moderation" in m: modality, lane = "moderation", "safety_gate"
    elif "image" in m: modality, lane = "image", "art_visual"
    elif "tts" in m or m.startswith("tts"): modality, lane = "tts", "voice_out"
    elif "whisper" in m or "transcribe" in m: modality, lane = "transcription", "voice_in"
    elif "realtime" in m or "live" in m: modality, lane = "realtime_audio", "live_call"
    elif "audio" in m: modality, lane = "audio", "voice"
    elif "search" in m: modality, lane = "search", "research"
    elif "codex" in m: modality, lane = "code", "coding_worker"
    elif "healthcare" in m: modality, lane = "text_healthcare", "biology_review_only"
    else: modality, lane = "text", "reasoning_worker"
    tier = "pro" if "-pro" in m else "mini" if "mini" in m else "nano" if "nano" in m else "standard"
    return {"id": mid, "modality": modality, "crew_lane": lane, "tier": tier,
            "dated_snapshot": bool(DATED.search(m)),
            "alias": not bool(DATED.search(m)),
            "generation_blocked": True,
            "block_reason": "no provably-free quota evidence; listed != free",
            "ray_gate_approved": False}

def build_registry(model_ids):
    rows = [classify(m) for m in sorted(set(model_ids))]
    return {"count": len(rows), "models": rows,
            "by_modality": dict(Counter(r["modality"] for r in rows)),
            "by_lane": dict(Counter(r["crew_lane"] for r in rows)),
            "by_tier": dict(Counter(r["tier"] for r in rows)),
            "dated_snapshots": sum(r["dated_snapshot"] for r in rows),
            "aliases": sum(r["alias"] for r in rows),
            "generation_blocked": len(rows), "spend_usd": 0,
            "ray_gate_approved": False,
            "registry_hash": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()}

def evaluate(reg):
    """Metadata-only evaluation: preferred alias per lane (standard tier first)."""
    pref = {}
    for r in reg["models"]:
        if not r["alias"]: continue
        cur = pref.get(r["crew_lane"])
        score = (0 if r["tier"]=="standard" else 1, r["id"])
        if cur is None or score < cur[0]: pref[r["crew_lane"]] = (score, r["id"])
    return {"preferred_alias_per_lane": {k: v[1] for k, v in sorted(pref.items())},
            "method": "metadata only; no generation, 0 tokens, $0",
            "next_gate": "Ray names a call + free-quota proof, else stays blocked"}

def generation_gate(model_id, free_quota_proof=None, ray_named_call=False):
    if free_quota_proof and ray_named_call:
        return {"model": model_id, "allowed": True, "reason": "free proof + Ray named call"}
    return {"model": model_id, "allowed": False,
            "reason": "blocked: need provably-free quota AND Ray naming the call"}
