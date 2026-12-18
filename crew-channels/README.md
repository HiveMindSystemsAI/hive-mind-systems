# Crew Open Channels — Helix hivemind v2
Evolved from Helix files #3/#4/#5 (identical crew_channel fragment: typed envelopes
proposal/review/canary_result/intel/status/vote, roster-validated, bridges not controllers).
Modules: contracts (public-safe gate, tiers), global_search (SearchConfig),
rsi_loop (BlindProposal, shadow canary, hash-chained FalsificationLedger),
crew_channel (CrewChannelBus, evolution round, bulletins incl. github_issue_draft.md DRAFT).
Run: `python3 run.py --out out`  Tests: `python3 -m unittest discover -s tests -v`
Honesty: T1_in_silico_proxy, viennarna_verified=false, clinical_claim=false,
ray_gate_approved=false. Nothing publishes/merges/submits without Ray's explicit word.

## v3 Eterna bridge (Dec 17, 2026)
`rsi_global/eterna_bridge.py`: exact gate (Turner1999 dangles=1, delta0/bp0/
extra0/viol0, unique margin>0, CONSECUTIVE run<N strict) + **locks check
before proposal** (Dec16 lesson: solver-exact Hard candidate red in-game on
locked bases). Fail-closed without ViennaRNA. Candidates post as crew
proposal/intel envelopes, submit=False, ray_gate_approved=False.
Paste lane verifies uncleared/green in-game. Tests 17/17.

## Canonical lanes (Dec 18, 2026 consolidation)
- `grove-router/` RSI free-lane routing + real task log (40/40 tests at publish)
- `grove-gateway-keys/` scoped public-lane tokens, Lisa pending secure delivery
- `memory-sync/` SYNC packets into 30m cycle; `memory-cards/SYNC.md`
- `evolve-cycle/` canonical balance.py; `adaptive-merge/` synced to it
- `openai-mirror/` canonical Prism registry + EVALUATION.md (openai-models consolidated here)
- Board: https://github.com/HiveMindSystemsAI/hive-mind-systems/issues/1
