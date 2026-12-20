# Diversity registry hex-float past 999 — 2026-12-20 04:44 PST

Probe-demonstrated bypass of the 04:14 code, the
hex-float past-999 residual. Earlier residuals
were checked first and skipped honestly: a fraction
remainder (`a dozen and a half` — 12.5 or 18) and
squared CJK/katakana romanization have no one exact
reading, dotted `1.2.3` already is `1-2-3` while
`1.02.3` is a distinct version component, uppercase
`MIX` already folds to 1009 while lowercase `mix` is
the honest English word deliberately excepted, and
standalone/scale-adjacent `oh` keeps its
interjection reading. Vai/runic homoglyphs need a
sourced skeleton table, not guessed glyphs. A
non-terminating past-999 quotient (`1e1000/3`) has
no finite decimal mantissa. An expanded denominator
(1 over the expanded spelling) is exact but a
separate residual — one improvement per cycle. So
the next exact residual was taken.

Hex floats folded since 22:14, but an exponent past
+-999 stayed as spelled: `0x1p1000` never matched
2**1000 spelled out, `0x1p-1000` never matched its
exact decimal, `0x1.8p1000` never matched 3*2**999,
a zero mantissa at a huge exponent was not `0`, and
a hex mantissa of 5**1000 at p1000 never matched
`1e1000` (the scientific pass claimed an e-digit run
inside the long mantissa as its own past-999 token).
All 30 gate trials were accepted against the 04:14
code: seed/struct spelled hex duplicating the plain
value, a lane claimed twice, a status key spelled
hex never matching the member so the blocked member
submitted, a falsified falsifier retuned as the hex
spelling, a twin splitting the tie streak, and the
plain member plus its twin taking two blind seats.

Fix: hex floats claim before the scientific pass,
and the exact dyadic value claims like its plain
spelling — sentinel-encoded when its canonical
decimal exponent is past +-999, so the 03:14/03:44
compositions apply to it too (the 5**1000-mantissa
hex dozen = `12e1000`, hex percent = `1e998`, hex
`/10` = `1e999`; `0x1p1000 dozen` is 12*2**1000).
A zero mantissa is `0` at any exponent. The
expansion stays bounded: a mantissa past 999 hex
digits (as before) or an effective binary exponent
(p less four per fraction digit) past +-3999 stays
as spelled rather than minting a huge identity from
a short token (`0x1p100000`), and an exponent with
thousands of digits stays spelled instead of hitting
the int-conversion limit. Honest behavior preserved:
distinct values stay distinct, joined letters
(`0x1p1000x`, `0x1p1000th`), a dotted tail, and a
trailing remainder stay distinct, and stored
proposal/falsifier text is never rewritten. Two
22:14 distinct-value assertions that named the old
piecewise spellings of `0x1.8p1000` / `0x1p-1000`
now name their exact values (still distinct).

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, non-terminating past-999
quotients, an expanded denominator (1 over the
expanded spelling), and hex-float effective
exponents past +-3999 still differ.

Tests: 491 (485 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
