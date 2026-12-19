# Diversity registry Armenian confusables — 2026-12-18 19:44 PST

Probe-demonstrated bypass of the 19:14 code: the `_CONFUSABLES`
table covered Cyrillic/Greek lookalikes (15:14), Greek capitals
(18:14), Coptic (18:44), and Lisu (19:14), but not Armenian.
Armenian small letters render as Latin ones — ցհոօզս read as
ghnoqu, յ is a dotless j, ա renders w, ե renders t, ռ renders
n, ք renders p (font-dependent p/f; p chosen) — and capitals
Տ/Լ render S/L. The UTS #39 whole-script confusables list puts
Armenian gim/za/ho/yi/vo/ra/seh/co/keh/oh against Latin. So
"phoe" + Armenian vo (U+0578) + "ix" — visually "phoenix" —
normalized to Armenian codepoints, a different identity at
every gate. All probe respellings were accepted against base:
`seed-օ`/`struct-ս` duplicating `seed-o`/`struct-u`, a lane
claimed twice under Armenian ho (glyph h), capital tiwn/liwn
duplicating `seed-s`/`struct-l`, a status key `phoeոix` never
matching member `phoenix` so the blocked member submitted, a
falsified `fails if none > 0` retuning as `fails if ոone > 0`
as a supposedly new falsifier, a `ոone` twin splitting the tie
streak, and `phoenix` plus `phoeոix` taking two blind seats.
The mirror inconsistency: a status spelled `blօcked` was
refused as unknown instead of gating as blocked.

Fix, fail-closed: the eleven Armenian small lookalikes fold to
their Latin skeleton in `_CONFUSABLES` (capitals through
casefold), and capital tiwn/liwn fold to `s`/`l` in
`_CAPITAL_CONFUSABLES` before casefold, since their small
forms are not s/l lookalikes. Honest behavior preserved:
non-lookalike Armenian (ben, da, zhe, sha) and small tiwn vs
`s` stay distinct, distinct falsifiers (`none > 0` vs
`ոone < 0`) stay distinct, and stored proposal/falsifier text
is never rewritten. Residual, noted not claimed fixed:
Cherokee homoglyphs and the prior residuals (scientific/hex/
fraction/percent spellings, dotted version chains, number
words) still differ.

Tests: 95 (89 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
