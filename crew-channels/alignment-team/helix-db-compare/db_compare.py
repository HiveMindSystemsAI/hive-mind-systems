#!/usr/bin/env python3
"""Database-comparison solver lane (Ray Dec 18 2026).

Ray: compare known RNA database shapes/patterns to puzzle shapes,
borrow patterns that fit. Helix was asked via Antigravity bounded
plan mode; quota exhausted (429, resets ~84h), so NO Helix answer
is claimed -- ask + error saved beside this file. Top comparison
idea implemented home instead, distinct from parallel Rfam graft
lane (which grafts unpaired motifs):

PROFILE-COMPARISON OBJECTIVE: build a context profile from public
Rfam seed consensus structures (home matrix-library pack, CC0:
5S rRNA, hammerhead III, tRNA, purine riboswitch -- no pathogen
sequences): for each structural context (hairpin loop / internal
unpaired / junction unpaired / external unpaired / closing pair /
stacked pair / terminal pair) the base or pair-type frequencies
nature uses. Score a candidate by log-likelihood of its bases
under the profile at the target's contexts; anneal objective =
exact cost - w * profile bonus. Hypothesis: database-like
sequences sit in deeper, more unique folds, escaping floor basin.

Control `shuffled_profile`: same profile with context labels
permuted -- separates real database signal from any bonus noise.
Baseline: combined-v2 pair-flip anneal. Equal wall budget.

Exact gate unchanged: Turner1999 dangles=1 delta0 bp0 extra0
viol0 lock0 margin>0 run<N ties never pass, submit=False.
Falsifiers pre-stated in README.
"""
import json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'combined-v2-20261218'))
sys.path.insert(0, os.path.join(HERE, '..', 'rfam-motif-20261218'))
import combined_v2 as cv
import rfam_motif as rm

W_PROFILE = 0.30
BASES = 'AUGC'
PAIRTYPES = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
             ('G', 'U'), ('U', 'G')]


def contexts(struct):
    """Per-position structural context label from dot-bracket."""
    p = rm.pairs_of(struct)
    n = len(struct)
    # children count per pair -> loop type for enclosed unpaired
    ctx = ['external'] * n
    for i, j in p.items():
        if i < j:
            stacked = p.get(i + 1) == j - 1
            closing = not any(i < k < j for k in p if k < p[k])
            ctx[i] = ctx[j] = ('stacked_pair' if stacked else
                               'closing_pair' if closing else
                               'junction_pair')
    for i in range(n):
        if i in p:
            continue
        # nearest enclosing pair
        enc = [(a, b) for a, b in p.items() if a < i < b]
        if not enc:
            ctx[i] = 'external'
            continue
        a, b = max(enc, key=lambda ab: ab[0])
        kids = [k for k in p if a < k < b and k < p[k]
                and not any(a < a2 < k and p[k] < b2 < b
                            for a2, b2 in p.items() if a2 < b2)]
        ctx[i] = ('hairpin_loop' if not kids else
                  'internal_unpaired' if len(kids) == 1 else
                  'junction_unpaired')
    return ctx, p


def build_profile(seeds):
    """{context: {symbol: logprob}} base contexts + pair contexts."""
    counts = {}
    for rec in seeds:
        seq, db = rec['consensus_sequence'], rec['dotbracket_a']
        if len(seq) != len(db) or not set(seq) <= set(BASES):
            continue
        ctx, p = contexts(db)
        for i, c in enumerate(ctx):
            if c.endswith('_pair'):
                if i < p[i]:
                    sym = seq[i] + seq[p[i]]
                    counts.setdefault(c, {}).setdefault(sym, 0)
                    counts[c][sym] += 1
            else:
                counts.setdefault(c, {}).setdefault(seq[i], 0)
                counts[c][seq[i]] += 1
    profile = {}
    for c, cc in counts.items():
        syms = [a + b for a, b in PAIRTYPES] if c.endswith('_pair') \
            else list(BASES)
        tot = sum(cc.values()) + len(syms)  # Laplace
        profile[c] = {s: math.log((cc.get(s, 0) + 1) / tot)
                      for s in syms}
    return profile


def shuffled(profile, seed=20261218):
    rng = random.Random(seed)
    base_ctx = [c for c in profile if not c.endswith('_pair')]
    pair_ctx = [c for c in profile if c.endswith('_pair')]
    out = dict(profile)
    for group in (base_ctx, pair_ctx):
        vals = [profile[c] for c in group]
        rng.shuffle(vals)
        for c, v in zip(group, vals):
            out[c] = v
    return out


class Profiler:
    def __init__(self, struct, profile):
        self.ctx, self.p = contexts(struct)
        self.profile = profile

    def bonus(self, seq):
        """Sum logp - log(uniform): >0 means database-like."""
        tot = 0.0
        for i, c in enumerate(self.ctx):
            dist = self.profile.get(c)
            if dist is None:
                continue
            if c.endswith('_pair'):
                if i < self.p[i]:
                    tot += dist.get(seq[i] + seq[self.p[i]],
                                    math.log(1 / 6)) - math.log(1 / 6)
            else:
                tot += dist.get(seq[i], math.log(0.25)) - math.log(0.25)
        return tot


def run_profile(target, variant, budget_s=15.0, seed=20261218):
    assert variant in ('db_profile', 'shuffled_profile')
    ctx = cv.RealCtx(target); ev = cv.ExactEval(ctx)
    _, seeds = rm.load_bank()
    profile = build_profile(seeds)
    if variant == 'shuffled_profile':
        profile = shuffled(profile)
    prof = Profiler(ctx.struct, profile)
    rng = random.Random(seed + sum(map(ord, variant)))
    cur = ctx.enforce(target['floor_seq']); cg = ev.evaluate(cur)
    best, bestg = cur, cg
    cur_obj = cg['cost'] - W_PROFILE * prof.bonus(cur)
    evals = 0; t0 = time.time()
    while time.time() - t0 < budget_s:
        s = list(cur)
        if ctx.pairs and rng.random() < 0.8:
            i, j = rng.choice(ctx.pairs)
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if opts:
                s[i], s[j] = rng.choice(opts)
        elif ctx.unpaired:
            s[rng.choice(ctx.unpaired)] = rng.choice(BASES)
        cand = ctx.enforce(''.join(s))
        if cand == cur:
            continue
        g = ev.evaluate(cand); evals += 1
        if g['viol'] > 0:
            continue
        obj = g['cost'] - W_PROFILE * prof.bonus(cand)
        frac = (time.time() - t0) / budget_s
        temp = max(0.03, 0.4 * (0.05 ** frac))
        if obj <= cur_obj or rng.random() < math.exp(
                -(obj - cur_obj) / temp):
            cur, cg, cur_obj = cand, g, obj
        if cv.rank_key(g) < cv.rank_key(bestg):
            best, bestg = cand, g
            if g.get('exact'):
                fg = ev.evaluate(best, want_rival=True)
                if fg.get('unique_exact'):
                    break
    final = ev.evaluate(best, want_rival=True)
    return dict(id=target['id'], title=target['title'],
                variant=variant, floor_cost=target['floor_cost'],
                cost=final['cost'], delta=final['delta'],
                bp=final['bp'], extra=final['extra'],
                viol=final['viol'], lock_viol=final['lock_viol'],
                margin=final.get('margin'),
                unique_exact=bool(final.get('unique_exact')),
                profile_bonus=round(prof.bonus(best), 3),
                seq=best, evals=evals,
                seconds=round(time.time() - t0, 1), submit=False)


def load_targets():
    return json.load(open(os.path.join(
        HERE, '..', 'rfam-motif-20261218', 'targets.json')))
