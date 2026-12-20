# Diversity registry count/fraction past-999 — 2026-12-20 03:44 PST

Probe-demonstrated bypass of the 03:14 code, the
count-unit/fraction past-999 residual. Earlier
residuals were checked first and skipped honestly: a
fraction remainder (`a dozen and a half` — 12.5 or
18) and squared CJK/katakana romanization have no
one exact reading, dotted `1.2.3` already is `1-2-3`
while `1.02.3` is a distinct version component,
uppercase `MIX` already folds to 1009 while lowercase
`mix` is the honest English word deliberately
excepted, and standalone/scale-adjacent `oh` keeps
its interjection reading. Vai/runic homoglyphs need a
sourced skeleton table, not guessed glyphs. The plain
expanded spelling and hex-float past 999 are exact
but separate residuals — one improvement per cycle.
So the next exact residual was taken.

The sentinel claim left mantissa compositions
piecewise: `1e1000 dozen` stayed `1e1000-12`, never
`12e1000`; `1e1000 gross` stayed `1e1000-144`, never
`144e1000`; `1e1000/10` stayed `1e1000-10`, never
`1e999`; `1e1000/2` never `5e999`. All 30 gate trials
were accepted against the 03:14 code: seed/struct
spelled `1e1000 dozen` duplicating `12e1000`, a lane
claimed twice, a status key spelled
`1e1000 dozen` / `1e1000 gross` / `1e1000/10` /
`1e1000/2` never matching the member so the blocked
member submitted, a falsified `margin > 12e1000`
retuned as `> 1e1000 dozen`, a twin splitting the tie
streak, and the plain member plus its twin taking
two blind seats.

Fix: a count unit (pair/dozen/baker's dozen/gross/
small/great gross/score/century/myriad) multiplies
the canonical mantissa by its exact value, and a
fraction slash or per-count-unit phrase divides it,
claimed only when the quotient is an exact
terminating decimal — the denominator's non-2/5 part
must divide the mantissa exactly (`3e1000/12` =
`25e998`, `1e1000 per pair` = `5e999` expanded) —
chaining with the 03:14 exponent shifts
(`1e1000 dozen thousand` = `12e1003`,
`1e1000/10/2` = `5e998`). String arithmetic
throughout, so a mantissa with thousands of digits
rescales instead of hitting the int-conversion
limit. Honest behavior preserved: distinct values
stay distinct, a non-terminating quotient
(`1e1000/3`, `1e1000/6`, `1e1000 per dozen`) stays
piecewise (no finite decimal mantissa to merge
into), a zero denominator, plurals/lookalikes
(`dozens`, `dozenx`), joined letters
(`1e1000dozen`), and a trailing remainder
(`1e1000 dozen and one`) stay distinct, and stored
proposal/falsifier text is never rewritten. One prior
assertion encoding the piecewise residual
(`seed-1e1000 dozen` normalizing to `seed-1e1000-12`)
now expects the folded value.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization, dotted
version chains, the numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero, Vai/runic
homoglyphs, non-terminating past-999 quotients, the
plain expanded spelling (1 followed by 1000 zeros),
and hex-float exponents past 999 still differ.

Tests: 479 (473 prior + 6 new; 1 prior count-unit
assertion updated to the folded value).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
