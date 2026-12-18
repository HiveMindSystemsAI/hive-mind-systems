#!/usr/bin/env python3
"""Hybrid GA seeded on the closest Hard floors, longer budget
(Ray Dec 18 2026, Grok outside-source lane: hybrid GA seeded
closest, longer; implement, test, publish, exact gate).

Why: outside-box found crossover GA beats single-trajectory anneal
6/6 on fresh short targets, but closest floors tied at 15s and
shorts were not easier. Next lever named there: GA population
seeded floor + neutral variants on the closest, minutes-long
budget. This lane is that, made hybrid (memetic):

- SEEDED population: floor seq + neutral/near-neutral floor
  variants (cost <= floor + 0.5, diverse) + fresh pair-valid
  constructions at varied GC bias + floor x fresh crosses.
- Pair-block crossover (target pairs inherited whole, never
  broken), tournament selection, elitism.
- MEMETIC polish: every generation the best child gets a short
  frustrated-biased hill-climb (pair flips + unpaired rewrites);
  polished result re-enters the population (Lamarckian).
- RIVAL-HOT mutation: periodically the elite's best non-target
  rival structure is computed (exact Turner1999 subopt); mutation
  is biased to positions where rival and target disagree.
- DIVERSITY: duplicate children are re-mutated harder; on
  stagnation, chaos immigrants (fresh + hard floor mutants)
  replace the worst slice; mutation rate grows with stagnation.
- Longer budget: 60s per variant/target in the experiment
  (4x the outside-box 15s), equal across variants.

Exact gate unchanged: Turner1999 dangles=1, delta0 bp0 extra0
viol0 lock0 margin>0 (real rival) run<N, ties never pass,
candidate-only submit=False. Any unique_exact claim is
re-verified with a fresh evaluator before it is reported.

Falsifiers (stated before running, README):
F1 hybrid beats no floor at equal longer budget -> probation/
   retire as Hard lane, keep as infrastructure.
F2 hybrid cost >= plain crossover GA cost on every target ->
   hybrid extras (seeding/polish/rival-hot) not worth it.
F3 a reported unique_exact that fails fresh re-verification ->
   claim discarded, gate bug hunt before any submit.
"""
import json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
for _cand in ('..', os.path.join('..', 'combined-v2-20261218'),
              os.path.join('..', 'combined-v2'), '.'):
    _p = os.path.normpath(os.path.join(HERE, _cand))
    if os.path.exists(os.path.join(_p, 'combined_v2.py')):
        sys.path.insert(0, _p)
        break
import combined_v2 as cv

PAIR = cv.PAIR


def seed_seq(ctx, rng, gc_bias=0.7):
    """Pair-valid random construction respecting locks/GC cap."""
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


def mutate(ctx, rng, seq, k=1, hot=None):
    """k moves: pair flip (hot-biased if hot positions given) or
    unpaired rewrite. Locks never touched (enforce + allowed)."""
    s = list(seq)
    hot_pairs = [(i, ctx.p[i]) for i in (hot or [])
                 if i in ctx.p and i < ctx.p[i]]
    for _ in range(k):
        r = rng.random()
        if hot_pairs and r < 0.5:
            i, j = rng.choice(hot_pairs)
            opts = [o for o in ctx.allowed(i, j)
                    if o != (s[i], s[j])]
            if opts:
                s[i], s[j] = rng.choice(opts)
        elif ctx.pairs and r < 0.85:
            i, j = rng.choice(ctx.pairs)
            opts = [o for o in ctx.allowed(i, j)
                    if o != (s[i], s[j])]
            if opts:
                s[i], s[j] = rng.choice(opts)
        elif ctx.unpaired:
            s[rng.choice(ctx.unpaired)] = rng.choice('ACGU')
    return ctx.enforce(''.join(s))


def crossover(ctx, rng, a, b):
    """Pair-block crossover: each target pair whole from one
    parent, unpaired per-position."""
    s = list(a)
    for i, j in ctx.pairs:
        src = a if rng.random() < 0.5 else b
        s[i], s[j] = src[i], src[j]
    for i in ctx.unpaired:
        s[i] = a[i] if rng.random() < 0.5 else b[i]
    return ctx.enforce(''.join(s))


def neutral_variants(ctx, ev, floor_seq, floor_cost, rng, want,
                     deadline):
    """Diverse floor mutants with cost <= floor + 0.5 (neutral
    network around the floor basin). Returns (seqs, evals)."""
    out, seen, evals, tries = [], {floor_seq}, 0, 0
    while len(out) < want and tries < want * 60 \
            and time.time() < deadline:
        tries += 1
        k = rng.choices([1, 2, 3, 4], [0.4, 0.3, 0.2, 0.1])[0]
        cand = mutate(ctx, rng, floor_seq, k=k)
        if cand in seen:
            continue
        seen.add(cand)
        g = ev.evaluate(cand); evals += 1
        if g['viol'] == 0 and g['cost'] <= floor_cost + 0.5:
            out.append(cand)
    return out, evals


def polish(ctx, ev, rng, seq, steps, deadline):
    """Memetic hill-climb: frustrated-biased single moves,
    accept only rank improvements (small sideways allowed).
    Returns (best_seq, best_g, evals)."""
    cur = seq
    cg = ev.evaluate(cur); evals = 1
    best, bestg = cur, cg
    for _ in range(steps):
        if time.time() >= deadline:
            break
        cand = mutate(ctx, rng, cur, k=1, hot=cg['frustrated'])
        if cand == cur:
            continue
        g = ev.evaluate(cand); evals += 1
        if g['viol'] > 0:
            continue
        if cv.rank_key(g) <= cv.rank_key(cg):
            cur, cg = cand, g
            if cv.rank_key(g) < cv.rank_key(bestg):
                best, bestg = cand, g
    return best, bestg, evals


def rival_hot(ctx, ev, seq):
    """Positions where elite's best non-target rival disagrees
    with the target. Returns (hot_positions, margin)."""
    g = ev.evaluate(seq, want_rival=True)
    hot = []
    rival = g.get('rival')
    if rival:
        rp = cv.pairs_of(rival)
        for i, j in ctx.pairs:
            if rp.get(i) != j:
                hot += [i, j]
        for i, j in rp.items():
            if i < j and ctx.p.get(i) != j:
                hot += [i, j]
    return sorted(set(hot)), g.get('margin')


def _finish(target, variant, ctx, ev, best, evals, t0, extra=None):
    final = ev.evaluate(best, want_rival=True, want_ed=True)
    # F3: fresh-evaluator re-verification of any exact claim
    reverified = None
    if final.get('unique_exact'):
        fresh = cv.ExactEval(ctx)
        fg = fresh.evaluate(best, want_rival=True)
        reverified = bool(fg.get('unique_exact')
                          and fg['delta'] == 0.0 and fg['bp'] == 0
                          and fg['extra'] == 0 and fg['viol'] == 0
                          and fg['lock_viol'] == 0
                          and (fg.get('margin') or 0) > 0
                          and fg['max_run'] < len(best))
    r = dict(id=target['id'], title=target['title'],
             len=target['len'], variant=variant,
             floor_cost=target.get('floor_cost'),
             cost=final['cost'], delta=final['delta'],
             bp=final['bp'], extra=final['extra'],
             viol=final['viol'], lock_viol=final['lock_viol'],
             margin=final.get('margin'), ed=final.get('ed'),
             unique_exact=bool(final.get('unique_exact')),
             reverified=reverified, seq=best, evals=evals,
             seconds=round(time.time() - t0, 1), submit=False)
    if extra:
        r.update(extra)
    return r


def run_hybrid(target, budget_s=60.0, seed=20261218, pop_n=48):
    """Seeded memetic hybrid GA on a closest Hard target."""
    ctx = cv.RealCtx(target); ev = cv.ExactEval(ctx)
    rng = random.Random(seed + 31 + target['id'] % 100000)
    t0 = time.time(); deadline = t0 + budget_s; evals = 0
    floor = ctx.enforce(target['floor_seq'])
    fg = ev.evaluate(floor); evals += 1
    floor_cost = target.get('floor_cost', fg['cost'])

    # --- seeded population (<=15% of budget on seeding) ---
    seed_deadline = t0 + budget_s * 0.15
    neutrals, ne = neutral_variants(
        ctx, ev, floor, floor_cost, rng, want=pop_n // 3,
        deadline=seed_deadline)
    evals += ne
    starts = [floor] + neutrals
    while len(starts) < pop_n:
        fresh = seed_seq(ctx, rng, gc_bias=rng.choice(
            [0.3, 0.5, 0.7, 0.9]))
        if rng.random() < 0.4:  # floor x fresh cross
            fresh = crossover(ctx, rng, floor, fresh)
        starts.append(fresh)
    pop = []
    for s in starts:
        g = ev.evaluate(s); evals += 1
        if g['viol'] == 0:
            pop.append((cv.rank_key(g), s))
    uniq, useen = [], set()
    for rk, s in sorted(pop):
        if s not in useen:
            useen.add(s); uniq.append((rk, s))
    pop = uniq[:pop_n]
    if not pop:
        return _finish(target, 'hybrid_ga', ctx, ev, floor,
                       evals, t0, {'gens': 0, 'pop_empty': True})
    best = pop[0][1]
    best_rank = pop[0][0]
    gens = 0; stagnant = 0; immigrants = 0; polishes = 0
    hot, hot_margin = rival_hot(ctx, ev, best); evals += 1

    while time.time() < deadline:
        gens += 1
        mut_k = rng.choices([1, 2, 3, 5],
                            [0.6, 0.25, 0.1, 0.05])[0] \
            + (2 if stagnant >= 25 else 0)
        children = [pop[0][1], pop[1][1]] if len(pop) > 1 \
            else [pop[0][1]]
        seen = {s for _, s in pop}
        while len(children) < pop_n:
            def tourney():
                return min(rng.sample(pop, min(4, len(pop))))[1]
            a, b = tourney(), tourney()
            child = crossover(ctx, rng, a, b) \
                if rng.random() < 0.85 else a
            child = mutate(ctx, rng, child, k=mut_k, hot=hot)
            if child in seen:  # diversity: re-mutate duplicates
                child = mutate(ctx, rng, child, k=mut_k + 2,
                               hot=hot)
            seen.add(child)
            children.append(child)
        scored = []
        for s in children:
            if time.time() >= deadline:
                break
            g = ev.evaluate(s); evals += 1
            if g['viol'] > 0:
                continue
            if g.get('exact'):
                g = ev.evaluate(s, want_rival=True)
                if g.get('unique_exact'):
                    return _finish(target, 'hybrid_ga', ctx, ev,
                                   s, evals, t0, {'gens': gens})
            scored.append((cv.rank_key(g), s))
        if not scored:
            break
        scored.sort()
        # memetic polish of the generation's best child
        if time.time() < deadline:
            p_seq, p_g, p_e = polish(ctx, ev, rng, scored[0][1],
                                     steps=60, deadline=deadline)
            evals += p_e; polishes += 1
            if p_g.get('exact'):
                rg = ev.evaluate(p_seq, want_rival=True)
                if rg.get('unique_exact'):
                    return _finish(target, 'hybrid_ga', ctx, ev,
                                   p_seq, evals, t0,
                                   {'gens': gens})
            if p_g['viol'] == 0:
                scored.append((cv.rank_key(p_g), p_seq))
                scored.sort()
        # dedup, keep elites
        uniq, useen = [], set()
        for rk, s in scored:
            if s not in useen:
                useen.add(s); uniq.append((rk, s))
        pop = uniq[:pop_n]
        if pop[0][0] < best_rank:
            best, best_rank, stagnant = pop[0][1], pop[0][0], 0
            hot, hot_margin = rival_hot(ctx, ev, best)
            evals += 1
        else:
            stagnant += 1
            if stagnant % 12 == 0 and time.time() < deadline:
                hot, hot_margin = rival_hot(ctx, ev, pop[0][1])
                evals += 1
            if stagnant >= 25 and len(pop) > 8:
                # chaos immigrants replace worst quarter
                n_imm = max(4, pop_n // 4)
                imm = []
                for _ in range(n_imm):
                    if rng.random() < 0.5:
                        cand = mutate(ctx, rng, floor, k=6)
                    else:
                        cand = seed_seq(ctx, rng, gc_bias=
                                        rng.choice([0.3, 0.9]))
                    g = ev.evaluate(cand); evals += 1
                    if g['viol'] == 0:
                        imm.append((cv.rank_key(g), cand))
                pop = sorted(pop[:pop_n - n_imm] + imm)[:pop_n]
                immigrants += len(imm)
                stagnant = 0
    return _finish(target, 'hybrid_ga', ctx, ev, best, evals, t0,
                   {'gens': gens, 'polishes': polishes,
                    'immigrants': immigrants,
                    'neutral_seeds': len(neutrals),
                    'hot_margin': hot_margin})


def run_plain_ga(target, budget_s=60.0, seed=20261218, pop_n=40):
    """Plain crossover GA control (outside-box run_ga shape):
    floor + fresh starts, no neutral seeding/polish/rival-hot."""
    ctx = cv.RealCtx(target); ev = cv.ExactEval(ctx)
    rng = random.Random(seed + target['id'] % 100000)
    t0 = time.time(); deadline = t0 + budget_s; evals = 0
    starts = [ctx.enforce(target['floor_seq'])]
    while len(starts) < pop_n:
        starts.append(seed_seq(ctx, rng, gc_bias=rng.choice(
            [0.3, 0.5, 0.7, 0.9])))
    pop = []
    for s in starts:
        g = ev.evaluate(s); evals += 1
        if g['viol'] == 0:
            pop.append((cv.rank_key(g), s))
    pop = sorted(pop)[:pop_n]
    if not pop:
        return _finish(target, 'plain_ga', ctx, ev, starts[0],
                       evals, t0, {'gens': 0, 'pop_empty': True})
    best = pop[0][1]; gens = 0
    while time.time() < deadline and pop:
        gens += 1
        children = [pop[0][1], pop[1][1]] if len(pop) > 1 \
            else [pop[0][1]]
        while len(children) < pop_n:
            def tourney():
                return min(rng.sample(pop, min(4, len(pop))))[1]
            a, b = tourney(), tourney()
            child = crossover(ctx, rng, a, b) \
                if rng.random() < 0.8 else a
            child = mutate(ctx, rng, child,
                           k=rng.choices([1, 2, 3],
                                         [0.7, 0.2, 0.1])[0])
            children.append(child)
        scored = []
        for s in children:
            if time.time() >= deadline:
                break
            g = ev.evaluate(s); evals += 1
            if g['viol'] > 0:
                continue
            if g.get('exact'):
                g = ev.evaluate(s, want_rival=True)
                if g.get('unique_exact'):
                    return _finish(target, 'plain_ga', ctx, ev, s,
                                   evals, t0, {'gens': gens})
            scored.append((cv.rank_key(g), s))
        if scored:
            pop = sorted(scored)[:pop_n]
            best = pop[0][1]
    return _finish(target, 'plain_ga', ctx, ev, best, evals, t0,
                   {'gens': gens})


def load_targets(path=None):
    p = path or os.path.join(HERE, 'targets.json')
    if not os.path.exists(p):
        p = os.path.join(HERE, '..', 'combined-v2-20261218',
                         'targets.json')
    return json.load(open(p))
