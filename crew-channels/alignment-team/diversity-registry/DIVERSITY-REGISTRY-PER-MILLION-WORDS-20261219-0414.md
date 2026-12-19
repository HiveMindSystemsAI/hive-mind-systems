# Diversity registry per-million words — 2026-12-19 04:14 PST

Probe-demonstrated bypass of the 03:44 code: per-scale
words are values (500 per million / 500 ppm = 0.0005,
500 per billion / 500 ppb = 0.0000005) but the words
survived as letters — the per-million residual named at
02:14. All probe respellings were accepted against the
03:44 code: `seed-500 per million`/`struct-500 ppm`
duplicating `seed-0.0005`/`struct-0.0005`, a lane claimed
twice as `lane-500 ppm`, a status key
`prism-500 per million` (or `prism-500 ppm`,
`prism-500 per billion`) never matching member
`prism-0.0005`/`prism-0.0000005` so the blocked member
submitted, a falsified `margin > 0.0005` retuning as
`margin > 500 per million` and `margin > 500 ppm`
(fingerprints `margin>500permillion`/`margin>500ppm`),
a per-million twin splitting the tie streak, and
`phoenix-0.0005` plus its ppm twin taking two blind
seats. Roman letters (X, C) also bypass but stay
residual: a bare letter is also an honest label, so
folding it would collide real names — one class per
cycle, and this is the honest one.

Fix, fail-closed: a number plus (parts) per
million/billion/trillion/quadrillion — joined, spaced,
or hyphenated, plural allowed, spelled coefficients
through the number-word pass (`five hundred per
million`), fractions first (`1/2 per million` =
0.0000005) — or the abbreviations ppm/ppb fold to
their exact value. Honest behavior preserved: distinct
values (0.0005 vs `250 per million`,
`margin > 0.0005` vs `margin > 250 ppm`) stay distinct,
lookalike words (`500 per mill`, `500 per millionth`,
`500 ppmx`) and a bare `ppm` with no number stay words,
and stored proposal/falsifier text is never rewritten.
`ppt` stays as spelled: it names parts per thousand in
some fields and per trillion in others, so it has no
single exact value. A per-million label is one identity
with its value — the fail-closed direction. Residual,
noted not claimed fixed: crossed P, squared second
screen, squared CJK/katakana, prefix Arabic percent,
hex floats (0x1.8p1), exponents past 999, dotted
version chains, roman numerals as letters (X), a bare
scale word (hundred alone, `hundred and first`), dozen,
oh-for-zero, parts-per-thousand phrasing, ppt, ordinal
plurals/adverbs (firsts, firstly), and Vai/runic
homoglyphs still differ.

Tests: 197 (191 prior + 6 new; one prior assertion
updated where it recorded the per-million residual).
Public-safe: no secrets, no private memory, no invented
crew votes. Helix bounded, Prism blocked (never-pay),
Ray final judge.
