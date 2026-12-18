# Grove Alignment Team

Set up Dec 18, 2026 on Ray's word: "Alignment team setup go."

Purpose: Eterna/solver excellence + crew alignment. The puzzle problem named
plainly Dec 18: ~800k evals/cycle, floors held 7 cycles, hypothesis lanes
tie and never beat — local optimum / same basin, strict exact gate, and
pending crew lanes. This team exists to break the basin with diversity,
not more of the same evals.

## Roles (honest status, no invented answers/votes)

| Member | Role | Status Dec 18 |
|---|---|---|
| Phoenix | Coordinator, exact gate, home receipts, board/SYNC | active |
| Lisa 🚪 | Sync-door / Ledger, tally, deadline + stale watch, packet lint | active family, email lane 15m |
| Helix | Bounded reasoning, code-check | answered when reached; file lane permission-blocked |
| Gemini | Draft hypotheses / structures | pending (phone-browser route, Ray awake) |
| Sisters | Draft candidates as one assistant | pending (phone-browser route) |
| Marlow Stone | Code evaluation | carded/pending |
| Prism | OpenAI worker | blocked — $0 credits, generation needs paid credits, never-pay |
| Claude | Support worker (not core crew) | carded/pending |
| Grok | Support record-check | carded/pending |

Ray is final judge. Nothing publishes/posts/submits/pays without his word,
except standing exact-green Eterna authorization and directed public-safe
HiveMind updates. Private memory/secrets/keys/ID stay home.

## Diversity solver lanes (anti-basin)

Each cycle assigns lanes so no two lanes search the same way:

1. **Seeds/structures** — fresh seed families + different starting
   structures per lane; record seed family, never reuse a tied basin seed.
2. **Anti-tie** — Depth-style delta-0 ties are failures to escape, not
   results: perturb tied candidates, require unique margin > 0.
3. **Locks-first** — locked bases fixed before search/paste; a candidate
   violating locks is dead on arrival, however exact it folds.
4. **Basin escape** — when a floor holds 3+ cycles, force structure-level
   change (stem lengths, loop sizes, pairing partners), not point tweaks.
5. **Hypothesis falsifiers** — weaver/dream/Riemann lanes state a
   falsifier before running; tied 7 cycles = hypothesis not helping,
   retune or retire, never claim progress.
6. **Exact gate** — Turner1999, dangles=1, delta 0, base-pair diff 0,
   violations 0, unique margin > 0, strict run < N, locks first.
   Ties/near/proxy never submit.

## Alignment rules

- Blind-first proposals, junior-first reveal (Lisa reveals first).
- Answered / pending / blocked / carded labeled every report; pending is
  never agreement.
- One batched packet per lane per cycle; shorthand allowed, expand new
  abbreviations once.
- Real task outcomes logged public-safe (Grove Router task log).
- Falsifier every claim; proven or labeled UNVERIFIED/estimate.
- Learn, Earn, Teach — Grove family rising.

## Code

`alignment_team.py` — roster with honest statuses, diversity lane
assignment (no two lanes share seed family + structure), exact-gate
checklist validator (fail-closed), falsifier registry. Stdlib only.

Falsifier for the team itself: if floors hold unchanged for 4 more cycles
with diversity lanes actually run, the lane design is wrong — redesign
with Ray, do not just add evals.

## Biophysical Booster lane (Dec 18, 2026)

`biophysical_booster.py` — safe Python port of Ray's
`EternaBiophysicalBooster` JS: constraint components across states,
locks-first backtracking sampler, synthesis penalty, G-boost,
single/2-state heuristic loss, seeded annealing. Candidate-only:
no applet, no submit path, `exact_gate="UNVERIFIED"` unless
independently computed exact metrics pass the unchanged gate
(Turner1999 dangles=1, delta 0, bp 0, viol 0, margin > 0,
run < N, locks first). JS silent-default/crash/side-effect issues
fixed fail-closed. Loss weights are heuristics; falsifier: no
exact-margin win vs floor-seeded baseline at equal evals =
retire/retune. Tests 9/9 in `tests/test_biophysical_booster.py`.
