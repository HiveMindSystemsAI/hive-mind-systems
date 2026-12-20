# Diversity registry per-plain percent — 2026-12-20 11:14 PST

Probe-demonstrated bypass of the 10:44 code, a
plain (non-fraction) per divisor with an attached
percent-sign tail (`480 per 2%`), the first
preferred residual from the 10:44 cycle.

Before, the spelled plain divisor already divided
exactly (`480 per two` = 240), the signed plain
digit divisor divided (`480 per minus 2`), an
attached percent sign binds a standalone plain
value (`2%` = 0.02, `two%` = 0.02), and the
fraction divisor claimed the sign since 10:44
(`480 per 1/2%` = 96000), but no plain divisor
branch claimed it, so the sign folded piecewise
after a literal `per`: `480 per 2%` never matched
24000, `480 per two%` was not 24000,
`480 per minus 2%` was not -24000,
`480 per 2 dozen%` was not 2000, and
`480 per second%` was not 24000. All 30 gate
trials were accepted against the 10:44 code:
seed/struct spelled that way duplicating the
plain basin, a lane claimed twice, a status key
spelled that way never matching the member so
the blocked member submitted, a falsified
falsifier retuned as the respelling, a twin
splitting the tie streak, and the plain member
plus its twin taking two blind seats.

Fix: every plain divisor branch — digit, spelled
cardinal, count phrase/unit, digit/spelled
coefficient plus scale/count/denominator,
ordinal, bare scale, signed or unsigned — claims
an attached percent sign (`%`, `٪`, `‰`, `‱`)
into its exact divisor value (`480 per 2%` =
24000, `480 per two dozen%` = 2000,
`480 per hundred%` = 480). A chained `per`, a
percent word, and a plain remainder still follow
the quotient. Honest behavior preserved: an
unsigned plain digit divisor with no sign still
does not divide (`480 per 2` keeps its piecewise
fold, by design); a composing
count/scale/denominator word after the sign
(`480 per 2% dozen`) stays piecewise rather than
rescaling the quotient; distinct values, joined
lookalikes, a second percent sign, and a zero
divisor stay distinct, and stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent
oh-for-zero, Vai/runic homoglyphs, hex-float
effective exponents past +-3999, a composing
count/scale word after that sign
(`480 per 1000/3% dozen`,
`480 per minus 1000/3% dozen`), a per-fraction
divisor with a scale-word numerator
(`480 per 1 thousand/3`), a spaced percent sign
(`480 per 2 %`), and a composing count-unit
divisor percent tail (`480 per dozen dozen%`)
still differ.

Tests: 569 (563 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
