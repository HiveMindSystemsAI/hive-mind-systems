# Lane ledger cross-entry hardening — evolve 2026-12-18 09:14 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Gap

08:44 made `verify_chain()` revalidate each stored entry alone
(schema, canonical identity, falsifier) — but none of the
cross-entry invariants `record()` enforces: cycles nondecreasing
(no backdating), no duplicate `(cycle, lane)`, no duplicate basin
within a cycle. Probe on the 08:44 code (four ties recorded,
`retire_due` True, then the tail entry edited and its `entry_hash`
recomputed):

- Fourth tie backdated cycle 3 → 0 (duplicate `(cycle, lane)` and
  duplicate basin): `verify_chain()` True, `retire_due("weaver")`
  flipped to `(False, "age 3/8, tie streak 3/4")` — distinct tied
  cycles shrank 4 → 3 and the hypothesis un-retired.
- Duplicate basin in one cycle, duplicate `(cycle, lane)`, and
  decreasing cycle order, each rehashed: all verified True.

## Fix

`verify_chain()` now re-checks all three cross-entry invariants
across the chain (nondecreasing cycles; `(cycle, lane)` and
`(cycle, basin)` seen at most once). A rehashed backdated or
duplicated entry is one `record()` could never have written, so it
is tampering: `verify_chain()` False, and the 08:14 decision paths
fail closed on it (retire-due, summary marks `chain_valid` False,
`record()` refuses to append, `hypothesis_state()` refuses).
Honest ledgers satisfy the invariants by construction — multi-lane
same cycle, same lane/basin in a later cycle, and sparse cycle
numbers all stay valid.

Residual, noted not claimed: a full-chain rewrite into other
canonical, invariant-satisfying values is what checkpoint pins
exist to catch; identity/falsifier length remains unbounded;
replacing the `_entries` container itself with a non-list still
raises in some paths instead of failing closed; falsifier age
counts the hypothesis's own recorded cycles, so absence while the
ledger advances does not age it (semantics question, not silently
changed here).

## Tests

50 total, all passing (46 prior + 4 new in
`TestCrossEntryHardening0914`): backdated tail cannot un-retire;
duplicate basin same cycle rehashed invalid; duplicate
`(cycle, lane)` and decreasing cycles rehashed invalid (checkpoint
also fails); honest multi-lane/same-lane-later/sparse-cycle
patterns still verify, checkpoint, and decide unchanged.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory,
no invented crew answers (Phoenix/Helix yes bounded,
Gemini/Sisters/Marlow pending, Prism blocked never-pay,
Claude/Grok support), never pay, Ray final judge. Nothing
submitted to Eterna by this lane; `ray_gate`/`submit` stay False
in summaries.
