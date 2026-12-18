# RSI Weaver — weight learning on top of Weaver/combined-v2

Ray direction 2026-12-18: improve RSI on top of code Weaver, after
combined-v2. Capability/chaos/woven/Higgs lane weights learn from
real outcomes; anti-stuck; publish tests/scan; experiment closest
Hard exact gate. No submit unless exact green.

## What it does
- One shared candidate; each step Thompson-samples a lane
  (pair / chaos / woven / higgs-mass / tetraloop / internal-GA /
  anti-tie / combined_v2 composite) from Beta posteriors with an
  exploration floor, applies its move, Metropolis-accepts.
- Posteriors seeded ONLY from observed real rows
  (`learn_from_rows`: cost vs prior floor). Skeptical prior
  alpha=1, beta=3 (tied-best mean 0.25). Improved alpha+=1+gain,
  tied beta+=0.5, worse beta+=1.
- Online: lane producing a new best is credited; lanes used through
  a stuck window are debited, weights decay to prior, and the
  anti-stuck detector fires a logistic-chaos kick growing with
  stuck depth.
- Higgs analogy objective weight starts 0 (real ablation falsifier
  triggered: on/off/shuffled tied) and only rises, capped 0.25,
  on a recorded REAL higgs floor improvement. Never softens gate.
- Exact gate: ViennaRNA Turner1999, dangles=1, 37C; unique_exact =
  delta0 bp0 extra0 viol0 lock_viol0 margin>0 (real rival subopt)
  run<N. Ties never pass. Candidate-only, submit=False.

## Experiment (2026-12-18, equal 15s, closest Hard)
History learned: **68 real rows** (alignment diversity, real-top2,
combined-v2, chaos, woven, Higgs ablation). Learned means:
woven/higgs 0.125, anti_tie 0.167, combined_v2 0.10, chaos 0.071,
pair 0.0625, tetraloop/internal_ga 0.25 (unexplored prior).
Analogy weight stayed **0.0**.

rsi_weaver vs fixed combined_v2 vs baseline, Depth/Basic/Tesla/
Malcolm: **all floors tied (2.2/2.7/3.0 tie/3.16), 0 exact,
0 floor beats, nothing submitted.** Anti-stuck kicks fired
(4/5/8/2); lane shares stayed woven (no lane >33%, F2 held).

## Falsifier verdict (stated before running)
F1 triggered: weight learning beat no floor at equal budget ->
Thompson weaving on probation/retire as Hard lane; keep anti-stuck
detector, lane-weight learner, and exact evaluator as
infrastructure for the next lane that earns a real improvement.
F2 held (no collapse). F3 held (analogy weight 0, tested).

Tests 8/8. Run: `BUDGET_S=15 venv-rna/bin/python run_experiment.py`
