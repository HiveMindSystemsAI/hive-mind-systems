# Lane ledger rehashed-entry schema hardening — evolve 2026-12-18 08:44 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Gap

08:14 made `verify_chain()` return False on malformed/wrong-typed
entries, even rehashed — but `_entry_schema_ok()` checked the
identity/falsifier fields only as non-empty strings, never
re-applying the rules `record()` enforces. Probe on the 08:14 code
(four ties recorded, `retire_due` True, then the tail entry edited
and its `entry_hash` recomputed):

- Falsifier replaced with a surrogate / bidi-override / ANSI+newline /
  invisible-only / whitespace-only string: `verify_chain()` True,
  and `entries()` served the poison — the surrogate form crashing
  UTF-8 export with `UnicodeEncodeError`, exactly the 07:44 poison,
  back in through the stored-entry door.
- Hypothesis respelt `"weaver"` → `"Weaver "`: `verify_chain()` True,
  `retire_due("weaver")` flipped to `(False, "age 3/8, tie streak
  3/4")` — a respelling `record()` would have canonicalized split
  the streak and un-retired the hypothesis.
- Lane respelt `ANTI_TIE`, basin respelt `["Seed_A", "stem 12"]`,
  invisible-only lane: all verified True.

## Fix

`_entry_schema_ok()` now requires a stored entry to be one
`record()` could actually have written: lane/hypothesis/basin parts
already in `_norm()` canonical form (`_norm(value) == value`), and
the falsifier passing `_check_falsifier()` exactly as stored
(stripped, visible, no control/bidi/tag/surrogate characters).
Anything else is tampering: `verify_chain()` False, and the 08:14
decision paths fail closed on it (retire-due, summary marks
`chain_valid` False, `record()` refuses to append). Honest entries
are written in exactly this form, so honest ledgers are unchanged.

Residual, noted not claimed: a full-chain rewrite into other
*canonical* values (e.g. renaming a hypothesis outright and
rehashing every link) is what checkpoint pins exist to catch;
raising `retire_after` to a larger valid int remains an operator
config change; identity/falsifier length remains unbounded.

## Tests

46 total, all passing (42 prior + 4 new in
`TestRehashedSchemaHardening0844`): rehashed poisoned falsifiers
(surrogate, bidi, ANSI/newline, invisible, whitespace, padded,
non-string) invalid across verify/retire/summary; rehashed respelt
hypothesis cannot un-retire; rehashed respelt lane/basin invalid and
blocks append; honest canonical entries still verify, checkpoint,
and decide unchanged.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory, no
invented crew answers (Phoenix/Helix yes bounded, Gemini/Sisters/
Marlow pending, Prism blocked never-pay, Claude/Grok support),
never pay, Ray final judge. Nothing submitted to Eterna by this
lane; `ray_gate`/`submit` stay False in summaries.
