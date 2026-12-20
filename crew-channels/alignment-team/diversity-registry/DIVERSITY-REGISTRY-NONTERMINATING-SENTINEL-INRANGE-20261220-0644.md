# Diversity registry non-terminating sentinel in-range — 2026-12-20 06:44 PST

Probe-demonstrated bypass of the 06:14 code, the
non-terminating quotient/sum within the float range
in sentinel spelling residual. Earlier residuals
were checked first and skipped honestly: a fraction
remainder (`a dozen and a half` — 12.5 or 18) and
squared CJK/katakana romanization have no one exact
reading, dotted `1.2.3` already is `1-2-3` while
`1.02.3` is a distinct version component, uppercase
`MIX` already folds to 1009 while lowercase `mix`
is the honest English word deliberately excepted,
and standalone/scale-adjacent `oh` keeps its
interjection reading. Vai/runic homoglyphs need a
sourced skeleton table, not guessed glyphs. A
hex-float effective exponent past +-3999 is exact,
but matching its plain expanded spelling needs the
bounded expansion capped at 04:44, and a compact
dyadic identity would have to re-claim every plain
and scientific spelling of the same value — a
separate redesign, not this cycle. So the next
exact residual was taken: one operand claims the
past-+-999 sentinel token, but the non-terminating
quotient lands back within the float range, where
the plain spelling claims the float skeleton.

Before, the sentinel spelling stayed piecewise:
`1e1000/3e1000` never matched `1/3`, the expanded
spelling over the expanded `3e1000` never matched
either, `1e1000/3e999` was not `10/3`,
`1e999/3e1000` was not `1/30`, `1 1e1000/3e1000`
was not `1 1/3`, and dozen/percent composed on the
denominator piece alone (`1e1000/3e1000` dozen
stayed piecewise, never 4). All 30 gate trials
were accepted against the 06:14 code: seed/struct
spelled that way duplicating the plain basin, a
lane claimed twice, a status key spelled that way
never matching the member so the blocked member
submitted, a falsified falsifier retuned as the
respelling, a twin splitting the tie streak, and
the plain member plus its twin taking two blind
seats.

Fix: a sentinel-spelled non-terminating quotient
or mixed sum claims the same rational sentinel
token in the composition loop even within the
float range, so percent/scale/count/per-count
compositions rescale it exactly
(`1e1000/3e1000` dozen = 4, as 1/3 dozen = 4;
`1e1000/3e1000%` = `1/300`), and an unconsumed
token decodes to the float skeleton the plain
spelling claims (`1e1000/3e1000` is `1/3`,
`1 1e1000/3e1000` is `1 1/3`). A magnitude-308
value past the float max (`999e308/101`) keeps
its exact rational spelling instead of crashing
the float skeleton. A plain/scientific in-range
quotient keeps its plain flow exactly (`1/3`,
`1e999/3e999`). Bounded as at 06:14: a canonical
A or B past 2000 digits, or both operand
exponents past 15 digits, stays piecewise. Honest
behavior preserved: distinct values stay distinct,
joined letters, a signed denominator, a slash
chain, a mixed sum with a scale word after the
denominator, and a trailing remainder stay
distinct, and stored proposal/falsifier text is
never rewritten.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent
oh-for-zero, Vai/runic homoglyphs, and hex-float
effective exponents past +-3999 still differ.

Tests: 515 (509 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
