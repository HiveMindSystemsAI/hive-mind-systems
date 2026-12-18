import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from rsi_global.riemann import (ZETA_ZERO_ORDINATES, primes_upto,
    explicit_wave, position_weights, temperature, prime_stride_positions,
    critical_balance, RepulsionArchive, plan_round, gate_blocked, HYPOTHESES)

def test_zero_ordinates():
    assert abs(ZETA_ZERO_ORDINATES[0] - 14.134725141734693) < 1e-9
    assert ZETA_ZERO_ORDINATES == sorted(ZETA_ZERO_ORDINATES)
    assert len(ZETA_ZERO_ORDINATES) == 20

def test_primes():
    assert primes_upto(20) == [2,3,5,7,11,13,17,19]
    assert primes_upto(1) == []

def test_wave_finite_and_decaying_terms():
    for x in (2, 10, 100, 1000):
        assert abs(explicit_wave(x)) < 1.0

def test_weights_positive():
    w = position_weights(60, random.Random(1))
    assert len(w) == 60 and all(v > 0 for v in w)
    assert max(w) > min(w)  # wave actually modulates

def test_temperature_positive_reheats():
    ts = [temperature(s) for s in range(0, 5000, 25)]
    assert all(t > 0 for t in ts)
    assert max(ts[10:]) > min(ts[10:])  # oscillation, not monotone only

def test_prime_stride():
    rng = random.Random(2)
    for _ in range(50):
        pos = prime_stride_positions(rng.randrange(58), 58, rng)
        assert pos and all(0 <= p < 58 for p in pos)
        if len(pos) > 2:
            diffs = {b - a for a, b in zip(pos, pos[1:])}
            assert len(diffs) == 1
            assert list(diffs)[0] in primes_upto(29)

def test_critical_balance():
    assert critical_balance({"GC": 10, "GU": 10, "AU": 10}) > 0.99
    assert critical_balance({"GC": 30, "GU": 0, "AU": 0}) == 0.0
    assert critical_balance({}) == 0.0

def test_repulsion_archive():
    a = RepulsionArchive(capacity=8, min_dist_frac=0.2)
    assert a.offer("ACGUACGUACGU", 5.0)
    assert not a.offer("ACGUACGUACGA", 6.0)   # near-duplicate, worse: repelled
    assert a.offer("ACGUACGUACGA", 4.0)       # better near-neighbour replaces
    assert a.offer("UUUUCCCCAAAA", 7.0)
    assert a.diversity() > 0

def test_gate_blocked_variants():
    assert gate_blocked(["publish"]) and gate_blocked([" Publish "])
    assert gate_blocked(["SUBMIT"]) and not gate_blocked(["explore"])

def test_plan_round():
    p = plan_round([6256231, 6262199], 900)
    assert p["ray_gate_approved"] is False and p["submit"] is False
    assert "uniform_control" in p["allocations"]["6256231"]
    assert len(HYPOTHESES) == 4 and all(h["falsifier"] for h in HYPOTHESES)
    assert plan_round([1], 60, tags=["publish"])["blocked"] is True
