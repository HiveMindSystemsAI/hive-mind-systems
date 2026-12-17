import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from rsi_global.botany import (
    SeedBank, StomataGate, VenationArchive, exact_gate, graft,
    phyllotaxis_positions, run_botany_round,
)


def test_phyllotaxis_spread_unique():
    pos = phyllotaxis_positions(40, 10)
    assert len(pos) == 10 and len(set(pos)) == 10
    assert all(0 <= p < 40 for p in pos)


def test_graft_preserves_length():
    rng = random.Random(1)
    assert len(graft("ACGUACGUAC", "UUUUCCCCAA", rng)) == 10


def test_seed_bank_dormancy_and_dispersal():
    rng = random.Random(2)
    bank = SeedBank()
    bank.deposit("ACGUACGU", 1.0)
    bank.deposit("ACGUACGU", 0.5)  # duplicate ignored
    assert len(bank.dormant) == 1
    assert bank.reactivate(rng) == "ACGUACGU"
    dispersed = bank.disperse("ACGUACGUACGU", rng, jumps=4)
    assert len(dispersed) == 12 and dispersed != "ACGUACGUACGU"


def test_stomata_gate_stress_and_breathe():
    gate = StomataGate(max_stress=3)
    for _ in range(3):
        gate.record(0.0, 10)
    assert not gate.open
    gate.breathe()
    gate.breathe()
    assert gate.open
    assert gate.record(5.0, 10) is True


def test_venation_archive_diversity():
    veins = VenationArchive()
    assert veins.offer("GCGCGCGC", 1.0)
    assert veins.offer("AUAUAUAU", 2.0)
    assert not veins.offer("GCGCGCGC", 3.0)  # worse, same bin
    assert len(veins.routes()) == 2


def test_exact_gate_fail_closed_or_exact():
    # Known stable hairpin target
    res = exact_gate("GGGAAACCC", "(((...)))")
    assert res["submit"] is False
    assert res["ray_gate_approved"] is False
    if res["viennarna_verified"]:
        assert res["gate_pass"] is True and res["delta"] == 0
    # length mismatch never passes
    assert exact_gate("GGG", "(((...)))")["gate_pass"] is False


def test_botany_round_improves_synthetic():
    # Synthetic objective: distance to a hidden target sequence
    target = "GCGCAUAUGCGC"

    def obj(seq):
        return float(sum(1 for a, b in zip(seq, target) if a != b))

    out = run_botany_round(obj, "AAAAAAAAAAAA", rounds=25, rng_seed=7)
    assert out["best_value"] < obj("AAAAAAAAAAAA")
    assert out["ledger_valid"] is True
    assert out["submit"] is False and out["ray_gate_approved"] is False
    assert out["seed_bank_size"] > 0 and out["venation_routes"] > 0
    assert set(out["lane_stats"]) >= {"phyllotaxis", "phototropism"}


def test_botany_round_rna_target_if_vienna():
    try:
        from rsi_global.botany import structure_objective
        obj = structure_objective("(((...)))")
    except Exception:
        return  # fail-closed environment; synthetic test covers lanes
    out = run_botany_round(obj, "AAAAAAAAA", rounds=30, rng_seed=11)
    assert out["best_value"] < obj("AAAAAAAAA")
    gate = exact_gate(out["best_seq"], "(((...)))")
    # honest: gate result reported, never auto-submitted
    assert gate["submit"] is False
