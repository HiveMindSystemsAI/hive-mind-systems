# Diversity registry per coefficient count — 2026-12-19 09:44 PST

Probe-demonstrated bypass of the 09:14 code, the
per coefficient count-phrase residual named at
09:14: `480 per dozen` divides, but `480 per two
dozen` folded piecewise to `480-per-24` and `240
per a dozen` to `240-per-12`. All 18 probe gate
trials were accepted against the 09:14 code:
`seed-480 per two dozen`/`struct-480 per two
dozen` (and `240 per a dozen` = 20, `480 per four
score` = 6) duplicating `seed-20`/`struct-20`
(resp. 20, 6), a lane claimed twice as `lane-480
per two dozen`, a status key `prism-480 per two
dozen` (or `prism-240 per a dozen`, `prism-480
per four score`) never matching member `prism-20`
(resp. 20, 6) so the blocked member submitted, a
falsified `margin > 20` retuning as `> 480 per
two dozen` (fingerprint `margin>480per24`), a
coefficient-divisor twin splitting the tie streak,
and `phoenix-20` plus its twin taking two blind
seats.

Fix: a number plus (parts) per plus a coefficient
count phrase divides exactly — `480 per two dozen`
= 20, `240 per a dozen` = 20, `480 per four score`
= 6, `480 per half a dozen` = 80, `480 per two
pair` = 120, `5760 per a dozen dozen` = 40,
`520 per two baker's dozen` = 20 — with a spelled,
a/an, fraction, mixed, or digit coefficient (`480
per 2 dozen` = 20, `480 per 1.5 score` = 16, `480
per 1/2 dozen` = 80, `2160 per three quarters
gross` = 20), hyphen/underscore joining, a spelled
or fraction/percent numerator too (`four hundred
eighty per two dozen` = 20, `1/2 per a score` =
0.025, `60% per two dozen` = 0.025), chained per
(`480 per two dozen per pair` = 10), and the
quotient flows through the numeric passes (`480
per two dozen percent` = 0.2). The divisor phrase
is carried to the per-count pass as a sentinel
exact value, stripped from caller text first so it
cannot be forged, and an unconsumed sentinel
spells its value back out (`hundred per two dozen`
stays `hundred-per-24`) — which is what keeps a
literal `per 24` piecewise while `per two dozen`
divides. Honest behavior preserved: distinct
values (20 vs `481 per two dozen`, `margin > 20`
vs `> 480 per three dozen`) stay distinct, and
lookalikes stay piecewise — plurals (`per two
dozens`), `per two paired`/`dozenx`, a literal
`per 24`, a bare `per two dozen` with no numerator
(`per-24`), `per zero dozen`, a remainder after
the divisor (`480 per two dozen and one` =
`20-and-1`); stored proposal/falsifier text is
never rewritten. Residual, noted not claimed
fixed: per plus a spelled cardinal divisor (`480
per twenty-four`), per plus a signed coefficient
(`480 per negative two dozen`), a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a second count phrase as
remainder (`four score and seven dozen`, `four
score and a dozen`, `four score and 7 dozen`), a
digit fraction remainder (`four score and 7/2`), a
thousands-grouped digit remainder (`a dozen and
1,000`), crossed P, squared second screen, squared
CJK/katakana, prefix Arabic percent, hex floats
(0x1.8p1), exponents past 999, dotted version
chains, the numeral reading of `mix` (1009), a
bare scale word (hundred alone, `hundred and
first`), oh-for-zero, ordinal plurals/adverbs
(firsts, firstly), and Vai/runic homoglyphs still
differ.

Tests: 263 (257 prior + 6 new; two prior residual
assertions updated — `seed-500 per two dozen`/`per
a dozen` now fold to their quotients
`seed-20-833333333333332`/`seed-41-666666666666664`
instead of staying piecewise `seed-500-per-24`/`-12`,
the exact behavior this cycle fixes). Public-safe:
no secrets, no private memory, no invented crew
votes. Helix bounded, Prism blocked (never-pay),
Ray final judge.
