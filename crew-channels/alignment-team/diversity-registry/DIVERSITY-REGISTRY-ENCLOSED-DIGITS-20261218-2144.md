# Diversity registry enclosed digits — 2026-12-18 21:44 PST

Probe-demonstrated bypass of the 21:14 code: NFKC folds circled
digits 0-20 (U+2460.., U+24EA), parenthesized digits, and
digit-full-stop to their value, and Nd digit scripts fold in
`_canonical` (17:14), but 61 enclosed digit forms stay
themselves — negative circled 11-20 (U+24EB..U+24F4) and 0
(U+24FF), double circled 1-10 (U+24F5..U+24FE), dingbat
circled / negative circled / sans-serif 1-10
(U+2776..U+2793) and sans-serif 0 (U+1F10B/C), and circled
10-80 on black square (U+3248..U+324F). They are category No,
so alphanumeric: unlike the 21:14 enclosed letters they did
not vanish, they survived as a distinct identity. Candidate
classes checked and already handled: circled/parenthesized
digits and digit-full-stop (NFKC folds), superscript/subscript
and modifier letters (NFKC folds), parenthesized letters
(NFKC `(p)`, normalizing to `p`), small capitals (folded).
All probe respellings were accepted against base:
`seed-` + dingbat negative-circled 1 / `struct-` + negative
circled 11 duplicating `seed-1`/`struct-11`, a lane claimed
twice as `lane` + negative-circled 1, a status key `prism` +
negative-circled 1 never matching member `prism1` so the
blocked member submitted, a falsified `margin > 0` retuning
as `margin >` negative-circled 0 as a supposedly new
falsifier, an enclosed-digit twin splitting the tie streak,
`phoenix1` plus its enclosed twin taking two blind seats, and
`seed-` + circled-10-on-black-square duplicating `seed-10`.

Fix, fail-closed: the 61 enclosed forms fold to their numeric
value in `_CONFUSABLES` — the same skeleton NFKC already gives
the circled forms — and `_normalize_numbers` then treats the
value as a number. Honest behavior preserved: distinct values
(1 vs negative-circled 2) stay distinct, distinct falsifiers
(`margin > 0` vs `margin >` negative-circled 1) stay distinct,
and stored proposal/falsifier text is never rewritten.
Residual, noted not claimed fixed: non-enclosed number forms
(Ethiopic/Tamil numbers, CJK number ideographs), Vai/runic
homoglyphs, multi-letter squared words (FREE, OK, SOS), and
the prior residuals (scientific/hex/fraction/percent
spellings, dotted version chains, number words) still differ.

Tests: 119 (113 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
