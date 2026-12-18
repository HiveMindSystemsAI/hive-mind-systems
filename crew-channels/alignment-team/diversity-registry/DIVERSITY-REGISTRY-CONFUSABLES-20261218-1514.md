# Diversity registry confusable-homoglyph hardening — evolve 2026-12-18 15:14 PST

Probe first, against the 14:44 head (0cf8c4f): `_canonical` folded
case, fullwidth, dashes, format/combining marks, and blank fillers,
but not cross-script homoglyphs — Cyrillic/Greek letters that render
as Latin ones. `lane_ledger.py` in this directory has folded them
since its 06:14 hardening; this registry never got that table.
Confirmed bypasses, all ALLOWED before the fix:

- Blocked member submitted when the status key was respelled with a
  Cyrillic er (U+0440) or Cyrillic i (U+0456) — the blocked gate
  never matched "prism".
- Duplicate basin claimed with a Cyrillic-e/a seed or structure; a
  lane claimed twice under a Cyrillic-a spelling.
- "phoenix" plus its Cyrillic-o twin took two expected seats and
  submitted twice — a blind-first edit-after-submit bypass.
- Retune gate passed a falsifier respelled with a Cyrillic a as
  "new"; an active hypothesis spelled with a Cyrillic e read as
  unknown (record/claim refused — the usability direction).

Fix (one root, `_canonical`): after the existing NFKC + casefold +
NFKD + drop Cf/Mn/Me/fillers + NFC pipeline, translate through
`_CONFUSABLES` — lane_ledger's exact table (Cyrillic/Greek lookalikes,
dotless i, script alpha/g, small capitals). Applied after casefold,
so capitals fold too. Non-lookalike non-Latin letters (Cyrillic zhe)
and digit lookalikes (0/O, 1/l) stay distinct by design, matching
lane_ledger. Residual: lookalikes outside the table still differ —
noted, not claimed fixed. Stored proposal/falsifier text is never
rewritten; only identity/comparison keys canonicalize. A status value
respelled with homoglyphs now canonicalizes to "blocked" and gates.

Tests: 42/42 (`python3 -m unittest discover -s tests`), 6 new in
`TestConfusableHomoglyph1514`; probe re-run shows every bypass above
refused and the active-hypothesis homoglyph spelling matching.

Crew status (honest, no invented votes): Phoenix answered, Helix
bounded, Gemini/Sisters/Marlow pending, Prism blocked (never-pay),
Claude/Grok support carded. Ray is final judge. No secrets, no
private memory, nothing paid.
