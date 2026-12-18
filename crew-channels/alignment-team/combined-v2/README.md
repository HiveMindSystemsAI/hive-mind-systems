# Combined-v2 — Ray paste adapted to real Hard, exact Turner1999

Ray direction 2026-12-18: implement the pasted `combined_v2` code as a
safe equivalent, adapted to real Hard targets.

## Toy -> real
- Oracle: ViennaRNA **Turner1999, dangles=1, 37C** (exact gate), not
  toy Turner2004/dangles=0. Toy design targets/IUPAC masks replaced by
  real Hard targets/locks/constraints/floor seeds (`targets.json`):
  Depth 69nt floor 2.2, Basic Boosting 56nt 2.7, Tesla 39nt 3.0
  tie-class, Malcolm 62nt 3.16 GC-cap-3.
- Kept: tetraloop-motif grafts (blocks found: Depth 1, Basic 1,
  Tesla 0, Malcolm 2), internal-loop GA motif (1/2/1/0),
  mass-weighted frustrated-component + neighbour resample, chaos
  logistic burst on stagnation, synthesis penalty (T7-GG term dropped:
  real locks/constraints decide the 5' end), final unpaired polish
  inside the budget (90% search / 10% polish).
- **ED objective**: ensemble defect from the real Turner1999
  partition function, weight 0.1, per candidate in `combined_v2`;
  `combined_v2_noed` = same moves, no ED (ablation).
- Locks first, never mutated; constraint violations hard-rejected in
  all variants; candidate-only `submit=False`. Exact unique green =
  delta0 bp0 extra0 viol0 lock_viol0 margin>0 run<N; ties fail.

## Falsifiers (stated before running)
- F1: combined_v2 beats no floor at equal budget vs baseline ->
  retire as Hard lane, keep evaluator/ED as infrastructure.
- F2: combined_v2 beats combined_v2_noed nowhere -> ED weight 0
  (pf costs ~15ms/candidate; v2 ran 335-1306 evals vs noed
  805-3505 in the same 20s).

## Result (2026-12-18, equal 20s x 3 variants x 4 closest Hard)
All 12 runs tied their floors exactly (2.2 / 2.7 / 3.0 tie /
3.16), **0 floor beats, 0 unique exact, nothing submitted**.
Best sequence remained the floor seed on every target.
**F1 and F2 both triggered**: combined_v2 retired as a Hard lane;
ED objective weight -> 0 for Hard search (ED kept as a reported
diagnostic: Depth 15.97, Basic 17.12, Tesla 12.88, Malcolm 15.89).
Tetraloop/internal/component/chaos moves all fired (see
`results.json` moves) — the moves work, they just do not beat
these floors at this budget. Baseline eval counts are inflated by
cache repeats; equal *time* is the budget metric.

## Run
`BUDGET_S=20 venv-rna/bin/python run_experiment.py` (Pool4)
Tests: `venv-rna/bin/python -m pytest tests -q` (7 tests; also
runnable as plain functions). Exact unique green only would ever
submit, under Ray standing authorization with locks verified;
this module itself never submits.
