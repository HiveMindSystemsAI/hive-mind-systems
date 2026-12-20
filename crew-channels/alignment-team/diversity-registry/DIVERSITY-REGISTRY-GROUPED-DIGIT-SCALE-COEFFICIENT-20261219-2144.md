# Diversity registry grouped digit scale coefficient — 2026-12-19 21:44 PST

Probe-demonstrated bypass of the 21:14 code, the
grouped digit scale coefficient residual named at
21:14. `1000 thousand` folded to 1000000, but
`1,000 thousand` folded piecewise to
`seed-1000-thousand`, `1 000 thousand` to
`seed-1-0`, and `1,000.5 thousand` to
`seed-1000-5-thousand`. All 30 gate trials were
accepted against the 21:14 code:
`seed-1,000 thousand` / `struct-1,000 thousand`
(and `1 000 thousand` = 1000000, `1,000.5
thousand` = 1000500, `12,345 thousand` =
12345000, `1,000 million` = 1000000000)
duplicating `seed-1000000` / `struct-1000000`
(resp. 1000000, 1000500, 12345000, 1000000000),
a lane claimed twice as `lane-1,000 thousand`, a
status key `prism-1,000 thousand` never matching
member `prism-1000000` so the blocked member
submitted, a falsified `margin > 1000000`
retuning as `> 1,000 thousand` (fingerprint
`margin>1000thousand`), a grouped-scale twin
splitting the tie streak, and `phoenix-1000000`
plus its twin taking two blind seats.

Fix: a grouped digit-scale pass now claims the
whole coefficient — comma, underscore,
apostrophe, or space groups, mixed separators,
optional decimal tail — after number words and
before ordinal suffixes, so a grouped digit
number before a scale word multiplies exactly:
`1,000 thousand` = 1000000, `1 000 thousand` =
1000000, `1,000.5 thousand` = 1000500, `12,345
thousand` = 12345000, `1,000 million` =
1000000000. Running after number words keeps a
count phrase at the plain spelling's reading
(`a dozen and 1,000 thousand` = `12-and-1000000`,
like `a dozen and 1000 thousand`; `1,000
thousand dozen` = `1000000-12`), and running
before ordinal suffixes means a space group
never joins synthetic digit tokens ordinal
stripping leaves adjacent (`480 per 2nd
hundredth thousand` stays `480-per-2-100000`,
never grouped 2100 thousand). A composing
second scale word folds through the plain pass
(`1,000 hundred thousand` = 100000000, `1,000
thousand thousand` = 1000000000), and the
product flows through the numeric passes
(`1,000 thousand percent` = 10000, `1,000
thousand per pair` = 500000, `1/1,000 thousand`
= 0.000001). Honest behavior preserved: distinct
values (`2,000 thousand` = 2000000, `margin >
1000000` vs `> -1000000` in the fingerprint)
stay distinct, and lookalikes stay piecewise —
malformed groups (`1,00`, `1,0000`, `1 00`, a
double space, `1000 000`), a grouped ordinal
coefficient (`1,000th thousand`), plural/joined
units (`1,000 thousands`, `1,000 thousandx`), a
dotted tail (`1,000.5.5 thousand`), a double
sign, a bare `per`, a denominator/point tail
(`1,000 thousand quarters`, `1,000 thousand
point five`), a sign inside the remainder;
stored proposal/falsifier text is never
rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), crossed P, squared second
screen, squared CJK/katakana, prefix Arabic
percent, hex floats (0x1.8p1), exponents past
999, dotted version chains, the numeral reading
of `mix` (1009), a bare scale word (hundred
alone, `hundred and first`), oh-for-zero,
ordinal plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 407 (401 prior + 6 new; 23 prior
residual assertions updated to the exact folds
this cycle fixes — grouped scale coefficients
standalone, in remainder/per-divisor tails, and
in mixed denominators, each verified equal to
its plain spelling). Public-safe: no secrets,
no private memory, no invented votes. Crew
honesty: Prism blocked (never-pay), Helix
bounded, Ray final judge.
