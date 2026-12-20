# Diversity registry expanded denominator — 2026-12-20 05:14 PST

Probe-demonstrated bypass of the 04:44 code, the
expanded-denominator residual. Earlier residuals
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
no finite decimal mantissa, and a hex-float
effective exponent past +-3999 stays spelled
(bounded expansion). So the next exact residual was
taken.

The plain expanded spelling canonicalized since
04:14, but a fraction over it stayed piecewise: 1
over the expanded `1e1000` normalized as `1-1e1000`,
never `1e-1000`; 1 over the expanded `1e-1000` never
matched `1e1000`; the expanded spelling over itself
was not `1`; 1 over the grouped expanded spelling
never matched `1e-1002`; and 1 over 25 followed by
999 zeros (canonical exponent 999, so no sentinel
claim) spelled its quotient out instead of matching
`4e-1001` — while 1 over 3 followed by 999 zeros
folded through the plain fraction pass to plain
`0`, a false merge. All 30 gate trials were accepted
against the 04:44 code: seed/struct spelled over the
expanded denominator duplicating the plain value, a
lane claimed twice, a status key spelled that way
never matching the member so the blocked member
submitted, a falsified falsifier retuned as that
spelling, a twin splitting the tie streak, and the
plain member plus its twin taking two blind seats.

Fix: a fraction whose denominator is the expanded
spelling (a plain/grouped token past 999 digits, or
the same sentinel value in scientific/hex spelling)
or a scientific denominator whose quotient lands
past +-999 claims its exact quotient as the same
sentinel token when the quotient terminates, before
the composition loop, so the 03:14/03:44
compositions apply to the quotient with plain
precedence (1 over expanded dozen = `12e-1000`,
thousand = `1e-997`, percent = `1e-1002`, per pair
= `5e-1001`, as `1/1000 dozen` = 0.012). A
non-terminating quotient stays piecewise with both
operands sentinel-encoded — never the
float-underflow `0`, and no later pass can claim it.
A sentinel in denominator position takes no
composition of its own, so a slash chain (`1` over
expanded `/2`) is not half-folded into 1 over half
the denominator. Bounded: a mantissa past 2000
digits, or both exponents past 15 digits, stays
piecewise. Honest behavior preserved: distinct
values stay distinct, slash chains, a signed or
bare-decimal denominator, a mixed sum over the
expanded denominator, joined letters, and a trailing
remainder stay distinct, and stored
proposal/falsifier text is never rewritten.

Residual, noted not claimed fixed: a fraction
remainder, squared CJK/katakana romanization,
dotted version chains, the numeral reading of
`mix` (1009), standalone/scale-adjacent oh-for-zero,
Vai/runic homoglyphs, non-terminating past-999
quotients, hex-float effective exponents past
+-3999, and a mixed sum over an expanded
denominator still differ.

Tests: 497 (491 prior + 6 new).
Public-safe: no secrets, no private memory, no
invented votes. Crew honesty: Prism blocked
(never-pay), Helix bounded, Ray final judge.
