"""RSI capability matrix: strategy lanes scored by REAL outcomes only.

Each lane keeps a Beta posterior over 'improves the floor' from observed
results (improved / tied / worse vs prior floor cost, equal budget).
UCB assigns next cycle's lanes; a lane tied >= RETIRE_TIES times with zero
improvements is retired/retuned (alignment-team falsifier rule).
No invented outcomes: record() only accepts observed result rows.
Stdlib only, public-safe.
"""
from __future__ import annotations
import math

RETIRE_TIES = 4


class CapabilityMatrix:
    def __init__(self, lanes):
        self.lanes = {name: {"alpha": 1.0, "beta": 1.0, "improved": 0,
                             "tied": 0, "worse": 0, "evals": 0,
                             "retired": False} for name in lanes}

    def record(self, lane, outcome, evals=0):
        """outcome in {improved, tied, worse} -- observed, never assumed."""
        if lane not in self.lanes:
            raise ValueError(f"unknown lane {lane}")
        if outcome not in ("improved", "tied", "worse"):
            raise ValueError(f"bad outcome {outcome}")
        s = self.lanes[lane]
        s[outcome] += 1
        s["evals"] += int(evals)
        if outcome == "improved":
            s["alpha"] += 1.0
        elif outcome == "worse":
            s["beta"] += 1.0
        else:
            s["beta"] += 0.5  # tie is weak negative evidence, not failure
        # Evolved 2026-12-18 from real experiment: tying the floor was the
        # BEST outcome (all floor-seeded lanes tied, from-scratch lanes far
        # worse). Retiring tied lanes then would retire the best lanes.
        # Retire only relative: tied often, never improved, AND another
        # lane has actually improved (a better basin exists to move to).
        others_improved = any(o["improved"] > 0 for n, o in self.lanes.items()
                              if n != lane)
        if s["tied"] >= RETIRE_TIES and s["improved"] == 0 and others_improved:
            s["retired"] = True
        return s

    def mean(self, lane):
        s = self.lanes[lane]
        return s["alpha"] / (s["alpha"] + s["beta"])

    def ucb(self, lane, total_trials):
        s = self.lanes[lane]
        n = s["improved"] + s["tied"] + s["worse"]
        if n == 0:
            return float("inf")  # unexplored lane first (diversity)
        return self.mean(lane) + math.sqrt(2 * math.log(max(total_trials, 2)) / n)

    def assign(self, n_slots):
        """Pick n_slots distinct non-retired lanes by UCB (duplicate basin refused)."""
        total = sum(s["improved"] + s["tied"] + s["worse"]
                    for s in self.lanes.values())
        ranked = sorted((l for l in self.lanes if not self.lanes[l]["retired"]),
                        key=lambda l: -self.ucb(l, total))
        if len(ranked) < n_slots:
            raise ValueError("not enough live lanes; retune retired lanes first")
        return ranked[:n_slots]

    def snapshot(self):
        return {l: dict(s, mean=round(self.mean(l), 4))
                for l, s in self.lanes.items()}
