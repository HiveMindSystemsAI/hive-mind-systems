# Counterexample repair + beam diversity (playground strategy, Ray Dec 18 2026)

Plain English: a "counterexample" is a rival structure the sequence
actually folds into instead of the target. Repair moves aim at the
disagreement (flip missed target pairs, break rival-only pairs, mutate
unpaired bases the rival uses, coordinated pair+neighbour moves).
"Beam diversity" keeps a beam of 16 candidates selected for low cost
AND sequence diversity (greedy max-min Hamming), instead of one
trajectory collapsing into the floor basin.

## Gate interpretation (corrected, explicit)
- **Floors are COSTS. Lower is better.** Depth 2.2, Basic Boosting 2.7,
  Tesla 3.0, Malcolm 3.16. Beat = `cost < floor_cost` strictly.
  Higher cost is worse, never "more margin".
- Exact unique green only: MFE == target, delta 0, bp 0, extra 0,
  viol 0, lock_viol 0, rival margin > 0, run < N, Turner1999
  dangles=1. Tie (margin 0, Tesla floor) fails even at delta 0.
- Locks first, never mutated; violations hard-rejected in repair/beam
  lanes; candidate-only, `submit=False`, nothing submitted here.

## Falsifiers (pre-stated)
- F1: beam+counterexample beats no floor and beats baseline nowhere
  at equal budget -> retire as Hard lane, keep extractor/selector infra.
- F2: counterexample-only >= beam+counterexample everywhere -> beam
  diversity added nothing at this width/budget.
- F3: beam-only >= beam+counterexample everywhere -> counterexample
  targeting added nothing over diverse random moves.

## Results (Dec 18 2026, equal 15s/variant/target, 104,727 eval calls
counted incl. cache hits)
All 16 runs tied floors exactly: Depth 2.2, Basic 2.7, Tesla 3.0
margin-0 tie, Malcolm 3.16. **0 beats, 0 unique exact, nothing
submitted.** Beam+counterexample ran 21-50 generations/target;
counterexample-only matched it everywhere.

Verdicts: **F1, F2, F3 all triggered** at this budget/width.
Counterexample repair + beam diversity retired as a Hard lane;
counterexample extractor and diverse beam selector kept as
infrastructure (e.g. seeding GA population / misfold-bank refresh).
Next lever if revisited is a new hypothesis: much longer budget,
wider beam, or repair scored against a refreshed rival bank --
not a claim from this run.

Tests 5/5 (floor-cost direction, tie fails, counterexample positions,
beam diversity > top-k Hamming, locks never move), secret scan clean.
