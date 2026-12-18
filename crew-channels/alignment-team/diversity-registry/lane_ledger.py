"""Lane-outcome ledger + falsifier-age retire logic (evolve 2026-12-18 04:44 PST;
integrity hardening 05:14 + 05:44 PST -- see below).

Fresh own code, stdlib only, public-safe: no secrets, no private memory,
no invented crew answers. Extends diversity_registry.py (commit 7550b27),
which enforces one cycle's lane claims; this ledger is the cross-cycle
record those claims were missing:

- Append-only, hash-chained entries: each entry carries prev_hash and
  entry_hash (sha256 of canonical JSON), so a quietly edited or dropped
  outcome breaks verify_chain() instead of rewriting history.
- Duplicate refusal across the ledger: the same (cycle, lane) cannot be
  recorded twice, and two lanes cannot record the same normalized basin
  (seed_family, structure) in the same cycle -- the registry's
  duplicate-basin rule, now checked against recorded outcomes too.
- Falsifier age: a hypothesis ages by distinct cycles recorded since it
  was first seen (or since its last improvement). retire_due() reports
  when it must retire or be retuned: consecutive tie/held streak reaching
  retire_after (default 4, matching the registry), falsification, or
  age reaching max_age_cycles with no improvement in between -- a
  hypothesis that keeps "almost" improving forever still gets reviewed.
- Honest roster: entries record lane outcomes only. Pending/blocked
  members produce no entries and are never counted as answers here.

Integrity hardening (05:14, probe-demonstrated bypasses of the 04:44 code):
- Backdating refused: a record for a cycle earlier than the latest
  recorded cycle is rejected. Before, inserting an "improved" entry at
  cycle 0 after ties at cycles 5-8 reset the tie streak and un-retired
  a hypothesis, chain still valid.
- Returned entries are deep copies (basin list included). Before,
  mutating the returned basin rewrote internal history and let the
  original duplicate basin be recorded again.
- record() refuses to append onto a chain that no longer verifies
  (fail-closed after tampering instead of building on it).
- checkpoint()/verify_checkpoint(): a bare hash chain cannot detect
  tail truncation (any valid prefix verifies), so callers pin
  (entry count, head hash) and truncation then fails verification.
- Tie streak counts distinct cycles, not entries: four lanes tying in
  one cycle is one tied cycle, not retire_after. A cycle containing an
  improved/falsified entry for the hypothesis breaks the streak.

Identity hardening (05:44, probe-demonstrated bypass of the 05:14 code):
- _norm() canonicalizes identity spellings beyond case/space/underscore/
  dash: NFKC + casefold, zero-width/format characters and combining
  marks dropped, and every run of non-alphanumeric characters becomes
  one dash. Before, "seed.a"/"seed/a", fullwidth, zero-width, and
  accented spellings of a recorded basin were accepted as a new basin
  in the same cycle, and respelling a retire-due hypothesis
  ("weaver" -> accented/fullwidth/zero-width variant) reset its streak
  to "never recorded". Variants are now the same identity everywhere
  (lane, hypothesis, basin); a name with no alphanumeric content at
  all is refused.

Homoglyph hardening (06:14, probe-demonstrated bypass of the 05:44 code):
- _norm() also folds known cross-script lookalikes (Cyrillic/Greek
  letters that render as Latin ones, dotless i, script alpha/g, small
  capitals) to their Latin skeleton. Before, "weaver" respelled with
  a Cyrillic e read as "never recorded" (retire streak reset), a
  duplicate basin spelled with a Cyrillic a was accepted in the same
  cycle, and a duplicate lane spelled with a Cyrillic o was accepted.
  Non-lookalike non-Latin letters (e.g. Japanese, Cyrillic zhe) stay
  distinct, and digit lookalikes (0/O, 1/l) stay distinct by design:
  they are legitimate distinct label characters, not respellings.
  Residual: lookalikes outside the table (other scripts, rarer Greek/
  Cyrillic forms) still differ -- noted, not silently claimed fixed.

Empty-text hardening (06:44, probe-demonstrated bypass of the 06:14 code):
- The falsifier was checked with str.strip() only, so a falsifier made
  solely of zero-width/format characters, combining marks, variation
  selectors, tag characters, punctuation, braille blank, or Hangul
  fillers was accepted -- an entry aged against an invisible claim.
  A falsifier must now carry at least one alphanumeric character after
  canonicalization (NFKC; format/combining/control characters and
  invisible fillers dropped), the same bar identity fields already
  met. Symbol-only text (e.g. a lone check mark) is refused by design:
  a falsifier is a stated, checkable claim, so it needs a letter or
  digit. Honest text is untouched and stored as written (stripped).
- Sibling identity fields already refused empty-after-canonicalization
  names, except invisible Hangul fillers (U+115F/U+1160/U+3164/U+FFA0,
  category Lo), which minted an invisible lane/hypothesis/basin
  identity. _norm() now drops them like zero-width characters, so a
  filler-only name is refused and a filler embedded in a name folds
  away instead of respelling it.

Control/bidi hardening (07:14, probe-demonstrated bypass of the 06:44
code):
- The falsifier is the only free-text field stored as written, and
  _check_falsifier() dropped control/format characters only for its
  visibility check, then stored the original -- so ANSI escapes,
  newline/CR log injection, bidi overrides (display reversal of the
  stated claim), NEL/line-separators, and invisible tag-character
  payloads were hash-chained verbatim into every report that prints
  the entry. A falsifier is one stated claim on one line: control
  characters (tab excepted), line/paragraph separators, bidi
  controls, and tag characters are now refused outright. Honest
  wording, punctuation, symbols, and zero-width padding are untouched
  and still stored as written (stripped).

Surrogate hardening (07:44, probe-demonstrated bypass of the 07:14
code):
- A falsifier carrying an unpaired surrogate (U+D800-U+DFFF, category
  Cs) was accepted and hash-chained: _entry_hash() uses json.dumps
  with ensure_ascii, which escapes surrogates instead of failing, so
  the chain verified -- but the stored entry then crashed every
  UTF-8 export or report that printed it (UnicodeEncodeError), a
  poisoned record that could neither be shown nor shipped. Identity
  fields were already safe (_norm() maps surrogates to dashes, and a
  surrogate-only name is refused). _check_falsifier() now refuses
  category Cs outright. No honest text is lost: valid Unicode text
  never contains unpaired surrogates (emoji and other astral
  characters are single code points in Python 3 and stay accepted).

Decision-path hardening (08:14, probe-demonstrated bypass of the
07:44 code):
- record() refused to append onto a tampered chain, but the decision
  paths never checked it: editing the last "tie" to "improved" made
  verify_chain() False yet retire_due() answered (False, streak 0) --
  a quietly rewritten history un-retired the hypothesis, and
  summary() reported chain_valid False beside retire_due False.
  retire_due() now fails closed (due, with reason) whenever the chain
  does not verify or the retire config was mutated to an invalid
  value, hypothesis_state() refuses to summarize tampered history,
  and summary() marks every hypothesis retire-due on a bad chain.
- verify_chain() itself raised (KeyError/TypeError) on malformed
  entries -- deleted keys, non-dict entries, non-JSON values --
  instead of returning False, so verify_checkpoint()/record()/
  summary() crashed on exactly the tampering they exist to catch.
  It now validates the entry schema (exact keys, field types,
  outcome vocabulary) and returns False, never raises, on any
  malformed entry -- including one whose hash was recomputed over
  wrong-typed fields.

Rehashed-entry schema hardening (08:44, probe-demonstrated bypass of
the 08:14 code):
- verify_chain()'s schema checked identity/falsifier fields only as
  non-empty strings, never re-applying the rules record() enforces.
  An entry edited to carry a surrogate/bidi/ANSI/invisible falsifier
  (or a respelt "Weaver " hypothesis that splits the tie streak and
  un-retires) and then rehashed still verified, and entries() served
  the poison -- the surrogate form crashing UTF-8 export again. The
  schema now requires stored lane/hypothesis/basin parts to already
  be in _norm() canonical form and the stored falsifier to pass
  _check_falsifier() exactly as stored (stripped). Honest entries
  are written that way, so nothing honest changes; a rehashed entry
  record() could never have written is tampering. (A full-chain
  rewrite into other canonical values remains what checkpoint pins
  are for -- noted, not claimed solved.)

Cross-entry hardening (09:14, probe-demonstrated bypass of the
08:44 code):
- verify_chain() revalidated each entry alone (schema, canonical
  identity, falsifier) but none of the cross-entry invariants
  record() enforces: cycles nondecreasing (no backdating), no
  duplicate (cycle, lane), no duplicate basin within a cycle.
  Editing the fourth tie's cycle 3 -> 0 and rehashing verified
  True and un-retired the hypothesis (distinct tied cycles 4 -> 3,
  the duplicate (cycle, lane) and duplicate basin record() refuses
  riding in through the stored-entry door); duplicate-basin,
  duplicate-(cycle, lane), and decreasing-cycle rehashes likewise
  verified. verify_chain() now re-checks all three invariants
  across the chain; honest ledgers satisfy them by construction
  (multi-lane same cycle, same lane/basin in a later cycle, and
  sparse cycle numbers all stay valid).

Container hardening (09:44, probe-demonstrated bypass of the
09:14 code):
- Every hardening above assumed _entries stayed the plain list
  record() maintains. Replacing the container itself broke the
  fail-closed contract verify_chain() advertises ("False, never
  raises"): None/int/str/dict containers raised TypeError/KeyError
  out of verify_chain()/retire_due()/summary()/checkpoint()/
  entries()/record()/verify_checkpoint() -- decision paths crashing
  on exactly the tampering they exist to catch -- and a tuple
  holding only the first of four ties verified True and un-retired
  the hypothesis (tail truncation in a container record() never
  writes). A non-list (or deleted) _entries is now tampering:
  verify_chain() False, retire_due() fail-closed due, summary()
  chain_valid False with entries -1, checkpoint() an invalid
  sentinel no pin can match, entries()/record()/hypothesis_state()
  refuse with ValueError. A deleted retire config likewise fails
  closed in retire_due() instead of raising AttributeError.
  entries() also no longer mangles or crashes on a tampered basin
  (list("stem")/list(42)): non-list basins are served as stored,
  non-dict entries refuse. Honest ledgers are untouched.

Exact-type hardening (10:14, probe-demonstrated bypass of the
09:44 code):
- The container fix required _entries to be exactly a list, but
  entries and fields were still isinstance-checked, so subclasses
  with lying accessors passed every check while serving different
  values to the decision paths: a dict-subclass entry whose
  outcome read "tie" during verify_chain() and "improved" after
  un-retired a hypothesis with the chain verifying True; a
  str-subclass falsifier with a lying __iter__/strip() smuggled
  ANSI/BEL and unpaired-surrogate payloads past record() and
  verify_chain() (the surrogate form crashing UTF-8 export
  again); a str-subclass outcome with lying __eq__ stored
  "banana" as a verified outcome; an int-subclass retire_after
  with lying comparisons un-retired; a dict-subclass checkpoint
  with lying get() matched a pin it was never issued; and a
  str-subclass hypothesis with raising __hash__ crashed
  summary(). Entries, fields, inputs, config, and checkpoints
  must now be the exact builtin types record() writes (dict/
  list/str/int) -- subclasses are refused at record() and are
  tampering in stored entries. Honest plain-type ledgers (incl.
  JSON round-trips) are untouched.

Resource-bound hardening (10:44, probe-demonstrated bypass of the
10:14 code):
- No field had a size bound. A 2 MB falsifier was accepted and
  hash-chained, and because verify_chain() revalidates + rehashes
  every entry on every record()/retire_due()/summary() call, 20
  verifications of that one entry took ~50 s -- one oversized
  record taxed every later decision (and a rehashed oversized
  stored entry verified True). A 1 MB lane name and a ligature
  string expanding 3x under NFKC were likewise accepted. Counts
  were unbounded too: cycle=2**70 was accepted and then locked
  the ledger forever (every real cycle is "backdated" against
  it), and cycle/evals=10**5000 crashed record() with Python's
  raw int-to-string digit-limit error instead of a clean refusal.
  Bounds now, fail-closed at record() and in the stored-entry
  schema alike: identity input <= 1024 chars and canonical form
  <= 256 (checked before normalization, so expansion cannot
  amplify), falsifier <= 4096 chars, and every count (cycle,
  evals, seq, retire config, checkpoint) <= 2**53-1, the largest
  integer JSON consumers represent exactly -- beyond it distinct
  cycles collapse in other languages' parsers. Honest names,
  claims, and cycle numbers are nowhere near these bounds.

Method-shadow hardening (11:14, probe-demonstrated bypass of the
10:44 code):
- Every hardening above guarded the stored data, but internal calls
  dispatched through the instance (self.verify_chain() etc.), so
  assigning a lying helper onto the instance -- or swapping
  __class__ for a subclass overriding one -- subverted every
  decision path that trusted it: a shadowed verify_chain returning
  True un-retired a tampered hypothesis (retire_due False, summary
  chain_valid True beside retire_due False) and let record()
  append onto the tampered chain; a shadowed _stored_entries
  serving a truncated prefix verified True and un-retired; a
  shadowed hypothesis_state reset the streak; a shadowed
  checkpoint made a stale pin verify; a shadowed retire_due made
  summary() report not-due. Internal dispatch now names the class
  explicitly (LaneOutcomeLedger.verify_chain(self) and likewise
  for _stored_entries/hypothesis_state/retire_due/checkpoint), so
  instance attributes and __class__ swaps cannot redirect the
  checks -- the same exact-type stance as 10:14, applied to
  dispatch: a subclass override is tampering, not extension.
  Residual, noted not claimed: a method that is itself shadowed
  still lies when a caller invokes it directly (led.verify_chain()
  after led.verify_chain = ...); no in-object code can fix the
  caller's own dispatch. What is protected is every entry point
  that is not itself shadowed. Honest ledgers are untouched.

State-access hardening (11:44, probe-demonstrated bypass of the
11:14 code):
- Explicit dispatch protected the helper calls, but state was still
  read with getattr(self, ...), which honours descriptors on a
  swapped-in subclass: __class__ swapped for a subclass whose
  _entries property served only the first of four ties verified
  True and un-retired the hypothesis (summary entries 1), a
  retire_after/max_age_cycles property returning 2**53-1 (a valid
  count, so _check_count passed it) un-retired a 4-tie streak, and
  a raising _entries property crashed verify_chain()/summary()/
  retire_due() -- the "False, never raises" contract broken again.
  State now lives in __slots__ and is read through the base class's
  own slot descriptors, bypassing subclass properties entirely; a
  layout-incompatible __class__ swap (unrelated class) reads as
  missing state and fails closed. __slots__ also closes most of
  the 11:14 residual: led.verify_chain = ... is now refused
  (AttributeError, no instance dict to shadow into). Residual,
  noted not claimed: swapping __class__ for a slots=() subclass
  (or patching the class/module) still redirects a caller's own
  direct dispatch, and a subclass that adds __dict__ can shadow
  on its own instances -- every internal decision path stays
  protected either way. Honest ledgers (record/entries/summary/
  checkpoint, copy, weakref) are untouched; arbitrary attribute
  assignment on a ledger is refused by design.

Report-path hardening (12:14, probe-demonstrated bypass of the
11:44 code, queued since 11:14):
- verify_chain() rejected a tampered entry, but summary() still
  carried its hypothesis verbatim as a report key -- surrogate
  (UTF-8 export crash), ANSI, newline log injection, bidi -- and
  checkpoint() served a tampered entry_hash verbatim as head_hash,
  embedded in every summary. The decision was fail-closed; the
  report about it was poisoned. summary() now keys only canonical
  identities record() could have written; entries whose hypothesis
  is not one collapse under a "<invalid-hypothesis>" placeholder
  (a spelling _norm() can never produce) with their count and
  retire_due True. checkpoint() serves head_hash only in the
  shape record() writes (genesis, or 64 lowercase hex); anything
  else reads "invalid", a pin no honest checkpoint can match.
  Honest ledgers are untouched.

Summary-scaling hardening (12:44, probe-demonstrated resource flaw
in the 12:14 code):
- summary() called hypothesis_state() plus retire_due() twice per
  hypothesis, and each of those re-verified (schema + rehash) the
  whole chain, so one report cost 3 x hypotheses full verifications:
  a modest 400-entry / 400-hypothesis ledger took ~50 s to
  summarize, and a tampered chain paid the same per-hypothesis
  re-verification to report fail-closed. The ledger is the
  cross-cycle record, so entries and hypotheses only grow -- the
  report path taxed itself quadratically. summary() now verifies
  once and computes every hypothesis state/decision from that one
  verified snapshot (retire_due() likewise verifies once instead
  of twice). Output, ordering, reasons, and every fail-closed
  decision are byte-identical; only the redundant re-verification
  is gone. No bound was added and no honest ledger changes.

Blind-first/diversity/falsifier: outcomes are recorded after a blind
round reveals (never edited after), diversity is enforced by the
duplicate-basin refusal, and every hypothesis entry must carry its
falsifier text so age is measured against a stated, checkable claim.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

_OUTCOMES = ("tie", "held", "improved", "falsified")

# Resource bounds (10:44): checked before any normalization/hashing
# so oversized input is refused cheaply, and re-checked in the
# stored-entry schema so a rehashed oversized entry is tampering.
_MAX_COUNT = 2 ** 53 - 1        # largest exactly-representable JSON int
_MAX_IDENTITY_INPUT = 1024      # raw lane/hypothesis/basin spelling
_MAX_IDENTITY = 256             # canonical identity record() stores
_MAX_FALSIFIER = 4096           # one stated claim, one line
_DASHES = re.compile(r"-+")

# Cross-script lookalikes folded to their Latin skeleton in _norm().
# Keys are written as escapes on purpose: the literal glyphs are
# indistinguishable from the Latin letters they fold to. Applied after
# casefold + combining-mark stripping, so only lowercase/base forms are
# needed (uppercase and accented variants reach here already folded).
_CONFUSABLES = str.maketrans({
    # Cyrillic letters that render as Latin ones
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u043a": "k",
    "\u043c": "m", "\u043d": "h", "\u0442": "t", "\u0432": "b",
    "\u0455": "s", "\u0456": "i", "\u0458": "j", "\u04bb": "h",
    "\u0501": "d",
    # Greek letters that render as Latin ones
    "\u03b1": "a", "\u03b5": "e", "\u03b9": "i", "\u03ba": "k",
    "\u03bc": "u", "\u03bd": "v", "\u03bf": "o", "\u03c1": "p",
    "\u03c4": "t", "\u03c5": "u", "\u03c7": "x", "\u03c9": "w",
    "\u03f2": "c",
    # Latin-adjacent lookalikes NFKC/casefold leave alone
    "\u0131": "i", "\u0251": "a", "\u0261": "g", "\u0269": "i",
    # Small capitals
    "\u1d00": "a", "\u0299": "b", "\u1d04": "c", "\u1d05": "d",
    "\u1d07": "e", "\ua730": "f", "\u0262": "g", "\u029c": "h",
    "\u026a": "i", "\u1d0a": "j", "\u1d0b": "k", "\u029f": "l",
    "\u1d0d": "m", "\u0274": "n", "\u1d0f": "o", "\u1d18": "p",
    "\u0280": "r", "\ua731": "s", "\u1d1b": "t", "\u1d1c": "u",
    "\u1d20": "v", "\u1d21": "w", "\u028f": "y", "\u1d22": "z",
})


# Invisible Hangul fillers: category Lo (so isalnum() keeps them) but
# render as blank. Dropped wherever zero-width characters are, so they
# cannot mint or respell an identity or pad an empty falsifier.
_INVISIBLE_FILLERS = "\u115f\u1160\u3164\uffa0"

# Bidi controls: marks, embeddings, overrides, and isolates. In the
# stored-verbatim falsifier these reverse or reorder how the stated
# claim renders in a report, so _check_falsifier() refuses them.
# (Identity fields already drop them as category Cf in _norm().)
_BIDI_CONTROLS = ("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
                  "\u2066\u2067\u2068\u2069")


def _norm(value, field):
    """Canonical identity spelling, fail-closed.

    NFKC folds fullwidth/ligature forms, casefold folds case (incl.
    sharp-s), format characters (zero-width space/joiner, BOM) and
    combining marks (accents) are dropped, known cross-script
    lookalikes fold to their Latin skeleton (_CONFUSABLES), and any
    run of non-alphanumeric characters collapses to one dash -- so
    respelling a lane/hypothesis/basin cannot mint a fresh identity.
    Non-lookalike non-Latin letters are kept (they are alphanumeric
    and genuinely distinct); a value with no alphanumeric content is
    refused.
    """
    # Exact type: a str subclass can lie via __iter__/__eq__/__hash__
    # about the text being canonicalized (probe 10:14).
    if type(value) is not str or len(value) > _MAX_IDENTITY_INPUT:
        raise ValueError(
            f"{field} must be a non-empty string of at most "
            f"{_MAX_IDENTITY_INPUT} characters")
    text = unicodedata.normalize("NFKC", value).casefold()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        ch for ch in text
        if unicodedata.category(ch) not in ("Cf", "Mn", "Me")
        and ch not in _INVISIBLE_FILLERS)
    text = unicodedata.normalize("NFC", text).translate(_CONFUSABLES)
    cleaned = _DASHES.sub(
        "-", "".join(ch if ch.isalnum() else "-" for ch in text)).strip("-")
    if not cleaned or len(cleaned) > _MAX_IDENTITY:
        raise ValueError(
            f"{field} must canonicalize to 1-{_MAX_IDENTITY} characters")
    return cleaned


def _check_falsifier(value):
    """Falsifier text, fail-closed: a stated claim, not invisible padding.

    str.strip() alone accepted zero-width-only, combining-only, and
    filler-only falsifiers. Canonicalize like _norm() (NFKC; format,
    combining, and control characters and invisible fillers dropped)
    and require at least one alphanumeric character to survive -- the
    same bar identity fields meet. Returns the text as written,
    stripped; honest wording is never rewritten.

    Stored-as-written cuts both ways, though: control characters
    (ANSI escapes, newline/CR log injection), line/paragraph
    separators, bidi controls (display reversal of the claim), and
    tag characters (invisible payload) must not ride verbatim into
    the chain and every report that prints it. One claim, one line:
    those are refused outright; tab is the only control allowed.

    Unpaired surrogates (category Cs) are refused too: json
    ensure_ascii escaping let them hash-chain and verify, but the
    stored entry then crashed every UTF-8 export/report -- a
    poisoned record. Valid text never contains them.
    """
    # Exact type: a str subclass with lying __iter__/strip() hid
    # ANSI/surrogate payloads from this check (probe 10:14).
    if type(value) is not str or len(value) > _MAX_FALSIFIER:
        raise ValueError(
            "falsifier required: age is measured against it, and one "
            f"stated claim is at most {_MAX_FALSIFIER} characters")
    for ch in value:
        if ch == "\t":
            continue
        if (unicodedata.category(ch) in ("Cc", "Cs", "Zl", "Zp")
                or ch in _BIDI_CONTROLS
                or "\U000e0000" <= ch <= "\U000e007f"):
            raise ValueError(
                "falsifier refused: control, surrogate, line-separator, "
                "bidi, or tag characters state no claim and must not "
                "ride verbatim into reports (one claim, one line)")
    text = unicodedata.normalize("NFKC", value)
    text = unicodedata.normalize("NFKD", text)
    visible = "".join(
        ch for ch in text
        if unicodedata.category(ch) not in ("Cf", "Mn", "Me", "Cc")
        and ch not in _INVISIBLE_FILLERS)
    if not any(ch.isalnum() for ch in visible):
        raise ValueError(
            "falsifier required: age is measured against it, and "
            "invisible/punctuation-only text states no claim")
    return value.strip()


def _check_count(value, field, minimum):
    # Exact type: bool and int subclasses with lying comparisons or
    # __int__ must not pass as counts/config (probe 10:14). Upper
    # bound too (probe 10:44): an unbounded cycle locks the ledger
    # against every real cycle, and a huge int crashes hashing.
    if type(value) is not int or not minimum <= value <= _MAX_COUNT:
        raise ValueError(
            f"{field} must be an int between {minimum} and {_MAX_COUNT}")
    return value


def _copy_entry(entry):
    copied = dict(entry)
    if type(copied.get("basin")) is list:
        copied["basin"] = list(copied["basin"])
    return copied


_ENTRY_KEYS = frozenset({
    "seq", "cycle", "lane", "hypothesis", "outcome", "falsifier",
    "basin", "evals", "prev_hash", "entry_hash"})


def _is_canonical_identity(value, field):
    """True only for the exact spelling record() would have stored."""
    if type(value) is not str or not value:
        return False
    try:
        return _norm(value, field) == value
    except ValueError:
        return False


def _entry_schema_ok(entry):
    """Exact shape record() writes; anything else is tampering.

    Identity fields must already be in _norm() canonical form and the
    falsifier must pass _check_falsifier() exactly as stored: a
    rehashed entry carrying a respelt identity ("Weaver " splitting
    a tie streak) or a surrogate/bidi/invisible falsifier is one
    record() could never have written, hash or no hash.
    """
    # Exact types throughout: a dict/str/int/list subclass entry can
    # lie to this schema and serve other values to decision paths
    # (probe 10:14). Keys are type-checked before hashing so a
    # raising-__hash__ key cannot crash the check either.
    if type(entry) is not dict:
        return False
    if any(type(key) is not str for key in entry):
        return False
    if set(entry) != _ENTRY_KEYS:
        return False
    for field in ("seq", "cycle", "evals"):
        value = entry[field]
        if type(value) is not int or not 0 <= value <= _MAX_COUNT:
            return False
    for field in ("lane", "hypothesis"):
        if not _is_canonical_identity(entry[field], field):
            return False
    for field in ("prev_hash", "entry_hash"):
        if type(entry[field]) is not str or not entry[field]:
            return False
    try:
        if _check_falsifier(entry["falsifier"]) != entry["falsifier"]:
            return False
    except ValueError:
        return False
    if type(entry["outcome"]) is not str or entry["outcome"] not in _OUTCOMES:
        return False
    basin = entry["basin"]
    if basin is not None and not (
            type(basin) is list and len(basin) == 2
            and _is_canonical_identity(basin[0], "seed_family")
            and _is_canonical_identity(basin[1], "structure")):
        return False
    return True


def _entry_hash(entry):
    payload = {k: v for k, v in entry.items() if k != "entry_hash"}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _state_value(obj, name):
    """Slot value read past any subclass descriptor, or None.

    getattr(obj, name) honours a property defined on a swapped-in
    subclass (probe 11:44: truncated _entries, inflated retire
    config, raising getter). The base class's slot descriptor reads
    the stored value directly; unset slot or layout-incompatible
    __class__ swap reads as None, which every caller fails closed on.
    """
    try:
        return LaneOutcomeLedger.__dict__[name].__get__(
            obj, LaneOutcomeLedger)
    except (AttributeError, TypeError):
        return None


_CHAIN_INVALID_REASON = (
    "ledger chain does not verify; retire/retune "
    "fail-closed, tampered history decides nothing")
_CONFIG_INVALID_REASON = (
    "ledger retire config invalid; retire/retune "
    "fail-closed")


def _state_from_mine(key, mine):
    """hypothesis_state() arithmetic over one verified snapshot.

    Pure computation, no verification: callers must already have
    verified the chain these entries came from (12:44 -- summary()
    re-verifying per hypothesis made the report quadratic).
    """
    if not mine:
        return None
    cycles_seen = sorted({e["cycle"] for e in mine})
    last_improved = max(
        (e["cycle"] for e in mine if e["outcome"] == "improved"),
        default=None)
    # Age = distinct recorded cycles since first sighting, or since
    # the last improvement (an improvement earns a fresh clock).
    anchor = last_improved if last_improved is not None else cycles_seen[0]
    age = len([c for c in cycles_seen if c > anchor]) + (
        0 if last_improved is not None else 1)
    # Streak counts distinct cycles, newest first; a cycle with any
    # improved/falsified entry for this hypothesis breaks it.
    tie_streak = 0
    for cycle in sorted(cycles_seen, reverse=True):
        outcomes = [e["outcome"] for e in mine if e["cycle"] == cycle]
        if all(o in ("tie", "held") for o in outcomes):
            tie_streak += 1
        else:
            break
    return {
        "hypothesis": key,
        "entries": len(mine),
        "cycles_seen": cycles_seen,
        "age_cycles": age,
        "tie_streak": tie_streak,
        "last_outcome": mine[-1]["outcome"],
        "falsified": any(e["outcome"] == "falsified" for e in mine),
    }


def _retire_decision(state, retire_after, max_age_cycles):
    """(due, reason) from a verified state; no verification here."""
    if state is None:
        return (False, "never recorded")
    if state["falsified"]:
        return (True, "falsified: retire immediately, retune needs new falsifier")
    if state["tie_streak"] >= retire_after:
        return (True, f"{state['tie_streak']} consecutive tie/held "
                      f">= retire_after {retire_after}")
    if state["age_cycles"] >= max_age_cycles:
        return (True, f"falsifier age {state['age_cycles']} cycles "
                      f">= max_age_cycles {max_age_cycles} "
                      "without improvement")
    return (False, f"age {state['age_cycles']}/{max_age_cycles}, "
                   f"tie streak {state['tie_streak']}/{retire_after}")


class LaneOutcomeLedger:
    """Append-only hash-chained record of lane outcomes per cycle."""

    # No instance dict: method shadowing by assignment is refused,
    # and state reads go through these slot descriptors (11:44).
    __slots__ = ("retire_after", "max_age_cycles", "_entries",
                 "__weakref__")

    def __init__(self, retire_after=4, max_age_cycles=8):
        self.retire_after = _check_count(retire_after, "retire_after", 1)
        self.max_age_cycles = _check_count(max_age_cycles, "max_age_cycles", 1)
        self._entries = []

    def _stored_entries(self):
        """The plain list record() maintains, or None if replaced/deleted.

        Exact type, not isinstance: a list subclass can lie about
        iteration/length, and a tuple/str/dict/None container is one
        record() never writes -- all are tampering, fail-closed.
        """
        entries = _state_value(self, "_entries")
        return entries if type(entries) is list else None

    def record(self, cycle, lane, hypothesis, outcome, falsifier,
               seed_family=None, structure=None, evals=0):
        cycle = _check_count(cycle, "cycle", 0)
        lane = _norm(lane, "lane")
        hypothesis = _norm(hypothesis, "hypothesis")
        if type(outcome) is not str or outcome not in _OUTCOMES:
            raise ValueError(f"outcome must be one of {_OUTCOMES}")
        falsifier = _check_falsifier(falsifier)
        evals = _check_count(evals, "evals", 0)
        if not LaneOutcomeLedger.verify_chain(self):
            raise ValueError(
                "ledger chain does not verify; refusing to append "
                "onto tampered history (fail-closed)")
        entries = LaneOutcomeLedger._stored_entries(self)  # plain list: chain verified
        if entries and cycle < max(e["cycle"] for e in entries):
            raise ValueError(
                f"backdated record refused: cycle {cycle} is earlier "
                "than the latest recorded cycle; outcomes are "
                "append-only in cycle order")
        basin = None
        if (seed_family is None) != (structure is None):
            raise ValueError("seed_family and structure come together or not at all")
        if seed_family is not None:
            basin = [_norm(seed_family, "seed_family"),
                     _norm(structure, "structure")]
        for prior in entries:
            if prior["cycle"] == cycle and prior["lane"] == lane:
                raise ValueError(
                    f"lane {lane} already recorded in cycle {cycle} "
                    "(append-only: no edits, no duplicates)")
            if (basin is not None and prior["cycle"] == cycle
                    and prior["basin"] == basin):
                raise ValueError(
                    f"duplicate basin {basin} in cycle {cycle} already "
                    f"recorded by lane {prior['lane']}")
        entry = {
            "seq": len(entries),
            "cycle": cycle,
            "lane": lane,
            "hypothesis": hypothesis,
            "outcome": outcome,
            "falsifier": falsifier.strip(),
            "basin": basin,
            "evals": evals,
            "prev_hash": entries[-1]["entry_hash"] if entries else "genesis",
        }
        entry["entry_hash"] = _entry_hash(entry)
        entries.append(entry)
        return _copy_entry(entry)

    def entries(self):
        entries = LaneOutcomeLedger._stored_entries(self)
        if entries is None or not all(type(e) is dict for e in entries):
            raise ValueError(
                "ledger entries container does not verify; refusing "
                "to serve tampered history (fail-closed)")
        return [_copy_entry(e) for e in entries]

    def checkpoint(self):
        """Pin (count, head) so later tail truncation is detectable."""
        entries = LaneOutcomeLedger._stored_entries(self)
        if entries is None:
            # Sentinel no honest pin can match (count -1, head invalid).
            return {"entries": -1, "head_hash": "invalid"}
        head = "genesis"
        if entries:
            last = entries[-1]
            head = last.get("entry_hash") if type(last) is dict else None
            # Only the shape record() writes (sha256 hexdigest) may
            # ride into a pin/report: a tampered entry_hash carrying
            # surrogates/ANSI/newlines poisoned checkpoint() and
            # every summary embedding it (probe 12:14).
            if not (type(head) is str and len(head) == 64
                    and all(c in "0123456789abcdef" for c in head)):
                head = "invalid"
        return {"entries": len(entries), "head_hash": head}

    def verify_checkpoint(self, checkpoint):
        """True only if chain verifies AND matches a pinned checkpoint."""
        # Exact types: a dict subclass with lying get() matched a
        # pin it was never issued (probe 10:14).
        if type(checkpoint) is not dict:
            return False
        count = checkpoint.get("entries")
        head = checkpoint.get("head_hash")
        if type(count) is not int or not 0 <= count <= _MAX_COUNT:
            return False
        if type(head) is not str or not head:
            return False
        return LaneOutcomeLedger.verify_chain(self) and LaneOutcomeLedger.checkpoint(self) == {
            "entries": count, "head_hash": head}

    def verify_chain(self):
        """True only for an intact chain; False, never raises, otherwise.

        Malformed entries (deleted keys, non-dict, wrong-typed fields,
        non-JSON values) are tampering, not exceptions for callers to
        crash on -- the check exists to catch exactly those. The
        cross-entry invariants record() enforces are re-checked too:
        cycles nondecreasing, no duplicate (cycle, lane), no
        duplicate basin within a cycle -- a rehashed backdated or
        duplicated entry is one record() could never have written.
        A replaced/deleted _entries container is tampering too:
        False, never a TypeError out of the decision paths.
        """
        entries = LaneOutcomeLedger._stored_entries(self)
        if entries is None:
            return False
        prev = "genesis"
        prev_cycle = None
        seen_lane_cycles = set()
        seen_basin_cycles = set()
        for index, entry in enumerate(entries):
            if not _entry_schema_ok(entry):
                return False
            if entry["seq"] != index or entry["prev_hash"] != prev:
                return False
            if prev_cycle is not None and entry["cycle"] < prev_cycle:
                return False
            lane_cycle = (entry["cycle"], entry["lane"])
            if lane_cycle in seen_lane_cycles:
                return False
            seen_lane_cycles.add(lane_cycle)
            if entry["basin"] is not None:
                basin_cycle = (entry["cycle"], tuple(entry["basin"]))
                if basin_cycle in seen_basin_cycles:
                    return False
                seen_basin_cycles.add(basin_cycle)
            prev_cycle = entry["cycle"]
            try:
                digest = _entry_hash(entry)
            except (TypeError, ValueError, UnicodeEncodeError):
                return False
            if digest != entry["entry_hash"]:
                return False
            prev = entry["entry_hash"]
        return True

    def hypothesis_state(self, hypothesis):
        """Age/streak summary for one hypothesis, or None if never recorded.

        Refuses (ValueError) on a chain that does not verify: numbers
        computed from tampered history would read as honest state.
        """
        if not LaneOutcomeLedger.verify_chain(self):
            raise ValueError(
                "ledger chain does not verify; refusing to summarize "
                "tampered history (fail-closed)")
        key = _norm(hypothesis, "hypothesis")
        mine = [e for e in LaneOutcomeLedger._stored_entries(self)
                if e["hypothesis"] == key]
        return _state_from_mine(key, mine)

    def retire_due(self, hypothesis):
        """(due: bool, reason: str) -- retire/retune decision, fail-closed.

        A chain that does not verify, or a retire config mutated to an
        invalid value after construction, is due immediately: neither
        may quietly un-retire a hypothesis.
        """
        # Verify once (12:44): hypothesis_state() re-verified the
        # whole chain a second time for the same decision. Order is
        # preserved -- bad chain, then bad config, then the
        # hypothesis spelling -- so every answer is unchanged.
        if not LaneOutcomeLedger.verify_chain(self):
            return (True, _CHAIN_INVALID_REASON)
        try:
            retire_after = _check_count(
                _state_value(self, "retire_after"), "retire_after", 1)
            max_age_cycles = _check_count(
                _state_value(self, "max_age_cycles"), "max_age_cycles", 1)
        except ValueError:
            return (True, _CONFIG_INVALID_REASON)
        key = _norm(hypothesis, "hypothesis")
        mine = [e for e in LaneOutcomeLedger._stored_entries(self)
                if e["hypothesis"] == key]
        return _retire_decision(
            _state_from_mine(key, mine), retire_after, max_age_cycles)

    def summary(self):
        chain_valid = LaneOutcomeLedger.verify_chain(self)
        entries = LaneOutcomeLedger._stored_entries(self)
        # Only canonical identities may key the report: a tampered
        # hypothesis (surrogate/ANSI/newline/bidi, respelt) rode
        # verbatim into summary keys and crashed UTF-8 export even
        # though the chain correctly failed (probe 12:14). Entries
        # without a canonical hypothesis are counted under a
        # placeholder _norm() can never produce, never served raw.
        hypotheses = sorted({
            e["hypothesis"] for e in (entries or [])
            if type(e) is dict
            and _is_canonical_identity(e.get("hypothesis"), "hypothesis")})
        invalid = sum(
            1 for e in (entries or [])
            if not (type(e) is dict
                    and _is_canonical_identity(e.get("hypothesis"),
                                               "hypothesis")))
        if chain_valid:
            # One verification total (12:44): states/decisions come
            # from the snapshot verified above, grouped in one pass,
            # instead of hypothesis_state()+retire_due() x2 each
            # re-verifying the whole chain per hypothesis.
            try:
                retire_after = _check_count(
                    _state_value(self, "retire_after"), "retire_after", 1)
                max_age_cycles = _check_count(
                    _state_value(self, "max_age_cycles"),
                    "max_age_cycles", 1)
                config_reason = None
            except ValueError:
                config_reason = _CONFIG_INVALID_REASON
            grouped = {}
            for e in entries or []:
                grouped.setdefault(e["hypothesis"], []).append(e)
            detail = {}
            for h in hypotheses:
                state = _state_from_mine(h, grouped[h])
                if config_reason is not None:
                    due, reason = True, config_reason
                else:
                    due, reason = _retire_decision(
                        state, retire_after, max_age_cycles)
                detail[h] = {**state, "retire_due": due,
                             "retire_reason": reason}
        else:
            # Never pair chain_valid False with retire_due False.
            # The reason is retire_due()'s chain-invalid answer,
            # served directly instead of re-verifying per hypothesis.
            detail = {h: {"hypothesis": h, "chain_valid": False,
                          "retire_due": True,
                          "retire_reason": _CHAIN_INVALID_REASON}
                      for h in hypotheses}
            if invalid:
                detail["<invalid-hypothesis>"] = {
                    "hypothesis": "<invalid-hypothesis>",
                    "chain_valid": False,
                    "retire_due": True,
                    "invalid_entries": invalid,
                    "retire_reason": _CHAIN_INVALID_REASON}
        return {
            "entries": len(entries) if entries is not None else -1,
            "chain_valid": chain_valid,
            "checkpoint": LaneOutcomeLedger.checkpoint(self),
            "hypotheses": detail,
            "ray_gate": False,
            "submit": False,
        }
