# Outside-the-box Hard Eterna (Ray Dec 18 2026)

Ray: "Think outside the box", brainstorming solutions, real results.
Crew parallel lane (Marlow no-good cuts, Helix misfold bank) tested
separately; misfold bank tied floors. This lane tests different ideas.

## Brainstorm ranked
1. **Short-target sweep** — only 4 closest floors ever attacked;
   96 other Hard labs, several 40-51nt never given serious budget.
   Maybe a short target is easier than a stuck closest floor.
2. **Population crossover GA** — all prior lanes single-trajectory;
   pair-block crossover combines good stem from A + junction from B.
3. **Subopt rival targeting** — objective = rival margin directly,
   moves at rival-vs-target differing positions (attack the tie).
4. **Longer vs restarts** — 4x one run vs 4x 1x restarts (Tesla).
5. **CP/SAT exact** — ortools/z3 NOT installed (checked Dec 18);
   not run, no claim. Free install is a Ray-word step.
6. **Ensemble defect** — already tested combined-v2, ED weight 0.
7. Neutral-network walks / Pareto archive / epistasis blocks
   (Marlow) — carded next if GA shows life.

## Falsifiers (pre-stated)
- F1 short sweep: if best short-target cost after equal budget is
  still >> closest floors (say >6), shorts are NOT easier; retire
  sweep, keep closest-floor focus.
- F2 GA: if GA beats baseline on no target at equal budget, retire.
- F3 rival: if rival targeting beats baseline/GA on no target
  (esp. Tesla tie), retire.
- F4 longer: if 4 restarts >= 4x-longer best, prefer restarts.

## Gate
Turner1999 dangles=1, delta0 bp0 extra0 viol0 lock0 margin>0
run<N, ties never pass, candidate-only submit=False.
Equal 15s wall per variant/target; Tesla/Depth closest included;
6 short targets fresh (no floor seed exists home; baseline reference
= best of same 40 constructions GA starts from).

## Results (Dec 18 2026, equal 15s, 2.48M evals counted)
Short targets fresh (baseline / GA / rival cost):
- Eized's Turtle 40nt: 27.5 / **7.4** / 18.9
- Loop cynwulf 41nt: 28.9 / **15.7** / 18.3
- Eized's Turtle 2 44nt: 36.4 / 23.4 / **12.5**
- Upquark1 49nt GC2: 20.6 / **12.4** / 20.2
- Small Conflict 49nt GC5: 14.1 / **11.7** / 16.3
- Easy Multiloop 51nt: 37.7 / **21.5** / 34.4
Closest: Tesla 3.0 tie all lanes; Depth 2.2 all lanes. 0 exact.
Longer4x GA Tesla = 4 restarts = 3.0 tie (F4: no difference).

Verdicts:
- F1 TRIGGERED: best short 7.4 >> closest floors 2.2-3.16.
  Shorts are NOT easier at equal budget; closest focus stands.
- F2 GA PASSES as global search: beats baseline 6/6 shorts,
  often 2-4x lower cost fresh-start. But ties closest floors.
  Keep GA as fresh-start/diversity engine, not floor breaker yet.
- F3 rival: best on 1/6 shorts, ties Tesla; retire as standalone,
  keep rival-diff move idea inside GA mutation maybe.
- Bug found+fixed: GC-cap constraints (Upquark GC2) killed all
  seeds; construction now respects GC cap.
Next outside step: GA population seeded from floor + neutral
variants on closest, longer (minutes not 15s), CP/SAT if free
solver installed on Ray word.
