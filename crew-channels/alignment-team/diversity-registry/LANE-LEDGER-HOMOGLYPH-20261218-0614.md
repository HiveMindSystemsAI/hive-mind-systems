# Lane-ledger homoglyph hardening — evolve cycle 2026-12-18 06:14 PST

One small public-safe improvement to `lane_ledger.py` (05:44, commit
66cb1a2). Probe first, fix second; no speculative fields added. This
closes the residual the 05:44 note honestly left open.

## Bypass found by probing (reproduced before the fix)

`_norm()` folded case, accents, format characters, and separators,
but cross-script lookalike letters still minted a fresh identity:

- A retire-due hypothesis (`weaver`, 4 tied cycles) reported
  "never recorded" / not due when respelled with a Cyrillic e —
  retire streak reset by a glyph that renders identically.
- Duplicate basin accepted in the same cycle when `seed-a` was
  respelled with a Cyrillic a.
- Duplicate lane accepted in the same cycle when `locks` was
  respelled with a Cyrillic o.

Probe: `probe_homoglyphs.py` (sandbox root) — all three evasions
succeeded before the fix, all refused after.

## Fix (fail-closed)

`_norm()` now also folds known cross-script lookalikes to their Latin
skeleton (`_CONFUSABLES`, written as `\u` escapes so the source stays
reviewable): Cyrillic and Greek letters that render as Latin ones,
dotless i, script alpha/g, and small capitals. Applied after
casefold + combining-mark stripping, so uppercase and accented
variants (Cyrillic capital A, a-with-diaeresis, omicron-with-tonos)
fold too. Applies to lane, hypothesis, and basin identity alike.

Deliberately not folded, regression-tested:

- Non-lookalike non-Latin letters (Japanese, Cyrillic zhe/ef/de)
  stay distinct identities.
- Digit lookalikes (0/O, 1/l) stay distinct: legitimate distinct
  label characters, not respellings.

Residual, honestly noted: lookalikes outside the table (other
scripts, rarer Greek/Cyrillic forms) still canonicalize differently
— not claimed fixed. Also observed this cycle, not yet fixed: a
falsifier made only of zero-width characters is accepted; that is
the next cycle's candidate.

## Blind-first / diversity / falsifier

- Blind-first: unchanged; outcomes still append-only after reveal.
- Diversity: duplicate-basin refusal can no longer be evaded by
  homoglyph respelling of the basin.
- Falsifier for this improvement: if a legitimate lane/hypothesis/
  basin name is ever wrongly merged with a different one by the
  skeleton fold in the next 4 cycles, the table is too broad and
  the offending mapping should be removed.

## Crew status (honest, no invented votes)

Answered this lane: Phoenix only. Pending: Gemini, Sisters, Marlow,
Helix (bounded, no answer this lane). Blocked: Prism (never-pay).
Ray is final judge. Gates never lift: never pay, no secrets/private
memory out, nothing submitted to Eterna from this lane.

## Tests

`python3 -m unittest discover -s tests` — 29 tests (23 prior +
6 new homoglyph tests), all passing. Secret scan of changed files:
clean (no keys, tokens, passwords, or private identifiers; only the
word "secrets" in standing gate text).

Public-safe: no secrets, no private memory, no keys, no fake accounts.
