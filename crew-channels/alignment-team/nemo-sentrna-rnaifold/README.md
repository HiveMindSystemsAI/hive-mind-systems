# NEMO / SentRNA / RNAiFold candidate generators — closest Hard

Ray Dec 18 2026: test NEMO/SentRNA/RNAiFold free open-source
candidate generators on closest Hard, exact gate, sandbox publish.
Plain English out, codes inside. Hypothesis creates the test.

## Upstream audit (Dec 18 2026)

- **RNAiFold 3.2** — GPL-3.0, https://github.com/clotelab/RNAiFold
  (cloned home, 4.9 MB). Supports `-EnergyModel 1999 -dangles 1`
  natively — exactly our gate model. Build requires OR-Tools 7.3
  C++ (old API); not installed, not built. Building it is a named
  next step if this lane shows signal.
- **SentRNA** — https://github.com/jadeshi/SentRNA, 1.86 GB repo,
  old TensorFlow + ViennaRNA 1.8.5 binaries, **no license detected**
  via GitHub API. Not cloned/run; no code or model copied.
- **NEMO** (Portela 2018, nested Monte Carlo, 98/100 Eterna100
  reported) — no public code repository found via web/GitHub
  search. Nothing to clone.

## What was tested

Clean-room reimplementations of the three published algorithms
(no upstream code copied), fresh-start (no floor seed), equal 15s
vs floor-seeded baseline anneal, 4 closest Hard (Depth 2.2,
Basic 2.7, Tesla 3.0 tie-class, Malcolm 3.16 GC-cap-3):

- `nemo_style`: nested Monte Carlo 5'->3' unit fill, player-rule
  rollout prior, level-1 nested best-of-k choice, local polish.
  (Level-2 nesting too slow in Python at these lengths — stated.)
- `sentrna_style`: one-shot human-strategy prior sampling +
  adaptive walk (good/bad/missing/boost moves). No neural net.
- `rnaifold_style`: pair-domain constraints + LNS destroy/repair
  beam + no-good cuts, exact-eval scored. No OR-Tools CP.

Exact gate unchanged: Turner1999 dangles=1, delta0 bp0 extra0
viol0 lock0 margin>0 run<N, ties never pass, candidate-only
`submit=False`. Floors are costs, lower better.

## Falsifiers (stated before running)

- F1: no generator beats any floor and none beats baseline cost
  on any target -> outside-generator lane retired as Hard lane;
  keep audit + machinery; building real RNAiFold only on new
  evidence or Ray's word.
- F2: a generator beats baseline fresh-start but not floor ->
  keep as fresh-target infrastructure only.
- F3: any unique_exact claim must re-verify fresh before report;
  ties never submit.

## Results

See results.json / run.log (filled after experiment).

Equal 15s, 16 runs, exact Turner1999 dangles=1:
baseline (floor-seeded) tied floors 2.2 / 2.7 / 3.0 tie / 3.16.
Fresh-start generators, best cost per target:
- Depth: sentrna 21.32, nemo 34.84, rnaifold 41.61 (floor 2.2)
- Basic: sentrna 27.7, nemo 32.8, rnaifold 38.1 (floor 2.7)
- Tesla: sentrna 4.6, nemo 12.3, rnaifold 12.6 (floor 3.0 tie)
- Malcolm: sentrna 21.39, nemo 24.36, rnaifold 32.67 (floor 3.16)
0 beats, 0 unique exact, nothing submitted.

Verdict: F1 triggered. Clean-room fresh generators at 15s in
Python do not approach the deep floor basins; SentRNA-style
adaptive walk was best of the three on every target (Tesla 4.6
fresh is its strongest signal). This does NOT test the real
NEMO (no public code), real SentRNA neural model (no license,
old TF), or real RNAiFold CP (needs OR-Tools 7.3 build; it
supports Turner1999/dangles=1 natively, so building it remains
the named next step on Ray's word). Lane retired as Hard lane;
audit + machinery kept.
