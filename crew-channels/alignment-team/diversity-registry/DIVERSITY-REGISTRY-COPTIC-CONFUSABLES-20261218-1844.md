# Diversity registry Coptic confusables — 2026-12-18 18:44 PST

Probe-demonstrated bypass of the 18:14 code: the `_CONFUSABLES`
table covered Cyrillic/Greek lookalikes (15:14) and Greek capitals
(18:14), but not Coptic — a Greek-derived script whose letters
render as Latin ones. Coptic small mi (U+2C99) renders m, ni
(U+2C9B) n, vida (U+2C83) b, hate (U+2C8F) h, ro (U+2CA3) p, sima
(U+2CA5) c, tau (U+2CA7) t, alfa/eie/iauda/kapa/o/khi/oou render
a/e/i/k/o/x/w, small ua (U+2CA9) renders u, and capital ua
(U+2CA8) renders Y while casefolding to small ua. So "pris" +
Coptic mi — visually "prism" — normalized to "pris" + mi, a
different identity at every gate. All probe respellings were
accepted against base: `seed-ⲙ`/`struct-ⲃ` duplicating
`seed-m`/`struct-b`, a lane claimed twice under Coptic hate, a
status key `prisⲙ` never matching member `prism` so the blocked
member submitted, a falsified `fails if margin > 0` retuning as
`fails if ⲙargin > 0` as a supposedly new falsifier, a `ⲙargin`
twin splitting the tie streak, `member` plus `ⲙember` taking two
blind seats, and `seed-Ⲩ` duplicating `seed-y`. The mirror
inconsistency: a status spelled `ⲃlocked` was refused as unknown
instead of gating as blocked.

Fix, fail-closed: the fifteen Coptic small lookalikes fold to
their Latin skeleton in `_CONFUSABLES` (capitals casefold to the
small forms, so they fold too), and capital ua folds to "y" in
`_CAPITAL_CONFUSABLES` before casefold, since small ua is "u".
Honest behavior preserved: non-lookalike Coptic (gamma, dalda,
ksi, pi, phi, psi) stays distinct, small ua (`u`) vs `y` stays
distinct, distinct falsifiers (`margin > 0` vs `ⲙargin < 0`)
stay distinct, and stored proposal/falsifier text is never
rewritten. Residual, noted not claimed fixed: Armenian/Cherokee/
Lisu homoglyphs and the prior residuals (scientific/hex/fraction/
percent spellings, dotted version chains, number words) still
differ.

Tests: 83 (77 prior + 6 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
