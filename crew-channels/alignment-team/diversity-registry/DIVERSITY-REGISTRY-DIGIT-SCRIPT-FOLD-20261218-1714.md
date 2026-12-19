# Diversity registry digit-script fold — 2026-12-18 17:14 PST

Probe-demonstrated bypass of the 16:44 code (the residual the 16:44
note left open): NFKC folds fullwidth/mathematical digits, but other
Unicode decimal-digit scripts (category Nd — Arabic-Indic,
Devanagari, Bengali, Thai, Extended Arabic-Indic, …) pass through
`_canonical` untouched, so the same number respelled in another
script was a different identity at every gate. All 7 probe respellings
were accepted: `seed-1`/`struct-1` claimed again as
`seed-١`/`struct-١` and `seed-2` as `seed-२` (duplicate basins),
`lane1` claiming twice as `lane١`, a falsified `fails if margin > 0`
retuning with `fails if margin > ٠` and `> 10` as Thai `> ๑๐` (the
identical falsifier counted new, claim back active as version 2), a
`weaver١` twin splitting the tie streak and re-registering with the
same falsifier, and `phoenix1` plus its Arabic-digit twin taking two
expected seats and submitting twice (blind-first edit bypass).

Fix, fail-closed in `_canonical` only: every category-Nd character
folds to its ASCII digit value (`unicodedata.digit`), so identity
keys, lane/basin claims, expected seats, and falsifier fingerprints
all see one number per value. Honest behavior unchanged: distinct
values stay distinct (`seed-1` vs `seed-٢` is a different basin,
`margin > ٠` vs `margin > ١` a different falsifier), digit lookalikes
(0/O, 1/l) stay distinct by design, and stored proposal/falsifier
text is never rewritten — only comparison keys fold. Residual, noted
not claimed fixed: number words/ideographs (e.g. CJK one, category
Lo) and lookalikes outside `_CONFUSABLES` still differ.

Tests: 64 (58 prior + 6 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
