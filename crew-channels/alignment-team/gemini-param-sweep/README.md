# Gemini parameter sweep + Hard triage (corrected)

Source: AI Studio artifact `browser-download-20261218T143334...ai_studio_code.py`
(Gemini Hydrogen). Reviewed, not copied: its gate omitted dangles/locks/
violations and treated Beg to Differ 0.5 as valid.

Corrections: **Beg to Differ 0.5 INVALID** (37 lock violations, verified
home 2026-12-18, never submit); floors are costs, lower better, beat iff
cost < floor strict; exact unique green = Turner1999 dangles=1, delta0
bp0 extra0 viol0 lock0, margin>0, run<N, ties fail; candidate-only
`submit=False, ray_gate=False`.

All-Hard triage (home CSV): solved 1, closest 5, near 8, far 69,
no-floor 17, invalid 1 (Beg) = **100 need solving**.

Experiment 2026-12-18: 6 configs (baseline / beam 16x14 / beam 8x24 /
beam+counterexample 32x8 / counterexample 24 / beam+counterexample
16x14) x closest 4 (Depth 2.2, Basic 2.7, Tesla 3.0 tie, Malcolm
3.16), equal 12s each, exact Turner1999 dangles=1, 81,105 evals.
**All 24 tied floors exactly, 0 beats, 0 unique exact, nothing
submitted.** Falsifier triggered: parameter sweep retired as Hard
lane at this budget; triage/planner/gate-validator kept.

Tests 5/5. Runner uses home counterexample-beam exact infra.
