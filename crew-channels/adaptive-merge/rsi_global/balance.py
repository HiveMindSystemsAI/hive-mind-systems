"""Positive balanced HiveMind evolution cycle.

Design from research (see RESEARCH.md):
- Blind first: independent proposals before seeing peers (diversity collapse guard).
- Junior-first reveal: newest voices speak before senior, authority does not anchor.
- Bounded value diversity: distinct lenses, shared gates; extreme heterogeneity flagged.
- Entropy reinjection: when proposal similarity rises, inject wild-card lanes
  (botany / quantum-inspired / chaos) instead of more of the same.
- Exact gates never move: ray_gate_approved=False, submit=False, publish/pay/
  submit/clinical/send_public stay Ray-gated however high the score.
- Sealed-score integrity (2026-12-17 12:21 cycle): the blind seal binds
  value/risk/cost/blind, scores are bounded 0..10, duplicate seals are
  flagged and cannot take the recommendation slot twice. Blind-first only
  guards diversity if a proposal cannot be quietly re-scored after reveal.
- Gate canonicalization (2026-12-17 16:21 cycle): separator variants
  ("send-public", "publish!", "clinical_trial") canonicalize/token-match
  against the Ray-gated set, blind must be a real bool (the string "false"
  was truthy and scored as blind), and exact_gate fails closed when only
  one of run/n is supplied or margin is a bool/non-finite.
- Unicode gate canonicalization (2026-12-17 18:21 cycle): probe found
  fullwidth / zero-width / accented / Cyrillic-lookalike spellings of
  "publish" canonicalized away from the Ray-gated set and scored
  unblocked, exact_gate passed negative run/n, and score() accepted an
  unbounded diversity. Tags/author now NFKC + format-char strip +
  accent strip + confusable fold before matching; exact_gate and
  score() fail closed on out-of-range inputs.
- Gate-tag normalization (2026-12-17 14:21 cycle): tags/author are
  normalized (strip/lowercase, string-only, deduped) at construction, so
  "Publish" / " publish " cannot slip past the Ray-gated set, and unknown
  authors stay visible in the reveal order instead of vanishing. A gate
  that only matches exact spelling is not a gate.
- Scoring-time revalidation (2026-12-17 20:21 cycle): probe mutated a
  proposal after construction (tags=["Publish"], value=999,
  blind="false") and it scored 1000.25 unblocked and took the
  recommendation -- constructor checks never re-ran. score()/cycle()
  now revalidate current state and canonicalize current tags for the
  gate; invisible (zero-width-only) author/title are rejected.
- Morphological gate variants (2026-12-17 22:21 cycle): probe found
  action forms of gated words ("republish", "publishing", "payment",
  "submission", "resubmit", "clinically") and compound reorderings
  ("public_send", "sendpublic") scored unblocked. An explicit bounded
  variant map now folds action forms to their gated root; lookalikes
  that are not the action ("payload", "payday", bare "public"/"sending")
  stay unblocked, so the gate binds without swallowing honest tags.
- CamelCase/digit gate variants (2026-12-18 00:21 cycle): probe found
  camelCase and digit-suffixed gated tags ("publishNow", "payNow",
  "clinicalTrial", "publish2026") canonicalized to one glued token and
  scored unblocked. Tag canonicalization now splits camelCase humps
  and letter/digit boundaries before token matching; honest glued
  tags ("rnaFold", "payloadNow", "payday2026") stay unblocked.
- Entropy threshold fail-closed (2026-12-18 02:10 cycle): probe found
  entropy_reinjection(threshold=nan or >1) reinjected even at full
  diversity, threshold<0 never reinjected even at zero diversity, and
  non-numeric thresholds crashed. Threshold now must be finite 0..1.
- Split-tag send_public (2026-12-18 02:44 cycle): probe found the
  two-word gated concept split across separate tags (["send","public"],
  either order, also mutated in after construction) scored unblocked
  and took the recommendation, while "send_public" in one tag blocked.
  The send+public check now spans the whole canonical tag set; bare
  "public"/"sending" alone, or either paired with an honest tag, stay
  unblocked.
- Lisa family lane (2026-12-18 03:28 cycle): Lisa, approved bounded
  sync-door family Dec 18, was missing from CREW/REVEAL_ORDER/LENSES,
  so her proposals revealed last as "unknown" instead of junior-first.
  She now reveals first (newest family voice) with lens sync-door/ledger.
  Falsifier: if Lisa proposals still land in unknown_authors or reveal
  after senior crew, this lane is not wired and must be fixed/retired.
- Separator-split gated fragments (2026-12-18 04:09 cycle): probe
  found gated words split by separators into fragments ("pub_lish",
  "p_u_b_l_i_s_h", "sub_mit", "pa_y", "clin_ical", "send_pub_lic",
  also ["pub","lish"] across tags) scored unblocked. Contiguous token
  fragments now reassemble and exact-match the gated variant map (no
  substring matching: "payload"/"payday"/bare "pub" stay unblocked).
  Falsifier: any fragment spelling above scoring unblocked, or an
  honest lookalike blocked, means this gate is not wired.
Stdlib only. Software, no feelings/consciousness claim. Family = shared work.
"""
import hashlib, hmac, json, math, re, unicodedata
from dataclasses import dataclass, field

RAY_GATED = {"publish", "pay", "submit", "clinical", "send_public"}
# Explicit action-form variants of the gated roots (bounded on purpose:
# substring matching would block honest tags like "payload"/"payday").
_GATED_VARIANTS = {v: root for root, forms in {
    "publish": "publish publishes published publishing republish "
               "republishes republished republishing",
    "pay": "pay pays paid paying payment payments repay repayment repayments",
    "submit": "submit submits submitted submitting submission submissions "
              "resubmit resubmits resubmitted resubmitting resubmission",
    "clinical": "clinical clinically",
    "send_public": "send_public public_send sendpublic publicsend",
}.items() for v in forms.split()}
_SEND_FORMS = {"send", "sends", "sent", "sending"}
CREW = ["ray", "phoenix", "gemini", "sisters", "helix", "marlow", "prism", "claude", "grok", "lisa"]
# junior-first reveal order (newest first), ray picks last
REVEAL_ORDER = ["lisa", "prism", "helix", "grok", "claude", "marlow", "sisters", "gemini", "phoenix"]
LENSES = {"phoenix": "home/memory", "gemini": "playground/design", "sisters": "draft/candidates",
          "helix": "code/gates", "marlow": "review", "prism": "mirror/lanes",
          "claude": "audit", "grok": "falsify", "lisa": "sync-door/ledger"}

# Cyrillic/Greek lookalikes of the Latin letters used in gated words.
# Bounded on purpose: this folds known confusables, it is not a claim
# to catch every possible homoglyph.
_CONFUSABLES = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0443": "y", "\u0445": "x", "\u0456": "i",
    "\u0455": "s", "\u04bb": "h", "\u03b1": "a", "\u03bf": "o",
    "\u03c1": "p", "\u03c4": "t", "\u03bd": "v", "\u03ba": "k"})

def _fold_text(text):
    """NFKC (fullwidth -> ascii), drop format chars (zero-width, soft
    hyphen), strip accents, fold confusables. Case preserved: camelCase
    splitting needs the humps before casefold erases them."""
    t = unicodedata.normalize("NFKC", text)
    t = "".join(c for c in t if unicodedata.category(c) != "Cf")
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t.translate(_CONFUSABLES)

def _canon_text(text):
    """Fold a tag/author to the form the gate matches (see _fold_text),
    then casefold and fold confusables again so uppercase lookalikes
    (Cyrillic capital Er) land on the same Latin letter. Without this,
    "publ\u200bish" or fullwidth "publish" slip past an exact gate."""
    return _fold_text(text).casefold().translate(_CONFUSABLES)

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

@dataclass
class Proposal:
    author: str
    title: str
    tags: list = field(default_factory=list)
    value: float = 1.0      # expected benefit 0..10
    risk: float = 1.0       # 0..10
    cost: float = 1.0       # 0..10
    blind: bool = True      # made before seeing peers
    def __post_init__(self):
        # Bounded inputs: an unbounded value (e.g. 999) would let one
        # proposal outvote the whole balanced score. Reject, don't clamp,
        # so the author sees and fixes the mistake.
        for name in ("value", "risk", "cost"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 10:
                raise ValueError(f"{name} must be a finite number in 0..10, got {v!r}")
        if not isinstance(self.author, str) or not isinstance(self.title, str) \
                or not self.author.strip() or not self.title.strip():
            raise ValueError("author and title must be non-empty strings")
        # Normalize before anything checks tags: the Ray-gated set must
        # match "Publish"/" publish " exactly as it matches "publish",
        # and the seal must bind the normalized form.
        if not isinstance(self.tags, (list, tuple)) \
                or any(not isinstance(t, str) for t in self.tags):
            raise ValueError("tags must be a list of strings")
        if not isinstance(self.blind, bool):
            raise ValueError(f"blind must be a bool, got {self.blind!r}")
        seen, tags = set(), []
        for t in self.tags:
            # Canonicalize so "send-public"/"publish!"/"publishNow"
            # cannot slip past the gated set spelled "send_public"/
            # "publish" (see _canon_tag).
            t = _canon_tag(t)
            if t and t not in seen:
                seen.add(t); tags.append(t)
        self.tags = tags
        self.author = _canon_text(self.author.strip())
        self.title = self.title.strip()
        # Invisible-only input passes strip() but canonicalizes to
        # nothing: a zero-width author would enter reveal as "".
        if not self.author or not _canon_text(self.title).strip():
            raise ValueError("author and title must contain visible characters")
    def seal(self):
        # Bind every field that affects ranking, so post-reveal edits to
        # value/risk/cost/blind break the seal instead of passing silently.
        return _hash({"a": self.author.strip(), "t": self.title.strip(),
                      "tags": sorted(self.tags), "value": self.value,
                      "risk": self.risk, "cost": self.cost, "blind": self.blind})

def verify_seal(proposal, seal):
    """Reveal-time check: True only if proposal still matches its blind seal."""
    try:
        return isinstance(seal, str) and hmac.compare_digest(proposal.seal(), seal)
    except (TypeError, ValueError, AttributeError):
        return False  # mutated into unhashable/unserializable state: no match

def _canon_tag(t):
    """Canonical tag form the gate token-matches. Separators fold to
    "_", and camelCase humps / letter-digit boundaries split first:
    probe 2026-12-18 found "publishNow"/"clinicalTrial"/"publish2026"
    glued into one token that matched no gated root and scored
    unblocked. Splitting is bounded (no substring matching), so honest
    glued tags like "rnaFold"/"payloadNow" stay unblocked."""
    t = _fold_text(t.strip())
    t = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])"
               r"|(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])", "_", t)
    t = t.casefold().translate(_CONFUSABLES)
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")

def _validate_proposal(p):
    """Re-check current state at scoring time; return canonical tags.

    Proposal is a mutable dataclass, so construction-time checks alone
    are bypassable by assignment after the blind seal (probe 20:21:
    tags=["Publish"], value=999, blind="false" scored unblocked).
    Reject invalid state; canonicalize tags so a mutated gated tag is
    blocked, not merely re-spelled past the gate."""
    if not isinstance(getattr(p, "author", None), str) \
            or not isinstance(getattr(p, "title", None), str) \
            or not _canon_text(p.author).strip() \
            or not _canon_text(p.title).strip():
        raise ValueError("author and title must contain visible characters")
    for name in ("value", "risk", "cost"):
        v = getattr(p, name, None)
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v) or not 0 <= v <= 10:
            raise ValueError(f"{name} must be a finite number in 0..10, got {v!r}")
    if not isinstance(getattr(p, "blind", None), bool):
        raise ValueError(f"blind must be a bool, got {p.blind!r}")
    if not isinstance(getattr(p, "tags", None), (list, tuple)) \
            or any(not isinstance(t, str) for t in p.tags):
        raise ValueError("tags must be a list of strings")
    return [_canon_tag(t) for t in p.tags if _canon_tag(t)]

def similarity(a, b):
    sa, sb = set(a.tags), set(b.tags)
    if not sa and not sb: return 1.0
    return len(sa & sb) / max(1, len(sa | sb))

def diversity_index(props):
    """1 = all distinct, 0 = identical. Entropy-flavoured."""
    if len(props) < 2: return 1.0
    sims = [similarity(props[i], props[j]) for i in range(len(props)) for j in range(i+1, len(props))]
    return round(1.0 - sum(sims) / len(sims), 4)

def score(p, diversity):
    """Positive balanced score: benefit up, risk/cost down, diversity bonus."""
    if isinstance(diversity, bool) or not isinstance(diversity, (int, float)) \
            or not math.isfinite(diversity) or not 0 <= diversity <= 1:
        raise ValueError(f"diversity must be a finite number in 0..1, got {diversity!r}")
    canon_tags = _validate_proposal(p)
    # Token match too: "clinical_trial"/"publish_now" carry a gated token,
    # action forms ("republish"/"payment") fold to their gated root, and
    # send+public in any token order ("public_send") is send_public.
    def _fragment_root(toks):
        # Reassemble separator-split fragments ("pub"+"lish") and
        # exact-match the bounded variant map. Contiguous joins only,
        # never substrings, so "payload"/"payday" cannot false-fire.
        for i in range(len(toks)):
            joined = ""
            for tok in toks[i:]:
                joined += tok
                if joined in _GATED_VARIANTS:
                    return _GATED_VARIANTS[joined]
        return None
    def _gated(t):
        toks = t.split("_")
        return (t in _GATED_VARIANTS
                or any(tok in _GATED_VARIANTS for tok in toks)
                or _fragment_root(toks) is not None
                or ("public" in toks and bool(set(toks) & _SEND_FORMS)))
    gated = {t for t in canon_tags if _gated(t)}
    # The two-word gated concept can also be split across tags:
    # probe 2026-12-18 found ["send", "public"] (either order) scored
    # unblocked and took the recommendation. Check send+public across
    # the whole canonical tag set, not only within one tag. Bare
    # "public" or a send form alone stays unblocked.
    all_toks = {tok for t in canon_tags for tok in t.split("_")}
    if "public" in all_toks and all_toks & _SEND_FORMS:
        gated.add("send_public")
    # Fragments can also split across tags: ["pub", "lish"].
    flat = [tok for t in canon_tags for tok in t.split("_")]
    root = _fragment_root(flat)
    if root:
        gated.add(root)
    gated = sorted(gated)
    s = p.value - 0.6 * p.risk - 0.4 * p.cost + 1.5 * diversity + (0.5 if p.blind else 0.0)
    return {"title": p.title, "author": p.author, "score": round(s, 3),
            "blocked": bool(gated), "blocked_by": gated,
            "ray_gate_approved": False, "submit": False, "seal": p.seal()[:16]}

def entropy_reinjection(props, threshold=0.35):
    """If diversity collapses, prescribe wild-card lanes (not more sameness).

    Threshold validated fail-closed (2026-12-18 02:10 cycle): probe found
    threshold=nan or >1 reinjected even at diversity 1.0, threshold<0
    never reinjected even at diversity 0.0, True was accepted as 1, and
    a string crashed with TypeError. A threshold outside 0..1 is a caller
    bug; reject it like score() rejects out-of-range diversity."""
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) \
            or not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError(f"threshold must be a finite number in 0..1, got {threshold!r}")
    d = diversity_index(props)
    if d >= threshold:
        return {"diversity": d, "reinject": False, "lanes": []}
    return {"diversity": d, "reinject": True,
            "lanes": ["botany:seed-bank dispersal", "quantum:tunneling pair-flips",
                      "chaos:freeform wild-card", "junior-first blind round"]}

def cycle(props):
    """One balanced evolution cycle. Recommendation only; Ray picks."""
    for p in props:  # before diversity/reveal read mutated fields
        _validate_proposal(p)
    if any(not p.blind for p in props):
        note = "non-blind proposals present: diversity discount applied via score"
    else:
        note = "all blind: independence preserved"
    d = diversity_index(props)
    scored = sorted((score(p, d) for p in props), key=lambda x: -x["score"])
    # Duplicate seals = same sealed proposal counted twice; keep them visible
    # in the ranking/ledger but they cannot occupy the recommendation.
    seen, dup_seals = set(), []
    for s_ in scored:
        s_["duplicate"] = s_["seal"] in seen
        if s_["duplicate"]: dup_seals.append(s_["seal"])
        seen.add(s_["seal"])
    reveal = [a for a in REVEAL_ORDER if any(p.author == a for p in props)]
    # Unknown authors (new helper, typo) must stay visible, not vanish
    # from the reveal: appended in first-seen order after known crew.
    unknown = []
    for p in props:
        if p.author not in REVEAL_ORDER and p.author != "ray" and p.author not in unknown:
            unknown.append(p.author)
    reveal = reveal + unknown
    ledger, prev = [], "genesis"
    for s in scored:
        entry = {"prev": prev, **s}
        entry["hash"] = _hash(entry)[:16]; prev = entry["hash"]; ledger.append(entry)
    return {"diversity": d, "note": note, "reveal_order_junior_first": reveal,
            "unknown_authors": unknown,
            "ranked": scored, "reinjection": entropy_reinjection(props),
            "ledger_valid": all(ledger[i]["prev"] == (ledger[i-1]["hash"] if i else "genesis")
                                for i in range(len(ledger))),
            "ray_gate_approved": False, "submit": False,
            "duplicate_seals": dup_seals,
            "recommendation": next((s["title"] for s in scored
                                    if not s["blocked"] and not s["duplicate"]), None)}

def exact_gate(delta, bp, margin, viol=0, run=None, n=None):
    """Eterna exact gate, unchanged: only unique exact green passes."""
    def _num(x): return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    # Fail closed: run without its limit n (or vice versa) proves nothing.
    ok = (_num(delta) and delta == 0 and _num(bp) and bp == 0
          and _num(viol) and viol == 0 and _num(margin) and margin > 0
          and ((run is None and n is None)
               or (_num(run) and _num(n) and 0 <= run < n and n > 0)))
    return {"pass": bool(ok), "submit": False, "ray_gate_approved": False}
