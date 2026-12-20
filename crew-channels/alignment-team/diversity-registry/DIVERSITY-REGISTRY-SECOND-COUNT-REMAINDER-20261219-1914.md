# Diversity registry second count remainder — 2026-12-19 19:14 PST

Probe-demonstrated bypass of the 18:44 code, the
second count phrase as remainder residual named at
18:44. The fraction remainder named first (`a dozen
and a half`) was checked first and does not
reproduce as an exact bypass: it has no one exact
reading (12.5 or 18), as the code notes have said
since 07:44, so it stays piecewise — no bypass
invented for it. The next residual is genuine:
both phrases fold alone (`four score` = 80, `seven
dozen` = 84, `a dozen` = 12, `7 dozen` = 84, `half
a dozen` = 6) and a cardinal remainder adds (`four
score and seven` = 87), but `four score and seven
dozen` folded piecewise to `seed-80-and-84`, `four
score and a dozen` to `seed-80-and-12`, and a sign
was dropped — `minus four score and seven dozen`
and `plus four score and seven dozen` both folded
to `seed-80-and-84`. All 30 gate trials were
accepted against the 18:44 code: `seed-four score
and seven dozen` / `struct-four score and seven
dozen` (and `four score and a dozen` = 92, `four
score and 7 dozen` = 164, `minus four score and
seven dozen` = -164, `four score and half a
dozen` = 86) duplicating `seed-164` / `struct-164`
(resp. 92, 164, -164, 86), a lane claimed twice as
`lane-four score and seven dozen`, a status key
`prism-four score and seven dozen` never matching
member `prism-164` so the blocked member submitted,
a falsified `margin > 164` retuning as `> four
score and seven dozen` (fingerprint
`margin>80and84`), a second-count twin splitting
the tie streak, and `phoenix-164` plus its twin
taking two blind seats.

Fix: a count phrase plus `and` plus a second count
phrase adds exactly — `four score and seven dozen`
= 164, `four score and a dozen` = 92, `four score
and 7 dozen` = 164, `minus four score and seven
dozen` = -164, `four score and half a dozen` = 86,
`two dozen and six dozen` = 96, `four score and
seven dozen dozen` = 1088, `four score and seven
dozen and one` = 165 — the second phrase being any
count phrase the standalone pass claims (bare/`a`-
`an` unit, spelled/fraction/mixed coefficient,
composing units, its own trailing remainder) or a
digit coefficient before a unit (`7 dozen`, `1.5
dozen`, `1/2 dozen`, `1 1/2 dozen`, `1 and a half
dozen`), signed through a sign on the whole head
phrase, and the sum flows through the numeric
passes (`four score and seven dozen percent` =
1.64, `four score and seven dozen per pair` = 82).
`count_remainder` now claims a second count phrase
through the same `count_phrase_at` machinery (with
a digit-coefficient gap allowed inside it, a digit
right after the `and` routed to the digit form, and
a scale/denominator tail the phrase did not
consume refused, so `seven dozen hundred` never
multiplies the sum). Honest behavior preserved:
distinct values (`four score and eight dozen` =
176, `margin > 164` vs `> -164` in the fingerprint)
stay distinct, and lookalikes stay piecewise — a
comma list (`four score, and seven dozen`), a
plural/lookalike/hyphen tail (`seven dozens`,
`seven dozenish`, `seven dozen-rate`), a fraction
remainder (`a dozen and a half` = `12-and-0-5`,
`seven dozen and a half`), a sign inside the
remainder, a double sign, a bare `per`, a grouped
digit coefficient (`and 1,000 dozen`, which does
not fold standalone either), a scale tail (`seven
dozen hundred` = `80-and-8400`); stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a digit fraction remainder
(`four score and 7/2`), a thousands-grouped digit
remainder (`a dozen and 1,000`), crossed P,
squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale word
(hundred alone, `hundred and first`), oh-for-zero,
ordinal plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 377 (371 prior + 6 new; five prior residual
assertions updated — `seed-four score and seven
dozen` and `seed-four score and 7 dozen` now fold
to `seed-164` and `seed-four score and a dozen` to
`seed-92`, the exact behavior this cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
