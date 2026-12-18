#!/usr/bin/env python3
"""Real-code adaptation of the toy top2/combined sampler (Ray, 2026-12-18).

Toy section -> REAL Hard targets/locks. Differences that make it real:
- Energy oracle is ViennaRNA Turner1999, dangles=1, 37C (the exact gate
  model), NOT the toy Turner2004/dangles=0 surrogate.
- "Top-2" is real: MFE structure + best non-target suboptimal structure
  (subopt band 150 dcal); margin = rival_e - target_e. Ties (margin<=0)
  fail, always.
- Locks ('x' in locks string) are enforced first and never mutated;
  pair mutations only use lock-compatible pair types; constraint
  violations (e.g. GC cap) are hard-rejected in combined/woven lanes.
- Variants: baseline / chaos (logistic burst) / woven (component
  resample) / Higgs (mass-weighted frustrated positions, analogy
  labelled, weight is a heuristic only) / combined (all three).
- Candidate-only: submit=False always here. Exact unique green
  (delta0 bp0 extra0 viol0 lockviol0 margin>0 run<N) is reported,
  never submitted by this module.

Falsifier (stated before running): if combined does not beat the prior
floor cost on any closest Hard target at equal budget vs baseline,
retire combined as a Hard lane; keep the real top-2 rival-margin
evaluator (it is gate infrastructure, not a hypothesis).
"""
import json, math, os, random, re, time
import ViennaRNA as vr

PAIR = [('G','C'),('C','G'),('A','U'),('U','A'),('G','U'),('U','G')]
BASES = 'ACGU'

def pairs_of(s):
    st, p = [], {}
    for i, c in enumerate(s):
        if c == '(': st.append(i)
        elif c == ')':
            j = st.pop(); p[i] = j; p[j] = i
    return p

def ptype(a, b):
    s = {a, b}
    return 'GC' if s == {'G','C'} else 'GU' if s == {'G','U'} else \
           'AU' if s == {'A','U'} else 'XX'

def parse_cons(cons):
    return {k: int(v) for k, v in re.findall(r'([A-Z_]+),(\d+)', cons or '')}

class RealCtx:
    """Real target + locks. Locks first, never moved."""
    def __init__(self, target):
        self.t = target
        self.struct = target['struct']
        self.p = pairs_of(self.struct)
        self.locks = target.get('locks') or 'o' * len(self.struct)
        self.begin = target.get('beginseq') or 'A' * len(self.struct)
        self.locked = {i: self.begin[i] for i, c in enumerate(self.locks)
                       if c == 'x'}
        self.cons = parse_cons(target.get('constraints'))
        self.pairs = [(i, j) for i, j in self.p.items() if i < j]
        self.unpaired = [i for i in range(len(self.struct))
                         if i not in self.p and i not in self.locked]
    def allowed(self, i, j):
        return [(a, b) for a, b in PAIR
                if (i not in self.locked or a == self.locked[i])
                and (j not in self.locked or b == self.locked[j])]
    def enforce(self, seq):
        s = list(seq)
        for i, b in self.locked.items(): s[i] = b
        for i, j in self.pairs:
            if (s[i], s[j]) not in PAIR:
                opts = self.allowed(i, j)
                if not opts: continue
                keep = [o for o in opts
                        if (i in self.locked or o[0] == s[i])
                        and (j in self.locked or o[1] == s[j])]
                s[i], s[j] = (keep or opts)[0]
        for i, b in self.locked.items(): s[i] = b
        return ''.join(s)
    def lock_viol(self, seq):
        return sum(1 for i, b in self.locked.items() if seq[i] != b)
    def components(self):
        adj = [set() for _ in self.struct]
        for i, j in self.pairs:
            adj[i].add(j); adj[j].add(i)
        seen, comps = [False]*len(self.struct), []
        for s0 in range(len(self.struct)):
            if seen[s0]: continue
            comp, stack = [], [s0]; seen[s0] = True
            while stack:
                u = stack.pop(); comp.append(u)
                for v in adj[u]:
                    if not seen[v]: seen[v] = True; stack.append(v)
            if any(u not in self.locked for u in comp):
                comps.append(sorted(comp))
        return comps

class RealTop2:
    """Exact Turner1999 dangles=1 evaluator with real rival margin."""
    def __init__(self, ctx):
        vr.params_load_RNA_Turner1999()
        self.md = vr.md(); self.md.dangles = 1; self.md.temperature = 37.0
        self.ctx = ctx; self.cache = {}
    def evaluate(self, seq, want_rival=False):
        if seq in self.cache and (not want_rival or 'margin' in self.cache[seq]):
            return self.cache[seq]
        ctx = self.ctx
        fc = vr.fold_compound(seq, self.md)
        te = fc.eval_structure(ctx.struct)
        ns, ne = fc.mfe()
        np_ = pairs_of(ns)
        bp = sum(1 for i, j in ctx.pairs if np_.get(i) != j)
        extra = sum(1 for i, j in np_.items()
                    if i < j and ctx.p.get(i) != j)
        counts = {'GC':0,'GU':0,'AU':0}
        for i, j in ctx.pairs:
            if ptype(seq[i], seq[j]) in counts:
                counts[ptype(seq[i], seq[j])] += 1
        viol, c = 0, ctx.cons
        if 'GC' in c and counts['GC'] > c['GC']: viol += counts['GC'] - c['GC']
        if 'GU' in c and counts['GU'] < c['GU']: viol += c['GU'] - counts['GU']
        if 'AU' in c and counts['AU'] < c['AU']: viol += c['AU'] - counts['AU']
        lv = ctx.lock_viol(seq)
        run, cur = 1, 1
        for i in range(1, len(seq)):
            cur = cur + 1 if seq[i] == seq[i-1] else 1
            run = max(run, cur)
        delta = round(te - ne, 2)
        exact = (ns == ctx.struct and abs(te - ne) <= 0.05
                 and viol == 0 and lv == 0)
        g = dict(seq=seq, delta=delta, target_e=round(te,2),
                 natural_e=round(ne,2), natural=ns, bp=bp, extra=extra,
                 viol=viol, lock_viol=lv, max_run=run, exact=exact,
                 submit=False)
        g['cost'] = round(max(0.0, te-ne) + 3*bp + 1.0*extra
                          + 8*viol + 100*lv, 3)
        # frustrated positions: target pairs natural misses + rival pairs
        frust = set()
        for i, j in ctx.pairs:
            if np_.get(i) != j: frust |= {i, j}
        for i, j in np_.items():
            if i < j and ctx.p.get(i) != j: frust |= {i, j}
        g['frustrated'] = sorted(frust)
        if want_rival or exact:
            margin, rival = None, None
            try:
                for x in fc.subopt(150):
                    if x.structure != ctx.struct:
                        margin = round(x.energy - te, 2); rival = x.structure
                        break
                if margin is None: margin = 1.5
            except Exception:
                margin = None
            g['margin'] = margin; g['rival'] = rival
            g['unique_exact'] = bool(exact and margin is not None
                                     and margin > 0 and run < len(seq))
            if exact and not g['unique_exact']:
                g['cost'] = round(g['cost'] + 0.5, 3)
        self.cache[seq] = g
        return g

def rank_key(g):
    # cost primary after viol: a lower-delta/higher-bp candidate must
    # never displace the floor (found in first real run, Malcolm).
    return (g['viol'], g['cost'], g['delta'],
            -(g.get('margin') or -99))

VARIANTS = ('baseline', 'chaos', 'woven', 'higgs', 'combined')

def run_variant(target, variant, budget_s=20.0, seed=20261218):
    """Equal-budget real sampler. Floor-seeded, locks first."""
    assert variant in VARIANTS
    ctx = RealCtx(target); ev = RealTop2(ctx)
    rng = random.Random(seed + hash(variant) % 10000)
    comps = ctx.components()
    cur = ctx.enforce(target['floor_seq'])
    cg = ev.evaluate(cur); best, bestg = cur, cg
    mass = [1.0] * len(ctx.struct)
    z = ((seed % 997) + 1.0) / 999.0
    if z in (0.25, 0.5, 0.75): z = 0.371
    stagnant, evals, t0 = 0, 0, time.time()
    def set_pair(s, i, j):
        opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
        if opts:
            s[i], s[j] = rng.choice(opts); return True
        return False
    def objective(g):
        o = g['cost']
        if g['delta'] <= 0.05 and (g['bp'] + g['extra']) > 0:
            o += 1.0  # tie-class penalty: delta0 alone is not progress
        return o
    cur_obj = objective(cg)
    while time.time() - t0 < budget_s:
        frac = (time.time() - t0) / budget_s
        z = 4.0 * z * (1.0 - z)
        if z < 1e-6 or z > 1 - 1e-6: z = 0.317
        s = list(cur)
        if variant == 'baseline':
            i, j = rng.choice(ctx.pairs); set_pair(s, i, j)
            temp = 0.35
        elif variant == 'chaos':
            burst = 1 + int(z * (3 if stagnant < 200 else 6))
            for i, j in rng.sample(ctx.pairs, min(len(ctx.pairs), burst)):
                set_pair(s, i, j)
            temp = 0.15 + 1.2 * z
        elif variant == 'woven':
            comp = rng.choice(comps)
            for i in comp:
                if i in ctx.p and i < ctx.p[i]:
                    set_pair(s, i, ctx.p[i])
                elif i not in ctx.locked and i not in ctx.p:
                    s[i] = rng.choice('AAAU')
            temp = max(0.05, 0.6 * (0.05 ** frac))
        elif variant == 'higgs':
            frust = set(cg['frustrated'])
            for i in range(len(s)):
                if i in ctx.locked: continue
                mass[i] = max(0.2, mass[i]*0.55) if i in frust \
                    else min(6.0, mass[i] + 0.35)
            cand_pos = [i for i, j in ctx.pairs]
            w = [1.0 / mass[i] for i in cand_pos]
            i = rng.choices(cand_pos, weights=w, k=1)[0]
            set_pair(s, i, ctx.p[i])
            temp = max(0.05, 0.6 * (0.05 ** frac))
        else:  # combined: mass-weighted component + chaos burst on stagnation
            frust = set(cg['frustrated'])
            for i in range(len(s)):
                if i in ctx.locked: continue
                mass[i] = max(0.2, mass[i]*0.5) if i in frust \
                    else min(6.0, mass[i] + 0.4)
            cw = [max([1.0/mass[u] for u in c if u not in ctx.locked]
                      or [0.1]) for c in comps]
            comp = rng.choices(comps, weights=cw, k=1)[0]
            for i in comp:
                if i in ctx.p and i < ctx.p[i] and rng.random() < 0.7:
                    set_pair(s, i, ctx.p[i])
                elif i not in ctx.locked and i not in ctx.p:
                    s[i] = rng.choice('AAAU')
            if stagnant >= 300 or (cg['delta'] <= 0.05
                                   and cg['bp'] + cg['extra'] > 0):
                burst = 1 + int(z * 3)
                for i, j in rng.sample(ctx.pairs,
                                       min(len(ctx.pairs), burst)):
                    set_pair(s, i, j)
            temp = (0.1 + 0.8*z) if stagnant >= 300 \
                else max(0.05, 0.6 * (0.05 ** frac))
        cand = ctx.enforce(''.join(s))
        if cand == cur: continue
        g = ev.evaluate(cand); evals += 1
        if variant in ('combined', 'woven') and g['viol'] > 0:
            continue  # hard constraint reject (GC cap etc.)
        if g.get('exact'):
            gm = ev.evaluate(cand, want_rival=True)
            if gm.get('unique_exact'):
                best, bestg = cand, gm; break
        o = objective(g)
        if o <= cur_obj or rng.random() < math.exp(-(o-cur_obj)/max(temp,0.01)):
            cur, cg, cur_obj = cand, g, o
        if rank_key(g) < rank_key(bestg):
            best, bestg, stagnant = cand, g, 0
        else:
            stagnant += 1
    final = ev.evaluate(best, want_rival=True)
    return dict(id=target['id'], title=target['title'], variant=variant,
                floor_cost=target['floor_cost'], cost=final['cost'],
                delta=final['delta'], bp=final['bp'], extra=final['extra'],
                viol=final['viol'], lock_viol=final['lock_viol'],
                margin=final.get('margin'),
                unique_exact=bool(final.get('unique_exact')),
                seq=best, evals=evals,
                seconds=round(time.time()-t0, 1), submit=False)

def load_targets(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'targets.json')
    return json.load(open(path))

if __name__ == '__main__':
    for t in load_targets():
        print(t['title'], t['len'], 'floor', t['floor_cost'])
