# Diversity registry permille/permyriad word — 2026-12-19 02:14 PST

Probe-demonstrated bypass of the 01:44 code: the permille and
per-ten-thousand signs fold to their value since 00:14
(500‰ = 0.5, 5000‱ = 0.5), but the words survived as letters —
the permille-word residual named at 01:44. All probe
respellings were accepted against the 01:44 code:
`seed-500 permille`/`struct-250 per mille` duplicating
`seed-0.5`/`struct-0.25`, a lane claimed twice as
`lane500 permille`, a status key `prism500 permille` never
matching member `prism0.5` so the blocked member submitted, a
falsified `margin > 0.5` retuning as `margin > 500 permille`,
a permille-word twin splitting the tie streak, and
`phoenix0.5` plus its permille twin taking two blind seats.
Superscript/subscript digits were probed too and already fold
(NFKC), so they were not the class.

Fix, fail-closed: `_normalize_numbers` now folds a number plus
the word permille/per mille (divisor 1000) or permyriad/per
myriad (divisor 10000) — joined, spaced, or hyphenated, plural
allowed, confusable letters already folded — to its exact
value, after mixed/fractions/percent-word so
`1 1/2 permille` = 0.0015 and `1/2 permille` = 0.0005.
Honest behavior preserved: distinct values (0.5 vs
`250 permille`, 0.5 vs `5000 permille`) stay distinct,
distinct falsifiers (`margin > 0.5` vs `margin > 250
permille`) stay distinct, lookalike words (`500 permill`,
`500 permilleage`, `500 per million`) are not the permille
word and stay words, and stored proposal/falsifier text is
never rewritten. A permille-word label is one identity with
its value — the fail-closed direction. Residual, noted not
claimed fixed: crossed P, squared second screen, squared
CJK/katakana, prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, spelled-out
numbers (fifty, one half), ordinal words (1st),
per-million/per-billion words, parts-per-thousand phrasing,
and Vai/runic homoglyphs still differ.

Tests: 173 (167 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
