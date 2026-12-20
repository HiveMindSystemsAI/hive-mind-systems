# Diversity registry oh-for-zero — 2026-12-19 23:14 PST

Probe-demonstrated bypass of the 22:44 code, the
oh-for-zero residual named at 22:44. "Oh" is how
zero is read aloud in a digit string and a point
decimal, but it folded as a plain word: `one oh
one` was a different identity from `one zero
one`, `oh point five` from `0.5`, `one point oh
five` from `1.05`, `oh seven` from `zero seven`,
`double oh seven` from `double zero seven`. All
30 gate trials were accepted against the 22:44
code: `seed-one oh one` / `struct-one oh one`
(and `oh point five`, `one point oh five`,
`oh seven`, `double oh seven`) duplicating the
plain basin, a lane claimed twice, a status key
`prism-oh point five` never matching member
`prism-0.5` so the blocked member submitted, a
falsified `margin > 101` retuned as `> one oh
one` (fingerprint `margin>1oh1`) and `> 0.5` as
`> oh point five`, an oh twin splitting the tie
streak, and the plain member plus its twin
taking two blind seats.

Fix: `_fold_number_words` now reads "oh" as zero
only inside a joined chain of digit words
(zero..nine), "oh", and "point" that contains a
real digit word, or joined straight onto a digit
character (`1 oh`, `oh 1`) — mirroring the "zero"
spelling exactly, point tail included (`oh
seven`, `seven oh`, `oh oh seven`, `five point
oh` = 5, `one point oh oh five` = 1.005, `minus
oh seven`, `point oh five`, `oh one hundred` =
100). Honest behavior preserved: standalone "oh"
is an interjection and stays a word, as do `oh
oh` and `double oh` with no digit word, `oh no`,
`oh percent` / `oh dozen` / `oh hundred` (no
digit sequence), a comma list (`one, oh, one`),
joined letters (`ohseven`), `oh point` / `point
oh` with no digit word, and `twenty oh` (a tens
word is not a digit sequence); distinct values
stay distinct and stored proposal/falsifier text
is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18,
no one exact reading), crossed P, squared
second screen, squared CJK/katakana, ASCII
prefix percent/permille, exponents past 999,
dotted version chains, the numeral reading of
`mix` (1009), a bare scale word (hundred alone,
`hundred and first`), standalone/scale-adjacent
oh-for-zero, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still differ.

Tests: 425 (419 prior + 6 new; no prior
assertions changed). Public-safe: no secrets,
no private memory, no invented votes. Crew
honesty: Prism blocked (never-pay), Helix
bounded, Ray final judge.
