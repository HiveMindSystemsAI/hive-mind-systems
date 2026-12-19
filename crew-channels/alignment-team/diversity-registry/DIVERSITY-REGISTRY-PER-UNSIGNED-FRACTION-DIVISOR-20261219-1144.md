# Diversity registry per unsigned fraction divisor — 2026-12-19 11:44 PST

Probe-demonstrated bypass of the 11:14 code, the
per unsigned fraction divisor residual named at
11:14: `480 per minus half` divides, but
`480 per half`, `480 per 1/2`, and `480 per
one twenty-fourth` folded piecewise to
`480-per-0-5` (resp. `480-per-0-04166...`). All 18
probe gate trials were accepted against the 11:14
code: `seed-480 per half`/`struct-480 per half`
(and `480 per 1/2` = 960, `480 per one
twenty-fourth` = 11520) duplicating
`seed-960`/`struct-960` (resp. 960, 11520), a
lane claimed twice as `lane-480 per half`, a
status key `prism-480 per half` (or
`prism-480 per 1/2`, `prism-480 per one
twenty-fourth`) never matching member `prism-960`
(resp. 960, 11520) so the blocked member
submitted, a falsified `margin > 960` retuning as
`> 480 per half` (fingerprint
`margin>480per0.5`), an unsigned-fraction twin
splitting the tie streak, and `phoenix-960` plus
its twin taking two blind seats.

Fix: a number plus (parts) per plus an unsigned
fraction divisor divides exactly — `480 per half`
= `480 per 1/2` = 960, `480 per quarter` = 1920,
`480 per one twenty-fourth` = `480 per 1/24` =
11520, `480 per twenty hundredths` = 2400, `480
per three quarters` = 640, `480 per a third` =
1440, `480 per 1 1/2` = 320 — a spelled fraction
phrase (bare half/quarter, a/an plus a
denominator, a cardinal numerator plus a
denominator) or a digit fraction / mixed number,
with hyphen joining, a spelled or percent
numerator too (`four hundred eighty per half` =
960, `60% per half` = 1.2), chained per (`480 per
half per pair` = 480), and the quotient flows
through the numeric passes (`480 per half
percent` = 9.6). The divisor is carried to the
per-count pass as the same sentinel exact value,
now unsigned as well as signed, stripped from
caller text first so it cannot be forged (a
forged sentinel stays piecewise `480-per-1-2`),
which keeps a literal decimal `per 0.5`
piecewise while `per half` / `per 1/2` divide. A
count-phrase divisor (`480 per half a dozen`
= 80) still claims first, and an ordinal phrase
is never read as a fraction (`480 per
twenty-fourth` stays piecewise `480-per-24`, the
ordinal 24, never twenty fourths = 5). Honest
behavior preserved: distinct values (960 vs
`481 per half`, `margin > 960` vs `> 480 per
quarter`) stay distinct, and lookalikes stay
piecewise — a bare `per half` with no numerator
(`per-0-5`), `per zero` / `per 0/2` / `per 1/0`,
`per halfx`, a slash chain (`per 1/2/3`), a
literal decimal divisor (`per 0.5`), a remainder
after the divisor (`480 per half and one` =
`960-and-1`); stored proposal/falsifier text is
never rewritten.
Residual, noted not claimed fixed: per plus a
signed or unsigned ordinal divisor (`480 per
minus twenty-fourth`, `480 per twenty-fourth`),
per plus a signed or unsigned bare scale word
(`480 per minus hundred`, `480 per hundred`), a
fraction remainder (`a dozen and a half` — 12.5
or 18, no one exact reading), a second count
phrase as remainder (`four score and seven
dozen`, `four score and a dozen`, `four score
and 7 dozen`), a digit fraction remainder
(`four score and 7/2`), a thousands-grouped
digit remainder (`a dozen and 1,000`), crossed
P, squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale
word (hundred alone, `hundred and first`),
oh-for-zero, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still differ.

Tests: 287 (281 prior + 6 new; three prior
residual assertions updated — `seed-480 per
half` now folds to its quotient `seed-960` (two
places) and `seed-480 per twenty hundredths` to
`seed-2400` instead of staying piecewise, the
exact behavior this cycle fixes). Public-safe:
no secrets, no private memory, no invented crew
votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
