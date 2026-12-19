# Diversity registry numeric-value fold — 2026-12-18 17:44 PST

Probe-demonstrated bypass of the 17:14 code: digit scripts folded to
ASCII values, but the *spelling* of a number still decided identity.
Leading zeros, decimal trailing zeros, and a bare decimal point made
the same value a different identity at every gate — all 8 probe
respellings were accepted: `seed-01`/`struct-01` duplicating
`seed-1`/`struct-1`, `lane01` claiming after `lane1`, a status key
`prism01` never matching member `prism1` so the blocked member
submitted, a falsified `fails if margin > 1` retuning as `> 01` and
`> 1.0` (and `> 0.5` as `> .50`, `> 1` as `> +1`) as a supposedly new
falsifier, a `weaver01` twin splitting the tie streak, and
`phoenix1` plus `phoenix01` taking two expected seats. The mirror
bug: the falsifier fingerprint dropped `.` and `-`, so
`margin > 1.5` fingerprinted as `>15` and `> -1` as `>1` — distinct
falsifiers refused as already used.

Fix, fail-closed: `_canonical` now normalizes numeric tokens to
their value (`_normalize_numbers`: leading zeros stripped, decimal
trailing zeros stripped, `.5` → `0.5`, thousands groups
`1,000`/`1_000`/`1 000` folded first so a trailing group is never
half-stripped), and the falsifier fingerprint keeps a decimal point
between digits and marks a unary minus after an operator (sentinel
stripped from caller text first, so it cannot be forged), drops a
unary plus there, and folds `-0` to `0`. Honest behavior preserved:
distinct values stay distinct (`seed-01` vs `seed-02`, `1.5` vs
`15`, `> 1` vs `> -1`, `1.05` vs `1.5`), hyphenation still does not
make a falsifier new (`well-known` == `well known`,
`margin - 1` == `margin − 1`), thousands spellings still collide
with `1000`, and stored proposal/falsifier text is never rewritten.
Tradeoff, fail-closed: an identifier where a leading zero is
significant (zip-style) is one identity with its unpadded spelling.
Residual, noted not claimed fixed: scientific/hex/fraction/percent
spellings (`1e3`, `0x10`, `1/2`, `50%`), dotted version chains
(`1.5.2`), number words, and a signed value after a word
(`below -1`) still differ or fingerprint unsigned.

Tests: 71 (64 prior + 7 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
