# Diversity registry per-permille word — 2026-12-20 12:44 PST

Probe-demonstrated bypass of the 12:14 code, a
permille/permyriad word after an unsigned plain
digit per divisor (`480 per 2 permille`), the
preferred residual from the 12:14 cycle.

Before, the words bound a standalone plain value
(`2 permille` = 0.002, `2 permyriad` = 0.0002) and
signs claimed this divisor (`480 per 2` with a
permille sign = 240000, with a permyriad sign =
2400000), but the unsigned plain digit divisor
does not divide with no tail (`480 per 2` stays
piecewise by design), so the word folded
piecewise after a literal `per`:
`480 per 2 permille` never matched 240000,
`480 per 24 permille` was not 20000,
`480 per 2.5 permille` was not 192000,
`480 per 1,000 permille` was not 480,
`480 per 2 per mille` was not 240000, and
`480 per 2 permyriad` was not 2400000. All 36
gate trials were accepted against the 12:14
code: seed/struct spelled that way duplicating
the plain basin, a lane claimed twice, a status
key spelled that way never matching the member
so the blocked member submitted, a falsified
falsifier retuned as the respelling, a twin
splitting the tie streak, and the plain member
plus its twin taking two blind seats.

Fix: the unsigned plain digit divisor branch
(plain, decimal, thousands-grouped, or
leading-dot) claims a permille/permyriad word
(`permille` / `per mille` / `permyriad` /
`per myriad`, plural, joined, spaced, or
hyphenated) into its exact divisor value
(`480 per 2 permille` = 240000,
`480 per 1 000 permille` = 480,
`480 per .5 permille` = 960000,
`480 per 2 permyriad` = 2400000). A chained
`per`, a second rate word, a spaced sign, and a
plain remainder still follow the quotient.
Honest behavior preserved: every other divisor
form already divides, so a permille word there
stays permille of the quotient
(`480 per two permille` = 0.24,
`480 per minus 2 permille` = -0.24,
`480 per 1000/3 permille` = 0.00144,
`480 per dozen permille` = 0.04); an unsigned
plain digit divisor with no tail still does not
divide; a composing count/scale/denominator
word after the word (`480 per 2 permille dozen`,
`480 per 2 per mille dozen`,
`480 per 2 per myriad dozen`) stays piecewise
rather than rescaling the quotient; distinct
values, joined lookalikes (`permill`,
`permilleage`, `per million`, `per mill`), an
attached sign after the word, a malformed group,
an underscore/tab-joined word, and a zero
divisor stay distinct, and stored
proposal/falsifier text is never rewritten. One
older distinct-value expectation for
`480 per 2 permille` was updated to its exact
value.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent
oh-for-zero, Vai/runic homoglyphs, hex-float
effective exponents past +-3999, a composing
count/scale word after an attached sign
(`480 per 1000/3% dozen`,
`480 per minus 1000/3% dozen`), a per-fraction
divisor with a scale-word numerator
(`480 per 1 thousand/3`), a composing count-unit
divisor percent tail (`480 per dozen dozen%`),
and a chained `per` after a per-cent/per-mille
tail (`480 per 2 per cent per two`,
`480 per 2 per mille per two`, pre-existing in
every divisor form) still differ.

Tests: 587 (581 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
