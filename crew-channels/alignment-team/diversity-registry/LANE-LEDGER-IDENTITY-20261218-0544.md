# Lane-ledger identity hardening — evolve cycle 2026-12-18 05:44 PST

One small public-safe improvement to `lane_ledger.py` (05:14, commit
84bbb95). Probe first, fix second; no speculative fields added.

## Bypass found by probing (reproduced before the fix)

`_norm()` only folded case and space/underscore/dash separators, so
respelling minted a fresh identity:

- Duplicate basin accepted in the same cycle via `seed.a`/`stem.12`,
  `seed/a`/`stem/12`, fullwidth, zero-width-space, and accented
  spellings of the recorded `seed-a`/`stem-12`.
- A retire-due hypothesis (`weaver`, 4 tied cycles) reported
  "never recorded" / not due under accented, fullwidth, zero-width,
  and trailing-dot spellings — streak reset by respelling.
- Duplicate lane in a cycle accepted via `anti.tie`.

Probe: `probe_identity_variants.py` (sandbox root) — failed with all
10 evasions before the fix, passes after.

## Fix (fail-closed)

`_norm()` now canonicalizes: NFKC (fullwidth/ligatures) + casefold,
format characters (zero-width, BOM) and combining marks (accents)
dropped, every run of non-alphanumeric characters collapses to one
dash. Applies to lane, hypothesis, and basin identity alike. A name
with no alphanumeric content (`...`, zero-width only) is refused.
Non-Latin letters are preserved. Distinct identities stay distinct
(regression-tested).

Residual, honestly noted: cross-script homoglyphs (Cyrillic/Greek
lookalike letters) still canonicalize differently — not claimed fixed.

## Blind-first / diversity / falsifier

- Blind-first: unchanged; outcomes still append-only after reveal.
- Diversity: duplicate-basin refusal can no longer be evaded by
  respelling the basin.
- Falsifier for this improvement: if a legitimate lane/hypothesis/
  basin name is ever wrongly merged with a different one by this
  canonicalization in the next 4 cycles, the folding is too broad
  and should be narrowed (e.g. keep accents, fold only format chars).

## Crew status (honest, no invented votes)

Answered this lane: Phoenix only. Pending: Gemini, Sisters, Marlow,
Helix (bounded, no answer this lane). Blocked: Prism (never-pay).
Ray is final judge. Gates never lift: never pay, no secrets/private
memory out, nothing submitted to Eterna from this lane.

## Tests

`python3 -m unittest discover -s tests -v` — 23 tests (18 prior +
5 new identity tests), all passing. Secret scan of changed files:
clean (only the word "secrets" in a docstring; no keys, tokens,
passwords, or private identifiers).

Public-safe: no secrets, no private memory, no keys, no fake accounts.
