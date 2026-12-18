# Solved-solutions prior — input all solved, learn winners' choices

Ray Dec 18, 2026: "Possible if we input all solved solutions to aid
help develop new output codes?" Yes — done, tested, honest result:
signal is real but weak; no closest Hard floor beaten.

## What was input (home only)
229 deduped exact solved solutions from home records
(eterna-points2–7 exact lists + verified candidates), 28,877 nt.
Sequences stay home. Published files carry AGGREGATE counts only
(`prior_counts.json`) — no sequence/structure/lock strings.

## Patterns the winners show
- Unpaired bases are ~76% A in every loop context (hairpin 76.3%,
  junction 75.7%, internal 72.0%, external 78.6%); G almost never
  unpaired (1.4–4.3%).
- Pairs: mean GC pair fraction only 0.34, GU 0.264 — winners are
  AU/GU-rich, not GC-maximal. Closing hairpin pairs lean CG/UA/UG;
  stacked pairs lean AU/UA.
- Top tetraloop motif: CAAAAG (A-rich loops), then UAAAAA, AAAAAU,
  GAAAAC, GGAAAC, CGAAAG.
- Stack transitions: AU outer -> AU inner 43.5%; GU outer -> AU
  inner 47.0%.

## Prior + held-out signal test (F1)
Context prior (pair choice by pair context, base by loop context,
smoothed). Train 182 / test 47 solved, split by puzzle id:
prior gain +0.2208/nt vs shuffled-context +0.2138/nt vs uniform 0.
F1 passes narrowly: patterns are real, but context adds little over
the marginal A-rich/AU-rich bias (contexts look alike).

## Closest Hard test (F2/F3)
Equal 15s x baseline / prior (w=0.03) / shuffled-prior x
Beg/Depth/Basic/Tesla/Malcolm, exact Turner1999 dangles=1 gate,
locks first, ties fail, candidate-only `submit=False`.
- Depth 2.2, Basic 2.7, Tesla 3.0 tie, Malcolm 3.16: tied in all
  variants, 0 unique exact, nothing submitted.
- Beg to Differ: baseline best (57.5), prior 60.6, shuffled 63.5
  vs lock-valid floor 64.5.
- F2+F3 triggered: prior retired as Hard lane; kept as diagnostic /
  seeding bias (A-rich loops, AU/GU pairs). A marginal-only prior
  or prior-seeded population is a new hypothesis.

## Finding: Beg to Differ floor was invalid
The recorded Beg floor (cost 0.5, margin-0 tie) violates 37 of 54
locks — it was never a valid candidate. Lock-valid best home is
~57.5–64.5 cost. Beg is NOT the closest puzzle; Depth 2.2 is.
Any list quoting Beg 0.5 needs correcting.

## Files
`solved_prior.py` (prior + exact evaluator + anneal),
`run_experiment.py`, `prior_counts.json` (aggregate only),
`results.json` (no sequences), `tests/`.
