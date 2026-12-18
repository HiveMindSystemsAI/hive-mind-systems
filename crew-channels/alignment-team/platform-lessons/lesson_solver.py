#!/usr/bin/env python3
"""Eterna platform lessons -> solver moves (Ray, 2026-12-18).

Plain English lessons implemented (see LESSONS.md for sources):
1. Loop boosting (Brourd / boosting tutorials / switch small-loop
   lessons 1l-1n): G/A-rich small loops, strong closing pair,
   1-1 / 2-2 / 1-3 internal-loop GA-style motifs.
2. Ribosome soft constraints (Astromon soft-constraint booster;
   OpenRibosome strategies): do not force everything GC; break
   homopolymer stretches; soft penalties, hard gate unchanged.
3. Switch balance (switch tutorials/guides): a rival structure is
   a second state. Strengthen target-exclusive pairs, soften
   rival-exclusive pairs, leave shared pairs alone -- balance the
   two states instead of only lowering target energy.
4. Domain copy/delete/replace + combine rounds (ribosome forum
   guides): transplant a stem/loop domain segment from a pool
   member into the current candidate.
5. Lab guides: avoid all-GC "Christmas trees", watch ensemble /
   dot-plot style rival probability via subopt rivals (diagnostic).

Gate unchanged: Turner1999 dangles=1, delta0 bp0 extra0 viol0
lock0 margin>0 run<N, ties fail, candidate-only submit=False.
Floors are costs, lower better, strict beat only.

Falsifiers (stated before running):
F1 lesson lane beats no floor and beats baseline on no closest
   target at equal budget -> retire as Hard lane, keep lessons doc.
F2 lesson_noswitch >= lesson everywhere -> switch-balance moves
   added nothing here.
"""
import math, os, random, sys, time
for _cand in ('counterexample-beam-20261218', 'counterexample-beam'):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', _cand))
from counterexample_beam import Ctx, ExactEval, pairs_of, ptype, rank_key, beats_floor, BASES, PAIR

VARIANTS = ('baseline', 'lesson', 'lesson_noswitch')


def loop_map(ctx):
    """Classify unpaired positions and closing pairs by loop type."""
    p, n = ctx.p, len(ctx.struct)
    kinds = {}
    # children of each pair
    for i, j in ctx.pairs:
        # direct children: pairs inside with no other pair between
        direct = []
        k = i + 1
        while k < j:
            if k in p and p[k] < j:
                direct.append((k, p[k])); k = p[k] + 1
            else:
                k += 1
        unpaired_inner = [k for k in range(i + 1, j) if k not in p]
        if not direct:
            kind = 'hairpin'
        elif len(direct) == 1:
            a, b = direct[0]
            left, right = a - i - 1, j - b - 1
            kind = ('stack' if left == 0 and right == 0 else
                    'bulge' if left == 0 or right == 0 else
                    f'internal{left}-{right}')
        else:
            kind = 'multiloop'
        for k in unpaired_inner:
            # only assign if this is the innermost enclosing pair
            enclosing = [a for a, b in ctx.pairs if a < k < b]
            if enclosing and max(enclosing) == i:
                kinds[k] = (kind, (i, j))
    for k in range(n):
        if k not in p and k not in kinds:
            kinds[k] = ('external', None)
    return kinds


def soft_score(g, seq):
    """Ribosome soft constraints: homopolymer + GC-extreme penalty.
    Soft only -- true ranking/gate use exact cost."""
    run_pen, cur = 0.0, 1
    for i in range(1, len(seq)):
        cur = cur + 1 if seq[i] == seq[i - 1] else 1
        if cur >= 4:
            run_pen += 0.15 * (cur - 3)
    gc = (seq.count('G') + seq.count('C')) / max(len(seq), 1)
    gc_pen = 0.5 * max(0.0, gc - 0.65) + 0.5 * max(0.0, 0.30 - gc)
    return g['cost'] + run_pen + gc_pen


def boost_candidates(ctx, seq, kinds, rng, limit=16):
    """Loop-boosting moves: G/A in small loops, closing-pair GC,
    GA motif in 1-1/2-2 internal loops."""
    out, seen = [], {seq}
    def add(s):
        s = ctx.enforce(''.join(s))
        if s not in seen:
            seen.add(s); out.append(s)
    small = [k for k, (kind, _) in kinds.items()
             if k not in ctx.locked and kind in
             ('hairpin', 'internal1-1', 'internal2-2', 'internal1-3',
              'internal3-1', 'internal2-1', 'internal1-2', 'bulge')]
    rng.shuffle(small)
    for k in small[:10]:
        for b in 'GA':
            if seq[k] != b:
                s = list(seq); s[k] = b; add(s)
        kind, closing = kinds[k]
        if closing and rng.random() < 0.7:
            i, j = closing
            for o in ctx.allowed(i, j):
                if ptype(*o) == 'GC' and o != (seq[i], seq[j]):
                    s = list(seq); s[i], s[j] = o
                    if seq[k] != 'G':
                        s[k] = 'G'
                    add(s)
    # multiloop unpaired: A/G rich (multiloop guide)
    multi = [k for k, (kind, _) in kinds.items()
             if kind == 'multiloop' and k not in ctx.locked]
    rng.shuffle(multi)
    for k in multi[:6]:
        for b in 'AG':
            if seq[k] != b:
                s = list(seq); s[k] = b; add(s)
    rng.shuffle(out)
    return out[:limit]


def switch_balance_candidates(ctx, seq, rival_structs, rng, limit=16):
    """Switch lesson: target-exclusive strengthen, rival-exclusive
    soften, shared pairs untouched."""
    out, seen = [], {seq}
    def add(s):
        s = ctx.enforce(''.join(s))
        if s not in seen:
            seen.add(s); out.append(s)
    target_pairs = set(ctx.pairs)
    for rs in rival_structs[:3]:
        rp = pairs_of(rs)
        rival_pairs = {(i, j) for i, j in rp.items() if i < j}
        exclusive_target = target_pairs - rival_pairs
        exclusive_rival = rival_pairs - target_pairs
        for i, j in exclusive_target:
            for o in ctx.allowed(i, j):
                if ptype(*o) == 'GC' and o != (seq[i], seq[j]):
                    s = list(seq); s[i], s[j] = o; add(s)
        for i, j in exclusive_rival:
            # soften: mutate a target-unpaired side away from pairing,
            # or flip overlapping target pair toward AU/GU
            for u in (i, j):
                if u in ctx.locked:
                    continue
                if u not in ctx.p:
                    for b in 'ACU':
                        if b != seq[u] and (b, seq[j if u == i else i]) not in PAIR:
                            s = list(seq); s[u] = b; add(s)
                else:
                    v = ctx.p[u]; a, b = min(u, v), max(u, v)
                    for o in ctx.allowed(a, b):
                        if ptype(*o) in ('AU', 'GU') and o != (seq[a], seq[b]):
                            s = list(seq); s[a], s[b] = o; add(s)
    rng.shuffle(out)
    return out[:limit]


def domain_transplant(ctx, seq, pool, rng):
    """Ribosome copy/replace: transplant one stem domain segment
    from a pool member."""
    if not pool or not ctx.pairs:
        return None
    donor = rng.choice(pool)
    if donor == seq:
        return None
    i, j = rng.choice(ctx.pairs)
    s = list(seq)
    for k in range(i, j + 1):
        if k not in ctx.locked:
            s[k] = donor[k]
    return ctx.enforce(''.join(s))


def random_move(ctx, seq, rng):
    s = list(seq)
    if ctx.pairs and (not ctx.unpaired or rng.random() < 0.75):
        i, j = rng.choice(ctx.pairs)
        opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
        if opts:
            s[i], s[j] = rng.choice(opts)
    elif ctx.unpaired:
        w = rng.choice(ctx.unpaired)
        s[w] = rng.choice([b for b in BASES if b != s[w]])
    return ctx.enforce(''.join(s))


def run_variant(target, variant, budget_s=12.0, seed=20261218):
    ctx = Ctx(target)
    ev = ExactEval(ctx)
    rng = random.Random(seed + hash(variant) % 1000)
    kinds = loop_map(ctx)
    floor = target['floor_seq']
    cur = floor
    cur_g = ev.evaluate(cur, want_rival=True)
    best_g = cur_g
    pool = [floor]
    evals = 1
    t0 = time.time()
    step = 0
    while time.time() - t0 < budget_s:
        step += 1
        frac = (time.time() - t0) / budget_s
        temp = max(0.03, 0.8 * (0.02 ** frac))
        if variant == 'baseline':
            cand = random_move(ctx, cur, rng)
        else:
            roll = rng.random()
            if roll < 0.35:
                cands = boost_candidates(ctx, cur, kinds, rng)
                cand = rng.choice(cands) if cands else random_move(ctx, cur, rng)
            elif roll < 0.70 and variant == 'lesson':
                rivals = ev.counterexamples(cur)
                cands = switch_balance_candidates(ctx, cur, rivals, rng)
                cand = rng.choice(cands) if cands else random_move(ctx, cur, rng)
            elif roll < 0.80:
                cand = domain_transplant(ctx, cur, pool, rng) or random_move(ctx, cur, rng)
            else:
                cand = random_move(ctx, cur, rng)
        if cand == cur:
            continue
        g = ev.evaluate(cand)
        evals += 1
        if g['viol'] > 0 or g['lock_viol'] > 0:
            continue
        score = soft_score(g, cand) if variant != 'baseline' else g['cost']
        cur_score = soft_score(cur_g, cur) if variant != 'baseline' else cur_g['cost']
        if score <= cur_score or rng.random() < math.exp(-(score - cur_score) / temp):
            cur, cur_g = cand, g
        if rank_key(g) < rank_key(best_g):
            best_g = ev.evaluate(cand, want_rival=True)
            if cand not in pool:
                pool.append(cand)
                pool = pool[-12:]
        if best_g.get('unique_exact'):
            break
    return dict(title=target['title'], variant=variant,
                floor_cost=target['floor_cost'], best_cost=best_g['cost'],
                delta=best_g['delta'], bp=best_g['bp'], extra=best_g['extra'],
                viol=best_g['viol'], lock_viol=best_g['lock_viol'],
                margin=best_g.get('margin'),
                unique_exact=bool(best_g.get('unique_exact')),
                beats_floor=beats_floor(best_g, target['floor_cost']),
                evals=evals, submit=False, best_seq=best_g['seq'])
