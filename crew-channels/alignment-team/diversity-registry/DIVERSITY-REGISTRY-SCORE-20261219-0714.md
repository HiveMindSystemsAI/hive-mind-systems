# Diversity registry score count unit — 2026-12-19 07:14 PST

Mixed-case roman was probed first against the 06:44
code and is not a bypass: casefold turns `Xl`/`xL`/
`XcIx` into the lowercase spelling the 06:44 pass
folds, so every mixed-case gate trial was already
refused. The next count unit was taken instead.
Probe-demonstrated bypass of the 06:44 code: a dozen
folds to 12 and a gross to 144 but `a score` (20)
survived as words. All 18 probe gate trials were
accepted against the 06:44 code: `seed-a score`/
`struct-a score` (and `two score`, `half a score`)
duplicating `seed-20`/`struct-20` (resp. 40, 10), a
lane claimed twice as `lane-a score`, a status key
`prism-a score` (or `prism-two score`, `prism-half
a score`) never matching member `prism-20`/
`prism-40`/`prism-10` so the blocked member
submitted, a falsified `margin > 20` retuning as
`margin > a score` (fingerprint `margin>ascore`), a
score twin splitting the tie streak, and
`phoenix-20` plus its score twin taking two blind
seats.

Fix: score is an exact count unit (x20; the form is
unchanged after a coefficient — `two score` = 40,
`four score` = 80) in the same count-unit machinery
as dozen/gross, with a spelled, digit, decimal,
fraction, or mixed coefficient (`a score`, bare
`score`, `half a score` = 10, `three quarters
score` = 15, `one and a half score` = 30, `2
score`, `1.5 score`, `1/2 score`), count units
compose (`score dozen` = `dozen score` = 240,
`score gross` = 2880), and the digits flow through
the numeric passes (`a score percent` = 0.2,
`a score/2` = 10, `a score per million` =
0.00002; fullwidth/Cyrillic-dze spellings fold too).
Honest behavior preserved: distinct values (20 vs
`two score`, `margin > 20` vs `margin > half a
score`) stay distinct, and lookalikes stay words —
`scores` (inexact plural/verb), `scored`, `scoring`,
`scorer`, `scorecard`, joined `prismscore`; stored
proposal/falsifier text is never rewritten.
Fail-closed tradeoff, like `gross margin`: the noun/
verb folds too (`score margin` is `20-margin`,
`final score` is `final-20`). Residual, noted not
claimed fixed: a trailing remainder (`four score
and seven` = 87, `a dozen and one`), per
dozen/gross/score phrasing, other count words (a
pair, a century, a myriad), crossed P, squared
second screen, squared CJK/katakana, prefix Arabic
percent, hex floats (0x1.8p1), exponents past 999,
dotted version chains, the numeral reading of `mix`
(1009), a bare scale word (hundred alone, `hundred
and first`), oh-for-zero, ordinal plurals/adverbs
(firsts, firstly), and Vai/runic homoglyphs still
differ.

Tests: 233 (227 prior + 6 new; no prior assertions
changed). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
