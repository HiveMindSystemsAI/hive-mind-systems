# Riemann hypothesis — what it is, honestly, and what we borrow

Ray direction 2026-12-17: team learn how it works, brainstorm HiveMind
codes, use them for Eterna Hard labs. Crew lanes are draft prompts
pending answers — no votes invented.

## The math (proved vs conjectured, kept separate)

- zeta(s) = sum_n 1/n^s for Re(s) > 1, and Euler's product
  zeta(s) = prod_p (1 - p^-s)^-1 over primes p: unique factorization
  written analytically. (Proved, Euler 1737.)
- Riemann (1859) analytically continued zeta to the complex plane
  (pole at s=1), proved the functional equation xi(s) = xi(1-s) for
  the completed xi function, so nontrivial zeros lie in the critical
  strip 0 < Re(s) < 1 and are symmetric about Re(s) = 1/2.
- **Riemann hypothesis (UNPROVEN conjecture): every nontrivial zero
  has Re(rho) = 1/2.** Trivial zeros at s = -2, -4, ... are understood.
  First zero ordinates gamma: 14.1347..., 21.0220..., 25.0108...
  (rho = 1/2 + i gamma for all zeros computed so far — computation,
  not proof).
- Prime number theorem (proved 1896): pi(x) ~ Li(x). RH is equivalent
  to a sharp error bound, roughly |pi(x) - Li(x)| = O(sqrt(x) log x).
- Explicit formula (proved, schematic): psi(x) = x - sum_rho x^rho/rho
  - ... Each zero contributes an oscillating wave of size x^Re(rho)
  with frequency Im(rho). Smooth main term + wave corrections.
- Zero spacing statistics resemble GUE random-matrix eigenvalues
  (Montgomery pair correlation, Odlyzko computations): strong
  evidence/conjecture, zeros appear to repel each other.

Sources consulted 2026-12-17: Wikipedia "Riemann hypothesis" (Ray's
link), riemann.wiki guide, leehyeokjong.com Riemann explainer,
docs.numerisect.com zeta notes. Statements above are standard;
nothing here is a new result.

## What we borrow for Eterna (heuristics only — analogy, not theorem)

RNA folding is NOT governed by zeta zeros, and RH being true/false
would change nothing about Turner1999 energies. We borrow shapes:

1. Explicit-formula waves -> log-periodic mutation weights and
   reheating schedule, frequencies = gamma_k. Multi-scale, deterministic,
   never purely periodic (gammas are incommensurate-ish), so the search
   keeps visiting new scales like waves over the primes.
2. Euler product / primes -> prime-stride correlated mutations and
   prime-length blocks, aimed at repeat/stacked-stem deadlocks
   (the anti-tie class that blocked To be at Odds until 2026-12-17).
3. Zero repulsion -> repulsion archive for population diversity.
4. Critical line symmetry -> critical-balance regularizer against
   pair-type / explore-exploit collapse. Gate constraints always win.

Hypotheses R1-R4 with falsifiers live in rsi_global/riemann.py.
A uniform-mutation control lane is kept in every allocation so the
falsifiers can actually fire. Equal-eval A/B decides; floors and the
absolute exact gate decide submission, never the analogy.

Gate absolute: Turner1999 dangles=1, delta0 bp0 extra0 viol0
lockviol0, unique margin>0, run<N strict, locks checked first.
Ties/near-misses/proxy never submit. ray_gate_approved=false,
submit=false in this package; exact unique-green paste is parent
lane under Ray's standing authorization. No cure/clinical claims.
