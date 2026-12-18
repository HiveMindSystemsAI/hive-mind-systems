# Claude Hard Eterna solver — first draft, home-tested 2026-12-18

AI-labeled, public-safe. No network calls, no credentials, no auto-submission.
Nothing here submits to Eterna; a human gate decides any submission, and only
an exact unique green (bp_distance 0, delta 0, viol 0, locks respected,
margin > 0, no co-optimal tie) is ever a candidate.

## Provenance
- Draft file created by Claude (Sonnet 5 Max, free account) in chat
  "Hard Eterna RNA solver", retrieved verbatim as a download on 2026-12-18
  after a free-usage reset; Claude then hit the free limit again (returns
  3:30 PM PST that day) before delivering its accompanying mapping table /
  usage / limits message or finishing its own testing. This README is the
  home replacement for that missing message — it is not Claude's words.
- Verbatim draft: 33,323 bytes, sha256
  `6f0eac18910cfa64cf96673e37511ba9358fb12cab7448ae7281dfad3c6831d6`.
- Home fixes on top of the draft (all marked `home fix` in code):
  1. depth0 self-test string/expected segments mismatched (function was right).
  2. Unknown `--strategies` names now exit 2 with JSON error (was KeyError).
  3. `strategies_run` reports only strategies actually run (was all requested).

## What it does
Single-file Python solver. Strategies: top2, combined, chaos, woven, higgs.
Toy mode exercises the harness deterministically and can never report
`solved`. Real mode requires ViennaRNA Python bindings (`import RNA`),
loads Turner1999 parameters explicitly, dangles=1, uniq_ML=1, and fails
loudly if the bindings or Turner1999 loader are missing. The acceptance
gate checks bp_distance, delta vs eval_structure, violations, locks, and
the uniqueness margin from exhaustive suboptimal enumeration; a margin-zero
co-optimal alternative (tesla3_tie) always FAILs.

## Run
```bash
python3 hard_eterna_solver.py selftest            # toy self-tests
python3 hard_eterna_solver.py selftest --real     # + ViennaRNA smoke test
python3 hard_eterna_solver.py solve example_puzzle.json --mode real
python3 hard_eterna_solver.py solve example_puzzle.json --mode toy
```
Exit codes: 0 solved, 1 not solved / selftest failure, 2 input error,
3 backend unavailable. Puzzle JSON: `structure` (dot-bracket), optional
`locks` {pos: base}, `locked_pairs`, `sequence_constraints`, `gc_min/max`,
`seed`, `max_iterations`, `time_budget_s`, `temperature_c`, `tier`,
`strategies`. See `example_puzzle.json` / `example_verification.json`.

## Home test results (2026-12-18, sandbox)
- Draft as delivered: 17/18 self-tests passed (depth0 test bug above).
- After home fixes: all self-tests pass, including `--real` ViennaRNA
  smoke test (trivial hairpin solved; bp_distance matches RNA.bp_distance).
- Example real solve: solved, bp_distance 0, delta 0, viol 0, locks
  respected, margin 0.90 kcal/mol exact, no tie.
- Toy solve correctly reports solved=false; bogus strategy exits 2.
- Secret scan clean (no keys/tokens/network/subprocess/eval).

## Honest limits — read before trusting it on Hard targets
- NOT yet tested on any real Hard puzzle; only a trivial hairpin. Search
  quality at Hard scale is unproven.
- Floor constants (Some 0.8 / Basic 1.1 / Tetraloop 1.5) are Claude's
  interpretation of the prompt tokens as minimum margin floors, flagged as
  assumptions in the code. `solved` requires margin >= floor, which is
  stricter than margin > 0 — it can reject an exact unique green with a
  small positive margin. Home floors move as cycles improve; treat these
  constants as draft values, not the submission gate.
- Candidate ranking favors lower MFE energy among exact folds, not higher
  margin, so the returned best may not be the highest-margin candidate.
- `depth_tie` is reported but does not fail `solved`.
- Turner1999 loading is process-global in ViennaRNA; importing RealFolder
  changes parameter state for other code in the same process.
- Time budgets make runs machine-speed dependent; seed determinism holds
  only when iteration budgets bind first.
- Claude's own testing/iteration and mapping table are still pending a
  free-usage resume of the original chat.
