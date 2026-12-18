# Top-2 DP + combined sampler — alignment-team/top2-combined
Ray paste Dec 18 05:34 PST, safe equivalent. Sandbox first, candidate-only,
submit=False, no applet/network/submit, no secrets.
SURROGATE: DP/energies Turner2004 dangles=0, labelled; exact gate
Turner1999 dangles=1 separate (home ViennaRNA evaluator) and decides.
Gate audit can never full-pass from surrogate (Turner1999/dangles checks fail).
Validation fail-closed: AUGC seq, balanced dot-bracket, IUPAC mask, lengths.
Top-2 DP verified vs brute-force enumeration in tests (7/7).
## Toy ablation (surrogate, budget45, 5 benchmarks x 3 seeds)
baseline 10/15 numeric cost2.6053; chaos 10/15 2.6333; woven 12/15 1.2027;
Higgs 8/15 1.3373 ties1; combined 14/15 cost0.1587 delta0.0293 margin1.176.
Full exact pass 0/15 all variants (surrogate, by design). Locks never violated.
## Closest Hard equal budget (4000 evals/variant/target, exact Turner1999)
Depth/Basic/Tesla/Malcolm x 5 variants: all tied floors
2.2/2.7/3.0(tie margin0)/3.16, 0 exact, 0 beat, nothing submitted.
Falsifier: combined wins toy but no Hard floor beat at equal budget ->
combined on probation for Hard lane; keep top-2 DP margin diagnostic.
Longer closest-only run decides retirement.
