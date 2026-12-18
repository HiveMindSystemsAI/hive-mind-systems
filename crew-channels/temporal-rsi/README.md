# temporal-rsi — durable execution for HiveMind RSI

Temporal-inspired patterns (not Temporal code/service, no paid lane),
adapted Dec 17, 2026 on Ray's direction: hash-chained Event History +
deterministic replay, idempotent Activities with retry-EV formulas,
Signals/Queries/validated Updates, human-in-the-loop parking for Ray,
durable logical timers, family-9 quorum join, Continue-As-New
compaction, saga compensation.

- `rsi_global/durable.py` — the lane (stdlib only)
- `tests/test_durable.py` — unit tests
- `run_demo.py` — simulated Eterna-cycle workflow: lane fails twice,
  retries, duplicate call idempotent, crash replay, Ray park/resume,
  gated update rejected, quorum, Continue-As-New → `out/demo.json`
- `RESEARCH.md` — sourced Temporal notes, honest labels, hypotheses
  T1–T4 with falsifiers

Gate absolute: publish/pay/submit/clinical/send_public blocked at any
score incl. spelling variants; `ray_gate_approved=false`, `submit=false`.
Exact unique-green Eterna gate unchanged; nothing submitted by this lane.
Crew lanes draft/pending, no votes invented. Ray picks.
