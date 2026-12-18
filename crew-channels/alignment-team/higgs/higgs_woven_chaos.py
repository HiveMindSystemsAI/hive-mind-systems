"""Gemini Higgs RSI integrated woven/chaos. Analogy hypothesis only.
Exact Turner1999 dangles=1 gate (laneC Evaluator) decides; submit=False.
Review fixes vs artifact: gate includes delta/bp/extra/viol/lock/margin/run,
locks never rewritten, best by exact then cost, shuffled deterministic stream.
Falsifier: on <= off/shuffled equal evals closest Hard -> analogy weight 0.
"""
import math, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/chaos-rsi-20261218"))
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/woven-solver-20261218"))
from gemini_higgs_rsi import higgs_potential, higgs_vev, higgs_mass_sq, higgs_gauge_mass_sq
from chaos_rsi import LogisticMap, AntiStuck, chaos_kick
from woven_solver import woven_bonus

def exact_gate(g, seq=""):
    run_ok = True
    if seq:
        run_ok = max((len(r) for r in __import__('re').findall(r'(.)\1*', seq)), default=0) < len(seq)
    return bool(g.get("unique_exact") and g["delta"]==0 and g["bp_mismatch"]==0
        and g["extra_pairs"]==0 and g["violations"]==0 and g["lock_violations"]==0
        and (g.get("margin") or 0)>0 and run_ok)

def guidance_loss(g, seq, target, mode, rng, drift=0):
    base = g["cost"] - woven_bonus(seq, target)
    if mode == "off":
        return base
    margin = g.get("margin") if g.get("margin") is not None else -g["delta"]
    if mode == "shuffled":
        margin = rng.uniform(-1.0, 1.0)
    v = higgs_vev(-1.2, 0.6)
    phi = v * math.tanh(max(0.0, margin)/2.0) if margin > 0 else 0.0
    anti_tie = 2.5*(0.5+max(0.0,-margin)) if margin <= 0 else 0.0
    inertia = 0.004 * higgs_gauge_mass_sq(0.85, v) * drift
    return base + higgs_potential(phi/math.sqrt(2), -1.2, 0.6) + anti_tie + inertia - 0.5*margin

def solve(ctx, ev, seed_seq, mode="on", eval_budget=3000, seed=42):
    rng = random.Random(seed); chaos = LogisticMap(seed=seed)
    seq = ctx.enforce(seed_seq); g = ev.gate(seq, want_margin=True); evals = 1
    cur_loss = guidance_loss(g, seq, ctx.target, mode, rng)
    best_seq, best_g = seq, g; stuck = AntiStuck(k=250)
    pairs = [(i,j) for i,j in ctx.p.items() if i<j]
    unpaired = [i for i in range(len(seq)) if i not in ctx.p and i not in ctx.locked]
    while evals < eval_budget:
        if stuck.observe(best_g["cost"]):
            cand = chaos_kick(best_seq, ctx, chaos, stuck.amplitude); stuck.stuck = 0
        else:
            s = list(seq)
            if pairs and rng.random() < 0.75:
                i,j = rng.choice(pairs); opts=[o for o in ctx.allowed(i,j) if o!=(s[i],s[j])]
                if opts: s[i],s[j]=rng.choice(opts)
            elif unpaired:
                s[rng.choice(unpaired)] = rng.choice("AUGC")
            cand = ctx.enforce("".join(s))
        cg = ev.gate(cand, want_margin=True); evals += 1
        drift = sum(a!=b for a,b in zip(cand,best_seq))
        cl = guidance_loss(cg, cand, ctx.target, mode, rng, drift)
        t = max(0.03, 0.35*(0.04**(evals/eval_budget)))
        if cl <= cur_loss or rng.random() < math.exp(-(cl-cur_loss)/t):
            seq, cur_loss = cand, cl
        if exact_gate(cg,cand) and not exact_gate(best_g,best_seq) or cg["cost"] < best_g["cost"]:
            best_seq, best_g = cand, cg
    return {"best_seq":best_seq,"gate":best_g,"evals":evals,"mode":mode,
            "exact":exact_gate(best_g,best_seq),"submit":False,
            "m_h_sq":higgs_mass_sq(-1.2,0.6)}
FALSIFIER="on <= off/shuffled at equal evals closest Hard -> analogy weight 0, keep chaos/woven"
