# Diversity registry per ordinal-coefficient scale/count — 2026-12-19 14:44 PST

Probe-demonstrated bypass of the 14:14 code, the
digit-ordinal coefficient scale residual named
at 13:14/13:44/14:14: `480 per 2 hundred`
divides, but `480 per 2nd hundred` and the
spelled `480 per second hundred` folded
piecewise to `480-per-200`. All 24 gate trials
were accepted against the 14:14 code:
`seed-480 per 2nd hundred` / `struct-480 per
2nd hundred` (and `480 per second hundred` =
2.4, `480 per minus 2nd hundred` = -2.4,
`480 per -2nd hundred` = -2.4) duplicating
`seed-2.4` / `struct-2.4` (resp. -2.4), a lane
claimed twice as `lane-480 per 2nd hundred`, a
status key `prism-480 per 2nd hundred` (or
`prism-480 per minus 2nd hundred`) never
matching member `prism-2.4` (resp. -2.4) so
the blocked member submitted, a falsified
`margin > 2.4` retuning as `> 480 per 2nd
hundred` (fingerprint `margin>480per200`), an
ordinal-coefficient twin splitting the tie
streak, and `phoenix-2.4` plus its twin taking
two blind seats. A sign was also dropped
entirely: `480 per -2nd hundred`, `480 per
minus second hundred`, and `480 per +2nd
hundred` all folded to the same unsigned
`480-per-200`, a wrong identity merging the
signed and unsigned spellings. (`480 per 2
hundred` already divided on the base and was
refused — not a residual.)

Fix: a number plus (parts) per plus an ordinal
coefficient plus a scale/count word divides
exactly — `480 per 2nd hundred` = 2.4, `480
per second hundred` = 2.4, `480 per minus 2nd
hundred` = -2.4, `480 per -2nd hundred` =
-2.4, `480 per 2nd dozen` = 20 — the
coefficient a digit ordinal (plain, decimal,
or thousands-grouped, any suffix fail-closed:
`per 0.5th hundred` = 9.6, `per 1,000th
hundred` = 0.0048, `per 2st hundred` = 2.4) or
a spelled ordinal phrase (`per twenty-fourth
hundred` = 0.2, `per hundredth hundred` =
0.048, `per one hundred and first hundred`),
scale words composing by multiplying (`480
per 2nd hundred thousand` = 0.0024, `480 per
2nd thousand hundred` = 0.0024) or a count
unit (`per 2nd pair`, `per second dozen`, `per
2nd century`), signed or unsigned, with hyphen
joining, a spelled or percent numerator too
(`four hundred eighty per 2nd hundred` = 2.4,
`60% per 2nd hundred` = 0.003), chained per
(`480 per 2nd hundred per pair` = 1.2), and
the quotient flows through the numeric passes
(`480 per 2nd hundred percent` = 0.024). The
divisor is carried to the per-count pass as
the same sentinel exact value, stripped from
caller text first so it cannot be forged (a
forged sentinel stays piecewise
`480-per-200-1`), which keeps a literal `per
200` piecewise while `per 2nd hundred`
divides. Honest behavior preserved: distinct
values (2.4 vs `480 per 3rd hundred`, `margin
> 2.4` vs `> -2.4` in the fingerprint) stay
distinct, and lookalikes stay piecewise — a
bare `per 2nd hundred` with no numerator, `per
0th hundred`, `per zeroth hundred`,
plurals/denominators (`per 2nd hundreds`, `per
2nd hundredth`, `per second hundredth`), a
literal `per 200`, a hyphen/count tail (`per
2nd hundred-rate`, `per 2nd hundred dozen`), a
fraction/percent-sign tail (`per 2nd
hundred/2`, `per 2nd hundred%`), a double
sign, a fraction ordinal coefficient (`per
1/2th hundred`), a bare scale chain (`per
hundred hundred`), a remainder after the
divisor (`per 2nd hundred and one` =
`2-4-and-1`); stored proposal/falsifier text
is never rewritten.

Residual, noted not claimed fixed: a
digit-coefficient denominator divisor (`480
per 2 hundredth`), a grouped fraction
coefficient (`480 per 1,000/2 hundred`), a
signed space-grouped plain divisor with no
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

Tests: 323 (317 prior + 6 new; six prior
residual assertions updated — `seed-480 per
2nd hundred` now folds to its quotient
`seed-2-4`, and `seed-480 per 24th dozen` /
`24th thousand` / `1,000th dozen` / `1,000th
thousand` to theirs, the exact behavior this
cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
