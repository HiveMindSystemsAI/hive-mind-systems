# Diversity registry fraction-again remainder — 2026-12-21 10:14 PST

Probe-demonstrated bypass of the 09:44 code,
the bare-fraction-remainder residual named
at 09:44 in its disambiguated form. The bare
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
The exact form is a head plus `and` plus a
fraction plus `again` (or `as much / as many
again`), which adds that fraction of the
head: `a dozen and half again` = 18, `a
hundred and half again` = 150, `a dozen and
three quarters again` = 21 — and the
standalone multiplier `half again as much`
= 1.5.

Before, both folded piecewise or worse:
`a dozen and half again` to 12-and-0.5-again,
`a hundred and half again` to 100.5-again
(the mixed claim took the fraction onto the
whole head), `a hundred and three quarters
again` to 103-quarters-again (the cardinal
numerator eaten as a group remainder), and
`half again as much` to 0.5-again-as-much.
All 42 gate trials were accepted against
the 09:44 code: seed/struct spelled that way
duplicating the plain basin, a lane claimed
twice, a status key spelled that way never
matching the member so the blocked member
submitted, a falsified falsifier retuned as
the respelling, a twin splitting the tie
streak, and the plain member plus its twin
taking two blind seats.

Fix: `fraction_again_remainder` in
`_fold_number_words` claims head x (1 +
fraction) exactly (count, cardinal, and
bounded count-with-remainder heads: `four
score and seven and half again` is 130.5),
signed through a sign on the whole head
phrase; norm drops sign as elsewhere, the
falsifier fingerprint carries it. Honest
behavior preserved: the bare fraction
remainder (`a dozen and a half`), a bare
`half again` with no as-much tail, a comma
list, an underscore/double-space join, a
plural or lookalike again stem (`agains`,
`againx`), a zero, fraction, or digit head
(`zero and half again`, `a half and half
again`, `100 and half again`), a scale/count
tail after again (`a dozen and half again
dozen`), a per-pair tail, a per-divisor
remainder (`480 per a dozen and half
again`), distinct values, and stored
proposal/falsifier text stay distinct / are
never rewritten.

Residual, noted not claimed fixed: the bare
fraction remainder, squared CJK/katakana
romanization, dotted version chains, the
numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, and hex-float
effective exponents past +-3999 still
differ.

Tests: 839 (833 prior + 6 new).
Public-safe: no secrets, no private memory,
no invented votes. Crew honesty: Prism
blocked (never-pay), Helix bounded, Ray
final judge.
