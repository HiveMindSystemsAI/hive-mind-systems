# Diversity registry prefix Arabic percent — 2026-12-19 22:44 PST

Probe-demonstrated bypass of the 22:14 code, the
prefix Arabic percent residual named at 22:14.
The Arabic percent sign stands before its
number, but the prefix spelling dropped the sign
and kept the number: `٪3` folded to 3 (not
0.03), `؉500` to 500 (not 0.5), `؊5000` to 5000,
`٪three` to 3, `٪a dozen` to 12 — while the
suffix spelling (`3٪` = 0.03) folded since
00:14. All 30 gate trials were accepted against
the 22:14 code: `seed-٪3` / `struct-٪3` (and
`٪three`, `؉500` = 0.5, `؊5000` = 0.5,
`٪a dozen` = 0.12) duplicating `seed-0.03` /
`struct-0.03` (resp. 0.03, 0.5, 0.5, 0.12), a
lane claimed twice as `lane-٪3`, a status key
`prism-٪3` never matching member `prism-0.03`
so the blocked member submitted, a falsified
`margin > 0.03` retuning as `> ٪3`
(fingerprint `margin>3`), a prefix twin splitting
the tie streak, and `phoenix-0.03` plus its twin
taking two blind seats.

Fix: a prefix pass now claims the Arabic sign
(percent U+066A, per mille U+0609, per ten
thousand U+060A) plus the whole following
numeric token — mixed/fraction, scientific,
radix, thousands-grouped, or plain, with an
optional ordinal suffix and leading sign — and
divides by 100/1000/10000. It runs before
number words, so digit forms flow through count
phrases and digit scale like their plain value
(`٪3 dozen` = 0.36, `٪3 thousand` = 30,
`٪50 per pair` = 0.25, `٪3 per million` =
0.00000003, `a dozen and ٪3` = 12.03), and
again after, so word forms claim the digits the
words pass leaves (`٪three` = 0.03,
`٪a dozen` = 0.12, `٪a dozen and three` =
0.15, `٪third` = 0.03). Token forms keep their
exact reading (`٪1/2` = 0.005, `٪1 1/2` =
0.015, `٪1,000` = 10, `٪1e3` = 10, `٪0x10` =
0.16, `٪0x1.8p1` = 0.03, `٪3rd` = 0.03); a
double marking divides twice (`٪3%` = `٪٪3` =
0.0003), like `3% percent`. Honest behavior
preserved: distinct values (`٪6` = 0.06,
`margin > 0.03` vs `> -0.03` via `٪-3` in the
fingerprint) stay distinct, and lookalikes stay
piecewise — an ASCII `%` or permille sign before
a number (modulo/format lookalikes), joined
letters (`٪3x`), a dotted tail (`٪3.5.2`), a
malformed group (`٪3,05`), a slash chain
(`٪1/2/3`), a zero denominator (`٪3/0`), a
double sign, a bare sign, a bare scale word
(`٪hundred`), a bare `per`, a sign in suffix
position between digits (`3٪3`), and exponents
past 999; stored proposal/falsifier text is
never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18,
no one exact reading), crossed P, squared
second screen, squared CJK/katakana, ASCII
prefix percent/permille, exponents past 999,
dotted version chains, the numeral reading of
`mix` (1009), a bare scale word (hundred alone,
`hundred and first`), oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 419 (413 prior + 6 new; no prior
assertions changed). Public-safe: no secrets,
no private memory, no invented votes. Crew
honesty: Prism blocked (never-pay), Helix
bounded, Ray final judge.
