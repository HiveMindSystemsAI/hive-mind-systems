# Diversity registry percent spellings — 2026-12-19 00:14 PST

Probe-demonstrated bypass of the 23:44 code: 50% is the value
0.5, 500 permille (‰) and 5000 per-ten-thousand (‱) likewise,
but the numeric fold folded only the digit spelling and the
sign survived as punctuation — the percent residual named in
the 17:44/23:14/23:44 notes. All probe respellings were
accepted against base: `seed-50%`/`struct-25％` (fullwidth
percent) duplicating `seed-0.5`/`struct-0.25`, `seed-500‰`
duplicating `seed-0.5`, a lane claimed twice as `lane50%`, a
status key `prism50%` (normalized `prism50`) never matching
member `prism0.5` so the blocked member submitted, a falsified
`margin > 0.5` retuning as `margin > 50%` (fingerprint
`margin>50%` — the sign kept as a claim symbol) and as
`margin > 500‰`, a percent twin splitting the tie streak, and
`phoenix0.5` plus its percent twin taking two blind seats.

Fix, fail-closed: `_normalize_numbers` now folds a number plus
percent/permille/per-ten-thousand sign (Arabic percent ٪
included; fullwidth/small percent NFKC-fold to `%`) to its
exact value, after the fraction and thousands passes so
`1/2%` = 0.005 and `1,000%` = 10. Honest behavior preserved:
distinct values (0.5 vs `5%`) stay distinct, distinct
falsifiers (`margin > 0.5` vs `margin > 25%`) stay distinct,
compact modulo (`50%5`), sign chains (`50%%`), and dotted
chains (`1.5.2%`) are left untouched rather than half-folded,
and stored proposal/falsifier text is never rewritten. A
percent label (50%) is one identity with its value (0.5) —
the fail-closed direction. Residual, noted not claimed fixed:
crossed P, squared second screen, squared CJK/katakana,
mixed numbers (1 1/2), the percent word (50 percent), prefix
Arabic percent, scientific/hex spellings, dotted version
chains, and Vai/runic homoglyphs still differ.

Tests: 149 (143 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
