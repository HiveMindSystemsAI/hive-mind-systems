# Diversity registry word-minus quotient — 2026-12-20 09:44 PST

Probe-demonstrated bypass of the 09:14 code, a
word-minus before a digit quotient. Earlier
residuals were checked first and skipped honestly:
a fraction remainder (`a dozen and a half` — 12.5
or 18) and squared CJK/katakana romanization have
no one exact reading, dotted `1.2.3` already is
`1-2-3` while `1.02.3` is a distinct version
component, uppercase `MIX` already folds to 1009
while lowercase `mix` is the honest English word
deliberately excepted, and standalone/scale-adjacent
`oh` keeps its interjection reading. Vai/runic
homoglyphs need a sourced skeleton table, not
guessed glyphs. A hex-float effective exponent past
+-3999 needs the bounded expansion capped at 04:44
and a compact dyadic identity would have to
re-claim every plain and scientific spelling — a
separate redesign. Both remaining exact residuals
were probed: the word-minus quotient and a
per-fraction divisor with a scale-word numerator
(`480 per 1 thousand/3`). The word-minus one was
taken; the per-fraction scale divisor is left as
residual, since claiming its quotient token would
strand it after `per` with no consumer for a
rational-token divisor — a separate pass.

Before, the sign word sat in the numberish-before
guard that keeps a spelled whole or a per-fraction
divisor in its plain flow, so the digit quotient
after it never claimed the rational sentinel token
and a composition after it rescaled the float
skeleton (the plain spelling already claimed
exactly, `1000/3%` = `10/3`): `minus 1000/3%`
never matched `minus 10/3`, `minus 1000/3 per
two` was not `minus 500/3`, `minus 1/3 percent`
was not `minus 1/300`, `minus 1 thousand/3%` was
not `minus 10/3`, and `minus 1000/3% dozen`
stayed `minus-39.999999999999996`. All 30 gate
trials were accepted against the 09:14 code:
seed/struct spelled that way duplicating the plain
basin, a lane claimed twice, a status key spelled
that way never matching the member so the blocked
member submitted, a falsified falsifier retuned as
the respelling, a twin splitting the tie streak,
and the plain member plus its twin taking two
blind seats.

Fix: a sign word alone (minus/plus/negative) no
longer blocks the quotient claim — the word stays
literal, exactly as the plain quotient spelling
keeps it, and the rational token rescales over
the composition exactly (`minus 1000/3%` =
`minus 10/3`, `minus 1000/3 per two` =
`minus 500/3`, `minus 1 1/3%` = `minus 1/75`).
The scale-numerator and mixed-sum passes ride the
same guard. Bounded as at 06:14. Honest behavior
preserved: a sign word right after `per` keeps
the plain per-signed-fraction divisor flow
(`480 per minus 1/3` = 1440,
`480 per minus 1000/3` = 1.44), distinct values
stay distinct, the sign word itself stays literal
(`minus 1000/3%` is not `10/3`, `minus 5` is not
`-5`), joined lookalikes, a remainder after the
composition, a zero denominator, and a slash
chain stay distinct, and stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, hex-float effective
exponents past +-3999, a sign word right after
`per` with a composition tail
(`480 per minus 1000/3%`), and a per-fraction
divisor with a scale-word numerator
(`480 per 1 thousand/3`) still differ.

Tests: 551 (545 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
