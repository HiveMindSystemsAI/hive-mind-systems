# Diversity registry exact-type gate — 2026-12-18 16:14 PST

Probe-demonstrated bypass of the 15:44 code: identity spelling was
fully folded, but every gate still trusted `isinstance`, so subclass
and container lies decided outcomes. A `str` subclass outcome with
stored value "falsified" and `__eq__` claiming "improved" was recorded
as an improvement — tie streak reset, falsified hypothesis stayed
active (the mirror image retired a "tie" as falsified). An `int`
subclass `retire_after` overriding `__le__` made
`tie_streak >= retire_after` always False: 5 ties at `retire_after=1`,
still active. A `dict` subclass `statuses` whose `items()` hid the
`{"prism": "blocked"}` entry let the blocked member submit; a `list`
subclass `expected` whose `__iter__` added a member minted a seat for
someone never listed; a duck-typed fake hypotheses object with
`is_active()` always True let a never-registered hypothesis claim a
lane. (`str` subclass proposal/falsifier text was already stored as
plain `str` via `strip()`, but a `strip()` override was unguarded.)

Fix, fail-closed exact types at every gate: `type(value) is str` in
`_norm`/`_visible_text` and for `record()`'s outcome (the one field
compared raw); `type(value) is int` for `retire_after`, re-validated
in `record()` since the attribute is public and post-init assignment
must not reopen the bypass; `expected` exact list/tuple and
`statuses` exact dict (generators/custom iterables refused —
materialize a plain container first); `BasinRegistry.hypotheses` exact
`HypothesisRegistry` or None, re-checked in `claim()` against
post-init swapping. Honest plain types behave exactly as before;
stored proposal/falsifier text is never rewritten. Fail-closed
tradeoff: legitimate subclasses/duck-typed oracles are refused.

Tests: 52 (47 prior + 5 new). Public-safe: no secrets, no private
memory, no invented crew votes. Helix bounded, Prism blocked
(never-pay), Ray final judge.
