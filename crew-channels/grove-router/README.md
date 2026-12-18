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
