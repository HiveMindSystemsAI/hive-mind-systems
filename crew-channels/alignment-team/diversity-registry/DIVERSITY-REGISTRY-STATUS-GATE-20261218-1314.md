# diversity_registry BlindRound status-gate hardening — 2026-12-18 13:14 PST evolve

Probe-demonstrated fail-open in `BlindRound`: member statuses were
stored raw and compared exactly to `"pending"`/`"blocked"`, so any
spelling variant unblocked a member — `"Blocked"`, `" blocked "`,
`"BLOCKED"`, `"pending "` all let a blocked/pending member submit
and be counted as an answer. Unknown statuses (`"yes"`, `None`,
`True`) were likewise silently treated as able to submit, a
duplicate normalized key (`prism: blocked` then `Prism: active`)
overwrote the block, a non-dict `statuses` crashed with
`AttributeError`, and a bare-string `expected` silently became
one member per character.

Fix (fail-closed, no semantics change for well-formed input):
statuses are canonicalized with the same `_norm` as member names
and validated at construction against
`active/bounded/pending/blocked`; unknown or non-string statuses,
duplicate normalized member keys, non-dict `statuses`, and
string/dict/None `expected` are refused with `ValueError`.
Roster-superset statuses (extra members not in the round) remain
allowed, as existing callers/tests use them.

Tests: 20 total (6 new in `TestBlindRoundStatusGate1314`), all
passing. Secret/private-data scan clean. Public-safe: no secrets,
no private memory, no invented crew answers. Roster honest: Helix
bounded, Prism blocked never-pay, Lisa family shorthand, others
pending — no crew votes claimed. Gates stand: never pay, Ray final
judge. Nothing submitted to Eterna by this lane.
