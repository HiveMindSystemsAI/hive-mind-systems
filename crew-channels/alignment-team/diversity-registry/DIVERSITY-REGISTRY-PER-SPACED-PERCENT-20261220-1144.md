# Diversity registry per-spaced percent — 2026-12-20 11:44 PST

Probe-demonstrated bypass of the 11:14 code, an
unsigned plain digit per divisor with a spaced
percent sign (`480 per 2 %`), the preferred
residual from the 11:14 cycle.

Before, a spaced sign bound a standalone plain
value (`2 %` = 0.02) and an attached sign claimed
this divisor since 11:14 (`480 per 2%` = 24000),
but the unsigned plain digit divisor does not
divide with no sign (`480 per 2` stays piecewise
by design), so the spaced sign folded piecewise
after a literal `per`: `480 per 2 %` never matched
24000, `480 per 24 %` was not 2000,
`480 per 2.5 %` was not 19200,
`480 per 1,000 %` was not 48, and
`480 per 2 ‰` was not 240000. All 30 gate trials
were accepted against the 11:14 code: seed/struct
spelled that way duplicating the plain basin, a
lane claimed twice, a status key spelled that way
never matching the member so the blocked member
submitted, a falsified falsifier retuned as the
respelling, a twin splitting the tie streak, and
the plain member plus its twin taking two blind
seats.

Fix: the unsigned plain digit divisor branch
(plain, decimal, thousands-grouped, or
leading-dot) claims a whitespace-separated percent
sign (`%`, `٪`, `‰`, `‱`) into its exact divisor
value (`480 per 2 %` = 24000,
`480 per 1 000 %` = 48, `480 per .5 %` = 96000).
A chained `per`, a percent word, a second spaced
sign, and a plain remainder still follow the
quotient. Honest behavior preserved: every other
divisor form already divides, so a spaced sign
there stays percent of the quotient
(`480 per two %` = 2.4, `480 per minus 2 %` =
-2.4, `480 per 1000/3 %` = 0.0144,
`480 per dozen %` = 0.4); an unsigned plain digit
divisor with no sign still does not divide; a
composing count/scale/denominator word after the
sign (`480 per 2 % dozen`) stays piecewise rather
than rescaling the quotient; distinct values,
joined lookalikes, a second attached percent
sign, a malformed group, a hyphen/underscore-
joined sign, and a zero divisor stay distinct,
and stored proposal/falsifier text is never
rewritten. One older distinct-value expectation
for `480 per 2 %` was updated to its exact value.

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
and a percent word after an unsigned plain digit
divisor (`480 per 2 percent`) still differ.

Tests: 575 (569 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
