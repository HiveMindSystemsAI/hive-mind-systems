# Diversity registry roman numerals — 2026-12-19 04:44 PST

Probe-demonstrated bypass of the 04:14 code: fifty folds
to 50 but the roman spelling survived as letters — the
roman residual named since 02:44. All probe respellings
were accepted against the 04:14 code: `seed-L`/`struct-L`
(and `XL`, `XCIX`) duplicating `seed-50`/`struct-50`, a
lane claimed twice as `lane-L`, a status key `prism-L`
(or `prism-XL`, `prism-XCIX`) never matching member
`prism-50`/`prism-40`/`prism-99` so the blocked member
submitted, a falsified `margin > 50` retuning as
`margin > L` (fingerprint `margin>l`), an L twin
splitting the tie streak, and `phoenix-50` plus its L
twin taking two blind seats. Fullwidth/circled L and
capital homoglyphs (Cyrillic Es glyph C, Greek Chi glyph
X, Greek Mu glyph M, Armenian liwn glyph L) bypassed the
same way.

Fix, fail-closed but case-scoped: a delimited uppercase
canonical roman token (I/V/X/L/C/D/M, value 1..3999)
folds to its exact value before casefold erases the case
that marks it as a numeral, so `L%` = 0.5, `L/2` = 25 and
`L per million` = 0.00005 through the existing numeric
passes. Fullwidth/circled/squared/accented capitals reach
the pass as ASCII via NFKC/NFKD; capital homoglyphs of
the roman letters (Cyrillic/Greek/Coptic/Armenian/
Cherokee/Lisu/small-capitals/enclosed) map to the
uppercase letter first, so a delimited token spelled
with them folds too while a joined spelling still
casefolds to the same lowercase skeleton as before
(all-enclosed PRISM is still the member prism).
Honest behavior preserved: distinct values (50 vs `LX`,
`margin > 50` vs `margin > XL`) stay distinct, lowercase
letters and words (`lane-c`, variable `x`, `mix`, `cm`,
lowercase `iv`/`xl` — the honest labels that kept roman
residual until now) stay words, non-canonical runs
(`IIII`, `IC`, `VV`, `LL`, `MMMM`) stay as spelled, and
joined or digit/dot-adjacent spellings (`prismL`, `L50`,
`5L`, `.L`, `L.5`) stay words; stored proposal/falsifier
text is never rewritten. Fail-closed tradeoff: an
uppercase canonical token that is also an acronym (`CD`,
`MD`, `CM`, `MM`, `XL`, `MIX`) is one identity with its
value. Residual, noted not claimed fixed: crossed P,
squared second screen, squared CJK/katakana, prefix
Arabic percent, hex floats (0x1.8p1), exponents past
999, dotted version chains, lowercase roman numerals
(iv, xl), a bare scale word (hundred alone, `hundred
and first`), dozen, oh-for-zero, parts-per-thousand
phrasing, ppt, ordinal plurals/adverbs (firsts,
firstly), and Vai/runic homoglyphs still differ.

Tests: 203 (197 prior + 6 new; nine prior assertions
updated where they recorded a delimited capital
homoglyph as a plain lowercase letter). Public-safe: no
secrets, no private memory, no invented crew votes.
Helix bounded, Prism blocked (never-pay), Ray final
judge.
