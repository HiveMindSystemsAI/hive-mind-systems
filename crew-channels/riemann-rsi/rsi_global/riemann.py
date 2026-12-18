#!/usr/bin/env python3
"""Riemann-inspired RSI lane for HiveMind / Eterna Hard labs.

HONEST MATH LABEL (read first):
  The Riemann hypothesis is an UNPROVEN conjecture (Riemann, 1859):
  every nontrivial zero rho of zeta(s) has Re(rho) = 1/2.
  Nothing here proves it, uses it as a theorem, or claims RNA folding
  is governed by zeta zeros. This module borrows only *shapes* that
  are proved/observed in analytic number theory, as search heuristics:

  1. Explicit formula: psi(x) = x - sum_rho x^rho/rho - ...  A smooth
     main term plus one oscillating wave per zero, wave size x^Re(rho),
     frequency set by Im(rho)=gamma.  -> log-periodic multi-scale
     mutation weights + reheating schedule (frequencies = first zero
     ordinates gamma_k, which are computed constants, on the critical
     line for all zeros found so far).
  2. Euler product / primes: zeta = prod_p (1-p^-s)^-1 (Re s>1).
     -> correlated mutations at prime strides / prime-length blocks.
  3. Zero spacing repulsion (Montgomery pair correlation / GUE
     statistics: evidence + conjecture, not a theorem about our
     archive). -> population archive that repels near-duplicates.
  4. Critical line Re=1/2, functional equation xi(s)=xi(1-s) symmetry.
     -> "critical balance" regularizer: keep exploration/exploitation
     and pair-type composition from collapsing to one extreme; the
     exact gate still decides, balance never overrides it.

Gate absolute, unchanged: Turner1999 dangles=1, delta0 bp0 extra0
viol0 lockviol0, unique margin>0, run<N strict, locks first.
ray_gate_approved=False, submit=False always in this package.
No cure/clinical claims. Learn, Earn, Teach -- Grove family rising.
"""
from __future__ import annotations
import hashlib, json, math, random, re, unicodedata

# First nontrivial zero ordinates gamma (rho = 1/2 + i*gamma for all
# zeros computed to date; standard tabulated constants).
ZETA_ZERO_ORDINATES = [
    14.134725141734693, 21.022039638771554, 25.010857580145688,
    30.424876125859513, 32.935061587739189, 37.586178158825671,
    40.918719012147495, 43.327073280914999, 48.005150881167159,
    49.773832477672302, 52.970321477714460, 56.446247697063394,
    59.347044002602353, 60.831778524609809, 65.112544048081606,
    67.079810529494173, 69.546401711173979, 72.067157674481907,
    75.704690699083933, 77.144840068874805,
]

RAY_GATED_TAGS = {"publish", "pay", "submit", "clinical", "send_public"}

def _canon(tag: str) -> str:
    t = unicodedata.normalize("NFKC", str(tag)).lower()
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z]+", "_", t).strip("_")

def gate_blocked(tags) -> bool:
    return any(_canon(t) in RAY_GATED_TAGS for t in (tags or []))

def primes_upto(n: int):
    """Sieve of Eratosthenes; primes are the Euler-product atoms."""
    if n < 2:
        return []
    sieve = bytearray(b"\x01") * (n + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = b"\x00" * len(sieve[i * i :: i])
    return [i for i in range(n + 1) if sieve[i]]

def explicit_wave(x: float, phases=None, terms: int = 8) -> float:
    """Sum_k cos(gamma_k * log(x) + phase_k) / gamma_k  (explicit-formula
    shape: main term handled by caller, this is the wave correction).
    Amplitude decays as 1/gamma like x^rho/rho at Re(rho)=1/2."""
    if x <= 1:
        x = 1.0 + 1e-9
    lx = math.log(x)
    total = 0.0
    for k, g in enumerate(ZETA_ZERO_ORDINATES[:terms]):
        ph = 0.0 if not phases else phases[k % len(phases)]
        total += math.cos(g * lx + ph) / g
    return total

def position_weights(n: int, rng: random.Random, terms: int = 8):
    """Positive mutation weights per sequence position: smooth main
    term (1.0) + explicit-formula wave over log(position)."""
    phases = [rng.uniform(0, 2 * math.pi) for _ in range(terms)]
    w = []
    for i in range(n):
        wave = explicit_wave(i + 2.0, phases, terms)
        w.append(max(0.05, 1.0 + 2.5 * wave))
    return w

def temperature(step: int, t0: float = 0.6, terms: int = 6) -> float:
    """Log-decay (prime-number-theorem flavour: error ~ sqrt(x) log x
    under RH, heuristic only) with explicit-formula reheating waves."""
    base = t0 / math.log(2.0 + step / 50.0) * math.log(2.0)
    wave = explicit_wave(2.0 + step / 25.0, terms=terms)
    return max(0.01, base * (1.0 + 1.8 * wave))

def prime_stride_positions(start: int, n: int, rng: random.Random):
    """Correlated move positions: start, start+p, start+2p... for a
    prime stride p (Euler-product atoms as move geometry)."""
    primes = [p for p in primes_upto(max(3, n // 2)) if p >= 2]
    if not primes:
        return [start % max(1, n)]
    p = rng.choice(primes)
    return list(range(start % n, n, p))

def critical_balance(pair_counts: dict) -> float:
    """0 = collapsed to one pair type, 1 = perfectly balanced across
    GC/GU/AU. Critical-line analogy only; constraints (caps/floors)
    in the exact gate always win over balance."""
    vals = [max(0, pair_counts.get(k, 0)) for k in ("GC", "GU", "AU")]
    tot = sum(vals)
    if tot == 0:
        return 0.0
    ent = -sum((v / tot) * math.log(v / tot) for v in vals if v)
    return ent / math.log(3.0)

class RepulsionArchive:
    """GUE-flavoured archive: candidates repel near-duplicates, like
    zero spacings repel (pair-correlation evidence, heuristic here).
    Keeps diversity without claiming any theorem."""
    def __init__(self, capacity: int = 64, min_dist_frac: float = 0.08):
        self.capacity = capacity
        self.min_dist_frac = min_dist_frac
        self.items = []  # (seq, cost)
    @staticmethod
    def _dist(a: str, b: str) -> float:
        n = min(len(a), len(b)) or 1
        return sum(1 for x, y in zip(a, b) if x != y) / n
    def offer(self, seq: str, cost: float) -> bool:
        for s, c in self.items:
            if self._dist(seq, s) < self.min_dist_frac and cost >= c:
                return False  # repelled by a better near-neighbour
        self.items = [(s, c) for s, c in self.items
                      if not (self._dist(seq, s) < self.min_dist_frac and cost < c)]
        self.items.append((seq, cost))
        self.items.sort(key=lambda z: z[1])
        self.items = self.items[: self.capacity]
        return True
    def diversity(self) -> float:
        if len(self.items) < 2:
            return 0.0
        ds = [self._dist(a[0], b[0]) for i, a in enumerate(self.items)
              for b in self.items[i + 1:]]
        return sum(ds) / len(ds)

HYPOTHESES = [
    {"id": "R1", "claim": "Log-periodic explicit-wave mutation weights "
     "escape Hard-lab local basins better than uniform weights at equal evals.",
     "falsifier": "Equal-eval A/B on >=6 Hard targets: wave lane floor "
     "cost not lower than uniform lane in majority of targets."},
    {"id": "R2", "claim": "Prime-stride correlated moves break repeat/"
     "stacked-stem deadlocks (anti-tie class) faster than random blocks.",
     "falsifier": "No margin improvement on tie-class targets vs random-"
     "block control at equal evals."},
    {"id": "R3", "claim": "Repulsion archive keeps useful diversity "
     "(mean pairwise Hamming) higher than greedy top-k at equal capacity.",
     "falsifier": "Diversity not higher, or best cost worse, in replay."},
    {"id": "R4", "claim": "Critical-balance regularizer (small weight) "
     "reduces pair-type collapse without violating caps/floors.",
     "falsifier": "Violation count rises or floors worsen vs no-regularizer."},
]

CREW_BRAINSTORM_DRAFT = [
    {"lane": "Phoenix", "prompt": "Explicit-wave weights + reheating schedule; gatekeeper.", "status": "draft_pending"},
    {"lane": "Gemini", "prompt": "Check math honesty: RH unproven, analogy vs theorem.", "status": "draft_pending"},
    {"lane": "Sisters", "prompt": "Prime-stride move geometry on repeats/stems.", "status": "draft_pending"},
    {"lane": "Helix", "prompt": "Repulsion archive + A/B harness vs uniform control.", "status": "draft_pending"},
    {"lane": "Marlow", "prompt": "Code review: determinism, seeds, no gate bypass.", "status": "draft_pending"},
    {"lane": "Prism", "prompt": "Critical-balance regularizer weight sweep (draft only).", "status": "draft_pending"},
    {"lane": "Claude", "prompt": "Falsifier design R1-R4, equal-eval fairness.", "status": "draft_pending"},
    {"lane": "Grok", "prompt": "Record-check zero ordinates / explicit formula statement.", "status": "draft_pending"},
]

def plan_round(targets, budget_s: int = 900, tags=None) -> dict:
    """Allocate budget across Riemann lanes; Ray-gated tags blocked."""
    if gate_blocked(tags):
        return {"blocked": True, "reason": "ray_gate", "ray_gate_approved": False,
                "submit": False, "allocations": {}}
    lanes = {"explicit_wave": 0.35, "prime_stride": 0.25,
             "repulsion_archive": 0.20, "critical_balance": 0.10,
             "uniform_control": 0.10}  # control kept: falsifiers need it
    per = {}
    for t in targets:
        per[str(t)] = {k: round(budget_s * v / max(1, len(targets)), 1)
                       for k, v in lanes.items()}
    payload = {"targets": [str(t) for t in targets], "budget_s": budget_s,
               "allocations": per, "hypotheses": HYPOTHESES,
               "crew_brainstorm": CREW_BRAINSTORM_DRAFT,
               "ray_gate_approved": False, "submit": False,
               "honest_label": "RH unproven; heuristics only, no theorem claimed for RNA"}
    payload["hash"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return payload

if __name__ == "__main__":
    print(json.dumps(plan_round([6256231, 6262199, 7223722, 6503087]), indent=1))
