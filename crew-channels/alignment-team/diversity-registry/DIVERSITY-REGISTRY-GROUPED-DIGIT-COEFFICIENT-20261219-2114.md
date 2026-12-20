# Diversity registry grouped digit coefficient — 2026-12-19 21:14 PST

Probe-demonstrated bypass of the 20:44 code, the
grouped digit coefficient residual named at
20:44. `1000 dozen` folded to 12000, a plain
digit coefficient remainder added (`a dozen and
1000 dozen` = 12012), and the grouped remainder
added (`a dozen and 1,000` = 1012), but `1,000
dozen` folded piecewise to `seed-1000-12`, `1 000
dozen` to `seed-1-0`, and `a dozen and 1,000
dozen` to `seed-12-and-1000-12`. All 30 gate
trials were accepted against the 20:44 code:
`seed-1,000 dozen` / `struct-1,000 dozen` (and
`1 000 dozen` = 12000, `a dozen and 1,000 dozen`
= 12012, `four score and 1 000 dozen` = 12080,
`1,000.5 dozen` = 12006) duplicating
`seed-12000` / `struct-12000` (resp. 12000,
12012, 12080, 12006), a lane claimed twice as
`lane-1,000 dozen`, a status key `prism-1,000
dozen` never matching member `prism-12000` so
the blocked member submitted, a falsified
`margin > 12000` retuning as `> 1,000 dozen`
(fingerprint `margin>100012`), a
grouped-coefficient twin splitting the tie
streak, and `phoenix-12000` plus its twin taking
two blind seats.

Fix: the digit-coefficient branches (standalone
unit coefficient, second-count-phrase remainder,
and the digit numerator / mixed whole part) now
claim the whole grouped form — comma, underscore,
apostrophe, or space groups, mixed separators,
optional decimal tail — so a grouped digit
number before a count unit multiplies exactly:
`1,000 dozen` = 12000, `1 000 dozen` = 12000,
`a dozen and 1,000 dozen` = 12012, `four score
and 1 000 dozen` = 12080, `1,000.5 dozen` =
12006, `12,345 dozen` = 148140, composing units
and a trailing remainder included (`1,000 dozen
dozen` = 144000, `1,000 dozen and one` = 12001),
signed through a sign on the whole head phrase
(`minus a dozen and 1,000 dozen` = -12012), and
the product flows through the numeric passes
(`1,000 dozen percent` = 120, `1,000 dozen per
pair` = 6000); a grouped digit numerator / mixed
whole part folds whole too (`1,000 quarters` =
250, `1,000 and a half dozen` = 12006). Honest
behavior preserved: distinct values (`2,000
dozen` = 24000, `margin > 12012` vs `> -12012`
in the fingerprint) stay distinct, and lookalikes
stay piecewise — malformed groups (`1,00`,
`1,0000`, `1 00`, a double space, `1000 000`),
plural/joined units (`1,000 dozens`, `1,000
dozenx`), a dotted tail (`1,000.5.5 dozen`), a
double sign, a bare `per`, a denominator/point
tail (`1,000 dozen quarters`, `1,000 dozen point
five`), a comma list, a sign inside the
remainder; stored proposal/falsifier text is
never rewritten.

Residual, noted not claimed fixed: a fraction
remainder (`a dozen and a half` — 12.5 or 18, no
one exact reading), a grouped digit scale
coefficient (`1,000 thousand`), crossed P,
squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the
numeral reading of `mix` (1009), a bare scale
word (hundred alone, `hundred and first`),
oh-for-zero, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still differ.

Tests: 401 (395 prior + 6 new; five prior
residual assertions updated — `four score and
1,000 dozen` now folds to `seed-12080`, `a dozen
and 1,000 dozen` / `a dozen and 1 000 dozen` to
`seed-12012`, and `a dozen and 1,000 quarters` /
`a dozen and 1 000 quarters` to `seed-12-and-250`,
the exact behavior this cycle fixes). Public-safe:
no secrets, no private memory, no invented votes.
Crew honesty: Prism blocked (never-pay), Helix
bounded, Ray final judge.
