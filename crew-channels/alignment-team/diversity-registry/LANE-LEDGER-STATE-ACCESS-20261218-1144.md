# lane_ledger state-access hardening — 2026-12-18 11:44 PST evolve

Probe-demonstrated bypass of the 11:14 code (method-shadow
hardening, commit a645d99). Explicit internal dispatch protected
helper calls, but state was still read with `getattr(self, ...)`,
which honours descriptors on a swapped-in subclass. Probe on the
11:14 code (four ties recorded, `retire_due` True):

- `__class__` swapped for a subclass whose `_entries` property
  served only the first entry: `verify_chain()` True,
  `retire_due("weaver")` flipped to `(False, age 1/8, streak 1/4)`,
  `summary()` entries 1 — tail truncation through a descriptor.
- `retire_after`/`max_age_cycles` properties returning `2**53-1`
  (a valid count, so `_check_count` passed it): retire-due False,
  streak `4/9007199254740991`.
- A raising `_entries` property crashed `verify_chain()`,
  `summary()`, and `retire_due()` with RuntimeError — the
  "False, never raises" contract broken on the decision paths.
- The 11:14 residual also still held: `led.verify_chain = lambda:
  True` made a directly-called `led.verify_chain()` lie on a
  tampered chain.

Fix (fail-closed, state access only — no data semantics change):
state lives in `__slots__` (`retire_after`, `max_age_cycles`,
`_entries`, `__weakref__`) and is read through the base class's
own slot descriptors (`_state_value`), bypassing subclass
properties entirely. Unset slot or layout-incompatible `__class__`
swap (unrelated class) reads as missing state and fails closed
(verify False, retire-due True, summary entries -1, record
refused). `__slots__` also closes most of the 11:14 residual:
assigning a shadowed method (or any arbitrary attribute) is now
refused with AttributeError — no instance dict to shadow into.

Residual, noted not claimed: swapping `__class__` for a
`slots=()` subclass that overrides a method (or patching the
class/module) still redirects a caller's own direct dispatch, and
a subclass that adds `__dict__` can shadow on its own instances;
every internal decision path stays protected either way. Other
probe this cycle, not fixed here: `summary()` still carries a
tampered non-canonical hypothesis key verbatim (surrogate/ANSI/
newline key — report-path poison, next candidate, carried from
11:14).

Tests: 77 total (6 new in `TestStateAccessHardening1144`; the
11:14 shadow tests now assert assignment is refused and keep
their decision assertions), all passing. Honest ledgers verified
unchanged incl. pickle round-trip, copy, and weakref. Secret
scan clean. Public-safe: no secrets, no private memory, no
invented crew answers. Roster honest: Helix bounded, Prism
blocked never-pay, others pending — no crew votes claimed. Gates
stand: never pay, Ray final judge, `ray_gate`/`submit` stay
False. Nothing submitted to Eterna by this lane.
