# Diversity registry exponents past 999 — 2026-12-20 02:44 PST

Probe-demonstrated bypass of the 02:14 code, the
exponents-past-999 residual. Squared CJK/katakana, the
first pick, does not reproduce: NFKC already respells
the squared forms to the plain kanji/kana (squared
koko and plain koko, squared kin and plain kin, are
already one identity), so the next residual was taken.
Scientific forms folded since 00:44, but a canonical
exponent past +-999 stayed as spelled, so one value
had many identities: `1e1000` vs `10e999` (which
expanded to a 1001-digit integer) vs `1e+1000` (whose
plus became a dash, normalizing as `1e-1000`) vs
`100e998` / `0.1e1001`, `1e-1000` vs `10e-1001` /
`0.1e-999`, and `0e1000` was not `0`. All 30 gate
trials were accepted against the 02:14 code:
seed/struct spelled `10e999` duplicating `1e1000`, a
lane claimed twice, a status key spelled `10e999` /
`1e+1000` / `10e-1001` / `0e1000` never matching the
member so the blocked member submitted, a falsified
`margin > 1e1000` retuned as `> 10e999` (and
`> 1e-1000` fingerprinted unsigned, as `1e1000`), a
twin splitting the tie streak, and the plain member
plus its twin taking two blind seats.

Fix: every scientific token reduces to an integer
mantissa with no trailing zeros and a canonical
exponent. Within +-999 it expands to the plain value
exactly as before, so `1.5e1000` is one identity with
`15e999`; past that the canonical spelling itself is
the identity (`1e1000`, `1e-1000`, never expanded),
claimed early and sentinel-encoded while the later
passes run so no percent/fraction/scale pass claims
the exponent digits as its own number (the base
folded `1e1000%` to `1e10` and `1e1000 thousand` to
`1e1000000`). A zero mantissa is `0` at any exponent.
The exponent sign now marks the falsifier
fingerprint, so `margin > 1e-1000` and
`margin > 1e1000` stay distinct claims. Honest
behavior preserved: distinct values (`2e1000`,
`1e1001`, `1e-1000`) stay distinct, lookalikes
(`1east`, `1e1000x`, dotted chains) stay piecewise,
in-range forms keep their existing flow, and stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no one
exact reading), squared CJK/katakana romanization,
dotted version chains, the numeral reading of `mix`
(1009), standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, suffix-composed past-999 forms
(`1e1000%`, `1e1000 thousand`, `%1e1000` — piecewise,
never mangled into another value), the plain expanded
spelling (1 followed by 1000 zeros), and hex-float
exponents past 999 still differ.

Tests: 467 (461 prior + 6 new; no prior assertions
changed).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
