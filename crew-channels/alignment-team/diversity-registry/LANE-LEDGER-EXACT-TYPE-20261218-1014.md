# Lane ledger exact-type hardening — evolve 2026-12-18 10:14 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Gap

The 09:44 container fix required `_entries` to be exactly a list,
but entries and fields were still `isinstance`-checked, so
subclasses with lying accessors passed every check while serving
different values to the decision paths. Probe on the 09:44 code
(four ties recorded, `retire_due` True):

- Dict-subclass entry whose `outcome` read `"tie"` during
  `verify_chain()` and `"improved"` after: chain verified True,
  `retire_due("weaver")` flipped to `(False, age 0/8, streak 0/4)`,
  `summary()` paired `last_outcome: improved` with retire-due
  False — a quietly rewritten history un-retiring the hypothesis
  through the accessor door.
- Str-subclass falsifier with lying `__iter__`/`strip()`:
  `record()` accepted and hash-chained ANSI/BEL payload
  (`\x1b[31mclaim\x07`) and an unpaired-surrogate payload
  (`claim\ud800`), both verifying True; the surrogate form again
  crashed UTF-8 export (`UnicodeEncodeError`) — the poisoned
  record 07:44 was meant to make impossible.
- Str-subclass outcome with lying `__eq__`: `"banana"` stored as
  a verified outcome (and counted falsified in state).
- Int-subclass `retire_after` with lying comparisons:
  `retire_due` flipped to False at streak 4/4.
- Dict-subclass checkpoint with lying `get()`: matched a pin it
  was never issued after an extra entry was recorded.
- Str-subclass hypothesis with raising `__hash__`:
  `verify_chain()` True, `summary()` raised `RuntimeError`.

## Fix

Exact builtin types everywhere `record()` writes plain types:
entries must be exactly `dict` (keys type-checked before hashing,
so a raising-`__hash__` key cannot crash the schema check),
basin exactly `list`, identity/falsifier/outcome/hash fields
exactly `str`, seq/cycle/evals and retire config exactly `int`
(bool and int subclasses refused — `int()` coercion is not used,
since it honours a lying `__int__`). Subclass inputs are refused
at `record()`/construction; subclass stored entries/fields are
tampering (`verify_chain()` False, `retire_due()` fail-closed
due, `entries()`/`record()` refuse, `summary()` reports
`chain_valid` False without crashing). Checkpoints must be
exactly `dict` with exact `int`/`str` pin fields. Honest
plain-type ledgers (including JSON round-trips, which produce
exact types) are untouched.

Residual, noted not claimed: a full-chain rewrite into other
canonical, invariant-satisfying plain-type values is what
checkpoint pins exist to catch; identity/falsifier length
remains unbounded; checkpoint extra keys are still ignored
(harmless); falsifier age counts the hypothesis's own recorded
cycles, so absence while the ledger advances does not age it
(semantics question, not silently changed here).

## Tests

60 total, all passing (55 prior + 5 new in
`TestExactTypeHardening1014`): lying dict entry cannot un-retire
and fails closed on every path; lying str falsifier/outcome and
subclass identity/count/config inputs refused at record with
nothing stored; lying config and lying checkpoint fail closed
(honest stale pin still False, honest current pin True);
subclass fields / hash-bomb hypothesis fail closed without
raising; honest ledger verifies, checkpoints, decides, and
keeps recording unchanged.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory,
no invented crew answers (Prism blocked never-pay, Helix
quota-out, no crew votes claimed), never pay, Ray final judge.
Nothing submitted to Eterna by this lane; `ray_gate`/`submit`
stay False in summaries.
