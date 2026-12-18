# Lane ledger decision-path hardening — evolve 2026-12-18 08:14 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Gap

`record()` already refused to append onto a tampered chain (05:14),
but the decision paths never checked it. Probe on the 07:44 code:
four ties recorded (`retire_due` True, streak 4), then the last
entry's outcome quietly edited `tie` → `improved`. Result:
`verify_chain()` False, yet `retire_due()` answered
`(False, "age 0/8, tie streak 0/4")` — rewritten history un-retired
the hypothesis — and `summary()` reported `chain_valid` False beside
`retire_due` False. Renaming a hypothesis inside an entry likewise
dropped the streak to 3/4, not due.

Sibling holes in the same paths: `verify_chain()` raised
`KeyError`/`TypeError` on malformed entries (deleted `entry_hash` or
`seq`, non-dict entry, non-JSON basin) instead of returning False, so
`verify_checkpoint()`/`summary()` crashed on exactly the tampering
they exist to catch; and mutating `retire_after` to `"x"`/`None`
crashed `retire_due()` while `True` silently meant 1.

## Fix

- `retire_due()` fails closed — `(True, reason)` — whenever the chain
  does not verify or the retire config was mutated to an invalid
  value. Tampered history decides nothing.
- `hypothesis_state()` refuses (ValueError) to summarize a chain that
  does not verify; `summary()` marks every hypothesis retire-due on
  a bad chain and never pairs `chain_valid` False with
  `retire_due` False. Honest summaries are unchanged.
- `verify_chain()` validates the entry schema (exact keys, field
  types, outcome vocabulary, basin shape) and returns False, never
  raises, on any malformed entry — including one whose hash was
  recomputed over wrong-typed fields (`cycle="3"`, `outcome="won"`,
  `evals=True`). `checkpoint()` no longer crashes on a malformed
  tail entry.

Residual, noted not claimed: raising `retire_after` to a larger
*valid* int is an operator config change the chain does not cover;
Armenian/Cherokee lookalike respellings still mint distinct
identities (probe-confirmed, outside the 06:14 table); falsifier /
identity length remains unbounded (07:44 residual).

## Tests

42 total, all passing (38 prior + 4 new in
`TestDecisionPathHardening0814`): tampered outcome cannot un-retire
and summary stays consistent; 8 malformed-entry variants fail closed
without raising across verify/retire/checkpoint/summary/record;
rehashed wrong-typed entries still invalid; mutated retire config
fails closed while honest due / not-due / unknown answers unchanged.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory, no
invented crew answers (crew pending/draft, Prism blocked, Helix no
answer this lane), never pay, Ray final judge. Nothing submitted to
Eterna by this lane; `ray_gate`/`submit` stay False in summaries.
