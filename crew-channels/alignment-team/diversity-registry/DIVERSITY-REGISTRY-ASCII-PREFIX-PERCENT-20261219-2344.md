# Diversity registry ASCII prefix percent — 2026-12-19 23:44 PST

Probe-demonstrated bypass of the 23:14 code, the
ASCII prefix percent/permille residual named at
23:14. The percent sign stands before its number
in Turkish/Basque-style formatting, but the ASCII
prefix spelling dropped the sign and kept the
number: `%3` folded to 3, not 0.03, the permille
sign then 500 to 500, not 0.5, the
per-ten-thousand sign then 5000 to 5000, `%three`
to 3, `%a dozen` to 12, `%1,000` to 1000 — while
the suffix spelling folded since 00:14 and the
Arabic prefix since 22:44. All 30 gate trials
were accepted against the 23:14 code:
`seed-%3` / `struct-%3` (and permille-500,
`%three`, `%a dozen`, `%1,000`) duplicating the
plain basin, a lane claimed twice, a status key
`prism-%3` never matching member `prism-0.03` so
the blocked member submitted, a falsified
`margin > 0.03` retuned as `> %3` (fingerprint
`margin>%3`), a prefix twin splitting the tie
streak, and the plain member plus its twin
taking two blind seats.

Fix: the 22:44 prefix pass now also claims `%`,
the permille sign, and the per-ten-thousand sign
(fullwidth/small percent NFKC-fold to `%` first),
claiming the whole following numeric token
(mixed/fraction, scientific, radix,
thousands-grouped, or plain, optional ordinal
suffix and leading sign) and dividing by
100/1000/10000, running before and after number
words so digit forms flow through count phrases
and digit scale (`%3 dozen` = 0.36, `%3
thousand` = 30, `%50 per pair` = 0.25) and word
forms claim the folded digits (`%three` = 0.03,
`%a dozen` = 0.12). Honest behavior preserved:
`%` is also the modulo operator, so an ASCII
sign right after an operand (a letter, digit,
dot, closing bracket, or another percent sign,
spaces aside) is modulo/format spelling and
stays piecewise — `margin % 3 > 0` keeps
fingerprint `margin%3>0`, `count %3`, `50%5`,
`3%3`, and `%%3` stay distinct — unless the
operand it follows is itself a prefix-percent
token (`%3 %6` is a list of two percents);
joined letters, a dotted tail, a slash chain, a
zero denominator, a double sign, a bare sign, a
bare scale word, a bare per, and exponents past
999 stay distinct, distinct values stay
distinct, and stored proposal/falsifier text is
never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18,
no one exact reading), crossed P, squared
second screen, squared CJK/katakana, exponents
past 999, dotted version chains, the numeral
reading of `mix` (1009), a bare scale word
(hundred alone, `hundred and first`),
standalone/scale-adjacent oh-for-zero, ordinal
plurals/adverbs (firsts, firstly), and
Vai/runic homoglyphs still differ.

Tests: 431 (425 prior + 6 new; two prior
assertions updated — the 22:44 distinct list's
`seed-%3` / permille-500 now fold to `seed-0-03`
/ `seed-0-5`, the residual this cycle fixes).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
