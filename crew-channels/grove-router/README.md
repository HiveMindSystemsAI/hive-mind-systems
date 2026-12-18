# Grove Router prototype

Home-built crew-lane router, stdlib Python. Concept inspired by model
routers generally (route each prompt to the right lane); no external
code copied.

## What it does
- Capability registry for Phoenix / Lisa / Helix (available),
  Gemini / Sisters / Marlow / Claude / Grok (pending), Prism (blocked:
  $0 balance, generation needs paid credits, never-pay).
- Rule/HMM-style classifier: keyword emissions + stay-transition prior.
- Adaptive UCB score: capability + Beta posterior mean + exploration
  bonus − token/time cost. `observe(lane, category, success)` learns.
- Ray gates fail closed: publish / pay / submit / clinical / public /
  post / send route to Ray, never to a lane.
- Pending/blocked/non-free lanes are never selected.

## Run
```
python3 grove_router.py
python3 -m unittest discover -s tests -v
```

## Falsifiers
- If routed lanes underperform Phoenix-always on logged tasks
  (success rate per token/time), the router is worse than no router:
  retire or retune.
- If a gated prompt ever routes to a lane, gate is broken: stop.
- If Prism/pending lane is ever selected, never-pay/status broken: stop.

## Honest labels
Prototype, not wired into live crew dispatch. Capability numbers are
starting priors, not measurements. No votes claimed.

## RSI base layer (Dec 18, 2026)
`rsi_router.py` evolves the prototype into a base:
- Adaptive UCB/Beta tuning via validated `RouterConfig` weights.
- Blind-first proposal variants: sealed hashes, junior-first reveal,
  tampered seals rejected.
- Canary shadow routing: candidate vs baseline, promote only if it
  beats baseline by margin, else rollback (keep baseline).
- Hash-chained falsification ledger, tamper-evident.
- Entropy/diversity floor with wild-card reinjection signal.
- Balance scoring: success - cost + diversity, gate violations absolute.
- Durable replay: event log JSON rebuilds router state deterministically.

### Synthetic benchmark (honest label)
350 synthetic tasks, seed 42, hidden ground-truth success probs:
Phoenix-always success 0.794 / balance 0.694; base router 0.831 /
0.823; RSI canary tuned = base (no variant beat baseline by margin,
canary correctly held). Synthetic only, priors not measurements.
Falsifier: on logged real tasks, tuned/base <= Phoenix-always
success-per-cost -> retire or retune. Gate/Prism selection -> stop.

Run: `python3 rsi_router.py` · Tests: 21/21.
Publish package prepared in `publish-package/`; NOT published —
awaiting Ray explicit go-ahead (execution-risk flag on repo clone).

## v2 HiveMind enhancements (Dec 18, 2026)
`hivemind_router.py`: matrix-library clusters + abbreviation keys
(RSI/SYNC/F9/UD/WVR/DRM/ETN/LET/GRV), weaver primary+support strong
points, dream-work config recombination, Riemann prime-stride/
log-periodic exploration schedule (hypothesis: RH unproven, shapes
only), universal-design motifs (analogy only), memory-sync packet
emission (ray_gate_approved=false, submit=false, private markers
rejected), Lisa/Helix lane-health feedback ingestion, durable replay.
Canary/ledger/balance gates preserved; Prism blocked never-pay.

Synthetic benchmark 350 seed42: v1 success 0.831/balance 0.823;
v2 success 0.840/balance 0.831; gate violations 0; ledger+SYNC
verified. Synthetic only, priors not measurements.
Falsifiers: v2 <= v1 on logged real tasks -> retire/retune; gated or
Prism/pending selection -> stop; SYNC packet approving gate -> stop.
Run: `python3 hivemind_router.py` · Tests: 33/33.

## Real task log (Dec 18, 2026)
`task_log.py` + `real_tasks.jsonl`: append-only JSONL, hash-chained
(prev_hash -> hash, tamper-evident, duplicate ids refused).
Public-safe fields only: ts, task_type, lane, outcome
(success/fail/blocked/pending), tokens/time estimates (labelled
estimate, not measured), gate_decision, slug note_code. No prompts,
no free text, no private memory/secrets — extra fields and
credential-looking values refused fail-closed. Prism success and
gated success are impossible entries.

Ingestion: success/fail updates lane/category Beta posteriors (UCB
exploration follows pulls); blocked/pending ledgered only, no
posterior. Every row enters the hash-chained falsification ledger.
Real canary is coverage-honest: a config scores only rows where its
predicted lane equals the logged lane; counterfactual unknown,
labelled, low coverage holds.

Seed: 14 real tasks from Dec 18 night, honestly labelled seed-real
(Eterna cycles 0-exact fail x2, evolve fixes success, Lisa
code-check pending, Helix check success, Prism blocked never-pay,
Lisa identity/card, Grove Router builds, memory-sync wiring).
Token/time figures are estimates.

Falsifier: real routed success <= Phoenix-always -> retire/retune.
Proxy label: Phoenix-lane logged rate stands in (counterfactual
unknowable from logs), minimum 20 trials each side before it can
trigger. Seed state: routed 10/12, Phoenix 7/9, not enough data.
Run: `python3 task_log.py` · Tests: 40/40.
Publish package prepared; publish only on Ray go past flag.
