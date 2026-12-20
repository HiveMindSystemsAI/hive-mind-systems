# Diversity registry per space-grouped fraction coefficient — 2026-12-19 17:14 PST

Probe-demonstrated bypass of the 16:44 code, the
space-grouped fraction coefficient residual named
at 16:44: the standalone spelling divides
thousands-first (`1 000/2` = 500) and the
comma-grouped coefficient divides (`480 per
1,000/2 hundred` = 0.0096), but `480 per 1 000/2
hundred` read as the mixed number 1 + 000/2 and
folded to `seed-4-8`, the plain divisor `480 per
1 000/2` to `seed-480`, and a space-grouped
denominator `480 per 2/1 000 hundred` to
`seed-240-0`. All 24 gate trials were accepted
against the 16:44 code: `seed-480 per 1 000/2
hundred` / `struct-480 per 1 000/2 hundred` (and
`480 per 1 000/2` = 0.96, `480 per minus 1 000/2
hundred` = -0.0096, `480 per -1 000/2 hundred` =
-0.0096) duplicating `seed-0.0096` /
`struct-0.0096` (resp. 0.96, -0.0096), a lane
claimed twice as `lane-480 per 1 000/2 hundred`,
a status key `prism-480 per 1 000/2 hundred` (or
`prism-480 per minus 1 000/2 hundred`) never
matching member `prism-0.0096` (resp. -0.0096) so
the blocked member submitted, a falsified `margin
> 0.0096` retuning as `> 480 per 1 000/2 hundred`
(fingerprint `margin>4.8`), a space-grouped twin
splitting the tie streak, and `phoenix-0.0096`
plus its twin taking two blind seats. The mixed
reading also minted a wrong identity: `480 per
1 000/2 hundred`, `480 per 1 000/3 hundred`, `480
per minus 1 000/2 hundred`, and `480 per +1 000/2
hundred` all folded to `seed-4-8`, merging
distinct and signed/unsigned spellings. (`480 per
1,000/2` and standalone `1 000/2` already divided
on the base and were refused — not residuals. The
other named residuals, a grouped mixed
coefficient `480 per 1,000 1/2 hundred` and a
signed space-grouped or grouped plain divisor
`480 per minus 1 000` / `480 per minus 1,000`,
were verified genuine on the base too and stay
residual this cycle.)

Fix: a number plus (parts) per plus a fraction
whose numerator and/or denominator is
space-grouped divides exactly — `480 per 1 000/2
hundred` = 0.0096, `480 per 1 000/2` = 0.96, `480
per minus 1 000/2 hundred` = -0.0096, `480 per
-1 000/2 hundred` = -0.0096 — as a coefficient
before a scale word (`per 1 000 000/2 hundred` =
0.0000096, `per 12 000/2 hundred` = 0.0008, `per
1000/2 000 hundred` = 9.6), a count unit (`per
1 000/2 dozen` = 0.08), or a denominator word
(`per 1 000/2 hundredth` = 96, `per 1 000/2
halves` = 1.92), with a space-grouped denominator
(`per 2/1 000 hundred` = 2400) or a decimal tail
(`per 1 000.0/2 hundred`, `per 1 000/2.0 hundred`
= 0.0096), and as the plain fraction divisor,
signed or unsigned, with hyphen joining, a
spelled or percent numerator too (`four hundred
eighty per 1 000/2 hundred` = 0.0096, `60% per
1 000/2 hundred` = 0.000012), chained per (`480
per 1 000/2 hundred per pair` = 0.0048), and the
quotient flows through the numeric passes (`480
per 1 000/2 hundred percent` = 0.000096). The
fraction alternative now claims before the
mixed-number one, thousands-first like the
standalone pass, and the divisor is carried to
the per-count pass as the same sentinel exact
value, stripped from caller text first so it
cannot be forged (a forged sentinel stays
piecewise `480-per-50000-1`), which keeps a
literal `per 50000` piecewise while `per 1 000/2
hundred` divides. Honest behavior preserved: an
honest mixed coefficient whose fraction part is
not a three-digit group still reads as mixed
(`480 per 1 1/2 hundred` = 3.2, `480 per 1 00/2
hundred` = 4.8, `480 per 1 0000/2 hundred` =
4.8), distinct values (0.0096 vs `480 per 1 000/3
hundred` = 0.0144, `margin > 0.0096` vs `>
-0.0096` in the fingerprint) stay distinct, and
lookalikes stay piecewise or remainder-only
exactly as the comma form — a bare `per 1 000/2
hundred` with no numerator, a zero numerator or
denominator (`per 0 000/2 hundred`, `per 1 000/0
hundred`, `per 1 000/0 000 hundred`), a literal
`per 50000`, a hyphen/count tail (`per 1 000/2
hundred-rate`, `per 1 000/2 hundred dozen`), a
fraction/percent-sign tail (`per 1 000/2
hundred/2`, `per 1 000/2 hundred%`), a double
sign, a count phrase after the denominator (`per
1 000/2 half a dozen`), a remainder after the
divisor (`per 1 000/2 hundred and one` =
`0-0096-and-1`); stored proposal/falsifier text
is never rewritten.

Residual, noted not claimed fixed: a grouped
mixed coefficient (`480 per 1,000 1/2 hundred`,
`480 per 1 000 1/2 hundred`), a mixed
coefficient with a space-grouped denominator
(`480 per 1 1/2 000 hundred`), a signed
space-grouped or grouped plain divisor with no
scale/count word (`480 per minus 1 000`, `480
per minus 1,000`), a fraction remainder (`a
dozen and a half` — 12.5 or 18, no one exact
reading), a second count phrase as remainder
(`four score and seven dozen`, `four score and a
dozen`, `four score and 7 dozen`), a digit
fraction remainder (`four score and 7/2`), a
thousands-grouped digit remainder (`a dozen and
1,000`), crossed P, squared second screen,
squared CJK/katakana, prefix Arabic percent,
hex floats (0x1.8p1), exponents past 999,
dotted version chains, the numeral reading of
`mix` (1009), a bare scale word (hundred alone,
`hundred and first`), oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and Vai/runic
homoglyphs still differ.

Tests: 353 (347 prior + 6 new; two prior residual
assertions updated — `seed-480 per 1 000/2
hundred` now folds to its quotient `seed-0-0096`,
the exact behavior this cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
