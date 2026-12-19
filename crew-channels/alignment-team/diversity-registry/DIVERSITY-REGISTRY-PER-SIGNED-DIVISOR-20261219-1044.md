# Diversity registry per signed divisor — 2026-12-19 10:44 PST

Probe-demonstrated bypass of the 10:14 code, the
per signed divisor residual named at 10:14:
`480 per twenty-four` divides, but `480 per -24`
and `480 per minus twenty-four` folded piecewise
to `480-per-24`. All 18 probe gate trials were
accepted against the 10:14 code: `seed-480 per
-24`/`struct-480 per -24` (and `480 per minus
twenty-four` = -20, `480 per negative eighty` =
-6) duplicating `seed--20`/`struct--20` (resp.
-20, -6), a lane claimed twice as `lane-480 per
-24`, a status key `prism-480 per -24` (or
`prism-480 per minus twenty-four`, `prism-480
per negative eighty`) never matching member
`prism--20` (resp. -20, -6) so the blocked member
submitted, a falsified `margin > -20` retuning as
`> 480 per -24` (fingerprint `margin>480per24`),
a signed-divisor twin splitting the tie streak,
and `phoenix--20` plus its twin taking two blind
seats.

Fix: a number plus (parts) per plus a signed
divisor divides exactly — `480 per -24` = `480
per minus twenty-four` = `480 per minus two
dozen` = -20, `480 per +24` = `480 per plus
twenty-four` = 20, `480 per minus a hundred` =
-4.8, `480 per minus two point five` = `480 per
minus two and a half` = -192 — sign word
(negative/minus/plus) or sign symbol (-/+/
unicode minus, spaced or hyphen-joined) before a
digit, spelled cardinal, or count-phrase divisor,
with hyphen joining, a spelled or percent
numerator too (`four hundred eighty per minus
twenty-four` = -20, `60% per minus twenty-four`
= -0.025), chained per (`480 per minus
twenty-four per pair` = -10), and the quotient
flows through the numeric passes (`480 per minus
twenty-four percent` = -0.2). The divisor is
carried to the per-count pass as the same
sentinel exact value, now signed, stripped from
caller text first so it cannot be forged (a
forged signed sentinel stays piecewise
`480-per-24-1`), which keeps a literal `per 24`
piecewise while `per -24` divides. Identity keys
keep their existing sign-dropping tradeoff (-20
and 20 are one key, as `-20` already was); the
falsifier fingerprint keeps the unary minus, so
`margin > -20` and `margin > 20` stay distinct
claims. Honest behavior preserved: distinct
values (-20 vs `481 per -24`, `margin > -20` vs
`> 480 per -25`) stay distinct, and lookalikes
stay piecewise — a literal `per 24`, a bare `per
minus twenty-four` with no numerator (`per-24`),
`per minus zero` / `per -0`, `per minus
twenty-fourx`, a double sign (`per minus -24`),
a remainder after the divisor (`480 per minus
twenty-four and one` = `20-and-1`); stored
proposal/falsifier text is never rewritten.
Residual, noted not claimed fixed: per plus a
signed fraction divisor (`480 per minus half`,
`480 per minus twenty hundredths`), per plus a
signed ordinal divisor (`480 per minus
twenty-fourth`), per plus a signed bare scale
word (`480 per minus hundred`), per plus an
unsigned fraction/ordinal/bare-scale divisor
(`480 per half`, `480 per twenty-fourth`, `480
per hundred`), a fraction remainder (`a dozen
and a half` — 12.5 or 18, no one exact reading),
a second count phrase as remainder (`four score
and seven dozen`, `four score and a dozen`, `four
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

Tests: 275 (269 prior + 6 new; one prior residual
assertion updated — `seed-480 per negative
twenty-four` now folds to its quotient `seed-20`
instead of staying piecewise `seed-480-per-24`,
the exact behavior this cycle fixes; README test
count corrected 263 -> 275). Public-safe: no
secrets, no private memory, no invented crew
votes. Helix bounded, Prism blocked (never-pay),
Ray final judge.
