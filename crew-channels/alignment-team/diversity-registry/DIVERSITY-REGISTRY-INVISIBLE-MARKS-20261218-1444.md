# Diversity registry invisible-marks hardening — evolve 2026-12-18 14:44 PST

Probe first, against the 14:14 head (c9a779d): `_canonical` dropped
only category Cf (13:44), so combining marks (Mn/Me — variation
selectors, combining grapheme joiner, accents) and blank-rendering
fillers (Hangul fillers Lo, braille blank So) still minted fresh
identities. Confirmed bypasses, all ALLOWED before the fix:

- Blocked member submitted when the status key was respelled
  "prism"+U+FE0F / U+034F / U+3164, or accented — the blocked gate
  never matched "prism".
- Duplicate basin claimed as "seed-a"+U+FE0F / U+3164, accented seed;
  a lane claimed twice under a variation-selector spelling.
- Variation-selector-only and filler-only proposals counted as
  submitted answers; filler/combining-only falsifiers registered.
- Retune gate passed a falsifier respelled with a variation selector
  or an accent as "new".

Fix (one root, `_canonical`): NFKC + casefold, NFKD decompose, drop
Cf/Mn/Me and blank fillers (U+115F U+1160 U+3164 U+FFA0 U+2800),
NFC recompose — the standard `lane_ledger.py` in this directory
already met, plus braille blank. Accent-folding (cafe == cafe with
acute) matches lane_ledger. Stored proposal/falsifier text is never
rewritten; only identity/comparison keys canonicalize. A status
value respelled with a variation selector now canonicalizes to
"blocked" and gates, instead of erroring at construction.

Tests: 36/36 (`python3 -m unittest discover -s tests`), 6 new in
`TestInvisibleCombining1444`; probe re-run shows every bypass above
refused and the active-hypothesis variant spelling matching.

Crew status (honest, no invented votes): Phoenix answered, Helix
bounded, Gemini/Sisters/Marlow pending, Prism blocked (never-pay),
Claude/Grok support carded. Ray is final judge. No secrets, no
private memory, nothing paid.
