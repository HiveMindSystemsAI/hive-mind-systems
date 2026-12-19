# Diversity registry per signed fraction divisor — 2026-12-19 11:14 PST

Probe-demonstrated bypass of the 10:44 code, the
per signed fraction divisor residual named at
10:44: `480 per minus twenty-four` divides, but
`480 per minus half`, `480 per -1/2`, and `480 per
minus one twenty-fourth` folded piecewise to
`480-per-0-5` (resp. `480-per-0-04166...`). All 18
probe gate trials were accepted against the 10:44
code: `seed-480 per minus half`/`struct-480 per
minus half` (and `480 per -1/2` = -960, `480 per
minus one twenty-fourth` = -11520) duplicating
`seed--960`/`struct--960` (resp. -960, -11520), a
lane claimed twice as `lane-480 per minus half`, a
status key `prism-480 per minus half` (or
`prism-480 per -1/2`, `prism-480 per minus one
twenty-fourth`) never matching member `prism--960`
(resp. -960, -11520) so the blocked member
submitted, a falsified `margin > -960` retuning as
`> 480 per minus half` (fingerprint
`margin>480per0.5`), a signed-fraction twin
splitting the tie streak, and `phoenix--960` plus
its twin taking two blind seats.

Fix: a number plus (parts) per plus a signed
fraction divisor divides exactly — `480 per minus
half` = `480 per -1/2` = `480 per negative half` =
-960, `480 per plus half` = 960, `480 per minus
one twenty-fourth` = `480 per -1/24` = -11520,
`480 per minus twenty hundredths` = -2400, `480
per minus three quarters` = -640, `480 per minus
a third` = -1440, `480 per minus 1 1/2` = -320 —
sign word (negative/minus/plus) or sign symbol
(-/+/unicode minus, spaced or hyphen-joined)
before a spelled fraction phrase (bare
half/quarter, a/an plus a denominator, a cardinal
numerator plus a denominator) or a digit fraction
/ mixed number, with hyphen joining, a spelled or
percent numerator too (`four hundred eighty per
minus half` = -960, `60% per minus half` = -1.2),
chained per (`480 per minus half per pair` =
-480), and the quotient flows through the numeric
passes (`480 per minus half percent` = -9.6). The
divisor is carried to the per-count pass as the
same sentinel exact value, now a signed fraction,
stripped from caller text first so it cannot be
forged (a forged signed sentinel stays piecewise
`480-per-1-2`), which keeps an unsigned `per half`
piecewise while `per minus half` divides. A
count-phrase divisor (`480 per minus half a dozen`
= -80) still claims first, and an ordinal phrase
is never read as a fraction (`480 per minus
twenty-fourth` stays piecewise `480-per-24`, the
ordinal 24, never twenty fourths = 5). Identity
keys keep their existing sign-dropping tradeoff
(-960 and 960 are one key, as `-960` already was);
the falsifier fingerprint keeps the unary minus,
so `margin > -960` and `margin > 960` stay
distinct claims. Honest behavior preserved:
distinct values (-960 vs `481 per minus half`,
`margin > -960` vs `> 480 per minus quarter`) stay
distinct, and lookalikes stay piecewise — an
unsigned `per half`, a bare `per minus half` with
no numerator (`per-0-5`), `per minus zero` / `per
-0/2` / `per -1/0`, `per minus halfx`, a double
sign (`per minus -1/2`), a slash chain (`per
-1/2/3`), a remainder after the divisor (`480 per
minus half and one` = `-960-and-1`); stored
proposal/falsifier text is never rewritten.
Residual, noted not claimed fixed: per plus a
signed ordinal divisor (`480 per minus
twenty-fourth`), per plus a signed bare scale
word (`480 per minus hundred`), per plus an
unsigned fraction/ordinal/bare-scale divisor
(`480 per half`, `480 per twenty-fourth`, `480
per hundred`), a fraction remainder (`a dozen and
a half` — 12.5 or 18, no one exact reading), a
second count phrase as remainder (`four score and
seven dozen`, `four score and a dozen`, `four
score and 7 dozen`), a digit fraction remainder
(`four score and 7/2`), a thousands-grouped digit
remainder (`a dozen and 1,000`), crossed P,
squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale
word (hundred alone, `hundred and first`),
oh-for-zero, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still differ.

Tests: 281 (275 prior + 6 new; two prior residual
assertions updated — `seed-480 per minus half`
now folds to its quotient `seed-960` and `seed-480
per minus twenty hundredths` to `seed-2400`
instead of staying piecewise, the exact behavior
this cycle fixes). Public-safe: no secrets, no
private memory, no invented crew votes. Helix
bounded, Prism blocked (never-pay), Ray final
judge.
