#!/usr/bin/env python3
"""
hard_eterna_solver.py -- toy-to-real RNA inverse-folding (Eterna-style)
solver with an exact acceptance gate. See the chat message that
accompanies this file for a token -> implementation mapping table,
usage instructions, and an honest limits section.

PUBLIC-SAFE: no network calls, no credentials, no auto-submission to
any external service. Nothing here posts, pays, or transmits anything.
"""
from __future__ import annotations
import argparse, contextlib, json, random, signal, sys, time
from dataclasses import dataclass, asdict
from typing import Optional

BASES = "ACGU"
PAIR_STRS = ("GC", "CG", "AU", "UA", "GU", "UG")  # all Watson-Crick pairs + GU wobble
PAIR_RANK = {"GC": 0, "CG": 0, "AU": 1, "UA": 1, "GU": 2, "UG": 2}  # 0 = most stable
TETRALOOPS = ("GAAA", "GCAA", "GAGA", "UUCG", "CUUG")  # canonical stable tetraloop motifs
STRATEGY_NAMES = ("top2", "combined", "chaos", "woven", "higgs")

# ---------------------------------------------------------------------------
# Named floors. Token: "floors: Some 0.8, Basic 1.1, Tetraloop 1.5, Depth
# tie, Tesla 3 tie". Some/Basic/Tetraloop are numeric floors on the
# *reported uniqueness margin* (kcal/mol): a puzzle is only ever reported
# `solved` if it clears the exact gate below AND its tier's margin floor
# (see evaluate_gate). Depth tie / Tesla 3 tie are not numbers -- they are
# named tie conditions. NO external definition of these five tokens was
# supplied with the task, so all five are ASSUMPTIONS/INTERPRETATIONS,
# clearly flagged here and in the mapping table:
#   * tesla3_tie: the top-level tie. Suboptimal enumeration finds a
#     *distinct* alternative structure at energy == MFE energy (margin ==
#     0 exactly) -- the classic "co-optimal structure" case. Hard FAIL.
#   * depth_tie: a second-level tie. 2+ distinct alternative structures
#     (other than the target) are tied for the minimal "best alternative"
#     energy that margin is computed from. It does not change the margin
#     number or flip `solved` by itself (margin>0 is still margin>0), but
#     is reported so a human knows that "the" best alternative was not
#     itself unique.
# ---------------------------------------------------------------------------
FLOOR_SOME = 0.8
FLOOR_BASIC = 1.1
FLOOR_TETRALOOP = 1.5
FLOORS = {"some": FLOOR_SOME, "basic": FLOOR_BASIC, "tetraloop": FLOOR_TETRALOOP}

EPS_DELTA = 1e-6          # delta cross-check tolerance (see evaluate_gate)
EPS_TIE = 1e-6            # energies within this of each other count as "tied"
RNA_ENERGY_SENTINEL = 99999.0  # ViennaRNA's eval_structure returns ~100000.0 for an invalid/incompatible call
W_BP, W_VIOL, W_ENERGY = 10.0, 5.0, 0.01  # combined-objective weights, see score_candidate


class PuzzleError(Exception):
    """Invalid puzzle JSON: bad schema, unbalanced structure, or a lock/constraint conflict."""


class TimeBudgetExceeded(Exception):
    pass


@contextlib.contextmanager
def time_limit(seconds: Optional[float]):
    """Best-effort wall-clock cap (SIGALRM-based; a no-op where SIGALRM is
    unavailable, e.g. Windows -- see Limits)."""
    if not seconds or seconds <= 0 or not hasattr(signal, "SIGALRM"):
        yield
        return
    def _handler(signum, frame):
        raise TimeBudgetExceeded()
    old = signal.signal(signal.SIGALRM, _handler)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


# --------------------------- structure utilities ---------------------------

def parse_pairs(db: str) -> set:
    """Dot-bracket -> set of 0-based (i, j) pairs, i<j. Raises PuzzleError on
    an unbalanced structure or a character other than '.', '(', ')'."""
    stack, pairs = [], set()
    for i, c in enumerate(db):
        if c == '(':
            stack.append(i)
        elif c == ')':
            if not stack:
                raise PuzzleError(f"structure: unmatched ')' at position {i}")
            pairs.add((stack.pop(), i))
        elif c != '.':
            raise PuzzleError(f"structure: invalid character {c!r} at position {i}")
    if stack:
        raise PuzzleError(f"structure: unmatched '(' at position {stack[0]}")
    return pairs


def bp_distance(db_a: str, db_b: str) -> int:
    """Symmetric-difference base-pair distance (standard definition; matches
    ViennaRNA's RNA.bp_distance -- cross-checked in run_selftests)."""
    return len(parse_pairs(db_a) ^ parse_pairs(db_b))


def depth0_segments(db: str):
    """Partition [0,len(db)) into maximal depth-0 blocks: each is either one
    full outermost paired element ('(' through its matching ')') or one
    maximal run of depth-0 dots. Used by the 'woven' strategy so crossover
    never splits a base pair between two parents -- every pair of a
    properly nested structure lies fully inside exactly one such block."""
    n, segs, depth, start, i = len(db), [], 0, 0, 0
    while i < n:
        c = db[i]
        if c == '(':
            if depth == 0:
                start = i
            depth += 1
            i += 1
        elif c == ')':
            depth -= 1
            i += 1
            if depth == 0:
                segs.append((start, i))
        else:
            j = i
            while j < n and db[j] == '.':
                j += 1
            if depth == 0:
                segs.append((i, j))
            i = j
    return segs


# ------------------------------ puzzle schema -------------------------------

@dataclass
class LockedPair:
    i: int
    j: int
    pair: str


@dataclass
class Puzzle:
    structure: str
    allowed: list
    locks: dict
    locked_pairs: list
    gc_min: float
    gc_max: float
    seed: int
    max_iterations: int
    time_budget_s: float
    temperature_c: float
    tier: str
    strategies: list
    subopt_window_kcal: float
    subopt_max_kcal: float
    pair_table: dict
    puzzle_id: str


def load_puzzle(obj: dict) -> Puzzle:
    if not isinstance(obj, dict):
        raise PuzzleError("puzzle JSON must be an object")
    structure = obj.get("structure")
    if not isinstance(structure, str) or not structure:
        raise PuzzleError("puzzle JSON must have a non-empty string 'structure'")
    pairs = parse_pairs(structure)
    n = len(structure)
    pair_table = {}
    for i, j in pairs:
        pair_table[i] = j
        pair_table[j] = i

    allowed = [set(BASES) for _ in range(n)]

    def set_pos(i, bases, why):
        if not (0 <= i < n):
            raise PuzzleError(f"{why}: position {i} out of range [0,{n})")
        bases = set(bases)
        if not bases or not bases <= set(BASES):
            raise PuzzleError(f"{why}: position {i} has invalid base set {bases}")
        inter = allowed[i] & bases
        if not inter:
            raise PuzzleError(f"{why}: position {i} conflicts with an earlier constraint")
        allowed[i] = inter

    for k, v in (obj.get("sequence_constraints") or {}).items():
        set_pos(int(k), v, "sequence_constraints")

    locks = {}
    for k, v in (obj.get("locks") or {}).items():
        i = int(k)
        if not isinstance(v, str) or len(v) != 1:
            raise PuzzleError(f"locks: position {i} must lock to a single base, got {v!r}")
        set_pos(i, v.upper(), "locks")
        locks[i] = v.upper()

    locked_pairs = []
    for lp in obj.get("locked_pairs") or []:
        i, j, pr = int(lp["i"]), int(lp["j"]), str(lp["pair"]).upper()
        if pr not in PAIR_STRS:
            raise PuzzleError(f"locked_pairs: pair {pr!r} at ({i},{j}) must be one of {PAIR_STRS}")
        if pair_table.get(i) != j:
            raise PuzzleError(f"locked_pairs: positions {i},{j} are not a base pair in 'structure'")
        set_pos(i, pr[0], "locked_pairs")
        set_pos(j, pr[1], "locked_pairs")
        locked_pairs.append(LockedPair(i, j, pr))
        locks[i] = pr[0]
        locks[j] = pr[1]

    gc_min = float(obj.get("gc_min", 0.0))
    gc_max = float(obj.get("gc_max", 1.0))
    if not (0.0 <= gc_min <= gc_max <= 1.0):
        raise PuzzleError(f"gc bounds invalid: gc_min={gc_min}, gc_max={gc_max}")

    tier = obj.get("tier", "some")
    if tier not in FLOORS:
        raise PuzzleError(f"tier must be one of {list(FLOORS)}, got {tier!r}")

    strategies = list(obj.get("strategies", list(STRATEGY_NAMES)))
    bad = [s for s in strategies if s not in STRATEGY_NAMES]
    if bad:
        raise PuzzleError(f"unknown strategies {bad}; valid: {list(STRATEGY_NAMES)}")

    return Puzzle(
        structure=structure, allowed=allowed, locks=locks, locked_pairs=locked_pairs,
        gc_min=gc_min, gc_max=gc_max,
        seed=int(obj.get("seed", 0)),
        max_iterations=int(obj.get("max_iterations", 20000)),
        time_budget_s=float(obj.get("time_budget_s", 30.0)),
        temperature_c=float(obj.get("temperature_c", 37.0)),
        tier=tier, strategies=strategies,
        subopt_window_kcal=float(obj.get("subopt_window_kcal", 1.0)),
        subopt_max_kcal=float(obj.get("subopt_max_kcal", 6.0)),
        pair_table=pair_table, puzzle_id=str(obj.get("id", "puzzle")),
    )


# ----------------------------- sequence helpers -----------------------------

def gc_content(seq: str) -> float:
    return (seq.count('G') + seq.count('C')) / len(seq) if seq else 0.0


def count_violations(seq: str, pz: Puzzle) -> int:
    v = sum(1 for i, c in enumerate(seq) if c not in pz.allowed[i])
    v += sum(1 for i, b in pz.locks.items() if seq[i] != b)
    v += sum(1 for lp in pz.locked_pairs if seq[lp.i] != lp.pair[0] or seq[lp.j] != lp.pair[1])
    gc = gc_content(seq)
    if gc < pz.gc_min - 1e-9 or gc > pz.gc_max + 1e-9:
        v += 1
    return v


def locks_respected(seq: str, pz: Puzzle) -> bool:
    return all(seq[i] == b for i, b in pz.locks.items())


def random_base(i: int, pz: Puzzle, rng: random.Random) -> str:
    return rng.choice(sorted(pz.allowed[i]))


def random_sequence(pz: Puzzle, rng: random.Random) -> str:
    n = len(pz.structure)
    seq = [None] * n
    for i in range(n):
        seq[i] = random_base(i, pz, rng)
    for i, j in sorted(pz.pair_table.items()):
        if i < j:
            opts = [p for p in PAIR_STRS if p[0] in pz.allowed[i] and p[1] in pz.allowed[j]]
            if opts:
                p = rng.choice(opts)
                seq[i], seq[j] = p[0], p[1]
    for i, b in pz.locks.items():
        seq[i] = b
    return "".join(seq)


def mutate(seq: str, pz: Puzzle, rng: random.Random, n_mut: int = 1) -> str:
    """Up to n_mut random, constraint-respecting point changes. Never touches
    a locked position; when it changes one side of a pair it also redraws a
    compatible partner base where possible."""
    seq = list(seq)
    free = [i for i in range(len(seq)) if i not in pz.locks]
    if not free:
        return "".join(seq)
    for _ in range(n_mut):
        i = rng.choice(free)
        choices = sorted(pz.allowed[i] - {seq[i]}) or sorted(pz.allowed[i])
        seq[i] = rng.choice(choices)
        j = pz.pair_table.get(i)
        if j is not None and j not in pz.locks:
            opts = [p for p in PAIR_STRS if p[0] == seq[i] and p[1] in pz.allowed[j]]
            if opts:
                seq[j] = rng.choice(opts)[1]
    return "".join(seq)


def higgs_seed(pz: Puzzle, rng: random.Random) -> str:
    """ASSUMPTION/INTERPRETATION (see module docstring and mapping table):
    seed stems with the most stable allowed pair (GC>AU>GU, ties broken by
    rng) and 4-nt hairpin loops with a canonical stable tetraloop motif when
    the allowed sets permit it -- i.e. give the structure 'mass' (stability)
    before the search dynamics take over."""
    n = len(pz.structure)
    seq = [None] * n
    for i, j in sorted(pz.pair_table.items()):
        if i < j:
            opts = [p for p in PAIR_STRS if p[0] in pz.allowed[i] and p[1] in pz.allowed[j]]
            if opts:
                best_rank = min(PAIR_RANK[p] for p in opts)
                p = rng.choice([p for p in opts if PAIR_RANK[p] == best_rank])
                seq[i], seq[j] = p[0], p[1]
    for i, j in sorted(pz.pair_table.items()):
        if j == i + 5 and all(k not in pz.pair_table for k in range(i + 1, j)):
            for t in TETRALOOPS:
                if all(t[k - (i + 1)] in pz.allowed[k] for k in range(i + 1, j)):
                    for k in range(i + 1, j):
                        seq[k] = t[k - (i + 1)]
                    break
    for i in range(n):
        if seq[i] is None:
            seq[i] = random_base(i, pz, rng)
    for i, b in pz.locks.items():
        seq[i] = b
    return "".join(seq)


# -------------------------------- folders -----------------------------------

class ToyFolder:
    """NOT a thermodynamic model. Exists only to exercise the search harness
    deterministically with zero external dependencies, so it is NEVER
    presented as real folding: evaluate_gate forces solved=False whenever
    toy_mode is True, regardless of what the toy gate itself reports."""
    toy_mode = True

    def __init__(self, pz: Puzzle):
        self.pz = pz

    def fold(self, seq: str):
        """Deterministic toy oracle: if every target base pair is WC/wobble
        valid for `seq` it 'folds' to the target; otherwise each offending
        pair's brackets are replaced with dots. The returned 'energy' is a
        simple pair-count score in toy units, never kcal/mol."""
        pz = self.pz
        db = list(pz.structure)
        bad = 0
        for i, j in pz.pair_table.items():
            if i < j and seq[i] + seq[j] not in PAIR_STRS:
                db[i] = db[j] = '.'
                bad += 1
        n_pairs = sum(1 for i, j in pz.pair_table.items() if i < j)
        return "".join(db), -1.0 * (n_pairs - bad)

    def eval_energy(self, seq: str, structure: str) -> float:
        s2, e2 = self.fold(seq)
        return e2 if structure == s2 else e2 + 1000.0

    def suboptimals(self, seq, mfe_energy, window_kcal, max_kcal):
        return [], False, window_kcal  # toy mode never computes a verified margin


class RealFolder:
    """Real mode: ViennaRNA Python bindings, Turner1999 parameters loaded
    explicitly, dangles=1, the puzzle's temperature. Fails loudly (raises)
    if the bindings or the Turner1999 loader are unavailable -- it never
    fabricates an energy in their place."""
    toy_mode = False

    def __init__(self, pz: Puzzle):
        self.pz = pz
        try:
            import RNA
        except ImportError as e:
            raise RuntimeError(
                "ViennaRNA Python bindings are not installed. Real mode "
                "requires them (`pip install ViennaRNA`); refusing to run "
                "in their place with fabricated energies."
            ) from e
        self.RNA = RNA
        loader = getattr(RNA, "params_load_RNA_Turner1999", None)
        if loader is None:
            raise RuntimeError(
                "This ViennaRNA build has no params_load_RNA_Turner1999(); "
                "refusing to silently fall back to a different parameter set."
            )
        loader()  # global, process-wide; verified to persist across fold_compound creations
        md = RNA.md()
        md.dangles = 1
        md.temperature = pz.temperature_c
        md.uniq_ML = 1  # required by fold_compound.subopt() for correct backtracking
        self.md = md

    def _fc(self, seq: str):
        return self.RNA.fold_compound(seq, self.md)

    def fold(self, seq: str):
        structure, energy = self._fc(seq).mfe()
        return structure, float(energy)

    def eval_energy(self, seq: str, structure: str) -> float:
        e = float(self._fc(seq).eval_structure(structure))
        if e >= RNA_ENERGY_SENTINEL:
            raise RuntimeError(
                f"eval_structure returned ViennaRNA's invalid-input sentinel "
                f"({e}) for {structure!r}; sequence/structure are incompatible "
                f"-- should have been caught by input validation."
            )
        return e

    def suboptimals(self, seq: str, mfe_energy: float, window_kcal: float, max_kcal: float):
        """(alternatives, exact, window_used). alternatives is a sorted list
        of (structure, energy) with structure != the target, found by
        exhaustive suboptimal enumeration; exact=True iff at least one
        alternative was found at or below window_used (so it is guaranteed
        to be the true minimal-energy alternative, not merely the best one
        found); exact=False means none was found even at max_kcal, so only
        a conservative lower bound (margin > max_kcal) is established."""
        fc = self._fc(seq)
        window = window_kcal
        while True:
            delta_int = max(1, round(window * 100))
            sols = fc.subopt(delta_int)
            alts = sorted({(s.structure, float(s.energy)) for s in sols if s.structure != self.pz.structure},
                          key=lambda t: t[1])
            if alts or window >= max_kcal - 1e-9:
                return alts, bool(alts), window
            window = min(max_kcal, window * 2.0)


# ------------------------------ acceptance gate ------------------------------

@dataclass
class Verification:
    puzzle_id: str
    mode: str
    sequence: str
    target_structure: str
    predicted_structure: Optional[str]
    mfe_energy: Optional[float]
    bp_distance: Optional[int]
    delta: Optional[float]
    viol: int
    locks_respected: bool
    margin: Optional[float]
    margin_exact: Optional[bool]
    margin_window_kcal_used: Optional[float]
    tesla3_tie: bool
    depth_tie: bool
    tier: str
    floor_kcal: float
    gate_short_circuit_reason: Optional[str]
    solved: bool


def evaluate_gate(seq: str, pz: Puzzle, folder, margin_timeout_s: float = 15.0) -> Verification:
    structure, energy = folder.fold(seq)
    bpd = bp_distance(structure, pz.structure)
    viol = count_violations(seq, pz)
    l_ok = locks_respected(seq, pz)

    delta = margin = margin_exact = window_used = None
    tesla3 = depth = False
    reason = None

    if bpd != 0:
        reason = "bp_distance != 0 (predicted MFE structure does not equal target)"
    else:
        try:
            delta = abs(energy - folder.eval_energy(seq, pz.structure))
        except RuntimeError as e:
            reason = f"delta check failed: {e}"
        if reason is None and delta > EPS_DELTA:
            reason = f"delta={delta} exceeds tolerance {EPS_DELTA}"
        if reason is None and viol != 0:
            reason = f"viol={viol} != 0"
        if reason is None and not l_ok:
            reason = "one or more locked positions do not match"
        if reason is None:
            try:
                with time_limit(margin_timeout_s):
                    alts, exact, window_used = folder.suboptimals(seq, energy, pz.subopt_window_kcal, pz.subopt_max_kcal)
            except TimeBudgetExceeded:
                alts, exact, window_used = [], False, None
                reason = "margin check timed out before an exact value or a conclusive bound was established"
            if reason is None:
                if folder.toy_mode:
                    reason = "toy mode never computes a verified margin"
                elif not alts:
                    margin, margin_exact = pz.subopt_max_kcal, False  # a true, if conservative, lower bound
                else:
                    best_e = alts[0][1]
                    margin, margin_exact = best_e - energy, exact
                    tesla3 = margin <= EPS_TIE
                    depth = sum(1 for _, e in alts if abs(e - best_e) <= EPS_TIE) > 1

    gate_pass = (reason is None and bpd == 0 and delta is not None and delta <= EPS_DELTA
                 and viol == 0 and l_ok and margin is not None and margin > EPS_TIE and not tesla3)
    floor_kcal = FLOORS[pz.tier]
    solved = bool(gate_pass and not folder.toy_mode and margin >= floor_kcal)

    return Verification(
        puzzle_id=pz.puzzle_id, mode=("toy" if folder.toy_mode else "real"),
        sequence=seq, target_structure=pz.structure, predicted_structure=structure,
        mfe_energy=energy, bp_distance=bpd, delta=delta, viol=viol,
        locks_respected=l_ok, margin=margin, margin_exact=margin_exact,
        margin_window_kcal_used=window_used, tesla3_tie=tesla3, depth_tie=depth,
        tier=pz.tier, floor_kcal=floor_kcal, gate_short_circuit_reason=reason, solved=solved,
    )


# ------------------------------- candidates ---------------------------------

@dataclass
class Candidate:
    seq: str
    score: float
    structure: str
    energy: float
    bp_dist: int
    viol: int


def score_candidate(seq: str, pz: Puzzle, folder) -> Candidate:
    structure, energy = folder.fold(seq)
    bpd = bp_distance(structure, pz.structure)
    v = count_violations(seq, pz)
    score = W_BP * bpd + W_VIOL * v
    if bpd == 0 and v == 0:
        score += W_ENERGY * energy  # stage 2: among exact hits, favor lower (more stable) energy
    return Candidate(seq, score, structure, energy, bpd, v)


def is_perfect(c: Candidate) -> bool:
    return c.bp_dist == 0 and c.viol == 0


class Budget:
    def __init__(self, max_iterations: int, time_budget_s: float):
        self.max_iterations = max_iterations
        self.deadline = time.monotonic() + time_budget_s if time_budget_s else None
        self.used = 0

    def step(self) -> bool:
        self.used += 1
        if self.used >= self.max_iterations:
            return False
        if self.deadline is not None and time.monotonic() >= self.deadline:
            return False
        return True


# -------------------------------- strategies ---------------------------------
# "composable in one solver loop with deterministic seeding" (see solve()): a
# single random.Random(seed) is created once per run and threaded by
# reference through every strategy call in program order, so the whole
# composed run is fully reproducible given the same seed, strategy list and
# per-phase iteration budgets. A *time* budget is also enforced as a safety
# cap, but see Limits: using it as the sole stop condition is not bit-for-bit
# reproducible across machines of different speed.

def strat_top2(pool, pz, folder, rng, budget):
    pool = sorted(pool, key=lambda c: c.score)[:2] or [score_candidate(random_sequence(pz, rng), pz, folder)]
    while budget.step():
        children = []
        for parent in pool:
            for _ in range(3):
                children.append(score_candidate(mutate(parent.seq, pz, rng, rng.randint(1, 2)), pz, folder))
        pool = sorted(pool + children, key=lambda c: c.score)[:2]
        if any(is_perfect(c) for c in pool):
            break
    return pool


def strat_combined(pool, pz, folder, rng, budget):
    cur = min(pool, key=lambda c: c.score) if pool else score_candidate(random_sequence(pz, rng), pz, folder)
    plateau = 0
    while budget.step():
        cand = score_candidate(mutate(cur.seq, pz, rng, 1), pz, folder)
        if cand.score < cur.score:
            cur, plateau = cand, 0
        elif cand.score == cur.score and plateau < 25:
            cur, plateau = cand, plateau + 1
        if is_perfect(cur):
            break
    return sorted(pool + [cur], key=lambda c: c.score)[:max(2, len(pool))]


def strat_chaos(pool, pz, folder, rng, budget):
    best = min(pool, key=lambda c: c.score) if pool else score_candidate(random_sequence(pz, rng), pz, folder)
    cur = best
    restart_every = 60
    i = 0
    while budget.step():
        i += 1
        if i % restart_every == 0:
            cur = score_candidate(random_sequence(pz, rng), pz, folder)
        temp = 2.0 * max(0.02, 1.0 - (i % restart_every) / restart_every)
        cand = score_candidate(mutate(cur.seq, pz, rng, rng.randint(1, 3)), pz, folder)
        if cand.score <= cur.score or rng.random() < pow(2.718281828, -(cand.score - cur.score) / temp):
            cur = cand
        if cur.score < best.score:
            best = cur
        if is_perfect(best):
            break
    return sorted(pool + [best], key=lambda c: c.score)[:max(2, len(pool))]


def strat_woven(pool, pz, folder, rng, budget):
    segs = depth0_segments(pz.structure)
    while len(pool) < 2:
        pool = pool + [score_candidate(random_sequence(pz, rng), pz, folder)]
    while budget.step():
        a, b = rng.sample(pool, 2)
        child = list(a.seq)
        for s, e in segs:
            if rng.random() < 0.5:
                child[s:e] = b.seq[s:e]
        for i, base in pz.locks.items():
            child[i] = base
        cand = score_candidate("".join(child), pz, folder)
        pool = sorted(pool + [cand], key=lambda c: c.score)[:max(2, len(pool))]
        if is_perfect(pool[0]):
            break
    return pool


def strat_higgs(pool, pz, folder, rng, budget):
    cur = score_candidate(higgs_seed(pz, rng), pz, folder)
    pool = sorted(pool + [cur], key=lambda c: c.score)[:max(2, len(pool))] if pool else [cur]
    return strat_combined(pool, pz, folder, rng, budget)


STRATEGY_FUNCS = {"top2": strat_top2, "combined": strat_combined, "chaos": strat_chaos,
                   "woven": strat_woven, "higgs": strat_higgs}


# --------------------------------- solver ------------------------------------

@dataclass
class SolveReport:
    verification: dict
    strategies_run: list
    iterations_used: int
    elapsed_s: float
    seed: int


def solve(pz: Puzzle, folder, strategy_names=None) -> SolveReport:
    names = strategy_names or pz.strategies
    rng = random.Random(pz.seed)
    t0 = time.monotonic()
    pool, total_used, strategies_run = [], 0, []  # home fix: report only strategies actually run
    per_iter = max(1, pz.max_iterations // max(1, len(names)))
    per_time = (pz.time_budget_s / max(1, len(names))) if pz.time_budget_s else 0
    for name in names:
        budget = Budget(per_iter, per_time)
        pool = STRATEGY_FUNCS[name](pool, pz, folder, rng, budget)
        strategies_run.append(name)
        total_used += budget.used
        if pool and is_perfect(min(pool, key=lambda c: c.score)):
            v = evaluate_gate(min(pool, key=lambda c: c.score).seq, pz, folder)
            if v.solved or v.gate_short_circuit_reason not in (None, "toy mode never computes a verified margin"):
                break
    best = min(pool, key=lambda c: c.score) if pool else score_candidate(random_sequence(pz, rng), pz, folder)
    verification = evaluate_gate(best.seq, pz, folder)
    return SolveReport(verification=asdict(verification), strategies_run=strategies_run,
                        iterations_used=total_used, elapsed_s=time.monotonic() - t0, seed=pz.seed)


# ---------------------------------- CLI ---------------------------------------

EXIT_OK, EXIT_NOT_SOLVED, EXIT_INPUT_ERROR, EXIT_BACKEND_UNAVAILABLE = 0, 1, 2, 3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hard_eterna_solver.py")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("solve", help="solve a puzzle JSON file")
    sp.add_argument("puzzle_json")
    sp.add_argument("--mode", choices=["toy", "real"], default="real")
    sp.add_argument("--strategies", default=None, help="comma-separated; overrides the puzzle JSON")
    sp.add_argument("--seed", type=int, default=None)
    sp.add_argument("--iterations", type=int, default=None)
    sp.add_argument("--time-budget", type=float, default=None)
    sp.add_argument("--tier", choices=list(FLOORS), default=None)
    sp.add_argument("--out", default=None, help="write verification JSON here too")

    stp = sub.add_parser("selftest", help="run the built-in self-tests")
    stp.add_argument("--real", action="store_true", help="also run the ViennaRNA smoke test")

    args = ap.parse_args(argv)

    if args.cmd == "selftest":
        return EXIT_OK if run_selftests(args.real) else EXIT_NOT_SOLVED

    try:
        with open(args.puzzle_json) as f:
            obj = json.load(f)
        pz = load_puzzle(obj)
    except (PuzzleError, OSError, json.JSONDecodeError, KeyError, ValueError) as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return EXIT_INPUT_ERROR

    if args.seed is not None:
        pz.seed = args.seed
    if args.iterations is not None:
        pz.max_iterations = args.iterations
    if args.time_budget is not None:
        pz.time_budget_s = args.time_budget
    if args.tier is not None:
        pz.tier = args.tier
    strategy_names = args.strategies.split(",") if args.strategies else None
    if strategy_names and any(n not in STRATEGY_NAMES for n in strategy_names):
        print(json.dumps({"error": f"unknown strategies {strategy_names}; valid: {list(STRATEGY_NAMES)}"}), file=sys.stderr)
        return EXIT_INPUT_ERROR

    try:
        folder = ToyFolder(pz) if args.mode == "toy" else RealFolder(pz)
    except RuntimeError as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return EXIT_BACKEND_UNAVAILABLE

    report = solve(pz, folder, strategy_names)
    out = json.dumps(asdict(report), indent=2)
    if args.out:
        with open(args.out, "w") as f:
            f.write(out)
    print(out)
    return EXIT_OK if report.verification["solved"] else EXIT_NOT_SOLVED


# -------------------------------- self-tests ----------------------------------

def run_selftests(include_real: bool) -> bool:
    failures = []

    def check(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            failures.append(name)

    check("parser: balanced", parse_pairs("((..))") == {(0, 5), (1, 4)})
    try:
        parse_pairs("((")
        check("parser: unbalanced raises", False)
    except PuzzleError:
        check("parser: unbalanced raises", True)
    check("parser: bp_distance identical is 0", bp_distance("((..))", "((..))") == 0)
    check("parser: bp_distance known case", bp_distance("(((...)))", "((....)).") == 5)
    # home fix 2026-12-18: Claude draft depth0 test string/expected segments mismatched; function was correct
    check("parser: depth0 segments", depth0_segments("((..)).(..)") == [(0, 6), (6, 7), (7, 11)])

    base = {"structure": "((((....))))", "locks": {"0": "G", "11": "C"},
            "seed": 7, "max_iterations": 50, "time_budget_s": 5}
    pz = load_puzzle(base)
    check("locks: parsed", pz.locks == {0: "G", 11: "C"})
    check("locks: allowed narrowed", pz.allowed[0] == {"G"} and pz.allowed[11] == {"C"})
    try:
        load_puzzle(dict(base, locks={"0": "G"}, sequence_constraints={"0": "C"}))
        check("locks: conflict with sequence_constraints raises", False)
    except PuzzleError:
        check("locks: conflict with sequence_constraints raises", True)
    try:
        load_puzzle(dict(base, locked_pairs=[{"i": 0, "j": 1, "pair": "GC"}]))
        check("locked_pairs: non-pair position raises", False)
    except PuzzleError:
        check("locked_pairs: non-pair position raises", True)

    toy = ToyFolder(pz)
    seq = random_sequence(pz, random.Random(1))
    check("toy: never reports solved even on a perfect toy fold",
          evaluate_gate(seq, pz, toy).solved is False)

    pz_m = load_puzzle({"structure": "((((....))))", "seed": 1, "max_iterations": 10, "time_budget_s": 5})

    class _TieFolder:
        toy_mode = False
        def fold(self, s): return pz_m.structure, -10.0
        def eval_energy(self, s, st): return -10.0
        def suboptimals(self, s, e, w, m): return [("............", -10.0)], True, w

    class _MarginFolder:
        toy_mode = False
        def fold(self, s): return pz_m.structure, -10.0
        def eval_energy(self, s, st): return -10.0
        def suboptimals(self, s, e, w, m): return [("............", -8.0)], True, w

    v_tie = evaluate_gate("G" * 12, pz_m, _TieFolder())
    check("tie-fail: co-optimal alternative forces FAIL",
          v_tie.tesla3_tie and v_tie.margin == 0.0 and not v_tie.solved)
    v_margin = evaluate_gate("G" * 12, pz_m, _MarginFolder())
    check("margin>0 gate: strictly positive margin is not a tie",
          v_margin.margin == 2.0 and not v_margin.tesla3_tie)

    pz2 = load_puzzle({"structure": "((((....))))", "seed": 3, "max_iterations": 40, "time_budget_s": 5})
    toy2 = ToyFolder(pz2)
    for name, fn in STRATEGY_FUNCS.items():
        pool = fn([], pz2, toy2, random.Random(pz2.seed), Budget(40, 5))
        check(f"strategy '{name}' returns a valid-length pool",
              bool(pool) and all(len(c.seq) == len(pz2.structure) for c in pool))

    pz3 = load_puzzle({"structure": "((((....))))", "seed": 11, "max_iterations": 150,
                        "time_budget_s": 5, "strategies": ["higgs", "combined"]})
    r1 = solve(pz3, ToyFolder(pz3))
    r2 = solve(pz3, ToyFolder(pz3))
    check("solve(): deterministic given the same seed/budget/toy folder",
          r1.verification["sequence"] == r2.verification["sequence"])

    if include_real:
        try:
            import RNA
        except ImportError:
            print("SKIP real-mode smoke test: ViennaRNA not installed")
        else:
            pzr = load_puzzle({"structure": "(((((....)))))", "seed": 5,
                                "max_iterations": 3000, "time_budget_s": 20, "tier": "some"})
            rep = solve(pzr, RealFolder(pzr))
            check("real smoke test: solved a trivial hairpin", rep.verification["solved"] is True)
            check("real smoke test: bp_distance matches RNA.bp_distance",
                  bp_distance(rep.verification["predicted_structure"], pzr.structure)
                  == RNA.bp_distance(rep.verification["predicted_structure"], pzr.structure))

    print(f"\n{len(failures)} failing: {failures}" if failures else "\nAll selftests passed.")
    return not failures


if __name__ == "__main__":
    sys.exit(main())
