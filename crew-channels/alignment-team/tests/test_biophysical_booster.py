import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import biophysical_booster as bb


def test_parse_pair_map_and_fail_closed():
    assert bb.parse_pair_map("((..))") == [5, 4, -1, -1, 1, 0]
    for bad in ["((.", "())", "((x))", "", None]:
        try:
            bb.parse_pair_map(bad)
            raise AssertionError(f"accepted {bad!r}")
        except ValueError:
            pass


def test_components_union_across_states_and_locked_omitted():
    # Two states pair different partners; union graph connects 0-3-1.
    comps = bb.connected_components(["(.)", ".()"], locks=[False, False, False])
    assert comps == [[0, 1, 2]]
    # Fully locked component omitted; unlocked singleton kept.
    comps = bb.connected_components(["().."], locks=[True, True, False, True])
    assert comps == [[2]]
    for targets, locks in [([], None), (["()"], [True]), (["()", "..."], None)]:
        try:
            bb.connected_components(targets, locks)
            raise AssertionError("accepted bad targets/locks")
        except ValueError:
            pass


def test_sample_component_respects_locks_and_pairs():
    targets = ["((..))"]
    adj = bb.adjacency(targets)
    locks = [True, False, False, False, False, True]
    rng = random.Random(7)
    for _ in range(50):
        out = bb.sample_component([0, 1, 2, 3, 4, 5],
                                  list("GAAAA C".replace(" ", "")), adj, locks, rng)
        assert out is not None
        assert out[0] == "G" and out[5] == "C"  # locks fixed
        assert out[1] + out[4] in bb.VALID_PAIRS
    # Locked-locked incompatibility -> None, input untouched.
    seq = list("AAAAAA")
    out = bb.sample_component([0, 5], seq, adj,
                              [True, False, False, False, False, True],
                              random.Random(1))
    assert out is None and seq == list("AAAAAA")


def test_synthesis_and_gboost():
    assert bb.synthesis_penalty("ACGUACGU") == 0.0
    # AAAA: run4 +2; GC frac 0 -> +15*0.35
    assert math.isclose(bb.synthesis_penalty("AAAA"), 2.0 + 5.25)
    # AAAAA: +2 (run4) +5 (run5); GC 0
    assert math.isclose(bb.synthesis_penalty("AAAAA"), 7.0 + 5.25)
    pm = bb.parse_pair_map("((..))")
    assert bb.g_boost_bonus("GCGAGC", pm) == 0.35  # unpaired G at idx3? idx2=A,idx3=G flanked
    assert bb.g_boost_bonus("GCAA GC".replace(" ", ""), pm) == 0.0


def _toy_oracles(target):
    # Deterministic toy oracle: fold returns target iff seq starts with G,
    # else all-unpaired. Energy: -1 per pair in structure, seq-independent.
    def fold(seq):
        return target if seq.startswith("G") else "." * len(seq)
    def energy(seq, struct):
        return -1.0 * struct.count("(")
    return fold, energy


def test_evaluate_single_and_two_state_and_no_silent_defaults():
    fold, energy = _toy_oracles("((..))")
    ev = bb.evaluate("GCGAGC", ["((..))"], fold=fold, energy=energy)
    assert ev.dist == 0 and ev.submit is False and ev.exact_gate == "UNVERIFIED"
    assert math.isclose(ev.loss, 0.0 + 0.0 + 0.0 + bb.synthesis_penalty("GCGAGC") - 0.35)
    ev2 = bb.evaluate("GCGAGC", ["((..))", ".(().)"], fold=fold, energy=energy)
    assert ev2.ddg is not None and ev2.amp is not None
    assert 0.0 <= ev2.amp <= 1.0
    try:
        bb.evaluate("GCGAGC", ["((..))"])  # no oracles -> fail closed
        raise AssertionError("silent defaults accepted")
    except ValueError:
        pass


def test_ensemble_defect():
    pm = bb.parse_pair_map("(.)")
    perfect = [[0, 0, 1], [0, 0, 0], [1, 0, 0]]
    fold, energy = _toy_oracles("(.)")
    ev = bb.evaluate("GAU", ["(.)"], fold=fold, energy=energy, pair_probs=perfect)
    assert math.isclose(ev.ed, 0.0)
    try:
        bb.evaluate("GAU", ["(.)"], fold=fold, energy=energy, pair_probs=[[0.0]])
        raise AssertionError("bad probs shape accepted")
    except ValueError:
        pass


def test_anneal_deterministic_locks_and_fully_locked():
    target = "((....))"
    fold, energy = _toy_oracles(target)
    locks = [True] + [False] * 6 + [True]
    r1 = bb.anneal("GAAAAAAC", [target], locks, fold, energy, steps=100, seed=42)
    r2 = bb.anneal("GAAAAAAC", [target], locks, fold, energy, steps=100, seed=42)
    assert r1.best.seq == r2.best.seq and r1.best.loss == r2.best.loss
    assert r1.best.seq[0] == "G" and r1.best.seq[-1] == "C"
    assert r1.submit is False and r1.exact_gate == "UNVERIFIED"
    # Fully locked: no crash, starting eval returned.
    r3 = bb.anneal("GCGAAAGC", [target], [True] * 8, fold, energy, steps=100, seed=1)
    assert r3.steps_run == 0 and r3.best.seq == "GCGAAAGC"


def test_exact_gate_unchanged_fail_closed():
    good = dict(delta=0.0, bp_diff=0, violations=0, margin=0.14, run=3, n=27,
                locks_ok=True)
    assert bb.exact_gate_passes(**good)
    for key, bad in [("delta", 0.8), ("bp_diff", 1), ("violations", 1),
                     ("margin", 0.0), ("margin", -0.1), ("run", 27),
                     ("locks_ok", False), ("margin", None)]:
        mutated = dict(good, **{key: bad})
        assert not bb.exact_gate_passes(**mutated), (key, bad)


def test_ddg_opt_placeholder_math():
    assert math.isclose(bb.ddg_opt(10.0, 5000.0),
                        0.5 * bb.RT * math.log(501.0))
    try:
        bb.ddg_opt(0.0, 1.0)
        raise AssertionError("kd=0 accepted")
    except ValueError:
        pass
