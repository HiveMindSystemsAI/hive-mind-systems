# Diversity registry fraction-remainder unit — 2026-12-21 09:44 PST

Probe-demonstrated bypass of the 09:14 code,
the fraction-remainder residual named at
09:14 in its disambiguated form. The bare
remainder still has no one exact reading
(`a dozen and a half` — 12.5 or 18) and stays
piecewise; squared CJK/katakana already match
their NFKC spellings exactly (romanization
has no one exact reading), dotted versions
stay version components, lowercase `mix`
stays the English word (`MIX` already folds
to 1009), standalone/scale-adjacent `oh`
keeps its interjection reading, Vai/runic
need a sourced skeleton table, and hex-float
effective exponents past +-3999 stay bounded.
The exact form is a head already ending in a
scale word or count unit, plus `and`, plus a
fraction, plus an explicit scale/count unit:
`a hundred and a half hundred` = 150, `a
thousand and a half thousand` = 1500, `a
dozen and a half hundred` = 62.

Before, the plain cardinal head already kept
the mixed-coefficient reading (`five and a
half hundred` is 550, `one and a half dozen`
is 18), the unit forms already folded alone
(`a half hundred` is 50, `a dozen and a half
dozen` is 18, `a hundred and fifty` is 150),
but the scale/count head folded piecewise or
worse: the mixed claim took the fraction
onto the whole head and the unit tail
rescaled the sum (`a hundred and a half
hundred` to 10050, `a hundred and a half
dozen` to 1206, `a thousand and a half
thousand` to 1000500), or the count
remainder refused a scale tail (`a dozen and
a half hundred` to 12-and-50, `four score
and a half hundred` to 80-and-50). All 42
gate trials were accepted against the 09:14
code: seed/struct spelled that way
duplicating the plain basin, a lane claimed
twice, a status key spelled that way never
matching the member so the blocked member
submitted, a falsified falsifier retuned as
the respelling, a twin splitting the tie
streak, and the plain member plus its twin
taking two blind seats.

Fix: `explicit_unit_fraction_remainder` in
`_fold_number_words` claims head + fraction
x explicit unit exactly (a composing
count-unit tail included: `a hundred and a
half dozen dozen` is 172), signed through a
sign on the whole head phrase; norm drops
sign as elsewhere, the falsifier fingerprint
carries it. Honest behavior preserved: the
bare fraction remainder (`a dozen and a
half`), a comma list, an underscore/double-
space join, a plural or lookalike unit stem
(`hundreds`, `hundredx`), an article before
the unit (`a half a hundred`), a cardinal-
numerator fraction after a scale head (`a
hundred and three quarters hundred`, `a
hundred and one half hundred`), a scale tail
on the head (`three dozen thousand and a
half hundred`), a count tail after a scale
unit (`a hundred and a half hundred dozen`),
a per-divisor remainder (`480 per a hundred
and a half hundred`), distinct values, and
stored proposal/falsifier text stay distinct
/ are never rewritten. One pinned distinct-
list expectation updated: `seed-500 per
1000/a dozen and a half thousand` from
`seed-500-per-83-33333333333333-and-500` to
the exact `seed-500-per-1-953125` (the
denominator is 512, 1000/512 is 1.953125).

Residual, noted not claimed fixed: the bare
fraction remainder, squared CJK/katakana
romanization, dotted version chains, the
numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, and hex-float
effective exponents past +-3999 still
differ.

Tests: 833 (827 prior + 6 new).
Public-safe: no secrets, no private memory,
no invented votes. Crew honesty: Prism
blocked (never-pay), Helix bounded, Ray
final judge.
