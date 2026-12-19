# Diversity registry lowercase roman numerals — 2026-12-19 06:44 PST

Probe-demonstrated bypass of the 06:14 code: uppercase
`L` folds to 50 but the lowercase spelling survived as
letters — the residual named at 04:44/06:14. All 18
probe gate trials were accepted against the 06:14 code:
`seed-l`/`struct-l` (and `xl`, `xcix`) duplicating
`seed-50`/`struct-50` (resp. 40, 99), a lane claimed
twice as `lane-l`, a status key `prism-l` (or
`prism-xl`, `prism-xcix`) never matching member
`prism-50`/`prism-40`/`prism-99` so the blocked member
submitted, a falsified `margin > 50` retuning as
`margin > l` (fingerprint `margin>l`), an l twin
splitting the tie streak, and `phoenix-50` plus its l
twin taking two blind seats.

Fix: a delimited lowercase canonical roman token
(i/v/x/l/c/d/m, value 1..3999) folds to its exact value
with the same guards as the uppercase rule — not joined
onto letters or digits, not dot-adjacent — in a pass
after casefold + confusables, so lowercase homoglyphs
(Cyrillic small kha + l = `xl` = 40, Coptic small mi =
`m` = 1000) and small roman numerals (NFKC respells
them to letters) fold too, and the digits flow through
the numeric passes (`l%` = 0.5, `l/2` = 25,
`l per million` = 0.00005). Honest behavior preserved:
distinct values (50 vs `lx`, `margin > 50` vs
`margin > xl`) stay distinct, and lookalikes stay
words — `mix` is canonical MIX (1009) but an honest
English word, so it is excepted and stays a word;
`civil`/`dill` are non-canonical and stay words;
non-canonical runs (`iiii`, `ic`, `vv`, `ll`, `mmmm`)
and joined or digit/dot-adjacent spellings (`prisml`,
`l50`, `5l`, `.l`, `l.5`) stay as spelled; stored
proposal/falsifier text is never rewritten. Fail-closed
tradeoff, flipping the 04:44 call: a delimited single
lowercase roman letter is one identity with its value
(`lane-c` = `lane-100`, `seed-m` = `seed-1000`,
`cm` = 900), like the uppercase acronym tradeoff
(`CD`, `MD`, `MIX`). Three prior test assertions
changed on purpose where they recorded the lowercase
residual as distinct (`seed-m`, the Coptic basin
structure, the 04:44 distinct list / `margin > l`).
Residual, noted not claimed fixed: crossed P, squared
second screen, squared CJK/katakana, prefix Arabic
percent, hex floats (0x1.8p1), exponents past 999,
dotted version chains, the numeral reading of `mix`
(1009), a bare scale word (hundred alone,
`hundred and first`), a dozen/gross and a half or and
one (trailing remainder), per dozen/gross phrasing,
oh-for-zero, ordinal plurals/adverbs (firsts, firstly),
and Vai/runic homoglyphs still differ.

Tests: 227 (221 prior + 6 new; three prior assertions
updated as above). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
