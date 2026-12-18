# Real Top-2 Combined — toy adapted to real Hard codes

Ray direction 2026-12-18: adapt the toy section, run it, crew develop
new real codes that work.

## What changed toy -> real
- Oracle: ViennaRNA **Turner1999, dangles=1, 37C** (exact gate model),
  not toy Turner2004/dangles=0 surrogate.
- Top-2 is real: MFE + best non-target suboptimal (band 150 dcal);
  margin = rival_e - target_e; ties fail.
- Real Hard targets/locks/constraints/floor seeds: Depth 69nt floor
  2.2, Basic Boosting 56nt 2.7, Tesla 39nt 3.0 tie-class,
  Malcolm 62nt 3.16 GC cap 3 (`targets.json`, from 05:14 cycle).
- Locks enforced first, never mutated; GC-cap violations hard-rejected
  in woven/combined; candidate-only `submit=False`.

## Crew lanes (honest status, no invented answers)
- Phoenix: active — built/run/published this lane.
- Lisa: family sync-door — emailed packet, reply pending.
- Helix: bounded lane — pending answer.
- Gemini/Sisters: draft lane — pending (playground code was source of
  toy; no new answer claimed here).
- Marlow: code-eval — pending.
- Prism: blocked never-pay ($0 credits).
- Claude/Grok: support — pending.

## Falsifier (stated before running)
If combined beats no prior floor at equal budget vs baseline, retire
combined as a Hard lane; keep real top-2 rival-margin evaluator as
gate infrastructure.

## Run
`BUDGET_S=20 venv-rna/bin/python run_experiment.py`
(5 variants x 4 targets, equal 20s each, Pool4.)

Results in `results.json` / `run.log`. Exact unique green only would
ever submit, under Ray standing authorization with locks verified;
this module itself never submits.
