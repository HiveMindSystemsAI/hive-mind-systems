# Diversity registry spelled-out number words — 2026-12-19 02:44 PST

Probe-demonstrated bypass of the 02:14 code: spelled-out
cardinal numbers are values (fifty = 50, twenty-one = 21,
one hundred = 100) but the words survived as letters — the
spelled-out residual named at 02:14. All probe respellings
were accepted against the 02:14 code: `seed-fifty`/
`struct-twenty-one` duplicating `seed-50`/`struct-21`, a
lane claimed twice as `lane-fifty`, a status key
`prism-fifty` never matching member `prism-50` so the
blocked member submitted, a falsified `margin > 50`
retuning as `margin > fifty`, a fifty twin splitting the
tie streak, and `phoenix-50` plus its fifty twin taking
two blind seats. Superscript/subscript digits were probed
too and already fold (NFKC), so they were not the class;
fraction words (one half), ordinals (1st, first), roman
letters (X), and per-million phrasing also bypass and stay
residual for a later cycle — one class per cycle.

Fix, fail-closed: `_normalize_numbers` now folds a spelled
cardinal phrase — zero..nineteen, tens, hundred/thousand/
million/billion/trillion groups (`a hundred`, `fifteen
hundred`, `one hundred and five`, `two million three
hundred thousand four hundred five`), a digit coefficient
plus a scale word (`500 thousand`, `1.5 million`), an
optional sign word (`negative fifty`), and a point-decimal
tail (`zero point five`) — spaced, hyphenated, or
underscored, confusable letters already folded — to its
exact value, before every other numeric pass so `fifty
percent` = 0.5 and `five hundred permille` = 0.5. Honest
behavior preserved: distinct values (50 vs `forty`,
`margin > 50` vs `margin > forty`) stay distinct,
lookalike or vague words (`fiftyish`, `fifties`, `ones`,
`someone`, `none`, `hundreds`, a bare scale word as in
`500 per million`) are not a cardinal token and stay
words, a number word joined straight onto letters
(`prismfifty`) has no token boundary marking it as a
number and stays a word, and stored proposal/falsifier
text is never rewritten. A spelled-number label is one
identity with its value — the fail-closed direction.
Residual, noted not claimed fixed: crossed P, squared
second screen, squared CJK/katakana, prefix Arabic
percent, hex floats (0x1.8p1), exponents past 999, dotted
version chains, fraction words (one half, three
quarters), ordinal words/suffixes (first, 1st), roman
numerals as letters (X), a bare scale word (hundred
alone), dozen, oh-for-zero, per-million/per-billion
words, parts-per-thousand phrasing, and Vai/runic
homoglyphs still differ.

Tests: 179 (173 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
