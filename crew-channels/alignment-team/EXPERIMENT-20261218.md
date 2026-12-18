# Alignment diversity experiment — 2026-12-18 ~04:12 PST (Ray direction)

Six distinct strategies, equal 45s budget, 4 closest Hard targets
(Tesla 7080667, Tricks 7995534, Basic 6262199, Malcolm 6338461),
exact gate Turner1999 dangles=1 delta0 bp0 extra0 viol0 lockviol0
margin>0. **Unique-exact: NONE. Nothing submitted.**

Total evals 157,407. Floors all held (costs Tesla 3.0 tie-class,
Tricks 3.6, Basic 2.7, Malcolm 3.16).

| strategy | outcome vs floor | evals |
|---|---|---|
| baseline-anneal | tied 4/4 | 28,891 |
| anti-tie | tied 4/4 | 25,554 |
| weaver-dream (hypothesis) | tied 4/4 | 31,174 |
| riemann-stride (shape only) | tied 4/4 | 36,930 |
| locks-first (no floor seed) | worse 4/4 (cost 5.2–36.5) | 18,045 |
| basin-escape (novelty bonus) | worse 4/4 (cost 11.7–34.6) | 16,813 |

## Honest findings
- Floor-seeded lanes all return to the same basin; objective/move
  variation does not escape it at 45s. Anti-tie did not break Tesla's
  margin-0 tie.
- From-scratch diversity (locks-first, basin-escape) is far worse at
  this budget — diversity needs much longer budgets or smarter starts,
  falsifier: if from-scratch never reaches floor cost at 4x budget,
  drop it as a Hard-lane strategy.
- RSI capability matrix evolved from this data: tying the floor was the
  best outcome, so retirement is now RELATIVE (tied + never improved +
  another lane improved), else the matrix retires its best lanes.
  Tests 7/7.
- Next UCB assignment: anti-tie, baseline-anneal, riemann-stride,
  weaver-dream. Locks-first/basin-escape deprioritized until retuned
  (longer budget / floor-seeded novelty).

Files: run_experiment.py, results.json, run.log, capability_matrix.py,
capability_snapshot.json, tests/. No secrets/private/pay. No cure claims.
