import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from chaos_rsi import LogisticMap, AntiStuck, chaos_kick, basin_hop_accept, lyapunov_estimate, exact_gate

def test_deterministic_same_seed():
    a, b = LogisticMap(42), LogisticMap(42)
    assert [a.next() for _ in range(20)] == [b.next() for _ in range(20)]

def test_sensitivity_different_seed_diverges():
    a, b = LogisticMap(42), LogisticMap(43)
    sa = [a.next() for _ in range(30)]; sb = [b.next() for _ in range(30)]
    assert sa != sb
    assert lyapunov_estimate() > 0  # positive exponent = chaos

def test_r_regime_guard():
    for bad in (3.0, 3.57, 4.1):
        try:
            LogisticMap(1, r=bad); assert False, bad
        except ValueError: pass

def test_values_in_unit_interval():
    m = LogisticMap(7)
    assert all(0.0 < m.next() < 1.0 for _ in range(500))

def test_antistuck_triggers_and_resets():
    d = AntiStuck(k=3)
    assert d.observe(3.0) is False
    assert d.observe(3.0) is False
    assert d.observe(3.0) is False
    assert d.observe(3.0) is True   # 3 tied checks = stuck
    assert d.amplitude >= 5
    assert d.observe(2.9) is False  # improvement resets
    assert d.stuck == 0

class FakeCtx:
    def __init__(self):
        self.p = {0: 7, 7: 0, 1: 6, 6: 1}
        self.locked = {0: 'G'}
    def allowed(self, i, j):
        from chaos_rsi import PAIR
        return [(a, b) for a, b in PAIR
                if (i not in self.locked or a == self.locked[i])
                and (j not in self.locked or b == self.locked[j])]
    def enforce(self, seq):
        s = list(seq)
        for i, b in self.locked.items(): s[i] = b
        return "".join(s)

def test_kick_respects_locks_and_length():
    ctx = FakeCtx(); chaos = LogisticMap(11)
    seq = "GCAAAU GC".replace(" ", "")
    for amp in (1, 3, 8, 12):
        out = chaos_kick(seq, ctx, chaos, amp)
        assert len(out) == len(seq) and out[0] == 'G'
        assert set(out) <= set("AUGC")

def test_kick_deterministic():
    ctx = FakeCtx()
    o1 = chaos_kick("GCAAAUGC", ctx, LogisticMap(5), 4)
    o2 = chaos_kick("GCAAAUGC", ctx, LogisticMap(5), 4)
    assert o1 == o2

def test_accept_improvement_always():
    chaos = LogisticMap(3)
    assert all(basin_hop_accept(-1.0, chaos) for _ in range(10))
    assert all(basin_hop_accept(0.0, chaos) for _ in range(10))

def test_exact_gate_tie_fails():
    base = dict(unique_exact=True, delta=0, bp_mismatch=0, extra_pairs=0,
                violations=0, lock_violations=0, margin=0.0)
    assert exact_gate(base) is False          # tie never passes
    base["margin"] = 0.1
    assert exact_gate(base) is True
    base["lock_violations"] = 1
    assert exact_gate(base) is False
