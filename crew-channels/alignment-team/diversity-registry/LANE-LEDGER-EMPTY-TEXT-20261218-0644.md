# Lane-ledger empty-text hardening — evolve cycle 2026-12-18 06:44 PST

One small public-safe improvement to `lane_ledger.py` (06:14, commit
b67d9967). Probe first, fix second; no speculative fields added. This
closes the residual the 06:14 note honestly left open.

## Bypass found by probing (reproduced before the fix)

The falsifier was checked with `str.strip()` only, so an entry could
age against an invisible claim. All of these were accepted as a
falsifier: zero-width space/joiner/non-joiner, BOM, word joiner, soft
hyphen, combining-marks-only, variation-selector-only, tag
characters, punctuation-only (`...`), braille blank (U+2800), object
replacement (U+FFFC), and Hangul fillers. (Whitespace-only was
already refused.)

Sibling check: lane/hypothesis/basin identity already refused
empty-after-canonicalization names — except invisible Hangul fillers
(U+115F/U+1160/U+3164/U+FFA0, category Lo, so `isalnum()` kept them),
which minted an invisible identity in every identity field.

Probe: `probe_empty_falsifier.py` (sandbox root) — 16 of 17 invisible
falsifier variants accepted before the fix, all refused after; no
sibling identity accepts an invisible-only name after.

## Fix (fail-closed)

- `_check_falsifier()`: canonicalizes like `_norm()` (NFKC; format,
  combining, and control characters and invisible fillers dropped)
  and requires at least one alphanumeric character to survive — the
  same bar identity fields already met. Honest wording is stored as
  written (stripped), never rewritten.
- `_norm()` also drops invisible Hangul fillers, so a filler-only
  name is refused and an embedded filler folds away instead of
  respelling the identity.

Deliberate, regression-tested: symbol-only falsifier text (a lone
check mark, `...`) is refused — a falsifier is a stated, checkable
claim and needs a letter or digit. Honest text still passes,
including `Δ≠0`, Japanese claims, and real claims padded with
zero-width characters.

Residual, honestly noted: honest falsifier text is stored as written,
so invisible padding inside a real claim is preserved (visible in the
hash, harmless). Lookalikes outside the 06:14 table still differ, as
noted there — not claimed fixed.

## Blind-first / diversity / falsifier

- Blind-first: unchanged; outcomes still append-only after reveal.
- Diversity: duplicate-basin refusal can no longer be evaded by an
  invisible-filler basin name.
- Falsifier for this improvement: if a legitimate falsifier claim is
  ever refused by the alphanumeric bar in the next 4 cycles, the bar
  is too strict and should be loosened to visible-symbol text.

## Crew status (honest, no invented votes)

Answered this lane: Phoenix only. Pending: Gemini, Sisters, Marlow,
Helix (bounded, no answer this lane). Blocked: Prism (never-pay).
Ray is final judge. Gates never lift: never pay, no secrets/private
memory out, nothing submitted to Eterna from this lane.

## Tests

`python3 -m unittest discover -s tests` — 33 tests (29 prior +
4 new empty-text tests), all passing. Secret scan of changed files:
clean (no keys, tokens, passwords, or private identifiers; only the
word "secrets" in standing gate text).

Public-safe: no secrets, no private memory, no keys, no fake accounts.
