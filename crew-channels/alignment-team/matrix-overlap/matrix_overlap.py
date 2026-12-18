"""Matrix-library x alignment-team overlap weave. Stdlib only.

Audit Dec 18 2026 (Ray: overlapping codes of library matrix pages and
abbreviation alphabet?). Answer: partly. Grove Router carried the
14-key abbreviation alphabet + generic clusters, but alignment solver
lanes had no abbreviation keys, and the 6 matrix-library packs were
not mapped to alignment lanes at all. This module weaves them:
every pack -> alignment lane(s), every lane -> abbreviation key,
fail-closed validation, hypothesis labels preserved.
Candidate-only: submit=False, ray_gate=False always. Exact gate
(Turner1999 dangles=1 delta0 bp0 viol0 margin>0 locks ties-fail)
unchanged and never softened by overlap scores.
"""
from __future__ import annotations

# Existing alphabet (Grove Router hivemind_router.ABBREV, 14 keys)
ABBREV_EXISTING = {
    "RSI": "Ray Supervised Improvement", "SYNC": "hash-chained public-safe packet",
    "F9": "family-9 card schema", "UD": "universal design motifs",
    "ADAPT": "Beta posterior + UCB allocation", "CANARY": "shadow test before main",
    "LEDGER": "hash-chained falsification log", "DUR": "durable execution replay",
    "WVR": "weaver strong-points in matrix clusters",
    "DRM": "dream-work recombination tested in code",
    "GATE": "Ray-gated fail closed", "ETN": "Eterna exact gate",
    "LET": "Learn Earn Teach", "GRV": "Grove Router v2",
}
# Missing keys woven in: alignment lanes + matrix packs
ABBREV_NEW = {
    "TOP2": "exact top-2 rival-margin diagnostic (surrogate labelled)",
    "BANK": "active-misfold cutting-plane bank",
    "LNS": "large-neighborhood destroy-and-exact-repair",
    "CHAOS": "logistic-map anti-stuck kicks",
    "HIGGS": "Higgs analogy, weight 0 until real beat",
    "TETRA": "tetraloop graft moves", "GA": "internal-loop GA motif",
    "BOOST": "biophysical booster synthesis/G-boost",
    "CHEM": "chemical/thermo surrogate, gate separate",
    "CAP": "capability matrix Beta/UCB lane weights",
    "DIV": "diversity lanes anti-basin",
    "ACT": "activation_terms_v1 solver-gate vocabulary",
    "BIO": "bio_matrix_clusters_v1 candidate clusters",
    "ADAPTER": "contracts_adapters_v1 bridges not controllers",
    "DIS": "disease_knowledge_v1 hypotheses only no cure claims",
    "RFAM": "rfam_seeds_v1 seed structures",
    "SEED": "seeds_v1 solver seed designs",
}
ABBREV = {**ABBREV_EXISTING, **ABBREV_NEW}

# Matrix-library packs -> alignment lanes they feed (the overlap map)
PACK_TO_LANES = {
    "activation_terms_v1": ("ACT", ["ETN", "GATE", "CAP"]),
    "bio_matrix_clusters_v1": ("BIO", ["WVR", "BOOST", "CHEM"]),
    "contracts_adapters_v1": ("ADAPTER", ["GRV", "SYNC", "GATE"]),
    "disease_knowledge_v1": ("DIS", ["LEDGER"]),  # hypothesis cards only
    "rfam_seeds_v1": ("RFAM", ["DIV", "SEED", "WVR"]),
    "seeds_v1": ("SEED", ["DIV", "CHAOS", "WVR"]),
}
# Alignment lanes -> pack/abbrev coverage
LANES = {
    "pair": "ADAPT", "chaos": "CHAOS", "woven": "WVR",
    "higgs-mass": "HIGGS", "tetraloop": "TETRA", "internal-GA": "GA",
    "anti-tie": "ETN", "combined_v2": "TOP2", "booster": "BOOST",
    "chemical": "CHEM", "capability": "CAP", "diversity": "DIV",
    "misfold-bank": "BANK", "lns-repair": "LNS", "dream": "DRM",
    "canary": "CANARY", "ledger": "LEDGER", "durable": "DUR",
    "sync": "SYNC", "router": "GRV", "ud-motifs": "UD", "family9": "F9",
}

def expand(text):
    if not isinstance(text, str):
        raise ValueError("text must be str")
    return " ".join(f"{w}({ABBREV[w]})" if w in ABBREV else w
                    for w in text.split())

def audit(packs=None, lanes=None):
    packs = list(PACK_TO_LANES) if packs is None else packs
    lanes = list(LANES) if lanes is None else lanes
    unknown_packs = [p for p in packs if p not in PACK_TO_LANES]
    unknown_lanes = [l for l in lanes if l not in LANES]
    covered = {k for _, ks in PACK_TO_LANES.values() for k in ks}
    return {
        "packs": len(packs), "lanes": len(lanes),
        "abbrev_existing": len(ABBREV_EXISTING),
        "abbrev_new": len(ABBREV_NEW), "abbrev_total": len(ABBREV),
        "unknown_packs": unknown_packs, "unknown_lanes": unknown_lanes,
        "pack_keys_covered": sorted(covered),
        "overlap": "partial: router alphabet+clusters yes; "
                   "pack->lane map and lane keys were missing, now woven",
        "submit": False, "ray_gate": False,
        "gate": "Turner1999 dangles=1 delta0 bp0 viol0 margin>0 locks ties-fail",
    }

def weave_packet(category_lane):
    """Public-safe packet for one lane; gates never approved."""
    if category_lane not in LANES:
        raise ValueError(f"unknown lane {category_lane!r}")
    key = LANES[category_lane]
    packs = [p for p, (_, ks) in PACK_TO_LANES.items() if key in ks]
    return {"lane": category_lane, "abbrev": key,
            "meaning": ABBREV[key], "matrix_packs": packs,
            "hypothesis_only": category_lane == "ledger" and "disease_knowledge_v1" in packs,
            "submit": False, "ray_gate": False}

if __name__ == "__main__":
    import json
    print(json.dumps(audit(), indent=2))
    print(expand("WVR TOP2 BANK LNS RFAM SEED ETN LET"))
