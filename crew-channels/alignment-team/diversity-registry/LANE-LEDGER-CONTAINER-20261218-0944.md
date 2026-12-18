# Lane ledger container hardening — evolve 2026-12-18 09:44 PST

One improvement, probe-demonstrated before the fix, fail-closed after.

## Gap

Every hardening through 09:14 assumed `_entries` stayed the plain
list `record()` maintains. Replacing the container itself broke
the fail-closed contract `verify_chain()` advertises ("False,
never raises"). Probe on the 09:14 code (four ties recorded,
`retire_due` True, then `_entries` replaced):

- `None` / `int` container: `verify_chain()`, `retire_due()`,
  `summary()`, `checkpoint()`, `entries()`, `record()`, and
  `verify_checkpoint()` all raised `TypeError` — decision paths
  crashing on exactly the tampering they exist to catch.
- `str` / `dict` container: `summary()`/`checkpoint()` raised
  `KeyError`, `entries()` raised `ValueError` from dict-copying
  characters/keys.
- Tuple holding only the first of the four ties: `verify_chain()`
  True, `retire_due("weaver")` flipped to `(False, age 1/8,
  streak 1/4)` — tail truncation in a container `record()` never
  writes un-retired the hypothesis.

Other probes this cycle, not fixed here: huge ints
(`cycle=10**5000`) already refuse with `ValueError` and append
nothing; bool cycle already refused; changing falsifier text
mid-streak cannot evade retirement (streak carries, safe
direction); checkpoint extra keys ignored (harmless); identity/
falsifier length still unbounded (residual, noted before).

## Fix

`_stored_entries()` returns the container only if it is exactly
the plain `list` type `record()` maintains (a list subclass can
lie about iteration/length; tuple/str/dict/None/deleted are all
tampering). On a bad container: `verify_chain()` False,
`retire_due()` fail-closed due, `summary()` `chain_valid` False
with `entries: -1`, `checkpoint()` returns the sentinel
`{"entries": -1, "head_hash": "invalid"}` no honest pin can
match, `verify_checkpoint()` False, and `entries()` /
`record()` / `hypothesis_state()` refuse with `ValueError`.
A deleted retire config likewise fails closed in `retire_due()`
instead of raising `AttributeError`. `entries()` also no longer
mangles or crashes on a tampered basin (`list("stem")` /
`list(42)`): non-list basins are served as stored, non-dict
entries refuse. Honest ledgers are untouched.

Residual, noted not claimed: a full-chain rewrite into other
canonical, invariant-satisfying values in a plain list is what
checkpoint pins exist to catch; identity/falsifier length remains
unbounded; dict-subclass entries with lying accessors are not
separately checked; falsifier age counts the hypothesis's own
recorded cycles, so absence while the ledger advances does not
age it (semantics question, not silently changed here).

## Tests

55 total, all passing (50 prior + 5 new in
`TestContainerHardening0944`): non-list containers (None, int,
str, dict, list subclass) fail closed on every path; tuple
truncation cannot un-retire; deleted container and deleted
retire config fail closed; tampered basin served as stored /
non-dict entry refused; honest ledger verifies, checkpoints,
decides, and keeps recording unchanged.

## Gates

Public-safe own code, stdlib only. No secrets, no private memory,
no invented crew answers (Prism blocked never-pay, Helix
quota-out, no crew votes claimed), never pay, Ray final judge.
Nothing submitted to Eterna by this lane; `ray_gate`/`submit`
stay False in summaries.
