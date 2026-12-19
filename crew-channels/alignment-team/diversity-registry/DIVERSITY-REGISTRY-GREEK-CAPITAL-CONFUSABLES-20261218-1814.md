# Diversity registry Greek-capital confusables — 2026-12-18 18:14 PST

Probe-demonstrated bypass of the 17:44 code: the `_CONFUSABLES`
table is applied after casefold, and its comment claimed lowercase
entries also cover capitals. That is false for Greek capitals whose
glyph is a Latin capital while the lowercase glyph is not: Beta
(U+0392, glyph B) casefolds to unmapped beta, Zeta (U+0396, glyph
Z) to unmapped zeta, Eta (U+0397, glyph H) to unmapped eta, Mu
(U+039C, glyph M) to mu, which maps to "u", Nu (U+039D, glyph N)
to nu, which maps to "v", and Upsilon (U+03A5, glyph Y) to
upsilon, which maps to "u". So "pris" + Greek capital Mu —
visually PRISM in an all-caps label — normalized to "prisu", a
different identity at every gate. All probe respellings were
accepted against base: `seed-Μ`/`struct-Β` duplicating
`seed-m`/`struct-b`, a lane claimed twice under capital Eta, a
status key `prisΜ` never matching member `prism` so the blocked
member submitted, a falsified `fails if margin > 0` retuning as
`fails if Μargin > 0` as a supposedly new falsifier, a `Μargin`
twin splitting the tie streak, and `member` plus `Μember` taking
two blind seats. The mirror inconsistency: a status spelled
`Βlocked` was refused as unknown instead of gating as blocked.

Fix, fail-closed: the six Greek capitals fold to their Latin
lookalike in a new `_CAPITAL_CONFUSABLES` table applied before
casefold; decomposition and mark-dropping now run before casefold
too, so accented capitals (Eta with tonos, U+0389) fold as well.
Honest behavior preserved: lowercase Greek keeps its prior
mapping (mu -> "u", lowercase beta unmapped), so `seed-μ` vs
`seed-m` and `seed-β` vs `seed-b` stay distinct — the capital
impersonates a Latin capital, the lowercase does not impersonate
m/b — distinct falsifiers (`margin > 0` vs `Μargin < 0`) stay
distinct, and stored proposal/falsifier text is never rewritten.
Residual, noted not claimed fixed: capital homoglyphs in other
scripts (Armenian, Cherokee, Lisu) and the prior residuals
(scientific/hex/fraction/percent spellings, dotted version
chains, number words) still differ.

Tests: 77 (71 prior + 6 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
