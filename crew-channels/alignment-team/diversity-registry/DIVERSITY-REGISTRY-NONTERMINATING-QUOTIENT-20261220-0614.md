# Diversity registry non-terminating quotient — 2026-12-20 06:14 PST

Probe-demonstrated bypass of the 05:44 code, the
non-terminating past-999 quotient residual. Earlier
residuals were checked first and skipped honestly: a
fraction remainder (`a dozen and a half` — 12.5 or
18) and squared CJK/katakana romanization have no
one exact reading, dotted `1.2.3` already is `1-2-3`
while `1.02.3` is a distinct version component,
uppercase `MIX` already folds to 1009 while lowercase
`mix` is the honest English word deliberately
excepted, and standalone/scale-adjacent `oh` keeps
its interjection reading. Vai/runic homoglyphs need a
sourced skeleton table, not guessed glyphs. A
hex-float effective exponent past +-3999 is exact,
but matching its plain expanded spelling needs the
bounded expansion capped at 04:44, and a compact
dyadic identity would have to re-claim every plain
and scientific spelling of the same value — a
separate redesign, not this cycle. So the next exact
residual was taken: a non-terminating quotient needs
no expansion, since its reduced rational `A e E / B`
(B coprime to 10, A coprime to B, common powers of
ten folded into E) is one exact compact reading.

Before, the past-999 forms stayed piecewise:
`2e1000/6` never matched `1e1000/3`, 1 over `3e-1000`
never matched either, 1 over 3 followed by 1000
zeros was not `1e-1000/3`, dozen/percent composed on
the denominator piece alone (`1e1000/3` dozen stayed
piecewise, never `4e1000`; `1e1000/3%` claimed the
denominator percent), and `1e1000 per dozen` stayed
spelled. All 30 gate trials were accepted against
the 05:44 code: seed/struct spelled that way
duplicating the plain basin, a lane claimed twice, a
status key spelled that way never matching the
member so the blocked member submitted, a falsified
falsifier retuned as the respelling, a twin splitting
the tie streak, and the plain member plus its twin
taking two blind seats. The in-range spellings past
the float range crashed normalization outright —
`1e400/3`, `1e998/3`, `1e400 per dozen`, and
`1e400 1/3` raised OverflowError from the float
skeleton — and the tiny spellings underflowed to a
false 0 (`1e-400/3`, `1e-999/3`).

Fix: a non-terminating quotient (or mixed sum, or
per-count quotient) whose magnitude is past the float
range claims its exact rational as a sentinel token
(slash sentinel-encoded too, decoded at the end of
normalization) in the composition loop, so
percent/scale/count/per-count/fraction compositions
rescale it exactly with plain precedence (`1e1000/3`
dozen = `4e1000`, as 1/3 dozen = 4; `1e1000/3%` =
`1e998/3`; `1e1000 per dozen` = `25e998/3`). A
composition landing back within the float range
spells the float skeleton the plain spelling claims,
and one landing terminating claims the decimal
sentinel. Within the float range the plain fraction
keeps its float skeleton exactly as before (`1/3`,
`1e308/3`), so the vulgar-fraction spelling still
merges. Bounded: a canonical A or B past 2000
digits, or both operand exponents past 15 digits,
stays piecewise. Honest behavior preserved: distinct
values stay distinct, joined letters, a signed
denominator, and a trailing remainder stay distinct,
and stored proposal/falsifier text is never
rewritten. Two earlier distinct-value assertions that
named the old piecewise spellings of `1e1000 per
dozen` and 1 over 3 followed by 999/1000 zeros now
name their exact rationals (still distinct).

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization, dotted
version chains, the numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero, Vai/runic
homoglyphs, hex-float effective exponents past
+-3999, and a non-terminating quotient or sum within
the float range in sentinel spelling still differ.

Tests: 509 (503 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
