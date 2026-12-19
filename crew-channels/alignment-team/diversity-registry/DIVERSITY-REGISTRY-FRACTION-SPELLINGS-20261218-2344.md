# Diversity registry fraction spellings — 2026-12-18 23:44 PST

Probe-demonstrated bypass of the 23:14 code: vulgar fractions
are number characters with a numeric value (½ = 0.5, ¼ = 0.25),
so the numeric fold was said to cover every number character —
but `_canonical` runs NFKC first, and NFKC respells them as
digit + fraction slash + digit (`1⁄2`), so the fold never sees
the character. Typed fractions (`1/2`, `2/4`) likewise never
folded to their value — the residual named in the
22:14/22:44/23:14 notes. All probe respellings were accepted
against base: `seed-½`/`struct-¼` duplicating
`seed-0.5`/`struct-0.25`, typed `seed-2/4` duplicating
`seed-0.5`, a lane claimed twice as `lane½`, a status key
`prism½` (normalized `prism1-2`) never matching member
`prism0.5` so the blocked member submitted, a falsified
`margin > 0.5` retuning as `margin > ½` (fingerprint
`margin>12` — the fraction slash dropped out) and as typed
`margin > 1/2`, a vulgar-fraction twin splitting the tie
streak, and `phoenix0.5` plus its vulgar twin taking two
blind seats.

Fix, fail-closed: `_normalize_numbers` now folds a
digit-slash-digit fraction (solidus, fraction slash, division
slash, or division sign) to its exact value before the
numeric pass — terminating values spell exactly (⅛ = 0.125),
non-terminating as the shortest round-tripping float (⅓ =
0.3333333333333333, the same skeleton the numeric fold gives
a one-third character). Honest behavior preserved: distinct
values (0.5 vs ⅓) stay distinct, distinct falsifiers
(`margin > 0.5` vs `margin > ¼`) stay distinct, division by
zero (`1/0`) and slash chains (dates, `12/18/2026`) are left
untouched rather than half-folded, and stored
proposal/falsifier text is never rewritten. A ratio label
(3/4) is one identity with its value (0.75) — the fail-closed
direction. Residual, noted not claimed fixed: crossed P,
squared second screen, squared CJK/katakana, mixed numbers
(1 1/2), scientific/hex/percent spellings, dotted version
chains, and Vai/runic homoglyphs still differ.

Tests: 143 (137 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
