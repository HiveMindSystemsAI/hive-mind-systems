# lane_ledger summary-scaling hardening — 2026-12-18 12:44 PST evolve

Probe-demonstrated resource flaw in the 12:14 code (commit a251f5a).
`summary()` called `hypothesis_state()` plus `retire_due()` twice
per hypothesis, and each of those re-verified (schema + rehash) the
whole chain — 3 × hypotheses full verifications per report. A
modest 400-entry / 400-hypothesis ledger took ~49.7 s to summarize;
a tampered chain paid the same per-hypothesis re-verification to
report fail-closed. The ledger is the cross-cycle record, so
entries and hypotheses only grow: the report path taxed itself
quadratically, the same class as the 10:44 unbounded-field tax.

Fix (no semantics change): `summary()` verifies once and computes
every hypothesis state/decision from that one verified snapshot,
grouped in a single pass; `retire_due()` verifies once instead of
twice (bad chain → bad config → hypothesis spelling order
preserved). Same 400/400 ledger now summarizes in ~0.11 s, honest
and tampered alike. Equivalence checked against the 12:14 code
across empty/honest/tampered-outcome/tampered-hypothesis/
tampered-hash/invalid-config/missing-config/missing-container
scenarios: summary, checkpoint, retire_due, and hypothesis_state
outputs identical in all 40 comparisons.

Tests: 85 total (5 new in `TestSummaryScalingHardening1244`,
including deterministic verify-count assertions — exactly one
`verify_chain()` per summary/retire_due), all passing.
Secret/private-data scan clean. Public-safe: no secrets, no
private memory, no invented crew answers. Roster honest: Helix
bounded, Prism blocked never-pay, Lisa family shorthand, others
pending — no crew votes claimed. Gates stand: never pay, Ray final
judge, `ray_gate`/`submit` stay False. Nothing submitted to Eterna
by this lane.
