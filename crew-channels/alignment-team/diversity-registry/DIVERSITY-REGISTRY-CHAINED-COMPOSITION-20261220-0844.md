# Diversity registry chained composition — 2026-12-20 08:44 PST

Probe-demonstrated bypass of the 08:14 code, a
chained composition after an in-range rescale.
Earlier residuals were checked first and skipped
honestly: a fraction remainder (`a dozen and a
half` — 12.5 or 18) and squared CJK/katakana
romanization have no one exact reading, dotted
`1.2.3` already is `1-2-3` while `1.02.3` is a
distinct version component, uppercase `MIX`
already folds to 1009 while lowercase `mix` is the
honest English word deliberately excepted, and
standalone/scale-adjacent `oh` keeps its
interjection reading. Vai/runic homoglyphs need a
sourced skeleton table, not guessed glyphs. A
hex-float effective exponent past +-3999 needs the
bounded expansion capped at 04:44 and a compact
dyadic identity would have to re-claim every plain
and scientific spelling — a separate redesign. The
next exact residual was taken: the chained
composition.

Before, the first composition on the rational
sentinel token landing within the float range
spelled the float skeleton (sentinel-encoded), so
a second composition after it stayed piecewise:
`1/3% dozen` never matched `0.04`,
`1 thousand/3% dozen` was not `40`,
`1/3% per pair` was not `1/600`,
`one third percent dozen` stayed piecewise (the
number-words pass folded the bare dozen to 12
before any composition could claim it), and
`1/7 dozen percent` was not `3/175`. All 30 gate
trials were accepted against the 08:14 code:
seed/struct spelled that way duplicating the plain
basin, a lane claimed twice, a status key spelled
that way never matching the member so the blocked
member submitted, a falsified falsifier retuned as
the respelling, a twin splitting the tie streak,
and the plain member plus its twin taking two
blind seats.

Fix: a rescale landing within the float range
stays the rational sentinel token instead of
spelling the float skeleton, so percent/permille/
per-scale/per-count/count/scale/prefix/slash
compositions chain exactly (`1/3% dozen` = `0.04`,
`1/3 per pair percent` = `1/600`,
`1/3% dozen percent` = `0.0004`); an unconsumed
token still decodes to the float skeleton the
plain spelling claims (`1/3%` = `1/300`), and a
terminating rescale still claims the decimal
sentinel, whose compositions now also run after
the number-words pass. A count unit right after a
composition tail is protected through the
number-words pass and restored for the rational
compositions / a late count pass, so the spelled
and terminating chains claim too
(`one third percent dozen` = `0.04`,
`50% dozen` = 6, `1/2% dozen` = `0.06`). Bounded
as at 06:14. Honest behavior preserved: distinct
values stay distinct, plural/joined lookalikes, a
modulo tail, a slash chain, a literal digit or
spelled cardinal after the tail
(`one third percent 12` / `percent twelve`), and a
per-divisor scale tail
(`480 per 2 hundred dozen`) stay distinct, and
stored proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, hex-float effective
exponents past +-3999, a plain/scale quotient
over a spelled per-divisor (`1000/3 per two`), a
word-minus before a digit quotient
(`minus 1000/3%`), and a per-fraction divisor with
a scale-word numerator (`480 per 1 thousand/3`)
still differ.

Tests: 539 (533 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
