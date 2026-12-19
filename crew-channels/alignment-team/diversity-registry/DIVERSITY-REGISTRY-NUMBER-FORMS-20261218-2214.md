# Diversity registry number forms — 2026-12-18 22:14 PST

Probe-demonstrated bypass of the 21:44 code: Nd digit scripts
fold in `_canonical` (17:14) and enclosed digits fold (21:44),
but the other two Unicode number categories — No (other) and
Nl (letter) — that NFKC leaves as themselves survived as a
distinct identity: Ethiopic digits/numbers (U+1369..U+137C),
Tamil/Malayalam number signs (U+0BF0.., U+0D70..), early- and
late-form Roman numerals (U+2180.., U+2185..), ideographic
number zero (U+3007), Tibetan half digits (U+0F2A..), runic
number symbols (U+16EE..), Khmer lek attak, Aegean/Greek/
Cuneiform numbers — 950 characters in all, the residual named
in the 21:44 note. Candidate classes checked and already
handled: mathematical alphanumeric variants, fullwidth,
superscript/subscript and modifier letters (NFKC folds),
standard Roman numerals (NFKC folds to letters), parenthesized
letters/digits (NFKC folds), small capitals (folded). All
probe respellings were accepted against base: `seed-` +
Ethiopic one / `struct-` + Ethiopic ten duplicating
`seed-1`/`struct-10`, a lane claimed twice as `lane` +
Ethiopic one, a status key `prism` + Ethiopic one never
matching member `prism1` so the blocked member submitted, a
falsified `margin > 0` retuning as `margin >` ideographic
zero and `> 0.5` as `> ` Tibetan half one as supposedly new
falsifiers, a number-form twin splitting the tie streak,
`phoenix1` plus its Ethiopic twin taking two blind seats, and
`seed-` + Tamil ten duplicating `seed-10`.

Fix, fail-closed: `_canonical` now folds every Unicode number
character (Nd/No/Nl) to its numeric value via
`_numeric_skeleton` — integral values as integers, fractional
values as the shortest round-tripping decimal (Tibetan half
one to `0.5`; a non-terminating fraction such as Greek
two-thirds to `0.6666666666666666`, colliding with that typed
decimal) — and `_normalize_numbers` then treats the value as
a number, so all three number categories share one identity
rule. The 21:44 enclosed-digit table stays as belt-and-braces.
Honest behavior preserved: distinct values (1 vs Ethiopic 2)
stay distinct, distinct falsifiers (`margin > 0` vs
`margin >` Ethiopic one) stay distinct, and stored
proposal/falsifier text is never rewritten. The one prior
test asserting Ethiopic one stayed distinct (the old residual)
now asserts the CJK residual only. Residual, noted not
claimed fixed: number words/ideographs in letter categories
(CJK one, category Lo), vulgar fractions NFKC respells as
`1/2` (fraction spelling), Vai/runic homoglyphs, multi-letter
squared words (FREE, OK, SOS), and the prior residuals
(scientific/hex/percent spellings, dotted version chains)
still differ.

Tests: 125 (119 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
