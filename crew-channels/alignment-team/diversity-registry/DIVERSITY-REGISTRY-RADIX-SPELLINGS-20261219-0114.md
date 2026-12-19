# Diversity registry radix spellings — 2026-12-19 01:14 PST

Probe-demonstrated bypass of the 00:44 code: 0x10 is the value
16, 0b1010 is 10, and 0o17 is 15, but the numeric fold folded
only the leading zero and the radix letters survived as a
letter-plus-digits identity — the hex residual named since
17:44. All probe respellings were accepted against base:
`seed-0x10`/`struct-0b1010` duplicating `seed-16`/`struct-10`,
a lane claimed twice as `lane0x10`, a status key `prism0x10`
never matching member `prism16` so the blocked member
submitted, a falsified `margin > 16` retuning as
`margin > 0x10` and `margin > 10` as `margin > 0b1010`, a
radix twin splitting the tie streak, and `phoenix16` plus its
radix twin taking two blind seats. Mixed numbers (`1 1/2`)
and the percent word (`50 percent`) were also probed and
still differ; they stay residuals, not this cycle's class.

Fix, fail-closed: `_normalize_numbers` now folds a 0x/0b/0o
literal to its exact value (Cyrillic-kha spelling included,
since confusable folding runs first), after the thousands
pass and before scientific notation/fractions/percent so
`0x1e3` = 483 (hex digits, not 0x1000), `0x10/2` = 8, and
`0x10%` = 0.16. Honest behavior preserved: distinct values
(16 vs `0x11`) stay distinct, distinct falsifiers
(`margin > 16` vs `margin > 0x11`) stay distinct, a prefix
with no valid digits (`0xZZ`) or an invalid digit for the
radix (`0b2`, `0o8`, `0b10102`) is not a literal and stays a
word, dotted chains (`0x10.5`) are left untouched rather
than half-folded, literals past 999 digits are left as
spelled rather than expanding into a huge identity, and
stored proposal/falsifier text is never rewritten. A
radix-looking label (0x10) is one identity with its value
(16) — the fail-closed direction. Residual, noted not
claimed fixed: crossed P, squared second screen, squared
CJK/katakana, mixed numbers (1 1/2), the percent word
(50 percent), prefix Arabic percent, hex floats (0x1.8p1),
exponents past 999, dotted version chains, and Vai/runic
homoglyphs still differ.

Tests: 161 (155 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
