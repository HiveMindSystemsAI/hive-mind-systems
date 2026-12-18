#!/usr/bin/env python3
"""Top-2 DP + combined sampler (Ray paste Dec 18, safe equivalent).

SURROGATE LABEL: the DP/energy engine here is Turner2004-style stacks,
dangles=0. It is NOT the Eterna exact gate. The exact gate is Turner1999
dangles=1 (ViennaRNA home evaluator) and decides separately; gate audit
here can never report a full pass from the surrogate engine.
Candidate-only: submit=False everywhere, no applet/network/submit.
Falsifier: combined never beats baseline/chaos/woven/Higgs at equal
budget on toy + closest Hard exact-gate cost -> retire combined, keep
top-2 DP margin diagnostic only.
"""
import math
import random

FLOORS = {
    "Some": {"floor": 0.8, "tie": False},
    "Basic": {"floor": 1.1, "tie": False},
    "Tetraloop": {"floor": 1.5, "tie": False},
    "Depth": {"floor": None, "tie": True},
}
HARD_CLOSEST = {
    "Depth": {"cost": 2.2, "delta": 1.2, "margin": None, "tie": False},
    "Basic": {"cost": 2.7, "delta": 1.7, "margin": None, "tie": False},
    "Tesla": {"cost": 3.0, "delta": None, "margin": 0.0, "tie": True},
    "Malcolm": {"cost": 3.16, "delta": None, "margin": None, "tie": False},
}
EXACT_GATE = {"energy_model": "Turner1999", "dangles": 1, "delta": 0.0,
              "bp": 0, "viol": 0, "margin_gt": 0.0, "run_lt_N": 4,
              "locks_first": True, "ties_fail": True}
SURROGATE_ENGINE = {"energy_model": "Turner2004", "dangles": 0}
RT_STD = 0.00198720425864083 * 310.15
IUPAC_MAP = {
    "A": ("A",), "U": ("U",), "G": ("G",), "C": ("C",),
    "R": ("A", "G"), "Y": ("C", "U"), "S": ("G", "C"), "W": ("A", "U"),
    "K": ("G", "U"), "M": ("A", "C"),
    "B": ("C", "G", "U"), "D": ("A", "G", "U"), "H": ("A", "C", "U"),
    "V": ("A", "C", "G"), "N": ("A", "U", "G", "C"),
}
VALID_PAIRS = {("A", "U"), ("U", "A"), ("G", "C"), ("C", "G"),
               ("G", "U"), ("U", "G")}


def _validate_seq(seq):
    if not seq or any(c not in "AUGC" for c in seq):
        raise ValueError("seq must be non-empty AUGC")
    return seq


def _validate_db(db, n=None):
    if not db or any(c not in ".()" for c in db):
        raise ValueError("dot-bracket must be non-empty .() only")
    if n is not None and len(db) != n:
        raise ValueError("dot-bracket length != seq length")
    depth = 0
    for c in db:
        depth += (c == "(") - (c == ")")
        if depth < 0:
            raise ValueError("unbalanced dot-bracket")
    if depth != 0:
        raise ValueError("unbalanced dot-bracket")
    return db


def _validate_mask(mask, n):
    if len(mask) != n or any(c not in IUPAC_MAP for c in mask):
        raise ValueError("mask must be IUPAC, same length as target")
    return mask


# --- Turner2004 surrogate stacks (labelled, not the exact gate) ---
def _build_stacks():
    named = {
        ("AA", "UU"): -0.93, ("AC", "UG"): -2.24, ("AG", "UC"): -2.08,
        ("AU", "UA"): -1.10, ("CA", "GU"): -2.11, ("CC", "GG"): -3.26,
        ("CG", "GC"): -2.36, ("GA", "CU"): -2.35, ("GC", "CG"): -3.42,
        ("UA", "AU"): -1.33, ("AG", "UU"): -0.55, ("AU", "UG"): -1.36,
        ("CG", "GU"): -1.41, ("CU", "GG"): -2.11, ("GG", "CU"): -1.53,
        ("GU", "CG"): -2.51, ("GA", "UU"): -1.27, ("GG", "UU"): -0.50,
        ("GU", "UG"): 1.29, ("UG", "AU"): -1.00, ("UG", "GU"): 0.30,
    }
    stacks = {}
    for (top, bot), dg in named.items():
        stacks[(top[0], top[1], bot[1], bot[0])] = dg
        stacks[(bot[1], bot[0], top[0], top[1])] = dg
    return stacks


STACKS = _build_stacks()
HAIRPIN_INIT = {3: 5.4, 4: 5.6, 5: 5.7, 6: 5.4, 7: 6.0, 8: 5.5, 9: 6.4}
BULGE_INIT = {1: 3.8, 2: 2.8, 3: 3.2, 4: 3.6, 5: 4.0, 6: 4.4}
INTERNAL_INIT = {2: 1.1, 3: 2.0, 4: 1.7, 5: 1.8, 6: 2.0}
TETRALOOPS = {"CGAAAG": -2.7, "CGAGAG": -2.7, "CGAUAG": -2.7,
              "CGCUAG": -2.5, "CUUCGG": -3.0, "UUUCGG": -1.8,
              "GGGGAC": -1.5, "GUGAAC": -1.5, "GGAAAC": -1.4,
              "GGAGAC": -1.4, "UGAAAG": -1.3}
ML_A, ML_B, ML_C = 3.4, 0.4, 0.1
TERM_AU = 0.45


def _au_gu(a, b):
    return (a, b) in {("A", "U"), ("U", "A"), ("G", "U"), ("U", "G")}


def hairpin_energy(seq, i, j):
    size = j - i - 1
    e = HAIRPIN_INIT[size] if size <= 9 else \
        HAIRPIN_INIT[9] + 1.75 * RT_STD * math.log(size / 9.0)
    if _au_gu(seq[i], seq[j]):
        e += TERM_AU
    if size > 3:
        if seq[i + 1] == "G" and seq[j - 1] == "A":
            e -= 0.8
        elif (seq[i + 1], seq[j - 1]) in {("U", "U"), ("A", "A")}:
            e -= 0.4
    if size == 4 and seq[i:j + 1] in TETRALOOPS:
        e += TETRALOOPS[seq[i:j + 1]]
    if size >= 3 and all(c == "C" for c in seq[i + 1:j]):
        e += (0.3 * size + 1.6) if size > 3 else 1.4
    return e


def internal_bulge_energy(seq, i, j, p, q):
    n1, n2 = p - i - 1, j - q - 1
    if n1 == 0 and n2 == 0:
        return STACKS[(seq[i], seq[p], seq[q], seq[j])]
    if n1 == 0 or n2 == 0:
        b = n1 + n2
        e = BULGE_INIT[b] if b <= 6 else \
            BULGE_INIT[6] + 1.75 * RT_STD * math.log(b / 6.0)
        if b == 1:
            e += STACKS[(seq[i], seq[p], seq[q], seq[j])]
        else:
            e += TERM_AU * (_au_gu(seq[i], seq[j]) + _au_gu(seq[p], seq[q]))
        return e
    size = n1 + n2
    e = INTERNAL_INIT[size] if size <= 6 else \
        INTERNAL_INIT[6] + 1.08 * math.log(size / 6.0)
    e += min(3.0, 0.5 * abs(n1 - n2))
    if n1 == 1 and n2 == 1 and seq[i + 1] == "G" and seq[j - 1] == "A":
        e -= 0.9
    elif (seq[i + 1], seq[j - 1]) == ("G", "A") or \
            (seq[p - 1], seq[q + 1]) == ("A", "G"):
        e -= 0.6
    e += 0.65 * (_au_gu(seq[i], seq[j]) + _au_gu(seq[p], seq[q]))
    return e


def dotbracket_to_pairs(db):
    _validate_db(db)
    stack, pairs, pm = [], [], [-1] * len(db)
    for idx, ch in enumerate(db):
        if ch == "(":
            stack.append(idx)
        elif ch == ")":
            o = stack.pop()
            pairs.append((o, idx))
            pm[o] = idx
            pm[idx] = o
    return pairs, pm


def eval_dotbracket_energy(seq, db):
    _validate_seq(seq)
    _validate_db(db, len(seq))
    pairs, pm_list = dotbracket_to_pairs(db)
    pm = {i: j for i, j in enumerate(pm_list) if j != -1}
    for i, j in pairs:
        if (seq[i], seq[j]) not in VALID_PAIRS:
            return 1e6

    def loop(i, j):
        children, k = [], i + 1
        while k < j:
            if k in pm:
                children.append((k, pm[k]))
                k = pm[k] + 1
            else:
                k += 1
        if not children:
            return hairpin_energy(seq, i, j)
        if len(children) == 1:
            p, q = children[0]
            return internal_bulge_energy(seq, i, j, p, q) + loop(p, q)
        unp = (j - i - 1) - sum(q - p + 1 for p, q in children)
        e = ML_A + ML_B * (1 + len(children)) + ML_C * unp
        e += TERM_AU * _au_gu(seq[i], seq[j])
        for p, q in children:
            e += TERM_AU * _au_gu(seq[p], seq[q]) + loop(p, q)
        return e

    tot, k, n = 0.0, 0, len(seq)
    while k < n:
        if k in pm:
            tot += TERM_AU * _au_gu(seq[k], seq[pm[k]]) + loop(k, pm[k])
            k = pm[k] + 1
        else:
            k += 1
    return tot


def top2_structures_dp(seq, max_loop=12):
    """Exact top-2 distinct structures under Turner2004 surrogate."""
    _validate_seq(seq)
    n = len(seq)
    if n > 120:
        raise ValueError("surrogate DP capped at 120nt (toy/diagnostic)")
    vp = [[(seq[i], seq[j]) in VALID_PAIRS for j in range(n)]
          for i in range(n)]
    tau = [[TERM_AU if _au_gu(seq[i], seq[j]) else 0.0 for j in range(n)]
           for i in range(n)]
    W = [[[(0.0, (), 0.0)] if i > j or j - i < 4 else []
          for j in range(n)] for i in range(n)]
    V = [[[] for _ in range(n)] for _ in range(n)]
    WM = [[[] for _ in range(n)] for _ in range(n)]
    WM2 = [[[] for _ in range(n)] for _ in range(n)]

    def insert2(lst, e, p):
        re = round(e, 11)
        if not lst:
            lst.append((re, p, e))
            return
        if len(lst) == 2 and re > lst[1][0]:
            return
        for idx, item in enumerate(lst):
            if p == item[1]:
                if e < item[2]:
                    lst[idx] = (re, p, e)
                    lst.sort(key=lambda t: (t[0], t[1]))
                return
        lst.append((re, p, e))
        lst.sort(key=lambda t: (t[0], t[1]))
        del lst[2:]

    for length in range(5, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            if vp[i][j]:
                eh = hairpin_energy(seq, i, j)
                vc = [(round(eh, 11), ((i, j),), eh)]
                for p in range(i + 1, min(j - 3, i + max_loop + 2)):
                    for q in range(max(p + 4, j - 1 - (max_loop - (p - i - 1))), j):
                        if V[p][q]:
                            ei = internal_bulge_energy(seq, i, j, p, q)
                            for _, pp, ep in V[p][q]:
                                insert2(vc, ei + ep, ((i, j),) + pp)
                if j - i >= 10 and WM2[i + 1][j - 1]:
                    eb = ML_B + tau[i][j]
                    for _, pm_, em in WM2[i + 1][j - 1]:
                        insert2(vc, ML_A + eb + em, ((i, j),) + pm_)
                V[i][j] = vc
            wc = list(W[i][j - 1])
            wmc = [(round(em + ML_C, 11), pm_, em + ML_C)
                   for _, pm_, em in WM[i][j - 1]]
            wm2c = [(round(em + ML_C, 11), pm_, em + ML_C)
                    for _, pm_, em in WM2[i][j - 1]]
            for k in range(i, j - 3):
                if V[k][j]:
                    t = tau[k][j]
                    left = [(0.0, (), 0.0)] if k == i else W[i][k - 1]
                    for _, pl, el in left:
                        for _, pr, er in V[k][j]:
                            insert2(wc, el + er + t, pl + pr)
                    if length >= 6:
                        eb = ML_B + t
                        for _, pr, er in V[k][j]:
                            insert2(wmc, (k - i) * ML_C + er + eb, pr)
                        if k > i and WM[i][k - 1]:
                            for _, pl, el in WM[i][k - 1]:
                                for _, pr, er in V[k][j]:
                                    insert2(wmc, el + er + eb, pl + pr)
                                    insert2(wm2c, el + er + eb, pl + pr)
            W[i][j], WM[i][j], WM2[i][j] = wc, wmc, wm2c
    out = []
    for _, pairs, e in W[0][n - 1]:
        db = ["."] * n
        for a, b in pairs:
            db[a], db[b] = "(", ")"
        out.append((e, "".join(db)))
    return out


def build_components(targets_db):
    for db in targets_db:
        _validate_db(db, len(targets_db[0]))
    n = len(targets_db[0])
    adj = [set() for _ in range(n)]
    for db in targets_db:
        for i, j in dotbracket_to_pairs(db)[0]:
            adj[i].add(j)
            adj[j].add(i)
    visited, comps = [False] * n, []
    for s in range(n):
        if not visited[s]:
            comp, stack = [], [s]
            visited[s] = True
            while stack:
                u = stack.pop()
                comp.append(u)
                for v in adj[u]:
                    if not visited[v]:
                        visited[v] = True
                        stack.append(v)
            comps.append((sorted(comp), {u: sorted(adj[u]) for u in comp}))
    return comps


def sample_component(comp, adj_sub, rng, domains):
    order = sorted(comp, key=lambda u: len(domains[u]))
    assign = {}

    def dfs(idx):
        if idx == len(order):
            return True
        u = order[idx]
        cands = [b for b in domains[u]
                 if all(v not in assign or (b, assign[v]) in VALID_PAIRS
                        for v in adj_sub[u])]
        rng.shuffle(cands)
        for b in cands:
            assign[u] = b
            if dfs(idx + 1):
                return True
            del assign[u]
        return False

    if not dfs(0):
        raise ValueError("unsatisfiable component constraints")
    return assign


def max_run(seq):
    best = cur = 1 if seq else 0
    for i in range(1, len(seq)):
        cur = cur + 1 if seq[i] == seq[i - 1] else 1
        best = max(best, cur)
    return best


def gate_audit(metrics, engine=SURROGATE_ENGINE, gate=EXACT_GATE):
    """Surrogate engine can never full-pass: Turner1999/dangles checks fail."""
    checks = {
        "Turner1999": engine["energy_model"] == gate["energy_model"],
        "dangles=1": engine["dangles"] == gate["dangles"],
        "delta=0": abs(metrics["delta"] - gate["delta"]) <= 1e-9,
        "bp=0": metrics["bp"] == gate["bp"],
        "viol=0": metrics["viol"] == gate["viol"],
        "margin>0": metrics["margin"] > gate["margin_gt"],
        "run<N": metrics["max_run"] < gate["run_lt_N"],
        "locks_first": bool(metrics["locks_first_ok"]) is gate["locks_first"],
        "ties_fail": (not metrics["is_tie"]) and metrics["margin"] > 0.0,
    }
    numeric = ("delta=0", "bp=0", "viol=0", "margin>0", "run<N",
               "locks_first", "ties_fail")
    return {"checks": checks,
            "numeric_passed": sum(checks[k] for k in numeric),
            "numeric_total": len(numeric),
            "numeric_all_pass": all(checks[k] for k in numeric),
            "total_passed": sum(checks.values()), "total_gates": len(checks),
            "full_exact_gate_pass": all(checks.values()),
            "engine": dict(engine), "submit": False}


def evaluate_toy(seq, target_db, mask, run_limit=EXACT_GATE["run_lt_N"]):
    _validate_seq(seq)
    _validate_db(target_db, len(seq))
    _validate_mask(mask, len(seq))
    lock_viol = sum(seq[i] not in IUPAC_MAP[mask[i]] for i in range(len(seq)))
    target_pairs = set(dotbracket_to_pairs(target_db)[0])
    pair_viol = sum((seq[i], seq[j]) not in VALID_PAIRS
                    for i, j in target_pairs)
    mrun = max_run(seq)
    run_viol = int(mrun >= run_limit)
    viol = lock_viol + pair_viol + run_viol
    top2 = top2_structures_dp(seq)
    dg_mfe, mfe_db = top2[0]
    dg_target = eval_dotbracket_energy(seq, target_db)
    delta = round(max(0.0, dg_target - dg_mfe), 9) if pair_viol == 0 else \
        round(10.0 * pair_viol + max(0.0, -dg_mfe), 9)
    bp = len(target_pairs ^ set(dotbracket_to_pairs(mfe_db)[0]))
    if mfe_db != target_db:
        dg_comp, comp_db = dg_mfe, mfe_db
    elif len(top2) >= 2:
        dg_comp, comp_db = top2[1]
    else:
        dg_comp, comp_db = 0.0, "." * len(seq)
    margin = round(dg_comp - dg_target, 9) if pair_viol == 0 else -delta
    is_tie = pair_viol == 0 and (abs(margin) <= 1e-9 or
                                 (mfe_db != target_db and
                                  abs(dg_mfe - dg_target) <= 1e-9))
    frustrated = set()
    for a, b in set(dotbracket_to_pairs(mfe_db)[0]) ^ target_pairs:
        frustrated.update((a, b))
    if is_tie or margin < 0.5:
        for a, b in set(dotbracket_to_pairs(comp_db)[0]) ^ target_pairs:
            frustrated.update((a, b))
    cost = round(delta + 0.5 * bp + viol +
                 (1.0 if is_tie else max(0.0, -margin)), 6)
    res = {"label": "TOY ONLY surrogate Turner2004", "seq": seq,
           "delta": delta, "bp": bp, "viol": viol, "lock_viol": lock_viol,
           "pair_viol": pair_viol, "run_viol": run_viol, "max_run": mrun,
           "margin": margin, "is_tie": is_tie,
           "locks_first_ok": lock_viol == 0, "dg_target": round(dg_target, 6),
           "dg_mfe": round(dg_mfe, 6), "mfe_db": mfe_db, "comp_db": comp_db,
           "frustrated": sorted(frustrated), "cost": cost, "submit": False}
    res["gate_audit"] = gate_audit(res)
    return res


def rank_key(res):
    return (res["viol"], res["bp"], round(res["delta"], 9),
            int(res["is_tie"]), round(max(0.0, -res["margin"]), 9),
            round(res["cost"], 9), -round(res["margin"], 9))


TOY_BENCHMARKS = {
    "Some_TOY": ("(((..(((....)))..)))", "GGNNNNNNNNNNNNNNNNCC"),
    "Basic_TOY": ("(((....)))(((....)))", "GGNNNNNNNCGGNNNNNNNC"),
    "Tetraloop_TOY": ("(((....)))..........", "GGNNNNNNCCGGCCGGCCUU"),
    "Depth_TOY": ("((((((....)))...))).....", "GGNNNNNNNNNNNNNNNNCCGGCC"),
    "Tesla_tie_TOY": ("((((....))))........", "GGCCWWWNGGCCWWWNGGCC"),
}
VARIANTS = ("baseline", "chaos", "woven", "Higgs", "combined")


def run_sampler(variant, domains, components, eval_fn, budget=45,
                seed=20261218, pair_init=True, shuffle_components=False,
                higgs_mass=True, higgs_symbreak=True):
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant}")
    if budget < 1:
        raise ValueError("budget >= 1")
    n = len(domains)
    locked = [i for i in range(n) if len(domains[i]) == 1]
    mutable = [i for i in range(n) if len(domains[i]) > 1]
    if not mutable:
        raise ValueError("no mutable positions")
    rng_init, rng = random.Random(seed * 31 + 7), random.Random(seed)
    comps = list(components)
    if shuffle_components:
        flat = list(range(n))
        random.Random(seed + 101).shuffle(flat)
        comps = [(sorted(flat[k:k + 2]),
                  {u: [v for v in flat[k:k + 2] if v != u]
                   for u in flat[k:k + 2]}) for k in range(0, n, 2)]
    mut_comps = [c for c in comps if any(u in mutable for u in c[0])]

    def enforce(arr):
        for i in locked:
            arr[i] = domains[i][0]
        return arr

    def objective(res, sym):
        obj = res["delta"] + 0.5 * res["bp"] + 2.0 * res["viol"]
        obj += 1.0 if res["is_tie"] else max(0.0, -res["margin"])
        if sym:
            obj += float(res["is_tie"]) + max(0.0, 1.0 - res["margin"]) * 0.25
        return obj

    seq = enforce([domains[i][0] for i in range(n)])
    if pair_init and not shuffle_components:
        for comp, adj in comps:
            for pos, val in sample_component(comp, adj, rng_init,
                                             domains).items():
                seq[pos] = val
    else:
        for i in mutable:
            seq[i] = rng_init.choice(domains[i])
    enforce(seq)
    curr = eval_fn("".join(seq))
    best = curr
    sym = variant in ("Higgs", "combined") and higgs_symbreak
    curr_obj = objective(curr, sym)
    z = ((seed % 997) + 1.0) / 999.0
    if z in (0.25, 0.5, 0.75):
        z = 0.371
    mass = [1e9 if i in locked else 1.0 for i in range(n)]
    stagnant = 0
    lock_viol_seen = not curr["locks_first_ok"]

    for step in range(budget - 1):
        z = 4.0 * z * (1.0 - z)
        if z < 1e-6 or z > 1 - 1e-6:
            z = 0.317
        cand = seq[:]
        if variant == "baseline":
            pos = rng.choice(mutable)
            opts = [v for v in domains[pos] if v != cand[pos]]
            if opts:
                cand[pos] = rng.choice(opts)
            temp = 0.4
        elif variant == "chaos":
            burst = min(len(mutable), 1 + int(z * (3 if stagnant < 5 else 6)))
            for pos in rng.sample(mutable, burst):
                opts = [v for v in domains[pos] if v != cand[pos]]
                if opts:
                    cand[pos] = rng.choice(opts)
            temp = 0.15 + 1.5 * z
        elif variant in ("woven", "combined"):
            if variant == "combined":
                frust = set(curr["frustrated"])
                for i in mutable:
                    mass[i] = max(0.2, mass[i] * 0.5) if i in frust else \
                        min(6.0, mass[i] + 0.4)
                weights = [max(1.0 / mass[u] for u in c[0] if u in mutable)
                           for c in mut_comps]
                c0 = rng.choices(mut_comps, weights=weights, k=1)[0]
            else:
                c0 = rng.choice(mut_comps)
            chosen = [c0]
            adj_pos = {u + d for u in c0[0] for d in (-1, 1)
                       if 0 <= u + d < n}
            neigh = [c for c in mut_comps if c is not c0 and
                     any(u in adj_pos for u in c[0])]
            p_neigh = 0.65 if variant == "combined" else 0.55
            if neigh and (rng.random() < p_neigh or curr["is_tie"] or
                          stagnant >= 3):
                chosen.append(rng.choice(neigh))
            if variant == "combined" and (stagnant >= 4 or curr["is_tie"]):
                rest = [c for c in mut_comps if c not in chosen]
                if rest:
                    chosen += rng.sample(
                        rest, min(len(rest), 1 + int(z * 2)))
            for comp, adj in chosen:
                if shuffle_components:
                    for pos in comp:
                        if pos in mutable:
                            cand[pos] = rng.choice(domains[pos])
                else:
                    for pos, val in sample_component(comp, adj, rng,
                                                     domains).items():
                        cand[pos] = val
            temp = (0.1 + 0.8 * z) if (variant == "combined" and
                                       (stagnant >= 4 or curr["is_tie"])) \
                else max(0.05, 0.7 * 0.05 ** (step / max(1, budget - 1)))
        else:  # Higgs
            if higgs_mass:
                frust = set(curr["frustrated"])
                for i in mutable:
                    mass[i] = max(0.2, mass[i] * 0.55) if i in frust else \
                        min(6.0, mass[i] + 0.35)
                weights = [1.0 / mass[i] for i in mutable]
            else:
                weights = [1.0] * len(mutable)
            pos = rng.choices(mutable, weights=weights, k=1)[0]
            opts = [v for v in domains[pos] if v != cand[pos]]
            if opts:
                cand[pos] = rng.choice(opts)
            temp = max(0.05, 0.7 * 0.05 ** (step / max(1, budget - 1)))
        enforce(cand)
        cand_res = eval_fn("".join(cand))
        lock_viol_seen |= not cand_res["locks_first_ok"]
        cand_obj = objective(cand_res, sym)
        if cand_obj <= curr_obj or \
                rng.random() < math.exp(-(cand_obj - curr_obj) / temp):
            seq, curr, curr_obj = cand, cand_res, cand_obj
        if rank_key(cand_res) < rank_key(best):
            best, stagnant = cand_res, 0
        else:
            stagnant += 1
    return best, lock_viol_seen


def run_toy_suite(variants=VARIANTS, seeds=(20261218, 20261219, 20261220),
                  budget=45, **kw):
    summary = {}
    caches = {k: {} for k in TOY_BENCHMARKS}
    for v in variants:
        records, lock_seen = [], False
        for name, (db, mask) in TOY_BENCHMARKS.items():
            domains = [IUPAC_MAP[m] for m in mask]
            comps = build_components([db])
            cache = caches[name]

            def eval_fn(s, _db=db, _mask=mask, _c=cache):
                if s not in _c:
                    _c[s] = evaluate_toy(s, _db, _mask)
                return _c[s]

            for sd in seeds:
                best, lv = run_sampler(v, domains, comps, eval_fn,
                                       budget=budget, seed=sd, **kw)
                lock_seen |= lv
                records.append((name, sd, best))
        n = len(records)
        summary[v] = {
            "label": "TOY ONLY surrogate", "n_runs": n,
            "numeric_pass": sum(r["gate_audit"]["numeric_all_pass"]
                                for _, _, r in records),
            "full_pass": sum(r["gate_audit"]["full_exact_gate_pass"]
                             for _, _, r in records),
            "mean_cost": sum(r["cost"] for _, _, r in records) / n,
            "mean_delta": sum(r["delta"] for _, _, r in records) / n,
            "mean_margin": sum(r["margin"] for _, _, r in records) / n,
            "ties": sum(r["is_tie"] for _, _, r in records),
            "any_lock_viol": lock_seen, "submit": False,
            "records": [(t, s, {k: r[k] for k in
                                ("seq", "delta", "bp", "viol", "margin",
                                 "is_tie", "cost", "max_run")})
                        for t, s, r in records],
        }
    return summary
