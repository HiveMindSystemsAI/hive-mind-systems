# Temporal durable execution → HiveMind RSI (research, Dec 17, 2026)

Ray's direction: adapt https://temporal.io/solutions/ai patterns to enhance
HiveMind systems, create improved RSI formulas, improve all family abilities.

## What Temporal is (sourced)

- Temporal orchestrates workflows/apps/agents across models, tools, systems
  and lengths of time, with **Durable Execution**: executions run to
  completion despite failures. Long-running sessions, state persistence,
  visibility, resilience to external failures are the named problems.
  (temporal.io/solutions/ai, fetched Dec 17, 2026)
- Workflows-as-code; orchestration across distributed stores/tools; state
  held over long periods without hand-built state machines;
  human-in-the-loop validation/approval; automatic retries until a
  probabilistic model returns valid data; parallel scale; testability;
  observability of inputs/outputs. (same page)
- **Event History**: append-only log, durably persisted, so application
  state survives crashes; it is what enables recovery and continued
  progress. Activity events are recorded at schedule/start/complete/fail/
  retry/timeout points. (docs.temporal.io/workflow-execution/event)
- **Signals** are async fire-and-forget commands, **Updates** synchronous
  validated request-response, **Queries** read-only state inspection;
  entity/actor workflows hold state and respond to messages; every
  Activity is retried per its Retry Policy (initial interval, backoff
  coefficient, maximum interval, maximum attempts).
  (docs.temporal.io/guides/durable-gaming-sessions)
- **Continue-As-New** atomically completes the current execution and starts
  a new one with the same ID, carrying provided state, so long sessions do
  not accumulate unbounded history. (same guide)

## Honest labels

- This lane adapts the *patterns* in stdlib Python. It is **not** Temporal,
  runs no Temporal service/SDK, and claims no Temporal guarantees. Our
  history is in-memory unless a caller persists it; replay is deterministic
  only for deterministic reducers.
- No paid lane: Temporal Cloud is not used. Never-pay stands.
- Crew lanes are draft prompts labeled pending; no votes invented.
  Prism/OpenAI generation stays blocked (listed is not free).
- No cure/clinical claims. Eterna exact unique-green gate unchanged;
  ties/near-misses/proxy never submit. `ray_gate_approved=false`,
  `submit=false` in every output.

## Mapping to HiveMind

| Temporal pattern | HiveMind RSI adaptation |
|---|---|
| Event History + replay | hash-chained ledger; crash = replay, tamper = refuse |
| Activities + retry policy | solver/crew lanes; typed non-retryable gate errors |
| Idempotency | activity keys memoised; duplicate/replay never re-executes |
| Signals / Queries / Updates | Ray approve signal; read-only rank query; gated updates rejected |
| Human-in-the-loop | workflow parks WAITING_RAY instead of guessing |
| Durable timers | logical-clock 2h cycle timer, survives in history |
| Child workflows / fan-out | family-9 lanes, quorum join with diversity bonus |
| Continue-As-New | compact history at formula threshold, genesis = old head |
| Saga compensation | reverse-order undo stack for partial lane work |

## Improved formulas + hypotheses (falsifiers attached)

- Retry delay `d(a)=min(dmax, d0*c^(a-1))*(1+0.25*jitter(key,a))`,
  deterministic jitter decorrelates lanes without randomness in replay.
- **T1** Retry-EV: retry iff `p_next*V > C + lambda*d(a)`, `p_next` a Beta
  posterior. Falsifier: EV-gated retries lose to fixed max-attempts on
  equal-cost lane-failure simulations.
- Pathway score `S=(pV-C-R+rev+mat)*D`, `D=1-exp(-h/k)`, h = verified
  history length. **T2**: durability-weighted pathways beat raw EV in
  cycle allocation. Falsifier: no improvement / worse floor movement over
  equal-eval cycles vs the adaptive-merge allocator.
- Quorum `Q=weighted_mean + beta*diversity`. **T3**: diversity-bonused
  quorum picks better lanes than plain mean. Falsifier: A/B lane picks
  underperform plain mean on recorded cycle outcomes.
- Continue-As-New `n*=sqrt(2*K_compact/c_replay)` minimises total
  replay+compaction cost. **T4**: measured replay cost grows ~linearly in
  history length. Falsifier: replay cost is flat/sublinear at our scale,
  making compaction pure overhead — then raise threshold.
- Heartbeat limit `mu + k*sigma` of observed activity durations.
