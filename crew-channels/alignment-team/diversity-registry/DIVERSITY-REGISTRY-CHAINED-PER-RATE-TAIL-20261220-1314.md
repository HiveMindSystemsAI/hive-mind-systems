# Diversity registry chained per rate tail — 2026-12-20 13:14 PST

Probe-demonstrated bypass of the 12:44 code, a
chained `per` after a per-cent/per-mille tail
(`480 per 2 per cent per two`), the preferred
residual from the 12:44 cycle.

Before, the joined rate words chained exactly
(`480 per 2 percent per two` = 12000,
`480 per 2 permille per two` = 120000,
`480 per 2 per myriad per two` = 1200000), but
the spaced `per cent` / `per mille` spelling and
every plural tail (`percents`, `per cents`,
`permilles`, `per milles`, `permyriads`,
`per myriads`) did not count as a numerator
ending, so the chained divisor folded to a
literal `per 2` after the quotient:
`480 per 2 per cent per two` never matched 12000,
`480 per 24 per cent per two` was not 1000,
`480 per 2.5 per cent per two` was not 9600,
`480 per 1,000 per cent per two` was not 24,
`480 per 2 per mille per two` was not 120000,
and `480 per 2 percents per two` was not 12000.
All 36 gate trials were accepted against the
12:44 code: seed/struct spelled that way
duplicating the plain basin, a lane claimed
twice, a status key spelled that way never
matching the member so the blocked member
submitted, a falsified falsifier retuned as the
respelling, a twin splitting the tie streak, and
the plain member plus its twin taking two blind
seats.

Fix: a rate-word tail right before a chained
`per` counts as a numerator ending in every
spelling the tail itself folds in — joined
`percent`/`permille`/`permyriad` (already
counted) plus the spaced `per cent` /
`per mille` / `per myriad` (spaces/hyphens only,
as the rate-word passes claim them) and every
plural — so the chained divisor divides exactly
as after the joined spelling
(`480 per 2 per cent per two` = 12000,
`480 per 2 per mille per two` = 120000,
`480 per 2 per cent per dozen` = 2000,
`2 per cent per two` = 0.01). Honest behavior
preserved: a bare chained `per cent` / `per mille`
stays percent/permille of the quotient
(`480 per 2 per cent per cent` = 240,
`480 per 2 per cent per mille` = 24); a bare
`cent`/`mille` with no `per` (`2 cent per two`),
an underscore/tab/comma join (`per_cent`,
tab-joined `per cent`, `per cent, per two`), a
lookalike (`per center`, `per mill`,
`per million`), a tail with no value before it
(`eggs per cent per two` spells back piecewise,
as `eggs percent per two` already did), a plain
digit or zero chained divisor
(`480 per 2 per cent per 1,000`,
`480 per 2 per cent per zero`), a composing
count word after the tail
(`480 per 2 per cent dozen`), distinct values,
and a zero divisor stay distinct, and stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent
oh-for-zero, Vai/runic homoglyphs, hex-float
effective exponents past +-3999, a composing
count/scale word after an attached sign
(`480 per 1000/3% dozen`,
`480 per minus 1000/3% dozen`), a per-fraction
divisor with a scale-word numerator
(`480 per 1 thousand/3`), and a composing
count-unit divisor percent tail
(`480 per dozen dozen%`) still differ.

Tests: 593 (587 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
