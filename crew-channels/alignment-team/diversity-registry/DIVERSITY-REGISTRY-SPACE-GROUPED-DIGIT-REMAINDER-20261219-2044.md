# Diversity registry space-grouped digit remainder — 2026-12-19 20:44 PST

Probe-demonstrated bypass of the 20:14 code, the
space-grouped digit remainder residual named at
20:14. `1 000` folded alone to 1000, a plain digit
remainder added (`a dozen and 1000` = 1012), and
the tight grouped remainder added (`a dozen and
1,000` = 1012), but `a dozen and 1 000` folded to
`seed-13000`, `four score and 1 000` to
`seed-81000`, and `minus a dozen and 1 000` to
-13000 in the fingerprint: the plain remainder
claimed only the head group (`a dozen and 1` =
13) and the later space-grouping pass grouped
that sum (`13 000` = 13000). All 30 gate trials
were accepted against the 20:14 code: `seed-a
dozen and 1 000` / `struct-a dozen and 1 000`
(and `four score and 1 000` = 1080, `two dozen
and 1 000` = 1024, `minus a dozen and 1 000` =
-1012, `a dozen and 1 000.5` = 1012.5)
duplicating `seed-1012` / `struct-1012` (resp.
1080, 1024, -1012, 1012.5), a lane claimed twice
as `lane-a dozen and 1 000`, a status key
`prism-a dozen and 1 000` never matching member
`prism-1012` so the blocked member submitted, a
falsified `margin > 1012` retuning as `> a dozen
and 1 000` (fingerprint `margin>13000`), a
space-grouped twin splitting the tie streak, and
`phoenix-1012` plus its twin taking two blind
seats.

Fix: the digit-remainder branch of
`count_remainder` now claims the whole grouped
form, space groups included (mixed separators,
optional decimal tail), so a count phrase plus
`and` plus a space-grouped digit number adds
exactly — `a dozen and 1 000` = 1012, `four score
and 1 000` = 1080, `two dozen and 1 000` = 1024,
`minus a dozen and 1 000` = -1012, `a dozen and
1 000.5` = 1012.5, `a dozen and 12 345` = 12357,
`a dozen and 1 000 and a half` = 1012.5 — signed
through a sign on the whole head phrase, and the
sum flows through the numeric passes (`a dozen
and 1 000 percent` = 10.12, `a dozen and 1 000
per pair` = 506). Honest behavior preserved: a
standalone space group still folds as itself
(`13 000` = 13000), distinct values (`a dozen
and 2 000` = 2012, `margin > 1012` vs `> -1012`
in the fingerprint) stay distinct, and lookalikes
stay piecewise — a comma list (`a dozen, and
1 000`), malformed groups (`1 00`, `1 0000`, a
double space, `1000 000`), an ordinal/plural tail
(`1 000th`, `1 000s`), a slash or dotted tail
(`1 000/2`, `1 000.5.5`), a sign inside the
remainder, a double sign, a bare `per`, a
scale/denominator/point tail (`1 000 hundred`,
`1 000 quarters`, `1 000 point five`); a count
unit after the grouped digits stays a grouped
digit coefficient (`a dozen and 1 000 dozen` =
`12-and-1-0`, which does not fold standalone
either); stored proposal/falsifier text is never
rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a grouped digit coefficient
(`and 1,000 dozen` / `and 1 000 dozen`), crossed
P, squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale
word (hundred alone, `hundred and first`),
oh-for-zero, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still differ.

Tests: 395 (389 prior + 6 new; one prior residual
assertion updated — `seed-a dozen and 1 000` now
folds to `seed-1012` instead of `seed-13000`, the
exact behavior this cycle fixes). Public-safe: no
secrets, no private memory, no invented votes.
Crew honesty: Prism blocked (never-pay), Helix
bounded, Ray final judge.
