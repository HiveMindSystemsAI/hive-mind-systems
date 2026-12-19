# Diversity registry per thousands-grouped coefficient — 2026-12-19 14:14 PST

Probe-demonstrated bypass of the 13:44 code, the
thousands-grouped coefficient residual named
at 13:14/13:44: `480 per 1000 hundred` divides,
but `480 per 1,000 hundred` and `480 per minus
1,000 hundred` folded piecewise to
`480-per-1000-hundred` /
`480-per-minus-1000-hundred`. All 18 gate trials
were accepted against the 13:44 code:
`seed-480 per 1,000 hundred` / `struct-480 per
1,000 hundred` (and `480 per minus 1,000
hundred` = -0.0048, `480 per -1,000 hundred` =
-0.0048) duplicating `seed-0.0048` /
`struct-0.0048` (resp. -0.0048), a lane claimed
twice as `lane-480 per 1,000 hundred`, a status
key `prism-480 per 1,000 hundred` (or
`prism-480 per minus 1,000 hundred`) never
matching member `prism-0.0048` (resp. -0.0048)
so the blocked member submitted, a falsified
`margin > 0.0048` retuning as `> 480 per 1,000
hundred` (fingerprint
`margin>480per1000hundred`), a
grouped-coefficient twin splitting the tie
streak, and `phoenix-0.0048` plus its twin
taking two blind seats. A sign symbol also
dropped the grouped coefficient entirely:
`480 per -1,000 hundred` claimed the bare scale
divisor 100 and folded to -4.8 (and `480 per
+1,000 hundred` to 4.8), a wrong duplicate, and
the space-grouped signed form claimed only its
head group: `480 per minus 1 000 hundred`
folded to `480-0`, a wrong identity. (`480 per
1000 hundred` already divided on the base and
was refused — not a residual.)

Fix: a number plus (parts) per plus a
thousands-grouped digit coefficient plus a
scale/count word divides exactly — `480 per
1,000 hundred` = 0.0048, `480 per 1,024
hundred` = 0.0046875, `480 per minus 1,000
hundred` = -0.0048, `480 per -1,000 hundred` =
-0.0048, `480 per 1,000 dozen` = 0.04 — the
same grouping the thousands pass folds
standalone (`1,000` = 1000): comma, underscore,
apostrophe, or space groups of three,
multi-group (`480 per 1,000,000 hundred` =
0.0000048, `480 per 1 000 000 hundred` =
0.0000048) and a decimal tail (`480 per
1,000.0 hundred` = 0.0048) included, scale
words composing by multiplying (`480 per 1,000
hundred thousand` = 0.0000048), signed or
unsigned, with hyphen joining, a spelled or
percent numerator too (`four hundred eighty
per 1,000 hundred` = 0.0048, `60% per 1,000
hundred` = 0.000006), chained per (`480 per
1,000 hundred per pair` = 0.0024, `480 per
1,000 hundred per 1,000 hundred` =
0.000000048), and the quotient flows through
the numeric passes (`480 per 1,000 hundred
percent` = 0.000048). The divisor is carried
to the per-count pass as the same sentinel
exact value, stripped from caller text first so
it cannot be forged (a forged sentinel stays
piecewise `480-per-100000-1`), which keeps a
literal `per 1,000` piecewise while `per 1,000
hundred` divides. A grouped coefficient after
a sign symbol is never dropped by a later
phrase branch (`per -1,000 hundredth`, `per
-1,000 half` stay piecewise, never a wrong
quotient), and a signed plain digit divisor
never claims only the head group of a
space-grouped coefficient (`per minus 1 000
hundred` is a -100000 divisor, never -1 plus a
remainder). Honest behavior preserved:
distinct values (0.0048 vs `480 per 2,000
hundred`, `margin > 0.0048` vs `> -0.0048` in
the fingerprint) stay distinct, and lookalikes
stay piecewise — a bare `per 1,000 hundred`
with no numerator, `per 0,000 hundred`,
malformed groups (`per 1,00 hundred`, `per
1,0000 hundred`, `per 10,00 hundred`),
plurals/denominators (`per 1,000 hundreds`,
`per 1,000 hundredth`), a literal `per 1,000`,
a hyphen/count tail (`per 1,000 hundred-rate`,
`per 1,000 hundred dozen`), a
fraction/percent-sign tail (`per 1,000
hundred/2`, `per 1,000 hundred%`), a double
sign, a standalone grouped coefficient (`1,000
hundred` alone), a remainder after the divisor
(`per 1,000 hundred and one` =
`0-0048-and-1`); stored proposal/falsifier
text is never rewritten.

Residual, noted not claimed fixed: a
digit-ordinal coefficient scale divisor (`480
per 2nd hundred`), a digit-coefficient
denominator divisor (`480 per 2 hundredth`), a
grouped fraction coefficient (`480 per 1,000/2
hundred`), a signed space-grouped plain divisor
with no scale/count word (`480 per minus
1 000`), a fraction remainder (`a dozen and a
half` — 12.5 or 18, no one exact reading), a
second count phrase as remainder (`four score
and seven dozen`, `four score and a dozen`,
`four score and 7 dozen`), a digit fraction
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

Tests: 317 (311 prior + 6 new; two prior
residual assertions removed — `seed-480 per
1,000 hundred` now folds to its quotient
`seed-0-0048`, the exact behavior this cycle
fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
