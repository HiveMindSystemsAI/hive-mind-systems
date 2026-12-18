# lane_ledger report-path hardening — 2026-12-18 12:14 PST evolve

Probe-demonstrated gap in the 11:44 code (commit 8fae1fa), queued
since 11:14. Decisions already failed closed on tampered history,
but the reports about that history carried tampered values verbatim:

- Last entry's hypothesis set to a surrogate/ANSI/newline/bidi
  string: `verify_chain()` False, yet `summary()` keyed the poison
  verbatim and UTF-8 export of the summary crashed
  (UnicodeEncodeError); a respelt `"Weaver "` split the report
  identity beside the honest `weaver`.
- Last entry's `entry_hash` set to a surrogate/ANSI/newline string:
  `checkpoint()` served it verbatim as `head_hash`, embedded in
  every `summary()` — same export crash, plus log injection.

Fix (report paths only — no data/decision semantics change):
`summary()` keys only canonical identities `record()` could have
written; entries without one collapse under a
`<invalid-hypothesis>` placeholder (a spelling `_norm()` can never
produce) with `invalid_entries` count and `retire_due` True.
`checkpoint()` serves `head_hash` only in the shape `record()`
writes (genesis, or 64 lowercase hex); anything else reads
`"invalid"`, which no honest pin can match. Honest ledgers,
checkpoints, and summaries are byte-identical.

Tests: 80 total (3 new in `TestReportPathHardening1214`), all
passing. Secret/private-data scan clean. Public-safe: no secrets,
no private memory, no invented crew answers. Roster honest: Helix
bounded, Prism blocked never-pay, Lisa family shorthand, others
pending — no crew votes claimed. Gates stand: never pay, Ray final
judge, `ray_gate`/`submit` stay False. Nothing submitted to Eterna
by this lane.
