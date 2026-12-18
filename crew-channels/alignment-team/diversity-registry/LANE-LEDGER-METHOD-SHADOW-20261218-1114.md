# lane_ledger method-shadow hardening — 2026-12-18 11:14 PST evolve

Probe-demonstrated bypass of the 10:44 code (resource-bound
hardening, commit 38330ba). Every prior hardening guarded the
stored data, but internal calls dispatched through the instance
(`self.verify_chain()` etc.), so a lying helper assigned onto the
instance — or a `__class__` swap to a subclass overriding one —
subverted every decision path that trusted it. Probe on the 10:44
code (four ties recorded, `retire_due` True, last tie edited to
"improved" so the chain no longer verifies):

- `led.verify_chain = lambda: True`: `retire_due("weaver")` flipped
  to `(False, age 0/8, streak 0/4)`, `summary()` paired
  `chain_valid True` with retire-due False, and `record()` appended
  a fifth entry onto the tampered chain.
- Shadowed `_stored_entries` serving only the first entry:
  `verify_chain()` True, retire-due False (streak 1/4), checkpoint
  pinned the truncated prefix — tail truncation through dispatch.
- Shadowed `hypothesis_state` returning a fresh state: streak reset,
  retire-due False. Shadowed `checkpoint` returning a stale pin:
  `verify_checkpoint(stale_pin)` True after another entry recorded.
  Shadowed `retire_due`: `summary()` reported not-due.
- `__class__` swapped for a subclass overriding `verify_chain`:
  same un-retire + append-onto-tampered as the instance shadow.

Fix (fail-closed, dispatch only — no data semantics change):
internal calls name the class explicitly
(`LaneOutcomeLedger.verify_chain(self)`, likewise
`_stored_entries` / `hypothesis_state` / `retire_due` /
`checkpoint`), so instance attributes and `__class__` swaps cannot
redirect the checks. Same exact-type stance as 10:14, applied to
dispatch: a subclass override is tampering, not extension. Honest
ledgers are untouched, including one carrying lying shadowed
helpers (internal paths ignore them and work normally).

Residual, noted not claimed: a method that is itself shadowed
still lies when a caller invokes it directly
(`led.verify_chain()` after `led.verify_chain = ...`) — no
in-object code can fix the caller's own dispatch; every entry
point not itself shadowed is protected. Other probes this cycle,
not fixed here: `_norm` is idempotent over every Unicode code
point (0 non-idempotent); `summary()` still carries a tampered
non-canonical hypothesis key verbatim (surrogate/ANSI key crashes
UTF-8 export of the summary — report-path poison, next candidate);
`retire_due` raising on an invalid hypothesis query is the tested
06:44 design, left alone; Cherokee/Armenian lookalikes remain
outside the confusables table (residual noted at 06:14).

Tests: 71 total (5 new in `TestMethodShadowHardening1114`), all
passing. Public-safe: no secrets, no private memory, no invented
crew answers. Roster honest: Helix bounded, Prism blocked
never-pay, others pending — no crew votes claimed. Gates stand:
never pay, Ray final judge, `ray_gate`/`submit` stay False.
Nothing submitted to Eterna by this lane.
