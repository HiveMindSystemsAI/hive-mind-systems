# Diversity registry per decimal fraction coefficient — 2026-12-19 16:44 PST

Probe-demonstrated bypass of the 16:14 code, the
decimal fraction coefficient residual named at
16:14: the plain decimal fraction divisor
`480 per 1000.0/2` divides (= 0.96) and the
grouped integer coefficient `480 per 1,000/2
hundred` divides (= 0.0096), but `480 per
1000.0/2 hundred` and `480 per 1,000.0/2
hundred` folded piecewise to `480-per-5` and
the grouped-decimal plain divisor `480 per
1,000.0/2` to `480-per-500`. All 24 gate trials
were accepted against the 16:14 code:
`seed-480 per 1000.0/2 hundred` /
`struct-480 per 1000.0/2 hundred` (and
`480 per 1,000.0/2` = 0.96, `480 per minus
1000.0/2 hundred` = -0.0096, `480 per
-1000.0/2 hundred` = -0.0096) duplicating
`seed-0.0096` / `struct-0.0096` (resp. 0.96,
-0.0096), a lane claimed twice as
`lane-480 per 1000.0/2 hundred`, a status key
`prism-480 per 1000.0/2 hundred` (or
`prism-480 per minus 1000.0/2 hundred`) never
matching member `prism-0.0096` (resp. -0.0096)
so the blocked member submitted, a falsified
`margin > 0.0096` retuning as `> 480 per
1000.0/2 hundred` (fingerprint
`margin>480per5`), a decimal-fraction twin
splitting the tie streak, and `phoenix-0.0096`
plus its twin taking two blind seats. A sign
symbol also minted a wrong identity: `480 per
-1000.0/2 hundred` and `480 per +1000.0/2
hundred` both folded to `seed-4-8`, merging
the signed and unsigned spellings.
(`480 per 1000.0/2` and `480 per 1,000/2`
already divided on the base and were refused
— not residuals. The other named residuals, a
space-grouped fraction coefficient `480 per
1 000/2 hundred`, a grouped mixed coefficient
`480 per 1,000 1/2 hundred`, and a signed
space-grouped plain divisor `480 per minus
1 000`, were verified genuine on the base too
and stay residual this cycle.)

Fix: a number plus (parts) per plus a fraction
whose numerator and/or denominator is decimal,
grouped-decimal with a comma, underscore, or
apostrophe, or leading-dot divides exactly —
`480 per 1000.0/2 hundred` = 0.0096, `480 per
1,000.0/2 hundred` = 0.0096, `480 per
1000/2.0 hundred` = 0.0096, `480 per 1,000.0/2`
= 0.96, `480 per minus 1000.0/2 hundred` =
-0.0096, `480 per -1000.0/2 hundred` =
-0.0096 — as a coefficient before a scale
word (`per 1000.0/2000.0 hundred` = 9.6,
`per 1.0/1000.0 hundred` = 4800, `per
1.5/2 hundred` = 6.4, `per .5/0.001 hundred`
= 0.0096), a count unit (`per 1000.0/2 dozen`
= 0.08), or a denominator word (`per
1000.0/2 hundredth` = 96, `per 1000.0/2
halves` = 1.92), and as the plain fraction
divisor, signed or unsigned, with hyphen
joining, a spelled or percent numerator too
(`four hundred eighty per 1000.0/2 hundred`
= 0.0096, `60% per 1000.0/2 hundred` =
0.000012), chained per (`480 per 1000.0/2
hundred per pair` = 0.0048), and the quotient
flows through the numeric passes (`480 per
1000.0/2 hundred percent` = 0.000096). The
divisor is carried to the per-count pass as
the same sentinel exact value, stripped from
caller text first so it cannot be forged (a
forged sentinel stays piecewise
`480-per-50000-1`), which keeps a literal
`per 50000` piecewise while `per 1000.0/2
hundred` divides. Honest behavior preserved:
distinct values (0.0096 vs `480 per 1000.0/3
hundred` = 0.0144, `margin > 0.0096` vs
`> -0.0096` in the fingerprint) stay distinct,
and lookalikes stay piecewise or
remainder-only exactly as the integer form —
a bare `per 1000.0/2 hundred` with no
numerator, a zero numerator or denominator
(`per 0.0/2 hundred`, `per 1000.0/0 hundred`,
`per 1000.0/0.0 hundred`), a malformed group
(`per 1,00.0/2 hundred`, `per 1,0000.0/2
hundred`), a trailing dot (`per 1000./2
hundred`), a literal `per 50000`, a
hyphen/count tail (`per 1000.0/2
hundred-rate`, `per 1000.0/2 hundred dozen`),
a fraction/percent-sign tail (`per 1000.0/2
hundred/2`, `per 1000.0/2 hundred%`), a double
sign, a count phrase after the denominator
(`per 1000.0/2 half a dozen`), a remainder
after the divisor (`per 1000.0/2 hundred and
one` = `0-0096-and-1`); stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a
space-grouped fraction coefficient (`480 per
1 000/2 hundred` — the mixed-number reading
claims it first, folding to `seed-4-8`), a
grouped mixed coefficient (`480 per 1,000 1/2
hundred`), a signed space-grouped or grouped
plain divisor with no scale/count word (`480
per minus 1 000`, `480 per minus 1,000`), a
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

Tests: 347 (341 prior + 6 new; one prior
residual assertion updated — `seed-480 per
1,000.0/2 hundred` now folds to its quotient
`seed-0-0096`, the exact behavior this cycle
fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
