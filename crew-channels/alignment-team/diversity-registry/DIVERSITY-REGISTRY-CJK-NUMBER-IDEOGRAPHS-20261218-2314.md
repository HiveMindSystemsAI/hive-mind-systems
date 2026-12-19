# Diversity registry CJK number ideographs — 2026-12-18 23:14 PST

Probe-demonstrated bypass of the 22:44 code: every Unicode
number character was said to fold to its value (22:14), but
that fold keyed on the three number categories (Nd/No/Nl).
81 characters carry a Unicode numeric value in a letter
category (Lo) — CJK one/two/…/ten/hundred/thousand/
ten-thousand (一二三四五六七八九十百千万), the formal financial
forms (壹=1, 贰=2, 拾=10, 佰=100, 仟=1000), zero (零), and
compatibility/rare variants — so they survived as a distinct
identity, the residual named in the 22:14/22:44 notes. All
probe respellings were accepted against base: `seed-` + CJK
one / `struct-` + CJK ten duplicating `seed-1`/`struct-10`,
a lane claimed twice as `lane` + CJK one, a status key
`prism` + CJK one (normalized `prism一`) never matching
member `prism1` so the blocked member submitted, a falsified
`margin > 0` retuning as `margin >` CJK zero (fingerprint
`margin>零`), a CJK-number twin splitting the tie streak,
and `phoenix1` plus its CJK twin taking two blind seats.

Fix, fail-closed: `_canonical` now folds by the numeric
property itself, not the category — `_numeric_skeleton`
(which returns non-numeric characters unchanged) applies to
every character, so Nd/No/Nl plus the 81 Lo CJK number
ideographs share the one identity rule. Honest behavior
preserved: distinct values (1 vs CJK two) stay distinct,
distinct falsifiers (`margin > 0` vs `margin >` CJK one)
stay distinct, non-numeric ideographs (人, person) are not
folded, and stored proposal/falsifier text is never
rewritten. The two prior tests asserting CJK one stayed
distinct (the old residual) now assert a non-numeric
ideograph only. Residual, noted not claimed fixed: crossed
P, squared second screen, squared CJK/katakana,
vulgar-fraction spelling, scientific/hex/percent spellings,
dotted version chains, and Vai/runic homoglyphs still
differ.

Tests: 137 (131 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
