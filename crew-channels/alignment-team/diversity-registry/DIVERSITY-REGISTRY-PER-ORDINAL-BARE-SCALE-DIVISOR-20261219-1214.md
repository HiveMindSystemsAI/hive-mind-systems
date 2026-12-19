# Diversity registry per ordinal / bare-scale divisor — 2026-12-19 12:14 PST

Probe-demonstrated bypass of the 11:44 code, the
per-ordinal / bare-scale divisor residual named
at 11:44: `480 per half` divides, but
`480 per twenty-fourth`, `480 per hundred`,
`480 per minus twenty-fourth`, and
`480 per minus hundred` folded piecewise to
`480-per-24` / `480-per-hundred`. All 24 probe
gate trials were accepted against the 11:44
code: `seed-480 per twenty-fourth` /
`struct-480 per twenty-fourth` (and
`480 per hundred` = 4.8,
`480 per minus twenty-fourth` = -20,
`480 per minus hundred` = -4.8) duplicating
`seed-20` / `struct-20` (resp. 4.8, -20, -4.8),
a lane claimed twice as
`lane-480 per twenty-fourth`, a status key
`prism-480 per twenty-fourth` (or
`prism-480 per hundred`,
`prism-480 per minus twenty-fourth`,
`prism-480 per minus hundred`) never matching
member `prism-20` (resp. 4.8, -20, -4.8) so the
blocked member submitted, a falsified
`margin > 20` retuning as
`> 480 per twenty-fourth` (fingerprint
`margin>480per24`), an ordinal twin splitting
the tie streak, and `phoenix-20` plus its twin
taking two blind seats.

Fix: a number plus (parts) per plus an ordinal
phrase or a single bare scale word divides
exactly — `480 per twenty-fourth` = 20 (the
ordinal 24, never twenty fourths = 5;
`480 per twenty fourths` stays the fraction
quotient 96), `480 per hundred` =
`480 per hundredth` = 4.8, `480 per first` =
480, `480 per third` = 160,
`480 per thousandth` = 0.48,
`500 per millionth` = 0.0005,
`480 per minus thousand` = -0.48 — signed or
unsigned, with hyphen joining, a spelled or
percent numerator too
(`four hundred eighty per hundred` = 4.8,
`60% per hundred` = 0.006,
`60% per thousand` = 0.0006), chained per
(`480 per hundred per pair` = 2.4), and the
quotient flows through the numeric passes
(`480 per hundred percent` = 0.048). The
divisor is carried to the per-count pass as the
same sentinel exact value, stripped from caller
text first so it cannot be forged (a forged
sentinel stays piecewise `480-per-100-1`),
which keeps a literal `per 24` / `per 100`
piecewise while `per twenty-fourth` /
`per hundred` divide. A fraction divisor still
claims first (`480 per one twenty-fourth` =
11520). Honest behavior preserved: distinct
values (20 vs `480 per twenty-fifth`,
`margin > 20` vs `> -20` in the fingerprint)
stay distinct, and lookalikes stay piecewise —
a bare `per twenty-fourth` / `per hundred`
with no numerator, `per zeroth`,
`per twenty-fourthx` / `per hundredx`, plurals
(`per firsts`, `per hundreds`), a literal
`per 24` / `per 100`, a hyphen/count/scale/
denominator tail (`per first-rate`,
`per hundred dozen`, `per hundred thousand`,
`per twenty-fourth quarters`), a double sign,
a bare scale word alone (`hundred`), a
remainder after the divisor
(`480 per hundred and one` = `4-8-and-1`);
stored proposal/falsifier text is never
rewritten.

Residual, noted not claimed fixed: a
digit-ordinal divisor (`480 per 24th`,
`per minus 24th`), a compound bare-scale
divisor (`480 per hundred thousand`,
`per hundred and first`), a fraction remainder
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

Tests: 293 (287 prior + 6 new; prior residual
assertions updated — `seed-480 per
twenty-fourth` now folds to its quotient
`seed-20`, `seed-480 per hundred` to
`seed-4-8`, the signed forms likewise, and
`seed-500 per millionth` / `parts per
thousandth` now divide as the ordinal
1000000 / 1000, the exact behavior this cycle
fixes). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded,
Prism blocked (never-pay), Ray final judge.
