"""Chaos RSI lane Dec 18 2026 (Ray: chaos theory to solve stuck codes).

Deterministic chaos as structured perturbation, not randomness-worship:
- Logistic map x' = r*x*(1-x), r in chaotic regime (3.9..4.0), seeded x0.
- Sensitivity: twin trajectories x0 vs x0+eps diverge; finite-time Lyapunov
  estimate reported. Small seed change -> different kick sequence (butterfly),
  same seed -> identical sequence (reproducible, auditable).
- Anti-stuck detection: cost history tied/no-improvement for >= K checks
  triggers a chaos kick whose amplitude grows with stuck depth.
- Basin hopping: chaos kick (structure moves) + local anneal + Metropolis
  accept at chaos-modulated temperature.
- Structure moves: whole pair-type flips, stem-segment flip, unpaired-block
  rewrite -- locks/pairs respected via ctx.allowed/enforce when provided.
Exact Turner1999 dangles=1 gate decides; candidate-only, submit=False here.
Falsifier: chaos lane never beats floor/baseline cost at equal budget on
closest Hard targets -> retire chaos kicks, keep detector only.
"""
import math

BASES = "AUGC"
PAIR = [('G','C'),('C','G'),('A','U'),('U','A'),('G','U'),('U','G')]

class LogisticMap:
    """Seeded deterministic chaos source. r=3.99 default (fully chaotic)."""
    def __init__(self, seed=42, r=3.99, x0=None):
        if not (3.57 < r <= 4.0):
            raise ValueError("r outside chaotic regime (3.57, 4.0]")
        self.r = r
        if x0 is None:
            # golden-ratio hashing of seed into (0,1), avoid fixed points
            x0 = ((seed * 0.6180339887498949) % 1.0) or 0.3183098861837907
        if not (0.0 < x0 < 1.0) or x0 in (0.25, 0.5, 0.75):
            raise ValueError("x0 must be in (0,1), not a fixed/period point")
        self.x = x0
        self.x0 = x0
        self.n = 0
        for _ in range(50):  # burn-in onto attractor
            self._step()
    def _step(self):
        self.x = self.r * self.x * (1.0 - self.x)
        self.n += 1
        return self.x
    def next(self):
        return self._step()
    def randrange(self, n):
        if n <= 0: raise ValueError("n>0")
        return min(n - 1, int(self.next() * n))
    def choice(self, seq):
        return seq[self.randrange(len(seq))]
    def temperature(self, t_lo=0.05, t_hi=1.2):
        """Chaos-modulated anneal temperature in [t_lo, t_hi]."""
        return t_lo + (t_hi - t_lo) * self.next()

def lyapunov_estimate(r=3.99, x0=0.3183098861837907, eps=1e-8, steps=200):
    """Finite-time sensitivity: twin trajectories diverge exponentially."""
    a, b = x0, x0 + eps
    for _ in range(50):
        a = r * a * (1 - a); b = r * b * (1 - b)
    sep0 = abs(b - a) or eps
    for _ in range(steps):
        a = r * a * (1 - a); b = r * b * (1 - b)
        if abs(b - a) > 0.1:  # saturated; measure growth to saturation
            break
    sep = max(abs(b - a), sep0)
    return math.log(sep / sep0) / steps

class AntiStuck:
    """Detect stuck cycling: no cost improvement for >=k checks."""
    def __init__(self, k=3, eps=1e-9):
        self.k = k; self.eps = eps
        self.best = None; self.stuck = 0; self.checks = 0
    def observe(self, cost):
        self.checks += 1
        if self.best is None or cost < self.best - self.eps:
            self.best = cost; self.stuck = 0
            return False
        self.stuck += 1
        return self.stuck >= self.k
    @property
    def amplitude(self):
        """Kick size grows with stuck depth, capped."""
        return min(12, 2 + self.stuck)

def chaos_kick(seq, ctx, chaos, amplitude):
    """Structure moves driven by chaos stream; locks/pairs respected.
    ctx needs .p (pair map), .locked (dict), .allowed(i,j), .enforce(seq).
    Move mix by chaos value: pair flips / stem segment / unpaired block."""
    s = list(seq); n = len(s)
    pairs = sorted((i, j) for i, j in ctx.p.items() if i < j)
    unpaired = [i for i in range(n) if i not in ctx.p and i not in ctx.locked]
    mode = chaos.next()
    if mode < 0.45 and pairs:
        # flip `amplitude` pair types (structure move, not point mutation)
        for _ in range(amplitude):
            i, j = pairs[chaos.randrange(len(pairs))]
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if opts:
                a, b = opts[chaos.randrange(len(opts))]
                s[i], s[j] = a, b
    elif mode < 0.75 and pairs:
        # stem-segment flip: contiguous run of pairs sharing a stack
        i0, _ = pairs[chaos.randrange(len(pairs))]
        seg = [(i, j) for i, j in pairs if abs(i - i0) <= amplitude]
        for i, j in seg:
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if opts:
                a, b = opts[chaos.randrange(len(opts))]
                s[i], s[j] = a, b
    elif unpaired:
        # unpaired-block rewrite
        start = chaos.randrange(len(unpaired))
        for t in range(amplitude):
            pos = unpaired[(start + t) % len(unpaired)]
            s[pos] = BASES[chaos.randrange(4)]
    return ctx.enforce("".join(s))

def basin_hop_accept(delta_cost, chaos, t_lo=0.05, t_hi=1.2):
    """Metropolis accept at chaos-modulated temperature."""
    if delta_cost <= 0:
        return True
    T = chaos.temperature(t_lo, t_hi)
    return chaos.next() < math.exp(-delta_cost / T)

def exact_gate(g):
    return bool(g.get("unique_exact") and g["delta"] == 0 and g["bp_mismatch"] == 0
                and g["extra_pairs"] == 0 and g["violations"] == 0
                and g["lock_violations"] == 0 and (g.get("margin") or 0) > 0)

FALSIFIER = ("chaos lane never beats floor/baseline cost at equal budget on "
             "closest Hard targets -> retire chaos kicks, keep detector only")
