# Rfam public-motif graft lane (2026-12-18)

Ray direction: use virus/RNA database research to generate solving
codes. Plain-English scope: the only database material used is the
home matrix-library Rfam seed pack (`rfam_seeds_v1`, Rfam 15.1 seed
alignments, CC0) — 5S rRNA (RF00001), hammerhead ribozyme type III
(RF00008), tRNA (RF00005), purine riboswitch aptamer (RF00167).
**No pathogen/virus sequences, no pathogen engineering, no medical
claims.** Short unpaired loop/bulge/junction runs (1–8 nt, 38 motifs)
from those natural non-coding RNA consensuses are grafted onto
same-length unpaired runs of real Hard floor seeds. Pairs and locks
are never touched by a graft. Candidate-only, `submit=False`.

Exact gate unchanged: ViennaRNA Turner1999, dangles=1, 37C; unique
green = delta0 bp0 extra0 viol0 lock_viol0 margin>0 (real rival
subopt) run<N. Ties never pass.

## Experiment (equal budget, closest Hard)

20s × {baseline pair-flip, rfam_graft, shuffled_motif control} ×
{Depth 2.2, Basic Boosting 2.7, Tesla 3.0 tie, Malcolm 3.16 GC-cap-3}
= 12 runs, exact Turner1999 gate.

Result: **all 12 tied their floors exactly, 0 floor beats, 0 unique
exact, nothing submitted.** The shuffled-motif control tied
identically, so motif content showed no signal over random unpaired
changes at this budget/bank size.

Falsifiers (stated before running in `rfam_motif.py`):
- F1 triggered: rfam_graft beat no floor vs baseline → retired as a
  Hard lane; motif extractor kept as infrastructure.
- F2 triggered: rfam_graft did not beat shuffled_motif anywhere →
  do not claim database research helped the solver here. A larger,
  still-safe motif bank (more non-pathogen Rfam families) or
  structure-context-matched grafts would be a new hypothesis, not a
  continuation of this one.

Tests 6/6 pass (safe families only, graft unpaired-only over 200
trials/target, locks untouched, shuffled control composition, Tesla
tie never unique, floor costs reproduce). Secret scan clean.

Run: `~/workspace/sandbox/venv-rna/bin/python run_experiment.py`
(`BUDGET_S` per variant/target).
