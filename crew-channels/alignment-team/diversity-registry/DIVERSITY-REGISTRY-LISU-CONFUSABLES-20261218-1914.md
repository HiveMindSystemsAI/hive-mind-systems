# Diversity registry Lisu confusables — 2026-12-18 19:14 PST

Probe-demonstrated bypass of the 18:44 code: the `_CONFUSABLES`
table covered Cyrillic/Greek lookalikes (15:14), Greek capitals
(18:14), and Coptic (18:44), but not Lisu. The Fraser (Lisu)
alphabet is built from Latin capitals upright and turned; its 25
upright forms — every Latin capital except Q, which Fraser does
not use — render exactly as those capitals (Lisu ma U+A4DF is the
glyph M, ba U+A4D0 is B, xa U+A4E7 is H, pa U+A4D1 is P, and so
on), and Lisu is unicase (category Lo, no casefold), so nothing
folded them. So "pris" + Lisu ma — visually "prism" — and even a
whole all-Lisu PRISM normalized to Lisu codepoints, a different
identity at every gate. All probe respellings were accepted
against base: `seed-ꓟ`/`struct-ꓐ` duplicating `seed-m`/`struct-b`,
a lane claimed twice under Lisu xa (glyph H), status keys
`prisꓟ` and all-Lisu PRISM never matching member `prism` so the
blocked member submitted, a falsified `fails if margin > 0`
retuning as `fails if ꓟargin > 0` as a supposedly new falsifier,
a `ꓟargin` twin splitting the tie streak, and `member` plus
`ꓟember` taking two blind seats. The mirror inconsistency: a
status spelled `ꓐlocked` was refused as unknown instead of
gating as blocked.

Fix, fail-closed: the 25 Lisu upright letters fold to their
Latin letter in `_CONFUSABLES`. Honest behavior preserved: the
turned (upside-down) Fraser forms (turned A U+A4EF, turned P
U+A4D2, etc.) and the tone marks are not Latin letters and stay
distinct, distinct falsifiers (`margin > 0` vs `ꓟargin < 0`)
stay distinct, and stored proposal/falsifier text is never
rewritten. Residual, noted not claimed fixed: Armenian/Cherokee
homoglyphs and the prior residuals (scientific/hex/fraction/
percent spellings, dotted version chains, number words) still
differ.

Tests: 89 (83 prior + 6 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
