# Diversity registry underscore chain divisor — 2026-12-21 06:14 PST

Probe-demonstrated bypass of the 05:44 code,
an underscore / apostrophe-grouped
coefficient chain divisor (`480 per 1_000
thousand dozen` = 0.00004, `480 per 1'000
thousand dozen`, `480 per 1_000th hundred
dozen` = 0.0004), a residual from the 05:44
cycle. Earlier residuals remain not proven
exact: a fraction remainder (`a dozen and a
half` — 12.5 or 18, ambiguous), squared
CJK/katakana romanization, dotted version
chains, `mix` = 1009 (lowercase word vs MIX
roman), standalone/scale-adjacent
oh-for-zero, Vai/runic homoglyphs, and
hex-float effective exponents past +-3999
(bounded expansion, plain spelling
likewise). A non-thousands grouping is not
claimed: `3_6` alone is not 36 in this
registry, so `480 per 3_6 thousand dozen`
stays distinct.

Before, the plain chain already folded
(`1_000 thousand dozen` = 12000000), the
comma/space-grouped chain divisor already
divided since 05:44 (`480 per 1,000 thousand
dozen`, `480 per 1 000th hundred dozen`),
and a grouped divisor without the chain
already divided (`480 per 1_000 thousand`,
`480 per 1_000 dozen`, `480 per 1_000th
hundred`), but the per-divisor guards in
`_protect_count_unit` did not admit `_` or
`'` in the divisor phrase, so the chain
unit was protected there and rescaled the
quotient instead: `480 per 1_000 thousand
dozen` folded to 0.00576 (the quotient by
1,000 thousand, times a dozen), `480 per
1_000th hundred dozen` to 0.0576, signed
forms likewise, and percent-sign / rate /
slash tails likewise (`480 per 1_000
thousand dozen%`, `... dozen percent`,
`... dozen per pair`, `... dozen/-2`). The
count head already divided (`480000 per
1_000 dozen thousand dozen`). 36 of 42 gate
trials were accepted against the 05:44 code:
seed/struct spelled that way duplicating
the plain basin, a lane claimed twice, a
status key spelled that way never matching
the member so the blocked member submitted,
a falsified falsifier retuned as the
respelling, a twin splitting the tie
streak, and the plain member plus its twin
taking two blind seats.

Fix: the grouping characters `_` and `'`
are admitted in those per-divisor guards,
so the chain unit is left for the exact
divisor claim in `_fold_number_words`,
which already parses the grouped
coefficient exactly (plain, decimal, and
mixed-separator groups included; sign
symbol or minus/plus/negative word
included), and the per pass divides
exactly, percent-sign / rate-word / chained
per tails and a slash denominator included
(`480 per 1_000 thousand dozen%`, `480 per
1_000 thousand dozen per pair`, `480 per
1_000th hundred dozen/-2`). A trailing
remainder follows the quotient (`480 per
1_000 thousand dozen and one`), as after
any per divisor. Norm drops sign as
elsewhere; the falsifier fingerprint
carries it. Honest behavior preserved: a
malformed group (`480 per 1_00 thousand
dozen`, `480 per 1__000 thousand dozen`,
`480 per 3_6 thousand dozen`), a zero head,
a double sign, a modulo lookalike (`480 per
1_000 thousand dozen%%`), an underscore /
double-space / tab chain or first-scale
join (`480 per 1_000 thousand_dozen`, `480
per 1_000 thousand  dozen`, `480 per 1_000
 thousand dozen`), a hyphen tail after a
scale head (`480 per 1_000 thousand
dozen-rate`), a plural stem (`480 per 1_000
thousand dozens`), no numerator (`per 1_000
thousand dozen`, `eggs per 1_000 thousand
dozen`), distinct values, and stored
proposal/falsifier text stay distinct / are
never rewritten. Older test rows that
encoded the piecewise norm now assert the
folded value (`480 per 2_000 ppt thousand`
is 0.24, as the comma form already was).

Residual, noted not claimed fixed: a
fraction remainder, squared CJK/katakana
romanization, dotted version chains, the
numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, hex-float effective
exponents past +-3999, a
percent/fraction/scientific numerator, a
spelled numerator over the chain, and a
composing count-unit divisor percent tail
(`480 per dozen dozen%` — it already folds
piecewise to 4.8, the quotient reading)
still differ.

Tests: 791 (785 prior + 6 new).
Public-safe: no secrets, no private memory,
no invented votes. Crew honesty: Prism
blocked (never-pay), Helix bounded, Ray
final judge.
