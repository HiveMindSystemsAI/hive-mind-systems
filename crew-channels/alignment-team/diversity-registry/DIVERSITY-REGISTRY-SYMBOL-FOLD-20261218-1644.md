# Diversity registry falsifier symbol fold — 2026-12-18 16:44 PST

Probe-demonstrated bypass of the 16:14 code: identity spelling and
exact types were gated, but the retune falsifier fingerprint kept
every Unicode symbol-category character while dropping punctuation,
so cosmetic symbol respellings made the identical falsifier "new"
and a falsified hypothesis cycled back active as version 2. All 12
probe respellings were accepted: the same falsifier plus a star,
an emoji, a currency sign, or a degree sign; and the same claim in
typographic math spelling — `≤` for `<=`, `≥` for `>=`, `≠` for
`!=`, minus sign (U+2212) for hyphen, `×`/`÷` for `*/`, `≈` for
`~=`, `√` for `sqrt`.

Fix, fail-closed in `_falsifier_fingerprint` only: typographic math
symbols fold to their ASCII claim spelling (`_SYMBOL_FOLD`:
relations, arrows, logic, `√`→`sqrt`, `∞`→`inf`, minus→hyphen),
and only alphanumerics plus the ASCII claim set `<>=!+*/%&|^~`
survive — every other symbol drops like the punctuation it
decorates. The fold runs before `_canonical`, because NFKD
decomposes `≠` to `=` plus combining long solidus overlay (U+0338,
an Mn mark canonicalization drops), which would erase the negation
and fingerprint `margin ≠ 0` as `margin = 0`; the decomposed
spelling (base + U+0338 typed out) folds the same way. Honest
behavior unchanged: distinct claim symbols stay distinct (`>` vs
`<`, `!=` vs `=`, `<=` vs `<`, `*` vs `+`, `&` vs `|`), genuinely
new falsifiers register, stored falsifier text is never rewritten,
symbol-only falsifiers are still refused. Fail-closed tradeoff:
falsifiers differing only by a non-claim symbol (currency, degree,
star) are one claim here. Residual, noted not claimed fixed: exotic
math symbols outside the table drop and collide rather than
distinguish; lookalikes outside `_CONFUSABLES` and non-ASCII digit
scripts still differ.

Tests: 58 (52 prior + 6 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
