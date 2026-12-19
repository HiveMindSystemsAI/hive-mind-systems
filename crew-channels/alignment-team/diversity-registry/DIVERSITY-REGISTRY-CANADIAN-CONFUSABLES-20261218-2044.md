# Diversity registry Canadian Aboriginal confusables — 2026-12-18 20:44 PST

Probe-demonstrated bypass of the 20:14 code: the `_CONFUSABLES`
table covered Cyrillic/Greek/Coptic/Lisu/Armenian/Cherokee
lookalikes but not Canadian Aboriginal syllabics — the residual
named in the 20:14 note. The Unicode confusables data maps
exactly six syllabics to Latin small letters: ka (U+1472) and
aivilik b (U+15AF) render b, ko (U+146F) renders d, and sayisi
yi (U+1541), hk (U+157D), and full stop (U+166E) render x. So
"phoeni" + sayisi yi — visually "phoenix" — normalized to
Canadian codepoints, a different identity at every gate. All
probe respellings were accepted against base: `seed-ᑲ`/`struct-ᑯ`
duplicating `seed-b`/`struct-d`, a lane claimed twice under
Canadian ka (glyph b), a status key `phoeniᕁ` never matching
member `phoenix` so the blocked member submitted, a falsified
`box > 0` retuning as Canadian `ᑲoᕁ > 0` as a supposedly new
falsifier, a `ᑲoᕁ` twin splitting the tie streak, and `phoenix`
plus `phoeniᕽ` taking two blind seats. The mirror
inconsistency: a status spelled `ᑲlocked` was refused as
unknown instead of gating as blocked. Full stop is category Po,
so it also vanished as punctuation: `phoeni᙮` normalized to
plain `phoeni`, not `phoenix`.

Fix, fail-closed: the six Canadian lookalikes fold to their
Latin skeleton in `_CONFUSABLES`. Canadian syllabics are unicase
(Lo/Po, no casefold), so they fold directly with no
`_CAPITAL_CONFUSABLES` entry; folding full stop to "x" also
stops it vanishing as punctuation. Honest behavior preserved:
non-lookalike syllabics (a, ki, ta) stay distinct, distinct
falsifiers (`box > 0` vs `ᑲoᕁ < 0`) stay distinct, and stored
proposal/falsifier text is never rewritten. Residual, noted not
claimed fixed: Vai homoglyphs and the prior residuals
(scientific/hex/fraction/percent spellings, dotted version
chains, number words) still differ.

Tests: 107 (101 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
