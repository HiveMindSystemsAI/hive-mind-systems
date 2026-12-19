# Diversity registry per digit-coefficient denominator — 2026-12-19 15:14 PST

Probe-demonstrated bypass of the 14:44 code, the
digit-coefficient denominator residual named at
13:14/13:44/14:14/14:44: the spelled `480 per
two hundredths` divides, but `480 per 2
hundredth` folded piecewise to `480-per-0-02`.
All 24 gate trials were accepted against the
14:44 code: `seed-480 per 2 hundredth` /
`struct-480 per 2 hundredth` (and `480 per 2
hundredths` = 24000, `480 per minus 2
hundredth` = -24000, `480 per -2 hundredth` =
-24000) duplicating `seed-24000` /
`struct-24000` (resp. -24000), a lane claimed
twice as `lane-480 per 2 hundredth`, a status
key `prism-480 per 2 hundredth` (or
`prism-480 per minus 2 hundredth`) never
matching member `prism-24000` (resp. -24000) so
the blocked member submitted, a falsified
`margin > 24000` retuning as `> 480 per 2
hundredth` (fingerprint `margin>480per0.02`),
a digit-coefficient twin splitting the tie
streak, and `phoenix-24000` plus its twin
taking two blind seats. A sign was also dropped
entirely: `480 per -2 hundredth` and `480 per
+2 hundredth` both folded to the same unsigned
`480-per-0-02`, a wrong identity merging the
signed and unsigned spellings. (`480 per two
hundredths` and `480 per 2/100` already divided
on the base and were refused — not residuals.)

Fix: a number plus (parts) per plus a digit
coefficient plus a denominator word divides
exactly — `480 per 2 hundredth` = 24000, `480
per minus 2 hundredth` = -24000, `480 per -2
hundredth` = -24000, `480 per 2 half` = 480 —
the coefficient plain, decimal,
thousands-grouped, a fraction, or mixed (`per
0.5 hundredth` = 96000, `per 1,000 hundredth`
= 48, `per 1 000 hundredth` = 48, `per 1/2
hundredth` = 96000, `per 1 1/2 hundredth` =
32000), the denominator compound included
(`per 2 twenty-first` = 5040, `per 3 quarters`
= 640), signed or unsigned, with hyphen
joining, a spelled or percent numerator too
(`four hundred eighty per 2 hundredth` =
24000, `60% per 2 hundredth` = 30), chained
per (`480 per 2 hundredth per pair` = 12000),
and the quotient flows through the numeric
passes (`480 per 2 hundredth percent` = 240).
The divisor is carried to the per-count pass as
the same sentinel exact value, stripped from
caller text first so it cannot be forged (a
forged sentinel stays piecewise
`480-per-1-50`), which keeps a literal `per
0.02` piecewise while `per 2 hundredth`
divides. Honest behavior preserved: distinct
values (24000 vs `480 per 3 hundredth`,
`margin > 24000` vs `> -24000` in the
fingerprint) stay distinct, and lookalikes stay
piecewise — a bare `per 2 hundredth` with no
numerator, `per 0 hundredth`, `per 1/0
hundredth`, a first/second lookalike (`per 2
first`, `per 2 second`), a literal `per 0.02`,
a hyphen/count tail (`per 2 hundredth-rate`,
`per 2 hundredth dozen`), a fraction/percent-
sign tail (`per 2 hundredth/2`, `per 2
hundredth%`), a double sign, a malformed group
(`per 1,00 hundredth`), a count phrase after
the denominator (`per 2 half a dozen`), a
remainder after the divisor (`per 2 hundredth
and one` = `24000-and-1`); stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: an
ordinal-coefficient denominator divisor (`480
per 2nd hundredth`, `480 per second
hundredth`), a grouped fraction coefficient
(`480 per 1,000/2 hundred`), a signed
space-grouped plain divisor with no
scale/count word (`480 per minus 1 000`), a
fraction remainder (`a dozen and a half` —
12.5 or 18, no one exact reading), a second
count phrase as remainder (`four score and
seven dozen`, `four score and a dozen`, `four
score and 7 dozen`), a digit fraction
remainder (`four score and 7/2`), a
thousands-grouped digit remainder (`a dozen
and 1,000`), crossed P, squared second screen,
squared CJK/katakana, prefix Arabic percent,
hex floats (0x1.8p1), exponents past 999,
dotted version chains, the numeral reading of
`mix` (1009), a bare scale word (hundred
alone, `hundred and first`), oh-for-zero,
ordinal plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 329 (323 prior + 6 new; nine prior
residual assertions updated — `seed-480 per 2
hundredth` now folds to its quotient
`seed-24000`, `seed-480 per -2 hundredth` to
`seed-24000`, `seed-480 per -2 half` to
`seed-480`, `seed-480 per 1,000 hundredth` and
`seed-480 per -1,000 hundredth` to `seed-48`,
and `seed-480 per -1,000 half` to `seed-0-96`,
the exact behavior this cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
