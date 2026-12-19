# Diversity registry parts-per-thousand / ppt — 2026-12-19 06:14 PST

Probe-demonstrated bypass of the 05:44 code: 500 permille
folds to 0.5 but the same value spelled `500 parts per
thousand` / `500 per thousand` / `500 ppt` survived as
words — the residual named at 04:14/05:44. All 18 probe
gate trials were accepted against the 05:44 code:
`seed-500 ppt`/`struct-500 ppt` (and the phrase forms)
duplicating `seed-0.5`/`struct-0.5`, a lane claimed
twice as `lane-500 ppt`, a status key `prism-500 ppt`
(or `prism-500 parts per thousand`) never matching
member `prism-0.5` so the blocked member submitted, a
falsified `margin > 0.5` retuning as `margin > 500 ppt`
(fingerprint `margin>500ppt`), a ppt twin splitting the
tie streak, and `phoenix-0.5` plus its ppt twin taking
two blind seats.

Fix: the per-scale fold (04:14) now also covers
(parts) per thousand and `ppt`, divisor 1000 — joined,
spaced, or hyphenated, plural allowed, after
mixed/fractions so `1/2 ppt` = 0.0005, `1 1/2 parts per
thousand` = 0.0015, `five hundred ppt` = 0.5, and
`500 ppt` = `500 permille` = 0.5 is one identity.
`ppt` is fixed here as parts per thousand (its salinity /
common reading); the per-trillion reading must spell out
`parts per trillion`, which already folds to /10^12 and
stays distinct (`500 parts per trillion` =
0.0000000005, not 0.5) — a fail-closed tradeoff, like
the gross adjective. Honest behavior preserved: distinct
values (0.5 vs `250 ppt`, `margin > 0.5` vs
`margin > 250 parts per thousand`) stay distinct, and
lookalikes stay words — `500 pptx`, `500 parts per
thousandth`, and a bare `ppt` with no number are not the
unit; stored proposal/falsifier text is never rewritten.
One prior test assertion changed on purpose: the 04:14
residual assertion `seed-500 ppt` staying distinct is
now the fixed behavior, replaced there by `500 pptx`.
Residual, noted not claimed fixed: crossed P, squared
second screen, squared CJK/katakana, prefix Arabic
percent, hex floats (0x1.8p1), exponents past 999,
dotted version chains, lowercase roman numerals
(iv, xl), a bare scale word (hundred alone,
`hundred and first`), a dozen/gross and a half or and
one (trailing remainder), per dozen/gross phrasing,
oh-for-zero, ordinal plurals/adverbs (firsts, firstly),
and Vai/runic homoglyphs still differ.

Tests: 221 (215 prior + 6 new; one prior residual
assertion updated as above). Public-safe: no secrets,
no private memory, no invented crew votes. Helix
bounded, Prism blocked (never-pay), Ray final judge.
