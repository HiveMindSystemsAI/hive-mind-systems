# Diversity registry per-percent word — 2026-12-20 12:14 PST

Probe-demonstrated bypass of the 11:44 code, a
percent word after an unsigned plain digit per
divisor (`480 per 2 percent`), the preferred
residual from the 11:44 cycle.

Before, the word bound a standalone plain value
(`2 percent` = 0.02) and signs claimed this divisor
(`480 per 2%` and `480 per 2 %` = 24000), but the
unsigned plain digit divisor does not divide with
no tail (`480 per 2` stays piecewise by design), so
the word folded piecewise after a literal `per`:
`480 per 2 percent` never matched 24000,
`480 per 24 percent` was not 2000,
`480 per 2.5 percent` was not 19200,
`480 per 1,000 percent` was not 48, and
`480 per 2 per cent` was not 24000. All 30 gate
trials were accepted against the 11:44 code:
seed/struct spelled that way duplicating the plain
basin, a lane claimed twice, a status key spelled
that way never matching the member so the blocked
member submitted, a falsified falsifier retuned as
the respelling, a twin splitting the tie streak,
and the plain member plus its twin taking two blind
seats.

Fix: the unsigned plain digit divisor branch
(plain, decimal, thousands-grouped, or
leading-dot) claims a percent word (`percent` /
`per cent`, plural, joined, spaced, or hyphenated)
into its exact divisor value
(`480 per 2 percent` = 24000,
`480 per 1 000 percent` = 48,
`480 per .5 percent` = 96000). A chained `per`, a
second percent word, a spaced sign, and a plain
remainder still follow the quotient. Honest
behavior preserved: every other divisor form
already divides, so a percent word there stays
percent of the quotient
(`480 per two percent` = 2.4,
`480 per minus 2 percent` = -2.4,
`480 per 1000/3 percent` = 0.0144,
`480 per dozen percent` = 0.4); an unsigned plain
digit divisor with no tail still does not divide; a
composing count/scale/denominator word after the
word (`480 per 2 percent dozen`,
`480 per 2 per cent dozen`) stays piecewise rather
than rescaling the quotient; distinct values,
joined lookalikes (`percentile`, `percentage`,
`per center`), an attached sign after the word, a
malformed group, an underscore/tab-joined word,
and a zero divisor stay distinct, and stored
proposal/falsifier text is never rewritten. One
older distinct-value expectation for
`480 per 2 percent` was updated to its exact value.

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
divisor percent tail (`480 per dozen dozen%`), a
permille/permyriad word after an unsigned plain
digit divisor (`480 per 2 permille`), and a chained
`per` after a per-cent tail
(`480 per 2 per cent per two`, pre-existing in
every divisor form) still differ.

Tests: 581 (575 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
