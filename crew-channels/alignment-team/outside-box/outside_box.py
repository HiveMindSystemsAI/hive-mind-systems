#!/usr/bin/env python3
"""Outside-the-box Hard Eterna lanes (Ray Dec 18 2026: brainstorm,
think outside the box, real results).

Brainstorm ranked (full list in README):
1. SHORT-TARGET SWEEP - we only ever attack the 4 closest floors;
   96 other Hard labs exist, several 40-60nt. A short target never
   given serious budget may be easier than a stuck closest floor.
2. POPULATION CROSSOVER (GA) - every prior lane is single-trajectory
   anneal; crossover of pair-blocks between two good parents can
   combine a good stem from A with a good junction from B.
3. SUBOPT RIVAL TARGETING - objective = margin vs best rival
   structure directly; moves concentrated at positions where rival
   differs from target (attack the tie, not the cost scalar).
4. LONGER vs RESTARTS - is 4x budget on one run better than 4
   restarts? (tested on Tesla)
5. CP/SAT exact - no solver installed (ortools/z3 absent, checked);
   NOT run, listed pending free install, no claim.
6. ED objective - already tested combined-v2, weight 0. Not rerun.

Exact gate unchanged: Turner1999 dangles=1, delta0 bp0 extra0 viol0
lock0 margin>0 run<N, ties never pass, candidate-only submit=False.
Falsifiers pre-stated in README. Equal wall budget per variant/target.
"""
import json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'combined-v2-20261218'))
import combined_v2 as cv

PAIR = cv.PAIR
AUDIT = os.path.expanduser(
    '~/workspace/sandbox/eterna-round-20261217/laneC/audit_raw.json')
CLOSEST_IDS = {6503087, 6262199, 7080667, 6338461,
               7995534, 16568220, 6256231, 7223722}


def seed_seq(ctx, rng, gc_bias=0.7):
    """Pair-valid random construction respecting locks/constraints."""
    s = ['A'] * len(ctx.struct)
    gc_cap = ctx.cons.get('GC')
    gc_used = 0
    order = list(ctx.pairs); rng.shuffle(order)
    for i, j in order:
        opts = ctx.allowed(i, j)
        gc = [o for o in opts if o in (('G', 'C'), ('C', 'G'))]
        non_gc = [o for o in opts if o not in (('G', 'C'), ('C', 'G'))]
        if gc_cap is not None and gc_used >= gc_cap and non_gc:
            pick = rng.choice(non_gc)
        elif gc and rng.random() < gc_bias:
            pick = rng.choice(gc)
        else:
            pick = rng.choice(opts)
        if pick in (('G', 'C'), ('C', 'G')):
            gc_used += 1
        s[i], s[j] = pick
    for i in ctx.unpaired:
        s[i] = rng.choice('AAAU')
    return ctx.enforce(''.join(s))


def short_targets(max_len=61, limit=6):
    audit = json.load(open(AUDIT))
    cands = [t for t in audit if t['len'] <= max_len
             and t['id'] not in CLOSEST_IDS]
    cands.sort(key=lambda t: t['len'])
    return cands[:limit]


def mutate(ctx, rng, seq, k=1):
    s = list(seq)
    for _ in range(k):
        if ctx.pairs and rng.random() < 0.8:
            i, j = rng.choice(ctx.pairs)
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if opts:
                s[i], s[j] = rng.choice(opts)
        elif ctx.unpaired:
            s[rng.choice(ctx.unpaired)] = rng.choice('ACGU')
    return ctx.enforce(''.join(s))


def crossover(ctx, rng, a, b):
    """Pair-block crossover: each target pair inherited whole from
    one parent (pairs never broken), unpaired per-position."""
    s = list(a)
    for i, j in ctx.pairs:
        src = a if rng.random() < 0.5 else b
        s[i], s[j] = src[i], src[j]
    for i in ctx.unpaired:
        s[i] = a[i] if rng.random() < 0.5 else b[i]
    return ctx.enforce(''.join(s))


def _finish(target, variant, ctx, ev, best, evals, t0, extra=None):
    final = ev.evaluate(best, want_rival=True, want_ed=True)
    r = dict(id=target['id'], title=target['title'], len=target['len'],
             variant=variant, floor_cost=target.get('floor_cost'),
             cost=final['cost'], delta=final['delta'], bp=final['bp'],
             extra=final['extra'], viol=final['viol'],
             lock_viol=final['lock_viol'], margin=final.get('margin'),
             ed=final.get('ed'),
             unique_exact=bool(final.get('unique_exact')),
             seq=best, evals=evals,
             seconds=round(time.time() - t0, 1), submit=False)
    if extra:
        r.update(extra)
    return r


def run_ga(target, budget_s=15.0, seed=20261218, pop_n=40):
    """Population crossover GA, fresh pair-valid starts."""
    ctx = cv.RealCtx(target); ev = cv.ExactEval(ctx)
    rng = random.Random(seed + target['id'] % 100000)
    t0 = time.time(); evals = 0
    starts = []
    if target.get('floor_seq'):
        starts.append(ctx.enforce(target['floor_seq']))
    while len(starts) < pop_n:
        starts.append(seed_seq(ctx, rng,
                               gc_bias=rng.choice([0.3, 0.5, 0.7, 0.9])))
    pop = []
    for s in starts:
        g = ev.evaluate(s); evals += 1
        if g['viol'] == 0:
            pop.append((cv.rank_key(g), s))
    pop.sort(); pop = pop[:pop_n]
    if not pop:  # all starts violate constraints; report seed honestly
        return _finish(target, 'crossover_ga', ctx, ev, starts[0],
                       evals, t0, {'gens': 0, 'pop_empty': True})
    best = pop[0][1]; gens = 0
    while time.time() - t0 < budget_s and pop:
        gens += 1
        children = [pop[0][1], pop[1][1]] if len(pop) > 1 else [pop[0][1]]
        while len(children) < pop_n:
            def tourney():
                return min(rng.sample(pop, min(4, len(pop))))[1]
            a, b = tourney(), tourney()
            child = crossover(ctx, rng, a, b) if rng.random() < 0.8 else a
            child = mutate(ctx, rng, child,
                           k=rng.choices([1, 2, 3], [0.7, 0.2, 0.1])[0])
            children.append(child)
        scored = []
        for s in children:
            if time.time() - t0 >= budget_s:
                break
            g = ev.evaluate(s); evals += 1
            if g['viol'] > 0:
                continue
            if g.get('exact'):
                g = ev.evaluate(s, want_rival=True)
                if g.get('unique_exact'):
                    return _finish(target, 'crossover_ga', ctx, ev, s,
                                   evals, t0, {'gens': gens})
            scored.append((cv.rank_key(g), s))
        if scored:
            pop = sorted(scored)[:pop_n]
            best = pop[0][1]
    return _finish(target, 'crossover_ga', ctx, ev, best, evals, t0,
                   {'gens': gens})


def run_rival(target, budget_s=15.0, seed=20261218):
    """Subopt rival targeting: objective penalizes rival margin
    directly; moves at rival-vs-target differing positions."""
    ctx = cv.RealCtx(target); ev = cv.ExactEval(ctx)
    rng = random.Random(seed + 7 + target['id'] % 100000)
    t0 = time.time(); evals = 0
    cur = ctx.enforce(target['floor_seq']) if target.get('floor_seq') \
        else seed_seq(ctx, rng)
    cg = ev.evaluate(cur, want_rival=True); evals += 1
    best, bestg = cur, cg
    stagnant = 0

    def objective(g):
        margin = g.get('margin')
        pen = 0.0
        if margin is not None:
            pen = max(0.0, 0.5 - margin) * 2.0  # attack tie/near-tie
        return g['cost'] + pen

    cur_obj = objective(cg)
    while time.time() - t0 < budget_s:
        frac = (time.time() - t0) / budget_s
        rival = cg.get('rival')
        hot = []
        if rival:
            rp = cv.pairs_of(rival)
            for i, j in ctx.pairs:
                if rp.get(i) != j:
                    hot += [i, j]
            for i, j in rp.items():
                if i < j and ctx.p.get(i) != j:
                    hot += [i, j]
        s = list(cur)
        if hot and rng.random() < 0.75:
            i = rng.choice(hot)
            if i in ctx.p:
                j = ctx.p[i]
                opts = [o for o in ctx.allowed(i, j)
                        if o != (s[i], s[j])]
                if opts:
                    s[i], s[j] = rng.choice(opts)
            elif i not in ctx.locked:
                s[i] = rng.choice('ACGU')
        else:
            s = list(mutate(ctx, rng, cur,
                            k=2 if stagnant > 200 else 1))
        cand = ctx.enforce(''.join(s))
        if cand == cur:
            continue
        # rival margin every eval is the point of this lane
        g = ev.evaluate(cand, want_rival=True); evals += 1
        if g['viol'] > 0:
            continue
        if g.get('unique_exact'):
            return _finish(target, 'rival_target', ctx, ev, cand,
                           evals, t0)
        o = objective(g)
        temp = max(0.03, 0.4 * (0.05 ** frac))
        if o <= cur_obj or rng.random() < math.exp(
                -(o - cur_obj) / temp):
            cur, cg, cur_obj = cand, g, o
        if cv.rank_key(g) < cv.rank_key(bestg):
            best, bestg, stagnant = cand, g, 0
        else:
            stagnant += 1
            if stagnant > 600:  # restart from best, fresh kick
                cur = mutate(ctx, rng, best, k=4)
                cg = ev.evaluate(cur, want_rival=True); evals += 1
                cur_obj = objective(cg); stagnant = 0
    return _finish(target, 'rival_target', ctx, ev, best, evals, t0)


def run_baseline_fresh(target, budget_s=15.0, seed=20261218):
    """Matched baseline: combined_v2 baseline anneal. For short
    targets with no floor, seed is pair-valid construction and its
    cost is the reference floor."""
    t = dict(target)
    if not t.get('floor_seq'):
        ctx = cv.RealCtx(t); ev = cv.ExactEval(ctx)
        rng = random.Random(seed + t['id'] % 100000)
        # best of 40 constructions = same starts GA sees (fair)
        cands = [seed_seq(ctx, rng, gc_bias=rng.choice(
            [0.3, 0.5, 0.7, 0.9])) for _ in range(40)]
        scored = [(ev.evaluate(s)['cost'], s) for s in cands
                  if ev.evaluate(s)['viol'] == 0]
        scored.sort()
        t['floor_cost'], t['floor_seq'] = scored[0]
    r = cv.run_variant(t, 'baseline', budget_s=budget_s, seed=seed)
    r['len'] = target['len']
    return r
