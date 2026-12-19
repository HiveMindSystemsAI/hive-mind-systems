# Diversity registry squared words — 2026-12-18 22:44 PST

Probe-demonstrated bypass of the 22:14 code: single enclosed
letters fold (21:14), enclosed digits fold (21:44), and every
Unicode number character folds to its value (22:14), but
multi-letter squared words — category So, left as themselves
by NFKC — vanished as non-alphanumeric, the residual named in
the 21:14/22:14 notes. NFKC folds squared HV/MV/SD/SS/PPV/WC
(U+1F14A..) to their letters, but not negative squared
IC/PA/SA/AB/WC, squared CL/COOL/FREE/ID/NEW/NG/OK/SOS/UP!/VS,
or the broadcast squared forms (3D, 2K/4K/8K, 5.1/7.1/22.2,
60P/120P, small d, HC, HDR, HI-RES, LOSSLESS, SHV, UHD, VOD)
— 32 characters in all. All probe respellings were accepted
against base: `seed-` + squared FREE / `struct-` + squared OK
duplicating `seed-free`/`struct-ok` (both normalized to plain
`seed`/`struct`), a lane claimed twice as `lane` + squared
FREE, a status key `prism` + squared FREE (normalized
`prism`) never matching member `prismfree` so the blocked
member submitted, a falsified `free > 0` retuning as
squared-FREE `> 0` (fingerprint `>0`), a squared-word twin
splitting the tie streak, `phoenixfree` plus its squared
twin taking two blind seats, and squared 8K/5.1 duplicating
`seed-8k`/`struct-5.1`.

Fix, fail-closed: `_CONFUSABLES` now folds each of the 32
forms to the word it renders (`free`, `ok`, `8k`, `5.1`,
`hi-res`, ...), the same skeleton NFKC already gives the
HV..WC forms, and `_normalize_numbers` then treats 5.1/22.2
as numbers. Honest behavior preserved: distinct words
(FREE vs OK) stay distinct, distinct falsifiers (`free > 0`
vs squared-OK `> 0`) stay distinct, and stored
proposal/falsifier text is never rewritten. The one prior
test asserting squared FREE stayed distinct (the old
residual) now asserts crossed P only. Residual, noted not
claimed fixed: crossed P (a no-parking sign, not the letter
P), squared second screen (no plain-text spelling), squared
CJK/katakana, and the prior residuals (CJK number
ideographs in letter categories, vulgar-fraction spelling,
scientific/hex/percent spellings, dotted version chains,
Vai/runic homoglyphs) still differ.

Tests: 131 (125 prior + 6 new). Public-safe: no secrets, no
private memory, no invented crew votes. Helix bounded, Prism
blocked (never-pay), Ray final judge.
