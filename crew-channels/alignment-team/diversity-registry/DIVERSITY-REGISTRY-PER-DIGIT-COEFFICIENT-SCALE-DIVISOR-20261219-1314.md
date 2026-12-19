# Diversity registry per digit-coefficient scale divisor — 2026-12-19 13:14 PST

Probe-demonstrated bypass of the 12:44 code, the
digit-coefficient scale divisor residual named
at 12:44: `480 per two hundred` divides, but
`480 per 2 hundred` and `480 per minus 2
thousand` folded piecewise to `480-per-200` /
`480-per-minus-2000`. All 12 gate trials were
accepted against the 12:44 code: `seed-480 per
2 hundred` / `struct-480 per 2 hundred` (and
`480 per minus 2 thousand` = -0.24) duplicating
`seed-2.4` / `struct-2.4` (resp. -0.24), a lane
claimed twice as `lane-480 per 2 hundred`, a
status key `prism-480 per 2 hundred` (or
`prism-480 per minus 2 thousand`) never
matching member `prism-2.4` (resp. -0.24) so
the blocked member submitted, a falsified
`margin > 2.4` retuning as `> 480 per 2
hundred` (fingerprint `margin>480per200`), a
digit-coefficient twin splitting the tie
streak, and `phoenix-2.4` plus its twin taking
two blind seats. A sign symbol also dropped the
coefficient entirely: `480 per -2 hundred`
claimed the bare scale divisor 100 and folded
to 4.8, a wrong duplicate. (`480 per two
hundred` already divided on the base and was
refused — not a residual.)

Fix: a number plus (parts) per plus a digit
coefficient plus a scale word divides exactly
— `480 per 2 hundred` = 2.4, `480 per 2
thousand` = 0.24, `480 per minus 2 thousand`
= -0.24, `480 per -2 hundred` = -2.4 — the
coefficient plain, decimal, a fraction, or
mixed (`480 per 1.5 hundred` = 3.2, `480 per
1/2 hundred` = 9.6, `480 per 1 1/2 hundred` =
3.2), scale words composing by multiplying
(`480 per 2 hundred thousand` = 0.0024, `480
per 2 thousand hundred` = 0.0024, `480 per 2
hundred hundred` = 0.024), signed or unsigned,
with hyphen joining, a spelled or percent
numerator too (`four hundred eighty per 2
hundred` = 2.4, `60% per 2 hundred` = 0.003),
chained per (`480 per 2 hundred per pair` =
1.2, `480 per 2 hundred per 2 hundred` =
0.012), and the quotient flows through the
numeric passes (`480 per 2 hundred percent` =
0.024). The divisor is carried to the per-count
pass as the same sentinel exact value, stripped
from caller text first so it cannot be forged
(a forged sentinel stays piecewise
`480-per-200-1`), which keeps a literal
`per 200` piecewise while `per 2 hundred`
divides. A coefficient after a sign symbol is
never dropped by a later phrase branch
(`per -2 hundredth`, `per -2 half`, `per -0
dozen` stay piecewise, never a wrong
quotient). Honest behavior preserved: distinct
values (2.4 vs `480 per 3 hundred`, `margin >
2.4` vs `> -2.4` in the fingerprint) stay
distinct, and lookalikes stay piecewise — a
bare `per 2 hundred` with no numerator,
`per 0 hundred`, `per 1/0 hundred`, plurals
(`per 2 hundreds`), a denominator lookalike
(`per 2 hundredth`), a literal `per 200`, a
hyphen/count tail (`per 2 hundred-rate`,
`per 2 hundred dozen`), a fraction/percent-sign
tail (`per 2 hundred/2`, `per 2 hundred%`), a
thousands-grouped coefficient (`per 1,000
hundred`), a digit-ordinal coefficient
(`per 2nd hundred`), a double sign, a remainder
after the divisor (`per 2 hundred and one` =
`2-4-and-1`); stored proposal/falsifier text is
never rewritten.

Residual, noted not claimed fixed: a
thousands-grouped digit ordinal (`480 per
1,000th`), a digit-ordinal coefficient scale
divisor (`480 per 2nd hundred`), a
digit-coefficient denominator divisor (`480
per 2 hundredth`), a fraction remainder
(`a dozen and a half` — 12.5 or 18, no one
exact reading), a second count phrase as
remainder (`four score and seven dozen`,
`four score and a dozen`, `four score and
7 dozen`), a digit fraction remainder
(`four score and 7/2`), a thousands-grouped
digit remainder (`a dozen and 1,000`), crossed
P, squared second screen, squared
CJK/katakana, prefix Arabic percent, hex
floats (0x1.8p1), exponents past 999, dotted
version chains, the numeral reading of `mix`
(1009), a bare scale word (hundred alone,
`hundred and first`), oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 305 (299 prior + 6 new; one prior
residual assertion updated — `seed-480 per 2
hundred` now folds to its quotient `seed-2-4`,
replaced in the lookalike list by the plural
`seed-480 per 2 hundreds`, the exact behavior
this cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
