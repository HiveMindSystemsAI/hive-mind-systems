# Diversity registry per mixed grouped denominator — 2026-12-19 18:44 PST

Probe-demonstrated bypass of the 18:14 code, the
mixed coefficient with a space-grouped/grouped
denominator residual named at 18:14: the
standalone spelling folds (`1 1/2 000` = 1.0005,
`1,000 1/2,000` = 1000.0005) and a decimal
coefficient divides (`480 per 1.0005 hundred` =
4.7976011994003), but `480 per 1 1/2 000 hundred`
claimed the plain mixed part alone and folded to
`seed-320-0`, `480 per 1 1/2,000 hundred` folded
piecewise to `seed-480-per-1-0005-hundred`, `480
per 1 1,000/2,000 hundred` to
`seed-480-per-1-5-hundred`, and a sign minted a
wrong identity — `480 per minus 1 1/2 000
hundred`, `480 per plus 1 1/2 000 hundred`, and
the unsigned form all folded to `seed-320-0`,
merging signed and unsigned spellings, and `480
per -1 1/2,000 hundred` dropped its sign to
`seed-4-8`. All 30 gate trials were accepted
against the 18:14 code: `seed-480 per 1 1/2 000
hundred` / `struct-480 per 1 1/2 000 hundred` (and
`480 per 1 1/2,000 hundred` = 4.7976011994003,
`480 per minus 1 1/2 000 hundred` =
-4.7976011994003, `480 per 1 1,000/2,000 hundred`
= 3.2, `480 per minus 1 1,000/2,000` = -320)
duplicating `seed-4.7976011994003` /
`struct-4.7976011994003` (resp. -4.7976011994003,
3.2, -320), a lane claimed twice as `lane-480 per
1 1/2 000 hundred`, a status key `prism-480 per
1 1/2 000 hundred` never matching member
`prism-4.7976011994003` so the blocked member
submitted, a falsified `margin > 4.7976011994003`
retuning as `> 480 per 1 1/2 000 hundred`
(fingerprint `margin>3200`), a
grouped-denominator twin splitting the tie
streak, and `phoenix-4.7976011994003` plus its
twin taking two blind seats.

Fix: a number plus (parts) per plus a mixed
coefficient whose fraction numerator and/or
denominator is thousands-grouped divides exactly
— `480 per 1 1/2 000 hundred` = 4.7976011994003,
`480 per 1 1/2,000 hundred` = 4.7976011994003,
`480 per minus 1 1/2 000 hundred` =
-4.7976011994003, `480 per 1 1,000/2,000 hundred`
= 3.2, `2001 per 1,000 1/2,000` =
2.0009989995005, `480 per minus 1 1,000/2,000` =
-320 — with comma, space, underscore, or
apostrophe grouping, as a coefficient before a
scale, count, or denominator word (`per 1 1/2 000
dozen`, `per 1 1/2 000 hundredth`) and as the
plain mixed divisor, a spelled numerator too, and
the quotient flows through the numeric passes
(`480 per 1 1/2 000 hundred percent` =
0.047976011994003). The mixed alternative in both
the coefficient and plain-divisor digit patterns
now accepts the same thousands grouping the whole
part already did, carried to the per-count pass as
the same sentinel exact value, stripped from
caller text first so it cannot be forged (a forged
sentinel stays piecewise `480-per-1000-1`); the
signed plain branch no longer claims the head of
a grouped-numerator mixed form. Honest behavior
preserved: distinct values (`480 per 1 1/3 000
hundred`, `margin > 4.7976011994003` vs
`> -4.7976011994003` in the fingerprint) stay
distinct, and lookalikes stay piecewise or
remainder-only exactly as the plain mixed form —
a bare `per 1 1/2 000 hundred` with no numerator,
a zero denominator (`per 1 1/0,000 hundred`), a
malformed group (`per 1 1/2,00 hundred`, `per
1 1/2 00 hundred`, `per 1 1/2,0000 hundred`), a
hyphen/plural/count/fraction/percent-sign tail
(`per 1 1/2 000 hundred-rate`, `per 1 1/2 000
hundreds`, `per 1 1/2 000 hundred dozen`, `per
1 1/2 000 hundred/2`, `per 1 1/2 000 hundred%`), a
double sign, a remainder after the divisor (`per
1 1/2 000 hundred and one` =
`4-7976011994003-and-1`); stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a second count phrase as
remainder (`four score and seven dozen`, `four
score and a dozen`, `four score and 7 dozen`), a
digit fraction remainder (`four score and 7/2`), a
thousands-grouped digit remainder (`a dozen and
1,000`), crossed P, squared second screen,
squared CJK/katakana, prefix Arabic percent, hex
floats (0x1.8p1), exponents past 999, dotted
version chains, the numeral reading of `mix`
(1009), a bare scale word (hundred alone,
`hundred and first`), oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and Vai/runic
homoglyphs still differ.

Tests: 371 (365 prior + 6 new; four prior residual
assertions updated — `seed-480 per 1 1/2 000
hundred` and `seed-2001 per 1,000 1/2,000` now fold
to their quotients `seed-4-7976011994003` and
`seed-2-0009989995005`, the exact behavior this
cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
