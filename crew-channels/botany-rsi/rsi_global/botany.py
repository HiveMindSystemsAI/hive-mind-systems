"""Botany-inspired RSI solver lanes for Hive Mind / Grove.

Ray's direction (2026-12-17): crew brainstorm how botany of plants ties
into biological-systems solutions; create new RSI codes from the ideas;
learn how universal design network is connected.

Honest labels:
- Every plant->solver mapping here is a HYPOTHESIS / design analogy,
  not a biological claim and not clinical guidance.
- Lanes propose candidates only. Exact gate decides. ray_gate_approved
  is always False; nothing submits/publishes from this module.
- Crew lane assignments are DRAFT brainstorm prompts for crew review,
  not answers received from those crew members.

Plant lanes implemented:
1. phyllotaxis   - golden-angle (137.508 deg) mutation-site spacing:
                   diversified, non-clumping exploration of positions.
2. root_foraging - root tips branch toward nutrient gradient
                   (objective improvement); poor tips prune.
3. mycorrhizal   - fungal-network sharing: population exchanges
                   successful sequence motifs between individuals.
4. seed_bank     - dormancy + dispersal: archive dormant candidates,
                   long-jump dispersal, reactivate on stagnation.
5. phototropism  - gradient ascent toward light (objective), small
                   auxin-like steps, re-aims each round.
6. stomata_gate  - resource gating: opens only when improvement per
                   evaluation cost clears a threshold; closes under
                   stress (repeated failure) to conserve budget.
7. grafting      - splice a contiguous segment from a donor parent
                   onto a stock parent (recombination with a union).
8. venation      - leaf-vein redundancy archive: keep diverse routes
                   (Hamming-binned elites) so one blocked path never
                   kills the whole search.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

BASES = "ACGU"
GOLDEN_ANGLE = 137.50776405003785  # degrees; phyllotaxis divergence
RAY_GATE_APPROVED = False

Objective = Callable[[str], float]  # lower is better


def _hash(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, default=str).encode()
    ).hexdigest()


def mutate(seq: str, pos: int, rng: random.Random) -> str:
    choices = [b for b in BASES if b != seq[pos]]
    return seq[:pos] + rng.choice(choices) + seq[pos + 1:]


def hamming(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))


# --- Lane 1: phyllotaxis -------------------------------------------------
def phyllotaxis_positions(n: int, count: int, offset: int = 0) -> List[int]:
    """Golden-angle spaced positions in [0,n): maximally spread sites."""
    if n <= 0:
        return []
    frac = GOLDEN_ANGLE / 360.0
    seen, out = set(), []
    k = offset
    while len(out) < min(count, n):
        p = int(((k * frac) % 1.0) * n) % n
        if p not in seen:
            seen.add(p)
            out.append(p)
        k += 1
        if k > offset + 100 * n + 100:
            break
    return out


def phyllotaxis_lane(seq: str, rng: random.Random, offset: int = 0,
                     sites: int = 6) -> List[str]:
    return [mutate(seq, p, rng)
            for p in phyllotaxis_positions(len(seq), sites, offset)]


# --- Lane 5: phototropism (gradient) -------------------------------------
def phototropism_lane(seq: str, objective: Objective,
                      rng: random.Random, probes: int = 12) -> Tuple[str, float, int]:
    """Probe single mutations, step toward the best (light)."""
    best, best_val, evals = seq, objective(seq), 1
    positions = phyllotaxis_positions(len(seq), min(probes, len(seq)),
                                       rng.randrange(len(seq) or 1))
    for p in positions:
        cand = mutate(seq, p, rng)
        val = objective(cand)
        evals += 1
        if val < best_val:
            best, best_val = cand, val
    return best, best_val, evals


# --- Lane 2: root foraging ------------------------------------------------
@dataclass
class RootTip:
    seq: str
    value: float
    depth: int = 0


def root_foraging_lane(tips: List[RootTip], objective: Objective,
                       rng: random.Random, branch: int = 3,
                       keep: int = 6) -> Tuple[List[RootTip], int]:
    """Each tip branches; tips in rich soil (low objective) survive."""
    evals = 0
    children: List[RootTip] = []
    for tip in tips:
        for cand in phyllotaxis_lane(tip.seq, rng,
                                     offset=rng.randrange(97), sites=branch):
            children.append(RootTip(cand, objective(cand), tip.depth + 1))
            evals += 1
    pool = sorted(tips + children, key=lambda t: t.value)
    # prune: keep best, but enforce a little spread (roots don't all
    # crowd one patch)
    kept: List[RootTip] = []
    for t in pool:
        if all(hamming(t.seq, k.seq) >= 1 for k in kept) or len(kept) < 2:
            kept.append(t)
        if len(kept) >= keep:
            break
    return kept, evals


# --- Lane 3: mycorrhizal sharing ------------------------------------------
def mycorrhizal_lane(population: List[str], objective: Objective,
                     rng: random.Random, motif: int = 6) -> Tuple[List[str], int]:
    """Exchange a motif segment from the best individual into others."""
    if len(population) < 2:
        return population, 0
    scored = sorted(population, key=objective)
    evals = len(population)
    donor = scored[0]
    out = [donor]
    n = len(donor)
    for seq in scored[1:]:
        start = rng.randrange(max(1, n - motif))
        grafted = seq[:start] + donor[start:start + motif] + seq[start + motif:]
        out.append(grafted if objective(grafted) <= objective(seq) else seq)
        evals += 2
    return out, evals


# --- Lane 7: grafting ------------------------------------------------------
def graft(stock: str, donor: str, rng: random.Random) -> str:
    n = min(len(stock), len(donor))
    a, b = sorted(rng.sample(range(n + 1), 2)) if n > 1 else (0, n)
    return stock[:a] + donor[a:b] + stock[b:]


# --- Lane 4: seed bank -----------------------------------------------------
@dataclass
class SeedBank:
    dormant: List[Tuple[float, str]] = field(default_factory=list)
    capacity: int = 64

    def deposit(self, seq: str, value: float) -> None:
        if all(seq != s for _, s in self.dormant):
            self.dormant.append((value, seq))
            self.dormant.sort()
            self.dormant = self.dormant[:self.capacity]

    def disperse(self, seq: str, rng: random.Random, jumps: int = 4) -> str:
        """Long-jump dispersal: several mutations at phyllotaxis sites."""
        out = seq
        for p in phyllotaxis_positions(len(seq), jumps, rng.randrange(131)):
            out = mutate(out, p, rng)
        return out

    def reactivate(self, rng: random.Random) -> Optional[str]:
        if not self.dormant:
            return None
        # germinate a random dormant seed, biased to the better half
        half = self.dormant[:max(1, len(self.dormant) // 2)]
        return rng.choice(half)[1]


# --- Lane 6: stomata gate --------------------------------------------------
@dataclass
class StomataGate:
    """Opens when improvement/eval clears threshold; stress closes it."""
    threshold: float = 0.0
    stress: float = 0.0
    max_stress: float = 5.0

    @property
    def open(self) -> bool:
        return self.stress < self.max_stress

    def record(self, improvement: float, evals: int) -> bool:
        rate = improvement / max(1, evals)
        if rate > self.threshold:
            self.stress = max(0.0, self.stress - 1.0)
            return True
        self.stress += 1.0
        return False

    def breathe(self) -> None:
        """Night recovery: stress decays so the gate can reopen."""
        self.stress = max(0.0, self.stress - 2.0)


# --- Lane 8: venation archive ----------------------------------------------
@dataclass
class VenationArchive:
    """Diverse elites binned by coarse signature (redundant routes)."""
    bins: Dict[str, Tuple[float, str]] = field(default_factory=dict)

    @staticmethod
    def signature(seq: str) -> str:
        # GC-content band + first/last bases: cheap diversity bin
        gc = sum(1 for b in seq if b in "GC") / max(1, len(seq))
        return f"{int(gc * 5)}:{seq[:2]}:{seq[-2:]}" if len(seq) >= 2 else "x"

    def offer(self, seq: str, value: float) -> bool:
        sig = self.signature(seq)
        if sig not in self.bins or value < self.bins[sig][0]:
            self.bins[sig] = (value, seq)
            return True
        return False

    def routes(self) -> List[str]:
        return [s for _, s in sorted(self.bins.values())]


# --- Exact gate (fail-closed) ----------------------------------------------
def exact_gate(seq: str, target_structure: str) -> Dict:
    """Eterna-style exact gate. Fail-closed without ViennaRNA.

    Turner1999 dangles=1 settings are the crew standard; ViennaRNA
    defaults approximate it -- label honestly, in-game green decides.
    """
    result = {"seq": seq, "target": target_structure,
              "viennarna_verified": False, "gate_pass": False,
              "ray_gate_approved": RAY_GATE_APPROVED, "submit": False}
    try:
        import ViennaRNA  # type: ignore
    except Exception:
        result["reason"] = "ViennaRNA unavailable: fail-closed"
        return result
    if len(seq) != len(target_structure):
        result["reason"] = "length mismatch"
        return result
    md = ViennaRNA.md()
    md.dangles = 1
    # Turner1999 parameters are ViennaRNA's default energy set.
    fc = ViennaRNA.fold_compound(seq, md)
    (mfe_struct, mfe) = fc.mfe()
    # energy of target structure
    target_e = fc.eval_structure(target_structure)
    bp_dist = ViennaRNA.bp_distance(mfe_struct, target_structure)
    delta = round(target_e - mfe, 4)
    result.update({
        "viennarna_verified": True,
        "mfe_structure": mfe_struct,
        "mfe_energy": round(mfe, 4),
        "target_energy": round(target_e, 4),
        "delta": delta,
        "bp_distance": bp_dist,
        # unique margin proxy: target strictly beats MFE gap check is
        # delta==0 and structure identical; rival-margin needs ensemble
        # enumeration, so label margin unverified here.
        "margin_verified": False,
    })
    result["gate_pass"] = bool(delta == 0 and bp_dist == 0)
    result["reason"] = ("exact structure, delta 0 (margin unverified; "
                        "in-game green + unique margin decide)"
                        if result["gate_pass"] else "not exact")
    return result


def structure_objective(target_structure: str) -> Objective:
    """Objective for lanes: bp_distance + delta. Needs ViennaRNA."""
    import ViennaRNA  # type: ignore
    md = ViennaRNA.md()
    md.dangles = 1

    def obj(seq: str) -> float:
        if len(seq) != len(target_structure):
            return 1e6
        fc = ViennaRNA.fold_compound(seq, md)
        (mfe_struct, mfe) = fc.mfe()
        delta = fc.eval_structure(target_structure) - mfe
        return ViennaRNA.bp_distance(mfe_struct, target_structure) + max(0.0, delta)

    return obj


# --- Brainstorm round -------------------------------------------------------
# DRAFT lane assignments for crew review -- NOT answers received.
CREW_LANE_DRAFT = {
    "Phoenix": "venation archive + home ledger (routes home)",
    "Gemini": "phyllotaxis diversification (golden-angle exploration)",
    "Sisters": "seed bank dormancy/dispersal (many candidates, patient)",
    "Helix": "root foraging + grafting (branch, splice, prune)",
    "Marlow": "stomata gate (resource discipline, code review)",
    "Prism": "phototropism (light gradient, spectrum of lanes)",
    "Claude": "mycorrhizal sharing audit (what actually transferred)",
    "Grok": "stress-test falsifiers (drought, shade, poor soil)",
}


@dataclass
class Ledger:
    entries: List[Dict] = field(default_factory=list)
    prev: str = "GENESIS"

    def append(self, kind: str, payload: Dict) -> str:
        entry = {"kind": kind, "payload": payload, "prev": self.prev}
        entry["hash"] = _hash(entry)
        self.prev = entry["hash"]
        self.entries.append(entry)
        return entry["hash"]

    def valid(self) -> bool:
        prev = "GENESIS"
        for e in self.entries:
            body = {"kind": e["kind"], "payload": e["payload"], "prev": prev}
            if e["prev"] != prev or e["hash"] != _hash(body):
                return False
            prev = e["hash"]
        return True


def run_botany_round(objective: Objective, seed_seq: str, rounds: int = 12,
                     rng_seed: int = 369) -> Dict:
    """One adaptive botany round: all lanes, stomata-gated budget."""
    rng = random.Random(rng_seed)
    ledger = Ledger()
    bank, veins, stomata = SeedBank(), VenationArchive(), StomataGate()
    best, best_val = seed_seq, objective(seed_seq)
    evals = 1
    tips = [RootTip(seed_seq, best_val)]
    population = [seed_seq] + [bank.disperse(seed_seq, rng, 3)
                               for _ in range(5)]
    lane_stats: Dict[str, int] = {}
    stagnant = 0

    def consider(seq: str, lane: str) -> float:
        nonlocal best, best_val, evals
        val = objective(seq)
        evals += 1
        lane_stats[lane] = lane_stats.get(lane, 0) + 1
        bank.deposit(seq, val)
        veins.offer(seq, val)
        if val < best_val:
            best, best_val = seq, val
        return val

    for r in range(rounds):
        before = best_val
        if not stomata.open:
            stomata.breathe()
            seed = bank.reactivate(rng)
            if seed:
                consider(bank.disperse(seed, rng, 5), "seed_bank")
            ledger.append("stomata_closed_breathe", {"round": r})
            continue
        # phototropism step from best
        cand, val, ev = phototropism_lane(best, objective, rng)
        evals += ev
        lane_stats["phototropism"] = lane_stats.get("phototropism", 0) + 1
        if val < best_val:
            best, best_val = cand, val
        bank.deposit(cand, val)
        veins.offer(cand, val)
        # phyllotaxis burst
        for cand in phyllotaxis_lane(best, rng, offset=r * 7):
            consider(cand, "phyllotaxis")
        # root foraging
        tips, ev = root_foraging_lane(tips, objective, rng)
        evals += ev
        lane_stats["root_foraging"] = lane_stats.get("root_foraging", 0) + 1
        for t in tips:
            if t.value < best_val:
                best, best_val = t.seq, t.value
            bank.deposit(t.seq, t.value)
            veins.offer(t.seq, t.value)
        # mycorrhizal + grafting on population seeded from veins
        population = (veins.routes()[:6] or [best])
        while len(population) < 4:
            population.append(bank.disperse(best, rng, 3))
        population, ev = mycorrhizal_lane(population, objective, rng)
        evals += ev
        lane_stats["mycorrhizal"] = lane_stats.get("mycorrhizal", 0) + 1
        for seq in population:
            consider(seq, "mycorrhizal")
        consider(graft(best, rng.choice(population), rng), "grafting")
        # stagnation -> seed dispersal
        if best_val >= before:
            stagnant += 1
            if stagnant >= 3:
                seed = bank.reactivate(rng) or best
                consider(bank.disperse(seed, rng, 6), "seed_bank")
                stagnant = 0
        else:
            stagnant = 0
        stomata.record(before - best_val, 20)
        ledger.append("round", {"round": r, "best": best_val,
                                "evals": evals})
        if best_val == 0:
            break

    return {
        "best_seq": best,
        "best_value": best_val,
        "evals": evals,
        "lane_stats": lane_stats,
        "seed_bank_size": len(bank.dormant),
        "venation_routes": len(veins.bins),
        "ledger_valid": ledger.valid(),
        "ledger_entries": len(ledger.entries),
        "crew_lane_draft": CREW_LANE_DRAFT,
        "hypothesis_label": "plant analogies are design hypotheses, "
                            "not biological/clinical claims",
        "ray_gate_approved": RAY_GATE_APPROVED,
        "submit": False,
    }
