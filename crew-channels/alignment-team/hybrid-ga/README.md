# Hybrid GA seeded closest, longer (Dec 18, 2026)

Ray's direction (Grok outside-source lane): hybrid GA seeded on
the closest Hard floors, longer budget, implement / test /
publish, exact gate. No verbatim Grok text was in the brief, so
no Grok words are quoted or invented here; the design follows
the outside-box lane's named next lever (GA population seeded
floor + neutral variants on the closest, minutes-long budget).

## Design (`hybrid_ga.py`)

- Seeded population (48): floor sequence + neutral/near-neutral
  floor variants (cost <= floor + 0.5, diverse) + fresh
  pair-valid constructions at varied GC bias + floor x fresh
  crosses.
- Pair-block crossover (target pairs inherited whole),
  tournament selection, elitism, duplicate re-mutation.
- Memetic polish: each generation's best child gets a short
  frustrated-biased hill-climb; polished result re-enters.
- Rival-hot mutation: elite's best non-target rival structure
  (exact Turner1999 subopt) biases mutation to disagreeing
  positions.
- Chaos immigrants replace the worst quarter on stagnation;
  mutation grows with stagnation.
- Controls at equal budget: plain crossover GA (floor + fresh,
  no seeding/polish/rival-hot) and baseline anneal
  (combined-v2). Exact gate unchanged: Turner1999 dangles=1,
  delta0 bp0 extra0 viol0 lock0 margin>0 run<N, ties never
  pass, candidate-only `submit=False`. Any unique-exact claim
  is re-verified with a fresh evaluator before reporting.

Depends on sibling `combined-v2` lane (`combined_v2.py`
RealCtx/ExactEval) and `targets.json` (4 closest Hard).

## Falsifiers (stated before running)

- F1: hybrid beats no floor at equal longer budget ->
  probation/retire as Hard lane, keep as infrastructure.
- F2: hybrid cost >= plain GA cost on every target -> hybrid
  extras not worth it.
- F3: a unique-exact claim failing fresh re-verification ->
  claim discarded, gate bug hunt before any submit.

## Experiment (60s per variant/target, 4x outside-box 15s)

12 jobs, pool of 4, exact Turner1999 dangles=1 gate.

| target | floor | hybrid | plain GA | baseline |
|---|---|---|---|---|
| Depth | 2.2 | 2.2 | 2.2 | 2.2 |
| Basic Boosting | 2.7 | 2.7 | 2.7 | 2.7 |
| Tesla (tie) | 3.0 | 3.0 margin 0 | 3.0 margin 0 | 3.0 margin 0 |
| Malcolm (GC-cap-3) | 3.16 | 3.16 | 3.16 | 3.16 |

**0 floor beats, 0 unique exact, nothing submitted.**
Hybrid ran 197-638 generations/target with polish every
generation, 72-300 immigrants, 3-16 neutral seeds found
(Basic's neutral network is thin: only 3 in the seeding
window). Eval counts are not comparable across variants
(baseline counts cache hits; GA lanes count mostly unique
candidates).

## Verdict

F1 and F2 both triggered honestly: at 4x budget, seeded
hybrid GA ties every floor and does not beat plain GA on any
target. Longer + seeded + memetic does not break these
basins. Hybrid GA -> probation as a Hard lane; keep the
seeded-population / polish / rival-hot machinery as
infrastructure for fresh targets (where GA already beat
anneal 6/6). Next levers remain Helix stem-polarity LNS
repair and Marlow no-good cuts (crew-what-else lane), not
more GA time on the closest.

Tests 7/7 pass, secret scan clean.
