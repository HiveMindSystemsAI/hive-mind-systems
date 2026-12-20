# Diversity registry per grouped mixed coefficient — 2026-12-19 17:44 PST

Probe-demonstrated bypass of the 17:14 code, the
grouped mixed coefficient residual named at
17:14: the standalone spelling folds (`1,000
1/2` = `1 000 1/2` = 1000.5) and a plain mixed
coefficient divides (`480 per 1 1/2 hundred` =
3.2), but `2001 per 1,000 1/2 thousand` and
`2001 per 1 000 1/2 thousand` folded piecewise
to `seed-2001-per-1000-0005`, the plain divisor
`2001 per 1,000 1/2` to `seed-2001-per-1000-5`,
and `480 per 1,000 1/2 hundred` to
`seed-480-per-1000-005`. All 30 gate trials
were accepted against the 17:14 code:
`seed-2001 per 1,000 1/2 thousand` /
`struct-2001 per 1,000 1/2 thousand` (and
`2001 per 1 000 1/2 thousand` = 0.002, `2001
per 1,000 1/2` = 2, `2001 per minus 1,000 1/2
thousand` = -0.002, `2001 per -1,000 1/2
thousand` = -0.002) duplicating `seed-0.002` /
`struct-0.002` (resp. 2, -0.002), a lane
claimed twice as `lane-2001 per 1,000 1/2
thousand`, a status key `prism-2001 per 1,000
1/2 thousand` (or `prism-2001 per minus 1,000
1/2 thousand`) never matching member
`prism-0.002` (resp. -0.002) so the blocked
member submitted, a falsified `margin > 0.002`
retuning as `> 2001 per 1,000 1/2 thousand`
(fingerprint `margin>2001per1000.0005`), a
grouped-mixed twin splitting the tie streak,
and `phoenix-0.002` plus its twin taking two
blind seats. A sign also minted a wrong
identity: `2001 per -1,000 1/2 thousand` and
`2001 per +1,000 1/2 thousand` both folded to
`seed-2-001`, `2001 per minus 1 000 1/2
thousand` to `seed-2001-0-0005`, and `2001 per
minus 1 000 1/2` claimed the head group alone
as a signed plain divisor (`seed-2001-0-5`).
(The other named residuals, a mixed
coefficient with a space-grouped denominator
`480 per 1 1/2 000 hundred` and a signed
space-grouped or grouped plain divisor `480
per minus 1 000` / `480 per minus 1,000`, were
verified genuine on the base too and stay
residual this cycle.)

Fix: a number plus (parts) per plus a mixed
coefficient whose whole part is
thousands-grouped divides exactly — `2001 per
1,000 1/2 thousand` = 0.002, `2001 per 1 000
1/2 thousand` = 0.002, `2001 per 1,000 1/2` =
2, `2001 per minus 1,000 1/2 thousand` =
-0.002, `2001 per -1,000 1/2 thousand` =
-0.002 — with comma, space, underscore, or
apostrophe grouping (`per 1_000 1/2 thousand`,
`per 1'000 1/2 thousand`, `per 1,000,000 1/2
thousand`, `per 1 000 000 1/2 thousand`), as a
coefficient before a scale word, a count unit
(`per 1,000 1/2 score` = 0.1, `per 1,000 1/2
pair` = 1), or a denominator word (`per 1,000
1/2 hundredth` = 200, `per 1,000 1/2 halves` =
4), and as the plain mixed divisor, signed or
unsigned, with a spelled numerator too (`two
thousand one per 1,000 1/2 thousand` = 0.002),
chained per (`2001 per 1,000 1/2 thousand per
pair` = 0.001), and the quotient flows through
the numeric passes (`2001 per 1,000 1/2
thousand percent` = 0.00002). The mixed
alternative's whole part now accepts the same
thousands grouping the plain and fraction
alternatives already did, in both the
coefficient and plain-divisor digit patterns,
and the divisor is carried to the per-count
pass as the same sentinel exact value, stripped
from caller text first so it cannot be forged
(a forged sentinel stays piecewise
`2001-per-1000500-1`), which keeps a literal
`per 1000500` piecewise while `per 1,000 1/2
thousand` divides; the signed plain branch no
longer claims the head group of a space-grouped
mixed form. Honest behavior preserved: an
honest plain mixed coefficient still reads as
mixed (`480 per 1 1/2 hundred` = 3.2), distinct
values (0.002 vs `2001 per 1,000 1/3 thousand`,
`margin > 0.002` vs `> -0.002` in the
fingerprint) stay distinct, and lookalikes stay
piecewise or remainder-only exactly as the
plain mixed form — a bare `per 1,000 1/2
thousand` with no numerator, a zero denominator
(`per 1,000 1/0 thousand`), a malformed group
(`per 1,00 1/2 thousand`, `per 1 00 1/2
thousand`, `per 1,0000 1/2 thousand`), a
decimal whole part (`per 1,000.0 1/2 thousand`,
not a mixed number), a hyphen-joined mixed form
(`per 1,000-1/2 thousand`, subtraction-shaped),
a plural/hyphen/count tail (`per 1,000 1/2
thousands`, `per 1,000 1/2 thousand-rate`, `per
1,000 1/2 thousand dozen`), a fraction/percent-
sign tail (`per 1,000 1/2 thousand/2`, `per
1,000 1/2 thousand%`), a double sign, a signed
lookalike tail (`per -1 000 1/2 thousand-rate`
stays piecewise, never a head-group quotient),
a remainder after the divisor (`per 1,000 1/2
thousand and one` = `0-002-and-1`); stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a mixed
coefficient with a space-grouped denominator
(`480 per 1 1/2 000 hundred`) or a grouped
denominator (`2001 per 1,000 1/2,000`), a
signed space-grouped or grouped plain divisor
with no scale/count word (`480 per minus
1 000`, `480 per minus 1,000`), a fraction
remainder (`a dozen and a half` — 12.5 or 18,
no one exact reading), a second count phrase
as remainder (`four score and seven dozen`,
`four score and a dozen`, `four score and 7
dozen`), a digit fraction remainder (`four
score and 7/2`), a thousands-grouped digit
remainder (`a dozen and 1,000`), crossed P,
squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale
word (hundred alone, `hundred and first`),
oh-for-zero, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still
differ.

Tests: 359 (353 prior + 6 new; three prior
residual assertions updated — `seed-480 per
1,000 1/2 hundred` and `seed-480 per 1 000 1/2
hundred` now fold to their quotient
`seed-0-0047976011994002995`, the exact
behavior this cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
