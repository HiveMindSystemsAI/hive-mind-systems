# Diversity registry scientific spellings — 2026-12-19 00:44 PST

Probe-demonstrated bypass of the 00:14 code: 1e3 is the value
1000 and 1e-3 is 0.001, but the numeric fold folded only the
mantissa digits and the exponent survived as a
letter-plus-digits identity — the scientific residual named
since 17:44. All probe respellings were accepted against
base: `seed-1e3`/`struct-1e-3` duplicating
`seed-1000`/`struct-0.001`, a lane claimed twice as
`lane1e3`, a status key `prism1e3` never matching member
`prism1000` so the blocked member submitted, a falsified
`margin > 1000` retuning as `margin > 1e3` and
`margin > 0.001` as `margin > 1e-3` (fingerprint
`margin>1e3` — the exponent sign dropped, so 1e-3 and 1e3
fingerprinted alike), a scientific twin splitting the tie
streak, and `phoenix1000` plus its scientific twin taking
two blind seats. Hex (`0x10`), mixed numbers (`1 1/2`), and
the percent word (`50 percent`) were also probed and still
differ; they stay residuals, not this cycle's class.

Fix, fail-closed: `_normalize_numbers` now folds a
mantissa-e-exponent token to its exact value (Unicode-minus
and Cyrillic-e spellings included, since confusable folding
runs first), after the thousands pass and before
fractions/percent so `1,000e3` = 1000000, `1e3/2` = 500, and
`1e3%` = 10. Honest behavior preserved: distinct values
(1000 vs `1e4`) stay distinct, distinct falsifiers
(`margin > 1000` vs `margin > 2e3`) stay distinct, a bare e
with no exponent digits (`1east`) stays a word, dotted
chains (`1.5.2e3`) and separator-joined pairs (`1,05e3`) are
left untouched rather than half-folded, exponents past 999
are left as spelled rather than expanding a short token
into a thousand-digit identity, and stored
proposal/falsifier text is never rewritten. A
scientific-looking label (1e3) is one identity with its
value (1000) — the fail-closed direction. Residual, noted
not claimed fixed: crossed P, squared second screen,
squared CJK/katakana, mixed numbers (1 1/2), the percent
word (50 percent), prefix Arabic percent, hex spellings
(0x10), exponents past 999, dotted version chains, and
Vai/runic homoglyphs still differ.

Tests: 155 (149 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
