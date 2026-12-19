# Diversity registry per ordinal-coefficient denominator — 2026-12-19 15:44 PST

Probe-demonstrated bypass of the 15:14 code, the
ordinal-coefficient denominator residual named at
14:44/15:14: the digit form `480 per 2 hundredth`
divides and the ordinal scale form `480 per 2nd
hundred` divides, but `480 per 2nd hundredth` and
the spelled `480 per second hundredth` folded
piecewise to `480-per-2100`. All 24 gate trials
were accepted against the 15:14 code:
`seed-480 per 2nd hundredth` /
`struct-480 per 2nd hundredth` (and `480 per
second hundredth` = 24000, `480 per minus 2nd
hundredth` = -24000, `480 per -2nd hundredth` =
-24000) duplicating `seed-24000` /
`struct-24000` (resp. -24000), a lane claimed
twice as `lane-480 per 2nd hundredth`, a status
key `prism-480 per 2nd hundredth` (or
`prism-480 per minus 2nd hundredth`) never
matching member `prism-24000` (resp. -24000) so
the blocked member submitted, a falsified
`margin > 24000` retuning as `> 480 per 2nd
hundredth` (fingerprint `margin>480per2100`),
an ordinal-coefficient twin splitting the tie
streak, and `phoenix-24000` plus its twin
taking two blind seats. A sign was also dropped
entirely: `480 per -2nd hundredth`, `480 per
minus second hundredth`, and `480 per +2nd
hundredth` all folded to the same unsigned
`480-per-2100`, a wrong identity merging the
signed and unsigned spellings. (`480 per 2
hundredth` and `480 per two hundredths` already
divided on the base and were refused — not
residuals.)

Fix: a number plus (parts) per plus an ordinal
coefficient plus a denominator word divides
exactly — `480 per 2nd hundredth` = 24000, `480
per second hundredth` = 24000, `480 per minus
2nd hundredth` = -24000, `480 per -2nd
hundredth` = -24000, `480 per 2nd half` = 480 —
the coefficient a digit ordinal (plain, decimal,
thousands-grouped: `per 0.5th hundredth` =
96000, `per 1,000th hundredth` = 48, `per
1 000th hundredth` = 48) or a spelled ordinal
phrase (`per twenty-fourth hundredth` = 2000,
`per hundredth hundredth` = 480, `per third
quarters` = 640), the denominator compound
included (`per 2nd twenty-first` = 5040, `per
second twenty-firsts` = 5040), signed or
unsigned, with hyphen joining, a spelled or
percent numerator too (`four hundred eighty per
second hundredth` = 24000, `60% per 2nd
hundredth` = 30), chained per (`480 per 2nd
hundredth per pair` = 12000), and the quotient
flows through the numeric passes (`480 per 2nd
hundredth percent` = 240). The divisor is
carried to the per-count pass as the same
sentinel exact value, stripped from caller text
first so it cannot be forged (a forged sentinel
stays piecewise `480-per-1-50`), which keeps a
literal `per 0.02` piecewise while `per 2nd
hundredth` divides. Honest behavior preserved:
distinct values (24000 vs `480 per 3rd
hundredth`, `margin > 24000` vs `> -24000` in
the fingerprint) stay distinct, and lookalikes
stay piecewise — a bare `per 2nd hundredth`
with no numerator, `per 0th hundredth`, `per
zeroth hundredth`, a first/second lookalike
(`per 2nd first`, `per second second`), a
literal `per 0.02`, a hyphen/count/scale tail
(`per 2nd hundredth-rate`, `per 2nd hundredth
dozen`, `per 2nd hundredth thousand`), a
fraction/percent-sign tail (`per 2nd
hundredth/2`, `per 2nd hundredth%`), a double
sign, a malformed group (`per 1,00th
hundredth`), a fraction ordinal coefficient
(`per 1/2th hundredth`), a count phrase after
the denominator (`per 2nd half a dozen`), a
remainder after the divisor (`per 2nd hundredth
and one` = `24000-and-1`); stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a grouped
fraction coefficient (`480 per 1,000/2 hundred`),
a signed space-grouped plain divisor with no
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

Tests: 335 (329 prior + 6 new; three prior
residual assertions updated — `seed-480 per 2nd
hundredth` and `seed-480 per second hundredth`
now fold to their quotient `seed-24000`, and
`seed-480 per twenty-fourth quarters` to
`seed-80`, the exact behavior this cycle
fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
