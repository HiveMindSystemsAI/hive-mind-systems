# Diversity registry Cherokee confusables — 2026-12-18 20:14 PST

Probe-demonstrated bypass of the 19:44 code: the `_CONFUSABLES`
table covered Cyrillic/Greek/Coptic/Lisu/Armenian lookalikes but
not Cherokee — the residual named in the 19:44 note. Sequoyah's
syllabary borrowed Latin shapes, and the Unicode confusables data
maps Cherokee go/yv/tli/a/gv/nah/mi/gu/tso/tle/lu/tlv/e/du/i/tse/
la/gi/no to Latin capitals A B C D E G H J K L M P R S T V W Y Z,
si/tsu/ni/yo/v to small b/d/h/h/i, and sv/mu/ta/tsa/wa/yu/lo/de/
tla to the same glyphs as e/gi/la/nah/du/tle (r/y/w/g/s/l). So
"pris" + Cherokee lu (U+13B7, glyph M) — visually "prism" —
normalized to Cherokee codepoints, a different identity at every
gate. All probe respellings were accepted against base:
`seed-Ꮇ`/`struct-Ꮲ` duplicating `seed-m`/`struct-p`, a lane
claimed twice under Cherokee mi (glyph H), a status key `prisᎷ`
never matching member `prism` so the blocked member submitted, a
falsified `margin > 0` retuning as Cherokee `ᎷᎪrgin > 0` as a
supposedly new falsifier, a `Ꮇargin` twin splitting the tie
streak, and `member` plus `Ꮇember` taking two blind seats. The
mirror inconsistency: a status spelled `blockᎬd` was refused as
unknown instead of gating as blocked.

Fix, fail-closed: the 33 Cherokee capital-form lookalikes fold to
their Latin skeleton in `_CONFUSABLES`. Cherokee casefold is
unusual — capitals fold to themselves and small letters (U+AB70
block) fold up to the capital form — so keying the capital forms
covers both cases with no `_CAPITAL_CONFUSABLES` entry. Honest
behavior preserved: non-lookalike Cherokee (ka, he, qua) stays
distinct, the digit lookalikes (se = 4, wv = 6) stay distinct by
the standing digit-lookalike rule, distinct falsifiers
(`margin > 0` vs `ᎷᎪrgin < 0`) stay distinct, and stored
proposal/falsifier text is never rewritten. Residual, noted not
claimed fixed: Canadian Aboriginal homoglyphs and the prior
residuals (scientific/hex/fraction/percent spellings, dotted
version chains, number words) still differ.

Tests: 101 (95 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
