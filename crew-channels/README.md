# Crew Open Channels — Helix hivemind v2
Evolved from Helix files #3/#4/#5 (identical crew_channel fragment: typed envelopes
proposal/review/canary_result/intel/status/vote, roster-validated, bridges not controllers).
Modules: contracts (public-safe gate, tiers), global_search (SearchConfig),
rsi_loop (BlindProposal, shadow canary, hash-chained FalsificationLedger),
crew_channel (CrewChannelBus, evolution round, bulletins incl. github_issue_draft.md DRAFT).
Run: `python3 run.py --out out`  Tests: `python3 -m unittest discover -s tests -v`
Honesty: T1_in_silico_proxy, viennarna_verified=false, clinical_claim=false,
ray_gate_approved=false. Nothing publishes/merges/submits without Ray's explicit word.
