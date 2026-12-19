# Diversity registry mixed numbers + percent word — 2026-12-19 01:44 PST

Probe-demonstrated bypass of the 01:14 code: 1 1/2 is the value
1.5 and 50 percent / 50 per cent is 0.5, but the fraction pass
folded only the fraction part (1 1/2 became "1 0.5", falsifier
fingerprint "margin>10.5") and the percent word survived as
letters — the two residuals named since the 23:44/00:14 notes.
All probe respellings were accepted against base:
`seed-1 1/2`/`struct-50 percent` duplicating
`seed-1.5`/`struct-0.5`, a lane claimed twice as `lane1 1/2`,
status keys `prism1 1/2` and `prism50 percent` never matching
members `prism1.5`/`prism0.5` so the blocked member submitted
both ways, a falsified `margin > 1.5` retuning as
`margin > 1 1/2` and `margin > 0.5` as `margin > 50 per cent`,
a percent-word twin splitting the tie streak, and `phoenix1.5`
plus its mixed twin taking two blind seats.

Fix, fail-closed: `_normalize_numbers` now folds a whole
number plus a space plus a fraction to its exact sum, before
the fraction pass and after thousands/radix/scientific so
`1,000 1/2` = 1000.5 and a spaced vulgar half folds too; and
folds a number plus the word percent/per cent (joined, spaced,
or hyphenated, plural allowed, confusable letters already
folded) to its exact value, after fractions so
`1/2 percent` = 0.005 and `1 1/2 percent` = 0.015. Honest
behavior preserved: distinct values (1.5 vs `1 1/3`, 0.5 vs
`25 percent`) stay distinct, distinct falsifiers
(`margin > 1.5` vs `margin > 1 1/3`) stay distinct, lookalike
words (`50 percentile`, `50 percentage`, `50 per center`,
`50 per centum`) are not the percent word and stay words, a
zero denominator (`1 1/0`) and slash chains (`1 1/2/3`) are
left untouched rather than half-folded, the hyphen form
(`1-1/2`, also subtraction) and the spaceless vulgar form
(NFKC respells it as the improper fraction 11/2) stay as
spelled, and stored proposal/falsifier text is never
rewritten. A mixed/percent-word label is one identity with
its value — the fail-closed direction. Residual, noted not
claimed fixed: crossed P, squared second screen, squared
CJK/katakana, prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, the permille
word, and Vai/runic homoglyphs still differ.

Tests: 167 (161 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
