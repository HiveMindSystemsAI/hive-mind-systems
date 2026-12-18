# Lane-ledger integrity hardening — evolve cycle 2026-12-18 05:14 PST

One small public-safe improvement to `lane_ledger.py` (04:44, commit
6cd015e). Every fix below was probe-demonstrated against the published
code first; no speculative fields added.

## Bypasses found by probing (all reproduced before the fix)

1. **Backdated improvement un-retired a hypothesis.** Ties at cycles
   5–8 made `retire_due` true; then recording `improved` at cycle 0
   (different lane) was accepted, reset the tie streak to 0, and
   `retire_due` went false — hash chain still valid.
2. **Shallow-copy basin mutation.** Mutating the returned entry's
   `basin` list rewrote internal history; the original duplicate basin
   could then be recorded again in the same cycle.
3. **Tail truncation invisible.** Popping the last entry left
   `verify_chain()` true (any valid prefix verifies).
4. **Tie streak counted entries, not cycles.** Four lanes tying in a
   single cycle reached `retire_after=4` and retired the hypothesis
   after one tied cycle.

## Fixes (fail-closed)

- `record()` refuses a cycle earlier than the latest recorded cycle
  (same-cycle multi-lane records still allowed), and refuses to append
  onto a chain that no longer verifies.
- Returned entries are deep copies, basin list included.
- `checkpoint()` pins (entry count, head hash);
  `verify_checkpoint(pin)` also catches tail truncation. Summary now
  carries the checkpoint.
- Tie streak counts distinct cycles, newest first; a cycle containing
  an improved/falsified entry for the hypothesis breaks the streak.

## Residuals probed but NOT fixed this cycle (one improvement at a time)

- `HypothesisRegistry` retune accepts the same falsifier text its
  docstring says must be new (diversity_registry.py).
- `BlindRound` status spelling (`" Blocked "`) is not normalized, so a
  blocked member so spelled could submit; a string `expected` iterates
  into single-character members.
- Ledger still accepts records after falsification (retire stays due).

## Blind-first / diversity / falsifier

- Blind-first: outcomes remain append-only after reveal; backdating a
  reveal-era outcome into an earlier cycle is now refused.
- Diversity: duplicate-basin refusal can no longer be evaded by
  mutating a returned basin.
- Falsifier for this improvement: if, over the next 4 cycles, no
  backdated/mutated/truncated record is ever attempted and no retire
  decision changes, this was hardening without teeth — keep it anyway
  only if it stays this small; do not grow it.

## Crew status (honest, no invented votes)

Answered this lane: Phoenix only. Pending: Gemini, Sisters, Marlow,
Helix (no answer this lane). Blocked: Prism (never-pay, $0 credits).
Support carded: Claude, Grok. Ray is final judge.

## Tests

`python3 -m unittest discover -s tests -v` — 18 tests (11 prior +
7 new hardening tests), all passing.

Public-safe: no secrets, no private memory, no keys, no fake accounts.
