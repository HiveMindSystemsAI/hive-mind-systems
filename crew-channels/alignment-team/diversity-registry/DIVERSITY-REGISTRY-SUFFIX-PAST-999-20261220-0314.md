# Diversity registry suffix-composed past-999 — 2026-12-20 03:14 PST

Probe-demonstrated bypass of the 02:44 code, the
suffix-composed past-999 residual. Earlier residuals
were checked first and skipped honestly: a fraction
remainder (`a dozen and a half` — 12.5 or 18) and
squared CJK/katakana romanization have no one exact
reading (kin is one reading of the kanji; apaato and
apartment both romanize the katakana word; koko/kin/mu
are honest words), dotted `1.2.3` already is `1-2-3`
while `1.02.3` is a distinct version component,
uppercase `MIX` already folds to 1009 while lowercase
`mix` is the honest English word deliberately excepted,
and standalone/scale-adjacent `oh` keeps its
interjection reading. Vai/runic homoglyphs need a
sourced skeleton table, not guessed glyphs. So the
next exact residual was taken.

The 02:44 sentinel claim left power-of-ten compositions
piecewise: `1e1000%` and `%1e1000` normalized to plain
`1e1000` (the sign dropped — a false merge with a
hundredfold value), never `1e998`; `1e1000 thousand`
stayed `1e1000-1000`, never `1e1003`; `1e1000 percent`
and `1e1000 permille` stayed words; `1e-1000%` was
`1e-1000`, never `1e-1002`. All 30 gate trials were
accepted against the 02:44 code: seed/struct spelled
`1e1000%` duplicating `1e998`, a lane claimed twice, a
status key spelled `1e1000%` / `%1e1000` /
`1e1000 thousand` / `1e-1000%` never matching the
member so the blocked member submitted, a falsified
`margin > 1e998` retuned as `> 1e1000%`, a twin
splitting the tie streak, and the plain member plus
its twin taking two blind seats.

Fix: every power-of-ten composition on the sentinel
token shifts the canonical exponent by its exact power
— percent/permille/per-ten-thousand signs suffix or
prefix (Arabic signs included, ASCII prefix signs
modulo-guarded as before), a scale word
(hundred..quadrillion), the percent/permille/permyriad
words, and per-scale words/abbreviations — chaining
(`1e1000% thousand` = `1e1001`, `1e1000 thousand
thousand` = `1e1006`), and a shift landing back within
+-999 expands like the plain spelling (`1e1000%` is
one identity with the expanded `1e998`). Honest
behavior preserved: distinct values (`1e1000`,
`2e1000%`) stay distinct, modulo/chain lookalikes
(`1e1000%5`, `1e1000%%`, `%%1e1000`, `count %1e1000`)
stay piecewise, joined letters (`1e1000thousand`,
`1e1000 thousandx`) stay words, count-unit
compositions (`1e1000 dozen`, a mantissa multiplier,
not an exponent shift) stay piecewise, and stored
proposal/falsifier text is never rewritten. Two prior
assertions encoding the piecewise prefix residual
(`seed-%1e1000`, `seed-` + Arabic percent + `1e1000`
normalizing to `seed-1e1000`) now expect the shifted
value.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization, dotted
version chains, the numeral reading of `mix` (1009),
standalone/scale-adjacent oh-for-zero, Vai/runic
homoglyphs, count-unit/fraction compositions on
past-999 forms (`1e1000 dozen`, `1e1000/10`), the
plain expanded spelling (1 followed by 1000 zeros),
and hex-float exponents past 999 still differ.

Tests: 473 (467 prior + 6 new; 2 prior prefix-percent
assertions updated to the shifted value).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
