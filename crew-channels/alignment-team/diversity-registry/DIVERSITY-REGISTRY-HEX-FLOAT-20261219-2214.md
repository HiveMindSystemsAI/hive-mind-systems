# Diversity registry hex float — 2026-12-19 22:14 PST

Probe-demonstrated bypass of the 21:44 code, the
hex-float residual named at 21:44. `0x10` folded
to 16, but `0x1.8p1` folded piecewise to
`seed-0x1-8p1`, `0x1p4` to `seed-1p4`, `0x.8p1`
to `seed-0x0-8p1`, and `0x1.8p-1` to
`seed-0x1-8p-1`. All 30 gate trials were
accepted against the 21:44 code:
`seed-0x1.8p1` / `struct-0x1.8p1` (and
`0x1p4` = 16, `0x.8p1` = 1, `0x1.8p-1` = 0.75,
`0x1p10` = 1024) duplicating `seed-3` /
`struct-3` (resp. 16, 1, 0.75, 1024), a lane
claimed twice as `lane-0x1.8p1`, a status key
`prism-0x1.8p1` never matching member
`prism-3` so the blocked member submitted, a
falsified `margin > 3` retuning as
`> 0x1.8p1` (fingerprint `margin>0x1.8p1`), a
hex-float twin splitting the tie streak, and
`phoenix-3` plus its twin taking two blind
seats.

Fix: a hex-float pass now claims the whole
token — `0x`, hex mantissa with optional point,
`p`, signed decimal binary exponent — before
number words, so the exact value flows through
every later pass like its plain spelling:
`0x1.8p1` = 3, `0x1p4` = 16, `0x.8p1` = 1,
`0x1.8p-1` = 0.75, `0x1.ffp0` = 1.99609375,
`0x1e3p0` = 483, `0x1.8p1 dozen` = 36,
`0x1.8p1 thousand` = 3000, `0x1.8p1 percent` =
0.03, `0x1.8p1/2` = 1.5, `a dozen and
0x1.8p1` = 15 (like `a dozen and 3`). The `p`
exponent is required: a bare dotted hex form
(`0x10.5`, `0x1.8`) stays a dotted chain, as
before. Honest behavior preserved: distinct
values (`0x1.8p2` = 6, `margin > 3` vs
`> -3` in the fingerprint) stay distinct, and
lookalikes stay piecewise — no exponent digits
(`0x1.8p`), a dotted tail (`0x1.8p1.5`),
joined letters (`0x1.8p1x`, `0x1.8p1th`,
`0x1.8pp1`, `0x1.8p1e3`), no mantissa digits
(`0x.p1`), a missing `0x` prefix, a wrong
exponent letter (`0x1.8q1`), a double sign, a
bare `per`, and exponents past 999 / mantissas
past 999 digits (the radix/scientific caps);
stored proposal/falsifier text is never
rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18,
no one exact reading), crossed P, squared
second screen, squared CJK/katakana, prefix
Arabic percent, exponents past 999, dotted
version chains, the numeral reading of `mix`
(1009), a bare scale word (hundred alone,
`hundred and first`), oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 413 (407 prior + 6 new; no prior
assertions changed). Public-safe: no secrets,
no private memory, no invented votes. Crew
honesty: Prism blocked (never-pay), Helix
bounded, Ray final judge.
