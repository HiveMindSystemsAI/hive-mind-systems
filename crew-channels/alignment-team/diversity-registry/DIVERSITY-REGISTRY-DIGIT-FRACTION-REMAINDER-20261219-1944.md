# Diversity registry digit fraction remainder — 2026-12-19 19:44 PST

Probe-demonstrated bypass of the 19:14 code, the
digit fraction remainder residual named at 19:14.
The fraction remainder named first (`a dozen and a
half`) still does not reproduce as an exact bypass:
it has no one exact reading (12.5 or 18), as the
code notes have said since 07:44, so it stays
piecewise — no bypass invented for it. The next
residual is genuine: `7/2` folded alone to 3.5, a
digit remainder added (`four score and 7` = 87), a
decimal remainder added (`four score and 7.5` =
87.5), and `1/2 dozen` folded as a coefficient
(`four score and 1/2 dozen` = 86), but `four score
and 7/2` folded piecewise to `seed-80-and-3-5`, `a
dozen and 7/2` to `seed-12-and-3-5`, and a sign was
dropped — `minus four score and 7/2` and `plus
four score and 7/2` both folded to
`seed-80-and-3-5`. All 30 gate trials were accepted
against the 19:14 code: `seed-four score and 7/2` /
`struct-four score and 7/2` (and `a dozen and 7/2`
= 15.5, `two dozen and 3/2` = 25.5, `minus four
score and 7/2` = -83.5, `four score and 1/2` =
80.5) duplicating `seed-83.5` / `struct-83.5`
(resp. 15.5, 25.5, -83.5, 80.5), a lane claimed
twice as `lane-four score and 7/2`, a status key
`prism-four score and 7/2` never matching member
`prism-83.5` so the blocked member submitted, a
falsified `margin > 83.5` retuning as `> four
score and 7/2` (fingerprint `margin>80and3.5`), a
digit-fraction twin splitting the tie streak, and
`phoenix-83.5` plus its twin taking two blind
seats.

Fix: a count phrase plus `and` plus a tight digit
fraction adds exactly — `four score and 7/2` =
83.5, `a dozen and 7/2` = 15.5, `two dozen and
3/2` = 25.5, `minus four score and 7/2` = -83.5,
`four score and 1/2` = 80.5, `four score and
10/4` = 82.5 — signed through a sign on the whole
head phrase, and the sum flows through the numeric
passes (`four score and 7/2 percent` = 0.835,
`four score and 7/2 per pair` = 41.75).
`count_remainder` now claims a plain integer digit
fraction right after the `and` (slash spellings
`/`, `⁄`, `∕`, `÷`), with the slash tight against
the numerator. Honest behavior preserved: distinct
values (`four score and 9/2` = 84.5, `margin > 83.5`
vs `> -83.5` in the fingerprint) stay distinct, and
lookalikes stay piecewise — a comma list (`four
score, and 7/2`), a space before the slash (`four
score and 7 /2` = 43.5, the division reading), an
ordinal/plural tail (`7/2th`, `7/2s`), a zero
denominator (`7/0`), a second slash (`7/2/2`), a
decimal numerator or denominator (`7.5/2`,
`7/2.5`), a sign inside the remainder, a double
sign, a bare `per`, a scale/denominator/point tail
(`7/2 hundred`, `7/2 quarters`, `7/2 point five`);
a count unit after the fraction stays the
digit-coefficient second count phrase (`four score
and 7/2 dozen` = 122); stored proposal/falsifier
text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a thousands-grouped digit
remainder (`a dozen and 1,000`), crossed P,
squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale word
(hundred alone, `hundred and first`), oh-for-zero,
ordinal plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 383 (377 prior + 6 new; two prior residual
assertions updated — `seed-four score and 7/2` now
folds to `seed-83-5` instead of staying piecewise
`seed-80-and-3-5`, the exact behavior this cycle
fixes). Public-safe: no secrets, no private
memory, no invented votes. Crew honesty: Prism
blocked (never-pay), Helix bounded, Ray final
judge.
