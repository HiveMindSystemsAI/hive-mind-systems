"""Safe Python port of Ray's EternaBiophysicalBooster JS (Dec 18, 2026).

What this is: a *candidate generator / heuristic loss* for Eterna-style
RNA design -- connected constraint components across target states,
backtracking component sampling respecting locks and valid pairs,
synthesis penalty, G-boost bonus, and simulated-annealing over a
biophysical loss (single-state and 2-state riboswitch forms).

What this is NOT: an exact gate, an applet driver, or a submitter.
The JS original read/wrote the live Eterna applet
(``applet.set_sequence_string``). This port has no applet, no network,
no file I/O, and no submit path. Every result is labelled
``submit=False`` and ``exact_gate="UNVERIFIED"`` unless the caller
supplies independently computed exact-gate metrics that pass
:func:`exact_gate_passes` -- and even then this module only *reports*
the pass; pasting/submitting stays with the standing exact-green
authorization and locks-first check outside this code.

Exact gate (unchanged, fail-closed): Turner1999, dangles=1, delta 0,
base-pair diff 0, violations 0, unique margin > 0, strict run < N,
locks checked first. Ties / near / proxy never pass.

Heuristic-loss honesty: the loss weights (2.0*dist + 2.5*gap +
0.8*ED + synthesis - G-boost; riboswitch contrast terms) are the JS
original's heuristics, not physics-derived constants. The riboswitch
Kd/ligand defaults (10 uM / 5000 uM) are placeholders from the JS --
edit per lab, never treat as measured. Falsifier: if annealing on
this loss does not beat the floor-seeded baseline lane on exact-gate
margin over equal evals, retire/retune the loss weights.

Stdlib only. Deterministic given a seeded ``random.Random``.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

# --- Physical constants (from JS original) ---------------------------------
R_KCAL_PER_MOL_K = 0.001987204
T_KELVIN = 310.15  # 37 C
RT = R_KCAL_PER_MOL_K * T_KELVIN  # ~0.6163 kcal/mol

VALID_PAIRS = {"AU", "UA", "GC", "CG", "GU", "UG"}
BASES = "ACGU"

# Placeholder riboswitch defaults from the JS -- per-lab, not measured.
DEFAULT_KD_UM = 10.0
DEFAULT_LIGAND_UM = 5000.0


def ddg_opt(kd_um: float = DEFAULT_KD_UM, ligand_um: float = DEFAULT_LIGAND_UM) -> float:
    """Optimal ddG midpoint term from the JS: 0.5*RT*ln(1 + L/Kd)."""
    if kd_um <= 0 or ligand_um < 0:
        raise ValueError("kd_um must be > 0 and ligand_um >= 0")
    return 0.5 * RT * math.log(1.0 + ligand_um / kd_um)


# --- Structure parsing / components -----------------------------------------

def parse_pair_map(dot_bracket: str) -> list[int]:
    """Pair map for a dot-bracket string; -1 = unpaired.

    Fail-closed vs the JS (which silently produced garbage on
    unbalanced input): raises ValueError on unbalanced brackets or
    characters other than ``.()``.
    """
    if not isinstance(dot_bracket, str) or not dot_bracket:
        raise ValueError("dot_bracket must be a non-empty string")
    pair_map = [-1] * len(dot_bracket)
    stack: list[int] = []
    for i, ch in enumerate(dot_bracket):
        if ch == "(":
            stack.append(i)
        elif ch == ")":
            if not stack:
                raise ValueError(f"unbalanced ')' at {i}")
            j = stack.pop()
            pair_map[j] = i
            pair_map[i] = j
        elif ch != ".":
            raise ValueError(f"invalid dot-bracket character {ch!r} at {i}")
    if stack:
        raise ValueError(f"unbalanced '(' at {stack[-1]}")
    return pair_map


def _validate_targets_locks(targets, locks):
    if not targets:
        raise ValueError("at least one target structure is required")
    n = len(targets[0])
    if any(len(t) != n for t in targets):
        raise ValueError("all target structures must have equal length")
    if locks is None:
        locks = [False] * n
    if len(locks) != n:
        raise ValueError("locks length must equal target length")
    return n, [bool(x) for x in locks]


def adjacency(targets: list[str]) -> list[list[int]]:
    """Pairing adjacency union across all target states (sorted)."""
    n, _ = _validate_targets_locks(targets, None)
    adj: list[set[int]] = [set() for _ in range(n)]
    for target in targets:
        for i, p in enumerate(parse_pair_map(target)):
            if p != -1:
                adj[i].add(p)
    return [sorted(s) for s in adj]


def connected_components(targets: list[str], locks=None) -> list[list[int]]:
    """Constraint components with at least one unlocked position.

    Deterministic order (by smallest index). Fully locked components
    are omitted -- nothing to sample there (JS behaviour, kept).
    """
    n, locks = _validate_targets_locks(targets, locks)
    adj = adjacency(targets)
    visited = [False] * n
    components: list[list[int]] = []
    for start in range(n):
        if visited[start]:
            continue
        comp, stack = [], [start]
        visited[start] = True
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    stack.append(v)
        if any(not locks[i] for i in comp):
            components.append(sorted(comp))
    return components


# --- Component sampling -------------------------------------------------------

def sample_component(component, seq, adj, locks, rng: random.Random):
    """Backtracking-sample one component; return new seq list or None.

    Locked bases are fixed and checked for pair compatibility;
    unlocked bases are tried in a shuffled palette (G/C first in
    stems, A/U first unpaired -- JS heuristic). No partial mutation:
    on failure the input sequence is untouched and None is returned.
    """
    seq = list(seq)
    n = len(seq)
    if len(locks) != n or len(adj) != n:
        raise ValueError("seq/adj/locks length mismatch")
    if any(not (0 <= i < n) for i in component):
        raise ValueError("component index out of range")
    if any(b not in BASES for b in seq):
        raise ValueError("sequence must be ACGU only")

    order = sorted(component, key=lambda i: (not locks[i], i))
    assign: dict[int, str] = {i: seq[i] for i in component if locks[i]}

    def compatible(u: int, base: str) -> bool:
        return all(
            assign[nb] is None or (base + assign[nb]) in VALID_PAIRS
            for nb in adj[u]
            if nb in assign
        )

    # Locked-locked incompatibility is dead on arrival (locks first).
    for i in list(assign):
        if not compatible(i, assign[i]):
            return None

    def dfs(idx: int) -> bool:
        if idx == len(order):
            return True
        u = order[idx]
        if locks[u]:
            return compatible(u, assign[u]) and dfs(idx + 1)
        palette = ["G", "C", "A", "U"] if adj[u] else ["A", "U", "G", "C"]
        rng.shuffle(palette)
        for base in palette:
            if compatible(u, base):
                assign[u] = base
                if dfs(idx + 1):
                    return True
                del assign[u]
        return False

    if not dfs(0):
        return None
    out = list(seq)
    for pos, base in assign.items():
        out[pos] = base
    return out


# --- Heuristic scoring terms --------------------------------------------------

def synthesis_penalty(seq: str) -> float:
    """Homopolymer + GC-window penalty (JS weights, heuristic)."""
    if not seq or any(b not in BASES for b in seq):
        raise ValueError("sequence must be non-empty ACGU")
    pen, run, gc = 0.0, 1, 0
    for i, base in enumerate(seq):
        if base in "GC":
            gc += 1
        if i > 0 and base == seq[i - 1]:
            run += 1
            if run == 4:
                pen += 2.0
            elif run >= 5:
                pen += 5.0
        else:
            run = 1
    gc_frac = gc / len(seq)
    if gc_frac < 0.35:
        pen += 15.0 * (0.35 - gc_frac)
    if gc_frac > 0.65:
        pen += 15.0 * (gc_frac - 0.65)
    return pen


def g_boost_bonus(seq: str, pair_map: list[int]) -> float:
    """Reward unpaired G flanking a pair (JS heuristic, 0.35 each)."""
    if len(seq) != len(pair_map):
        raise ValueError("seq/pair_map length mismatch")
    bonus = 0.0
    for i in range(1, len(seq) - 1):
        if pair_map[i] == -1 and seq[i] == "G" and (
            pair_map[i - 1] != -1 or pair_map[i + 1] != -1
        ):
            bonus += 0.35
    return bonus


def struct_distance(s1: str, s2: str) -> int:
    if len(s1) != len(s2):
        raise ValueError("structure length mismatch")
    return sum(1 for a, b in zip(s1, s2) if a != b)


@dataclass
class Evaluation:
    seq: str
    loss: float
    dist: int
    ed: float | None = None
    dg_mfe: float | None = None
    dg_target: float | None = None
    ddg: float | None = None
    amp: float | None = None
    activation_ratio: float | None = None
    # Honest labels: heuristic loss never authorizes a submit.
    submit: bool = False
    exact_gate: str = "UNVERIFIED"


def _ensemble_defect(pair_probs, pair_map) -> float:
    """ED = N - sum of correct-pairing probabilities (JS formula).

    ``pair_probs`` must already be probabilities P_ij. The JS legacy
    branch squared applet values on an EternaJS sqrt(P) assumption;
    this port does not guess -- callers pass true probabilities.
    """
    n = len(pair_map)
    if len(pair_probs) != n or any(len(row) != n for row in pair_probs):
        raise ValueError("pair_probs must be an N x N matrix")
    correct = 0.0
    for i in range(n):
        if pair_map[i] != -1:
            correct += min(1.0, max(0.0, float(pair_probs[i][pair_map[i]])))
        else:
            paired = sum(min(1.0, max(0.0, float(v))) for v in pair_probs[i])
            correct += max(0.0, 1.0 - paired)
    return n - correct


def evaluate(seq, targets, fold=None, energy=None, pair_probs=None,
             kd_um=DEFAULT_KD_UM, ligand_um=DEFAULT_LIGAND_UM) -> Evaluation:
    """Heuristic loss. ``fold(seq)->structure`` and
    ``energy(seq, structure)->kcal/mol`` are caller-supplied oracles
    (e.g. ViennaRNA Turner1999 dangles=1 wrapper home-side).

    Fail-closed vs the JS: missing oracles raise instead of silently
    scoring energy 0.0 / target-as-MFE, which fabricated good losses.
    """
    n, _ = _validate_targets_locks(targets, None)
    if len(seq) != n or any(b not in BASES for b in seq):
        raise ValueError("sequence must be ACGU with target length")
    if fold is None or energy is None:
        raise ValueError("fold and energy oracles are required (no silent defaults)")
    if len(targets) > 2:
        raise ValueError("only single-state and 2-state losses are ported")

    pair_maps = [parse_pair_map(t) for t in targets]
    mfe_struct = fold(seq)
    if len(mfe_struct) != n:
        raise ValueError("fold oracle returned wrong-length structure")
    dg_mfe = float(energy(seq, mfe_struct))
    syn = synthesis_penalty(seq)
    boost = g_boost_bonus(seq, pair_maps[0])

    if len(targets) == 1:
        dg_target = float(energy(seq, targets[0]))
        dist = struct_distance(mfe_struct, targets[0])
        gap = max(0.0, dg_target - dg_mfe)
        ed = float(dist) if pair_probs is None else _ensemble_defect(pair_probs, pair_maps[0])
        loss = 2.0 * dist + 2.5 * gap + 0.8 * ed + syn - boost
        return Evaluation(seq=seq, loss=loss, dist=dist, ed=ed,
                          dg_mfe=dg_mfe, dg_target=dg_target)

    dg_off = float(energy(seq, targets[0]))
    dg_on = float(energy(seq, targets[1]))
    dist_off = struct_distance(mfe_struct, targets[0])
    gap_off = max(0.0, dg_off - dg_mfe)
    ddg = dg_on - dg_off
    k_iso = math.exp(-max(-40.0, min(40.0, ddg / RT)))
    if kd_um <= 0 or ligand_um < 0:
        raise ValueError("kd_um must be > 0 and ligand_um >= 0")
    ratio = ligand_um / kd_um
    f0 = k_iso / (1.0 + k_iso)
    fl = (k_iso * (1.0 + ratio)) / (1.0 + k_iso * (1.0 + ratio))
    amp = fl - f0
    loss = (2.0 * dist_off + 2.5 * gap_off
            + 3.0 * (ddg - ddg_opt(kd_um, ligand_um)) ** 2
            - 8.0 * amp + syn - boost)
    return Evaluation(seq=seq, loss=loss, dist=dist_off, dg_mfe=dg_mfe,
                      ddg=ddg, amp=amp,
                      activation_ratio=fl / max(1e-9, f0))


# --- Annealing ------------------------------------------------------------------

@dataclass
class AnnealResult:
    best: Evaluation
    steps_run: int
    accepted: int
    submit: bool = False
    exact_gate: str = "UNVERIFIED"
    history: list[float] = field(default_factory=list)


def anneal(seq, targets, locks, fold, energy, steps=400, seed=0,
           pair_probs_fn=None, kd_um=DEFAULT_KD_UM,
           ligand_um=DEFAULT_LIGAND_UM) -> AnnealResult:
    """Simulated annealing over component resamples (JS schedule).

    Returns a candidate only -- never writes anywhere, never submits.
    Deterministic for a given seed. Fully-locked puzzles (no
    components) return the starting evaluation instead of crashing
    on an empty component choice (JS bug, fixed).
    """
    if steps < 0:
        raise ValueError("steps must be >= 0")
    n, locks = _validate_targets_locks(targets, locks)
    if len(seq) != n or any(b not in BASES for b in seq):
        raise ValueError("sequence must be ACGU with target length")
    rng = random.Random(seed)
    adj = adjacency(targets)
    components = connected_components(targets, locks)

    def ev(s: str) -> Evaluation:
        probs = pair_probs_fn(s) if pair_probs_fn else None
        return evaluate(s, targets, fold=fold, energy=energy,
                        pair_probs=probs, kd_um=kd_um, ligand_um=ligand_um)

    current = list(seq)
    for comp in components:
        sampled = sample_component(comp, current, adj, locks, rng)
        if sampled is not None:
            current = sampled
    current_eval = ev("".join(current))
    best = current_eval
    history = [current_eval.loss]
    accepted = 0

    if not components:
        return AnnealResult(best=best, steps_run=0, accepted=0, history=history)

    for step in range(steps):
        temp = max(0.05, 1.8 * (0.025 ** (step / max(1, steps - 1))))
        comp = components[rng.randrange(len(components))]
        cand = sample_component(comp, current, adj, locks, rng)
        if cand is None:
            continue
        cand_eval = ev("".join(cand))
        dl = cand_eval.loss - current_eval.loss
        if dl <= 0 or rng.random() < math.exp(-dl / temp):
            current, current_eval = cand, cand_eval
            accepted += 1
            if cand_eval.loss < best.loss:
                best = cand_eval
        history.append(current_eval.loss)

    return AnnealResult(best=best, steps_run=steps, accepted=accepted,
                        history=history)


# --- Exact gate (unchanged, fail-closed, report-only) ---------------------------

def exact_gate_passes(*, delta, bp_diff, violations, margin, run, n,
                      locks_ok) -> bool:
    """Standing exact gate. All metrics must be independently computed
    (Turner1999, dangles=1) by the caller; heuristic loss is not an
    input here and can never substitute. Ties (margin 0) fail."""
    try:
        return bool(
            locks_ok
            and float(delta) == 0.0
            and int(bp_diff) == 0
            and int(violations) == 0
            and float(margin) > 0.0
            and int(run) < int(n)
        )
    except (TypeError, ValueError):
        return False
