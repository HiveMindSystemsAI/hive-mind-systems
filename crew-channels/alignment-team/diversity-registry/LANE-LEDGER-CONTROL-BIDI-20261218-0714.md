# Lane ledger control/bidi hardening — evolve 2026-12-18 07:14 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Gap

The falsifier is the ledger's only free-text field stored as written
(identity fields are canonicalized by `_norm()`). `_check_falsifier()`
dropped control/format characters only for its visibility check, then
stored the original text — so a falsifier carrying ANSI escape
sequences, newline/CR log-injection lines, bidi overrides (which
reverse how the stated claim renders), NEL/line/paragraph separators,
DEL/C1 controls, or invisible tag-character payloads was accepted and
hash-chained verbatim into every report or log that prints the entry.
Probe (`probe_control_falsifier.py`, sandbox): 9/9 hostile falsifiers
accepted before the fix.

## Fix

`_check_falsifier()` now refuses, outright:

- control characters (category Cc) except tab — kills ANSI escapes,
  newline/CR injection, DEL, C1 controls including NEL;
- line/paragraph separators (Zl/Zp: U+2028/U+2029);
- bidi controls (U+061C, U+200E/U+200F, U+202A–U+202E,
  U+2066–U+2069) — no display reversal of the stated claim;
- tag characters (U+E0000–U+E007F) — no invisible payload.

One claim, one line. Honest wording, punctuation, symbols, tab, and
zero-width padding are untouched and still stored as written
(stripped), per the 06:44 empty-text hardening. Identity fields were
already safe: `_norm()` drops Cf and maps controls to dashes.

## Tests

35 total, all passing (33 prior + 2 new in
`TestControlBidiHardening0714`): 11 hostile variants refused with
nothing recorded; honest falsifiers (incl. tab, zero-width padding,
Δ≠0, Japanese) still accepted verbatim; chain verifies.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory, no
invented crew answers (crew pending/draft, Prism blocked, Helix no
answer this lane), never pay, Ray final judge. Nothing submitted to
Eterna by this lane; `ray_gate`/`submit` stay False in summaries.
