#!/usr/bin/env python3
"""Toy ablation (surrogate) + closest Hard equal-eval exact-gate ablation.
Exact gate Turner1999 dangles=1 via home Evaluator; nothing submitted."""
import json, math, os, random, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/workspace/sandbox/eterna-round-20261217/laneC"))
from top2_combined import run_toy_suite, VARIANTS, build_components

EVAL_BUDGET = 4000  # equal evals per variant per target
CLOSEST = ["Tesla's Bag o' Tricks-", "Depth", "Basic Boosting",
           "Malcolm's 925th mod"]


def hard_job(args):
    f, variant = args
    from solve_laneC import LockCtx, Evaluator, mutate, PAIR
    audit = {a['id']: a for a in json.load(open(os.path.expanduser(
        "~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json")))}
    cand = dict(audit.get(f['id'], f))
    ctx = LockCtx(cand)
    ev = Evaluator(ctx)
    rng = random.Random(518500 + f['id'] % 10000)
    n = len(ctx.target)
    mutable = [i for i in range(n) if i not in ctx.locked]
    comps = [c for c in build_components([ctx.target])
             if any(u in mutable for u in c[0])]
    cur = ctx.enforce(f['seq'])
    curJ = ev.gate(cur)['cost']
    best, bestJ = cur, curJ
    evals = 1
    z = 0.371
    mass = [1.0] * n
    stagnant = 0
    while evals < EVAL_BUDGET:
        z = 4.0 * z * (1.0 - z)
        if z < 1e-6 or z > 1 - 1e-6:
            z = 0.317
        s = list(cur)
        if variant == 'baseline':
            cand_s = mutate(rng, cur, ctx, 1)
            temp = 0.3
        elif variant == 'chaos':
            burst = 1 + int(z * (3 if stagnant < 200 else 8))
            cand_s = mutate(rng, cur, ctx, burst)
            temp = 0.1 + 1.2 * z
        elif variant in ('woven', 'combined'):
            if variant == 'combined':
                g = ev.gate(cur)
                frust = set()
                from solve_laneC import pairs_of
                np_ = pairs_of(g['natural'])
                for i, j in ctx.p.items():
                    if np_.get(i) != j:
                        frust.update((i, j))
                for i in mutable:
                    mass[i] = max(0.2, mass[i] * 0.7) if i in frust else \
                        min(6.0, mass[i] + 0.1)
                w = [max(1.0 / mass[u] for u in c[0] if u in mutable)
                     for c in comps]
                c0 = rng.choices(comps, weights=w, k=1)[0]
            else:
                c0 = rng.choice(comps)
            chosen = [c0]
            if len(comps) > 1 and rng.random() < 0.5:
                chosen.append(rng.choice(comps))
            for comp, adj in chosen:
                for u in comp:
                    if u in ctx.locked:
                        continue
                    j = ctx.p.get(u)
                    if j is not None and u < j:
                        opts = ctx.allowed(u, j)
                        if opts:
                            a, b = rng.choice(opts)
                            s[u], s[j] = a, b
                    elif j is None:
                        s[u] = rng.choice("AUGC")
            cand_s = ctx.enforce("".join(s))
            temp = 0.3 if variant == 'woven' else (0.1 + 0.8 * z
                                                   if stagnant >= 200 else 0.3)
        else:  # Higgs mass-weighted single mutation
            from solve_laneC import pairs_of
            g = ev.gate(cur)
            np_ = pairs_of(g['natural'])
            frust = set()
            for i, j in ctx.p.items():
                if np_.get(i) != j:
                    frust.update((i, j))
            for i in mutable:
                mass[i] = max(0.2, mass[i] * 0.7) if i in frust else \
                    min(6.0, mass[i] + 0.1)
            pos = rng.choices(mutable,
                              weights=[1.0 / mass[i] for i in mutable], k=1)[0]
            j = ctx.p.get(pos)
            if j is not None:
                opts = ctx.allowed(min(pos, j), max(pos, j))
                if opts:
                    a, b = rng.choice(opts)
                    s[min(pos, j)], s[max(pos, j)] = a, b
            else:
                s[pos] = rng.choice([b for b in "AUGC" if b != s[pos]])
            cand_s = ctx.enforce("".join(s))
            temp = 0.3
        j_cost = ev.gate(cand_s)['cost']
        evals += 1
        if j_cost <= curJ or rng.random() < math.exp(-(j_cost - curJ) / temp):
            cur, curJ = cand_s, j_cost
        if j_cost < bestJ:
            best, bestJ, stagnant = cand_s, j_cost, 0
        else:
            stagnant += 1
    g = ev.gate(best, want_margin=True)
    exact = bool(g.get('unique_exact'))
    return dict(id=f['id'], title=f['title'], variant=variant, len=n,
                floor_cost=f['cost'], seq=best, cost=g['cost'],
                delta=g['delta'], bp=g['bp_mismatch'],
                extra=g['extra_pairs'], viol=g['violations'],
                lock_viol=g['lock_violations'], margin=g.get('margin'),
                unique_exact=exact, evals=evals,
                beat_floor=g['cost'] < f['cost'], submit=False)


if __name__ == "__main__":
    toy = run_toy_suite(budget=45)
    for v in VARIANTS:
        d = toy[v]
        print(f"TOY {v:8s} num_pass={d['numeric_pass']}/{d['n_runs']} "
              f"full={d['full_pass']} cost={d['mean_cost']:.4f} "
              f"delta={d['mean_delta']:.4f} ties={d['ties']} "
              f"margin={d['mean_margin']:.4f} lockviol={d['any_lock_viol']}")
    floors = json.load(open(os.path.expanduser(
        "~/workspace/sandbox/eterna-cycle-20261218-0514/results.json")))
    targets = [f for f in floors if f['title'] in CLOSEST]
    jobs = [(f, v) for f in targets for v in VARIANTS]
    with Pool(10) as p:
        res = p.map(hard_job, jobs)
    for r in res:
        print(f"HARD {r['title'][:20]:20s} {r['variant']:8s} "
              f"floor={r['floor_cost']} cost={r['cost']} delta={r['delta']} "
              f"bp={r['bp']} margin={r['margin']} exact={r['unique_exact']} "
              f"beat={r['beat_floor']}")
    out = {"toy": {v: {k: d[k] for k in d if k != 'records'}
                   for v, d in toy.items()},
           "toy_records": {v: toy[v]['records'] for v in VARIANTS},
           "hard_eval_budget_per_variant_target": EVAL_BUDGET,
           "hard": res, "submit": False}
    json.dump(out, open(os.path.join(os.path.dirname(
        os.path.abspath(__file__)), "results.json"), "w"), indent=1)
    print("saved results.json")
