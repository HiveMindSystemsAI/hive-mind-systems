# Diversity registry digit remainder — 2026-12-19 08:44 PST

Probe-demonstrated bypass of the 08:14 code, the
digit-remainder residual named at 07:44/08:14:
`four score and seven` folds to 87, but `four
score and 7` folded piecewise to `80-and-7`. All
18 probe gate trials were accepted against the
08:14 code: `seed-four score and 7`/`struct-four
score and 7` (and `two dozen and 3` = 27, `a
century and 1` = 101) duplicating `seed-87`/
`struct-87` (resp. 27, 101), a lane claimed twice
as `lane-four score and 7`, a status key
`prism-four score and 7` (or `prism-two dozen and
3`, `prism-a century and 1`) never matching member
`prism-87`/`prism-27`/`prism-101` so the blocked
member submitted, a falsified `margin > 87`
retuning as `> four score and 7` (fingerprint
`margin>80and7`), a digit-remainder twin splitting
the tie streak, and `phoenix-87` plus its twin
taking two blind seats.

Fix: `and` plus a plain digit number right after a
count phrase adds exactly, like the cardinal
remainder — `four score and 7` = 87, `two dozen
and 3` = 27, `a dozen and 1` = 13, `a gross and
1` = 145, `a pair and 1` = 3, `a century and 1` =
101, `a myriad and 1` = 10001, with a digit,
decimal, or mixed coefficient too (`4 score and
7` = 87, `2 dozen and 3` = 27, `1 and a half
dozen and 1` = 19), a decimal or bare-decimal
remainder (`four score and 7.5` = 87.5, `and .5`
= 80.5), a mixed remainder (`four score and 7 and
a half` = 87.5), hyphen/underscore joining
(`four-score-and-7` = 87), and the sum flows
through the numeric passes (`four score and 7
percent` = 0.87, `a pair and 1 percent` = 0.03).
Honest behavior preserved: distinct values (87 vs
`four score and 8`, `margin > 87` vs `margin > two
dozen and 3`) stay distinct, and lookalikes stay
piecewise — a comma list (`four score, and 7`), a
second count phrase (`four score and 7 dozen`,
`four score and a dozen`), a digit ordinal (`four
score and 7th`), a digit fraction (`four score
and 7/2`), a digit scale phrase (`four score and
7 thousand`), a fraction phrase (`four score and
7 quarters`), `scores and 7`; stored
proposal/falsifier text is never rewritten.
Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a second count phrase as
remainder (`four score and seven dozen`, `four
score and a dozen`, `four score and 7 dozen`), a
digit fraction remainder (`four score and 7/2`),
a thousands-grouped digit remainder (`a dozen and
1,000`), per count-unit phrasing (`500 per pair`,
`500 per century`), crossed P, squared second
screen, squared CJK/katakana, prefix Arabic
percent, hex floats (0x1.8p1), exponents past 999,
dotted version chains, the numeral reading of
`mix` (1009), a bare scale word (hundred alone,
`hundred and first`), oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and Vai/runic
homoglyphs still differ.

Tests: 251 (245 prior + 6 new; two prior residual
assertions updated — `seed-four score and 7` now
folds to `seed-87` instead of staying piecewise
`seed-80-and-7`, the exact behavior this cycle
fixes). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded,
Prism blocked (never-pay), Ray final judge.
