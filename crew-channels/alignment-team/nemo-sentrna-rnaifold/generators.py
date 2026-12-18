#!/usr/bin/env python3
"""NEMO / SentRNA / RNAiFold-style candidate generators on closest
Hard targets, exact Turner1999 gate (Ray Dec 18 2026).

UPSTREAM AUDIT (checked Dec 18 2026, see README):
- RNAiFold 3.2: GPL-3.0, github.com/clotelab/RNAiFold, cloned.
  Build needs OR-Tools 7.3 (not installed; old C++ API) -> not built.
  It does support -EnergyModel 1999 -dangles 1 natively.
- SentRNA: github.com/jadeshi/SentRNA, 1.86 GB repo, old
  TensorFlow, ViennaRNA 1.8.5 binaries, NO license detected via
  GitHub API -> not cloned/run, no code copied.
- NEMO (Portela 2018): no public code repository found via web /
  GitHub search -> nothing to clone.

So this module is a CLEAN-ROOM reimplementation of the three
published algorithms (no upstream code copied), tested as
candidate generators under our exact gate:
- nemo_style: Nested Monte Carlo, 5'->3' unit fill, player-rule
  rollout prior (GC-strong pairs, A-rich unpaired), level-1 nested
  choice by best-of-k rollouts, then frustrated local polish.
- sentrna_style: one-shot prior sampling (human-strategy prior
  weights, no neural net) + adaptive-walk refinement with the
  published move families (good/bad/missing pairs, G/U boost).
- rnaifold_style: constraint domains per pair + Large Neighborhood
  Search destroy-and-repair (beam over destroyed pair domains,
  no-good cuts for tested sequences), exact-eval scored.

Exact gate unchanged: Turner1999 dangles=1, delta0 bp0 extra0
viol0 lock0 margin>0 run<N, ties never pass, candidate-only
submit=False. Floors are costs, lower better; beat iff cost<floor.
Fresh-start generators (no floor seed) vs floor-seeded baseline
anneal at equal budget -- that asymmetry is the point: do outside
generators find a different basin?
"""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
for _cand in ('..', os.path.join('..', 'combined-v2-20261218')):
    _p = os.path.normpath(os.path.join(HERE, _cand))
    if os.path.exists(os.path.join(_p, 'combined_v2.py')):
        sys.path.insert(0, _p); break
import combined_v2 as cv

PAIR_W = {('G', 'C'): 0.42, ('C', 'G'): 0.30, ('A', 'U'): 0.12,
          ('U', 'A'): 0.08, ('G', 'U'): 0.04, ('U', 'G'): 0.04}
UNP_W = {'A': 0.55, 'U': 0.20, 'G': 0.15, 'C': 0.10}


def _wchoice(rng, opts, weights):
    tot = sum(weights.get(o, 0.01) for o in opts)
    r = rng.random() * tot
    for o in opts:
        r -= weights.get(o, 0.01)
        if r <= 0:
            return o
    return opts[-1]


def construct(ctx, rng, partial=None):
    """Prior construction respecting locks + GC cap. partial:
    dict pos->base already fixed (kept)."""
    s = ['A'] * len(ctx.struct)
    fixed = dict(partial or {})
    for i, b in fixed.items():
        s[i] = b
    gc_cap = ctx.cons.get('GC')
    gc_used = sum(1 for i, j in ctx.pairs
                  if i in fixed and j in fixed
                  and (s[i], s[j]) in (('G', 'C'), ('C', 'G')))
    pairs = list(ctx.pairs); rng.shuffle(pairs)
    for i, j in pairs:
        if i in fixed and j in fixed:
            continue
        opts = ctx.allowed(i, j)
        if i in fixed:
            opts = [o for o in opts if o[0] == s[i]] or opts
        if j in fixed:
            opts = [o for o in opts if o[1] == s[j]] or opts
        if gc_cap is not None and gc_used >= gc_cap:
            non = [o for o in opts if o not in (('G', 'C'), ('C', 'G'))]
            if non:
                opts = non
        pick = _wchoice(rng, opts, PAIR_W)
        if pick in (('G', 'C'), ('C', 'G')):
            gc_used += 1
        s[i], s[j] = pick
    for i in ctx.unpaired:
        if i not in fixed:
            s[i] = _wchoice(rng, list('ACGU'), UNP_W)
    return ctx.enforce(''.join(s))


def polish(ctx, ev, rng, seq, deadline, evals):
    """Frustrated-biased hill climb; returns (seq, grade, evals)."""
    best, bg = seq, ev.evaluate(seq); evals += 1
    cur, cg = best, bg
    while time.time() < deadline:
        s = list(cur)
        frust = cg['frustrated']
        hot = [(i, ctx.p[i]) for i in frust
               if i in ctx.p and i < ctx.p[i]]
        r = rng.random()
        if hot and r < 0.6:
            i, j = rng.choice(hot)
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if opts:
                s[i], s[j] = rng.choice(opts)
        elif ctx.pairs and r < 0.85:
            i, j = rng.choice(ctx.pairs)
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if opts:
                s[i], s[j] = rng.choice(opts)
        elif ctx.unpaired:
            s[rng.choice(ctx.unpaired)] = rng.choice('ACGU')
        cand = ctx.enforce(''.join(s))
        g = ev.evaluate(cand); evals += 1
        if cv.rank_key(g) <= cv.rank_key(cg):
            cur, cg = cand, g
        if cv.rank_key(g) < cv.rank_key(bg):
            best, bg = cand, g
            if bg.get('exact'):
                bg = ev.evaluate(best, want_rival=True)
                if bg.get('unique_exact'):
                    break
    return best, bg, evals


def nemo_style(ctx, ev, rng, deadline):
    """Nested MC: units in 5' order; each unit chosen by best of
    k rollouts completing the rest; repeat restarts till deadline,
    polish the best. Level-1 nesting (level-2 too slow in Python
    at these lengths -- stated, not hidden)."""
    units = sorted(ctx.pairs) + [(i, i) for i in ctx.unpaired]
    units.sort()
    best, bg, evals = None, None, 0
    while time.time() < deadline:
        fixed = {}
        for (i, j) in units:
            if time.time() >= deadline:
                break
            if i == j:
                cands = [('A',), ('U',), ('G',), ('C',)]
            else:
                cands = ctx.allowed(i, j)
            scored = []
            for c in cands:
                trial = dict(fixed)
                trial[i] = c[0]
                if j != i:
                    trial[j] = c[1]
                vals = []
                for _ in range(3):
                    seq = construct(ctx, rng, trial)
                    vals.append(ev.evaluate(seq)['cost']); evals += 1
                scored.append((min(vals), c))
            scored.sort(key=lambda x: x[0])
            # nested MC keeps best; small epsilon exploration
            pick = scored[0][1] if rng.random() < 0.85 else \
                rng.choice(scored[:2])[1]
            fixed[i] = pick[0]
            if j != i:
                fixed[j] = pick[1]
        seq = construct(ctx, rng, fixed)
        g = ev.evaluate(seq); evals += 1
        if bg is None or cv.rank_key(g) < cv.rank_key(bg):
            best, bg = seq, g
    if best is not None and time.time() < deadline + 2:
        best, bg, evals = polish(ctx, ev, rng, best,
                                 min(deadline + 2, time.time() + 2),
                                 evals)
    return best, bg, evals


def sentrna_style(ctx, ev, rng, deadline):
    """One-shot prior samples + adaptive walk (good/bad/missing/
    boost moves) from the best samples."""
    best, bg, evals = None, None, 0
    pool = []
    sample_deadline = time.time() + max(1.0, (deadline - time.time()) * 0.3)
    while time.time() < sample_deadline:
        seq = construct(ctx, rng)
        g = ev.evaluate(seq); evals += 1
        pool.append((cv.rank_key(g), seq))
        if bg is None or cv.rank_key(g) < cv.rank_key(bg):
            best, bg = seq, g
    pool.sort(key=lambda x: x[0])
    for _, start in pool[:5]:
        if time.time() >= deadline:
            break
        cur, cg = start, ev.evaluate(start)
        while time.time() < deadline:
            s = list(cur)
            npairs = cv.pairs_of(cg['natural'])
            move = rng.choice(['good', 'bad', 'missing', 'boost'])
            if move == 'missing':
                miss = [(i, j) for i, j in ctx.pairs
                        if npairs.get(i) != j]
                if miss:
                    i, j = rng.choice(miss)
                    s[i], s[j] = _wchoice(rng, ctx.allowed(i, j), PAIR_W)
            elif move == 'bad':
                extra = [(i, j) for i, j in npairs.items()
                         if i < j and ctx.p.get(i) != j]
                if extra:
                    i, j = rng.choice(extra)
                    if j not in ctx.locked:
                        s[j] = rng.choice([b for b in 'ACGU'
                                           if (s[i], b) not in cv.PAIR]
                                          or ['A'])
            elif move == 'boost' and ctx.unpaired:
                s[rng.choice(ctx.unpaired)] = rng.choice('GGU')
            elif ctx.pairs:
                i, j = rng.choice(ctx.pairs)
                s[i], s[j] = _wchoice(rng, ctx.allowed(i, j), PAIR_W)
            cand = ctx.enforce(''.join(s))
            g = ev.evaluate(cand); evals += 1
            if cv.rank_key(g) <= cv.rank_key(cg):
                cur, cg = cand, g
            if cv.rank_key(g) < cv.rank_key(bg):
                best, bg = cand, g
            if rng.random() < 0.02:
                break  # next trajectory
    return best, bg, evals


def rnaifold_style(ctx, ev, rng, deadline):
    """CP domains + LNS: start prior construction; repeatedly
    destroy a neighborhood (stem segment or random pair subset),
    repair by beam over pair domains scored by exact eval of
    completions; no-good cuts skip tested sequences."""
    nogood = set()
    best = construct(ctx, rng)
    bg = ev.evaluate(best); evals = 1
    cur, cg = best, bg
    while time.time() < deadline:
        k = rng.randint(3, max(4, len(ctx.pairs) // 3))
        if ctx.pairs and rng.random() < 0.5:
            start = rng.randrange(len(ctx.pairs))
            neigh = [ctx.pairs[(start + t) % len(ctx.pairs)]
                     for t in range(min(k, len(ctx.pairs)))]
        else:
            neigh = rng.sample(ctx.pairs, min(k, len(ctx.pairs)))
        fixed = {i: cur[i] for i in range(len(cur))
                 if all(i not in pr for pr in neigh)}
        # beam repair
        beam = [(0.0, dict(fixed))]
        for (i, j) in neigh:
            nxt = []
            for _, part in beam:
                for o in ctx.allowed(i, j):
                    trial = dict(part); trial[i], trial[j] = o
                    seq = construct(ctx, rng, trial)
                    if seq in nogood:
                        continue
                    nogood.add(seq)
                    g = ev.evaluate(seq); evals += 1
                    nxt.append((g['cost'], trial, seq, g))
                    if cv.rank_key(g) < cv.rank_key(bg):
                        best, bg = seq, g
            if not nxt:
                break
            nxt.sort(key=lambda x: x[0])
            beam = [(c, t) for c, t, _, _ in nxt[:4]]
            if time.time() >= deadline:
                break
        if beam:
            seq = construct(ctx, rng, beam[0][1])
            g = ev.evaluate(seq); evals += 1
            if cv.rank_key(g) <= cv.rank_key(cg) or rng.random() < 0.1:
                cur, cg = seq, g
        if bg.get('exact'):
            bg = ev.evaluate(best, want_rival=True)
            if bg.get('unique_exact'):
                break
    return best, bg, evals


GENERATORS = {'nemo_style': nemo_style,
              'sentrna_style': sentrna_style,
              'rnaifold_style': rnaifold_style}


def run_generator(target, name, budget_s=15.0, seed=20261218):
    ctx = cv.RealCtx(target); ev = cv.ExactEval(ctx)
    rng = random.Random(seed + sum(map(ord, name)))
    t0 = time.time()
    best, bg, evals = GENERATORS[name](ctx, ev, rng, t0 + budget_s)
    final = ev.evaluate(best, want_rival=True, want_ed=True)
    return dict(id=target['id'], title=target['title'], variant=name,
                floor_cost=target['floor_cost'], cost=final['cost'],
                delta=final['delta'], bp=final['bp'],
                extra=final['extra'], viol=final['viol'],
                lock_viol=final['lock_viol'],
                margin=final.get('margin'), ed=final.get('ed'),
                unique_exact=bool(final.get('unique_exact')),
                seq=best, evals=evals,
                seconds=round(time.time() - t0, 1), submit=False)
