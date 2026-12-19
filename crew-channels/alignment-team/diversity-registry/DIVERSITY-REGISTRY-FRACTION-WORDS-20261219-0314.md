# Diversity registry fraction words — 2026-12-19 03:14 PST

Probe-demonstrated bypass of the 02:44 code: fraction words
are values (one half = 0.5, three quarters = 0.75) but the
denominator word survived as letters — the fraction-word
residual named at 02:44. All probe respellings were accepted
against the 02:44 code: `seed-one half`/`struct-three
quarters` duplicating `seed-0.5`/`struct-0.75`, a lane
claimed twice as `lane-one half`, a status key
`prism-one half` never matching member `prism-0.5` so the
blocked member submitted, a falsified `margin > 0.5`
retuning as `margin > one half` (fingerprint
`margin>1half`), a one-half twin splitting the tie streak,
and `phoenix-0.5` plus its one-half twin taking two blind
seats. Ordinals (1st, first), roman letters (X), and
per-million phrasing also bypass and stay residual for a
later cycle — one class per cycle.

Fix, fail-closed: `_fold_number_words` now folds a fraction
phrase — a spelled or digit numerator plus a denominator
word (`one half`, `three quarters`, `twenty-one
hundredths`, `3 quarters`, `one twenty-first`), bare
`half`/`quarter`, `a`/`an` plus a denominator (`a third`,
`an eighth`), a mixed spelled or digit whole part (`one
and a half`, `1 and a half`, `two and three quarters`),
and an optional sign word (`negative one half`) — spaced,
hyphenated, or underscored, confusable letters already
folded — to its exact value, before the percent/permille
passes so `one half percent` = 0.005. Honest behavior
preserved: distinct values (0.5 vs `one quarter`,
`margin > 0.5` vs `margin > one quarter`) stay distinct,
lookalike or numerator-less words (`halfway`, `quarterly`,
`halved`, bare `thirds`/`quarters`/`halves`, a bare ordinal
`third`) are not a fraction phrase and stay words, and
stored proposal/falsifier text is never rewritten. A
fraction-word label is one identity with its value — the
fail-closed direction. Residual, noted not claimed fixed:
crossed P, squared second screen, squared CJK/katakana,
prefix Arabic percent, hex floats (0x1.8p1), exponents past
999, dotted version chains, ordinal words/suffixes (first,
1st), roman numerals as letters (X), a bare scale word
(hundred alone), dozen, oh-for-zero, per-million/
per-billion words, parts-per-thousand phrasing, and
Vai/runic homoglyphs still differ.

Tests: 185 (179 prior + 6 new; one prior assertion updated
where it recorded the fraction-word residual). Public-safe:
no secrets, no private memory, no invented crew votes.
Helix bounded, Prism blocked (never-pay), Ray final judge.
