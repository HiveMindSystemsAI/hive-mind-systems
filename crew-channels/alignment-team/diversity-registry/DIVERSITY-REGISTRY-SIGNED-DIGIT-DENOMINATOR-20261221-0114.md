# Diversity registry signed digit denominator — 2026-12-21 01:14 PST

Probe-demonstrated bypass of the 00:44 code,
a signed digit denominator after a digit
divisor or plain fraction (`five hundred per
1000/-3` = -1.5, `500/-3` =
-166.66666666666666), a residual from the
00:44 cycle. Earlier residuals remain not
proven exact: a fraction remainder (`a dozen
and a half` — 12.5 or 18, ambiguous), squared
CJK/katakana romanization, dotted version
chains, `mix` = 1009 (lowercase word vs MIX
roman), standalone/scale-adjacent
oh-for-zero, Vai/runic homoglyphs, and
hex-float effective exponents past +-3999
(bounded expansion, plain spelling
likewise).

Before, the unsigned forms already folded
(`500 per 1000/3` = 1.5, `500/3` =
166.66666666666666), a signed spelled
divisor already folded (`five hundred per
one thousand/-3` = -1.5 since 00:14), and a
signed plain number folds, but the digit
fraction divisor claim and the plain
fraction claim both required an unsigned
denominator, so the signed denominator
stayed piecewise: `five hundred per
1000/-3` folded to 500-per-1000-3, never
1.5, `500/-3` to 500-3, `500/+3` and
`500/minus three` likewise, and `five
hundred per 12/-3` was not 125. All 42 gate
trials were accepted against the 00:44 code:
seed/struct spelled that way duplicating the
plain basin, a lane claimed twice, a status
key spelled that way never matching the
member so the blocked member submitted, a
falsified falsifier retuned as the
respelling, a twin splitting the tie streak,
and the plain member plus its twin taking
two blind seats.

Fix: the denominator sign claims into the
exact divisor sentinel value (`per 1000/-3`,
`per 1000/+3`, `per 1/-2 dozen`, `per
1 1/-2`, percent-sign / composing tails
included; a signed divisor times a signed
denominator is positive) and into the plain
quotient token, so compositions rescale
exactly (`1/-3%` = -1/300, `500/-3 dozen` =
-2000, `3/-4 quarters` = -3 through the
words pass). Norm drops sign as elsewhere;
the falsifier fingerprint carries it. Honest
behavior preserved: a signed zero, a double
sign or en-dash lookalike, a slash chain or
modulo lookalike (`500/-3/2`, `500/-3%%`), a
bare-decimal denominator (`500/-.5`), a
mixed whole before it (`1 1/-2`), a spelled
denominator after a digit divisor (`per
1000/minus three`, `per 1000/three`), a
signed scientific denominator (`1/-3e1000`),
a percent/fraction numerator (`50%/-3`, `one
third/-3`), a bare per with no numerator,
distinct values, and stored
proposal/falsifier text stay distinct / are
never rewritten. The older test rows that
encoded the piecewise norm now assert a
spelled denominator after a digit divisor
residual.

Residual, noted not claimed fixed: a
fraction remainder, squared CJK/katakana
romanization, dotted version chains, the
numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, hex-float effective
exponents past +-3999, a scale-group, count,
or fraction spelled denominator, a spelled
denominator after a digit divisor, a
percent/fraction numerator, and a composing
count-unit divisor percent tail (`480 per
dozen dozen%` — it already folds piecewise
to 4.8, the quotient reading) still differ.

Tests: 731 (725 prior + 6 new).
Public-safe: no secrets, no private memory,
no invented votes. Crew honesty: Prism
blocked (never-pay), Helix bounded, Ray
final judge.
