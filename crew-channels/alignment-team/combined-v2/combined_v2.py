#!/usr/bin/env python3
"""Combined-v2 (Ray paste 2026-12-18) adapted to REAL Hard targets.

Toy -> real changes (safe equivalent, not a verbatim copy):
- Oracle is ViennaRNA Turner1999, dangles=1, 37C (exact gate model),
  not the toy Turner2004/dangles=0 surrogate. Toy design targets and
  IUPAC masks are replaced by real Hard targets/locks/constraints/
  floor seeds (Depth 2.2, Basic Boosting 2.7, Tesla 3.0 tie-class,
  Malcolm 3.16 GC-cap-3; targets.json from the 05:14 cycle).
- Kept from combined_v2: tetraloop-motif grafts, internal-loop GA
  motif, mass-weighted frustrated-component resample + neighbour,
  chaos (logistic) burst on stagnation/tie, synthesis penalty in the
  objective, final unpaired single-site polish.
- ED objective: ensemble defect from the real Turner1999 partition
  function (bpp), weight W_ED, computed per candidate in
  combined_v2; combined_v2_noed is the ablation (same moves, no ED).
- Locks enforced first, never mutated; constraint violations
  hard-rejected in all variants; candidate-only, submit=False.
- Exact unique green = delta0 bp0 extra0 viol0 lock_viol0
  margin>0 (real rival subopt) run<N. Ties never pass.

Falsifiers (stated before running):
F1: if combined_v2 beats no prior floor at equal budget vs baseline,
    retire it as a Hard lane (keep evaluator/ED as infrastructure).
F2: if combined_v2 does not beat combined_v2_noed on any target,
    ED objective weight -> 0 (it costs ~15ms/candidate pf time).
"""
import json, math, os, random, re, time
import ViennaRNA as vr

PAIR = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
        ('G', 'U'), ('U', 'G')]
TETRALOOPS = ["CGAAAG", "CGAGAG", "CGAUAG", "CGCUAG", "CUUCGG",
              "UUUCGG", "GGGGAC", "GUGAAC", "GGAAAC", "GGAGAC",
              "UGAAAG"]
W_ED = 0.1
VARIANTS = ('baseline', 'combined_v2', 'combined_v2_noed')


def pairs_of(s):
    st, p = [], {}
    for i, c in enumerate(s):
        if c == '(':
            st.append(i)
        elif c == ')':
            j = st.pop(); p[i] = j; p[j] = i
    if st:
        raise ValueError('unbalanced structure')
    return p


def ptype(a, b):
    s = {a, b}
    return 'GC' if s == {'G', 'C'} else 'GU' if s == {'G', 'U'} else \
        'AU' if s == {'A', 'U'} else 'XX'


def parse_cons(cons):
    return {k: int(v) for k, v in re.findall(r'([A-Z_]+),(\d+)', cons or '')}


def synthesis_penalties(seq):
    """Toy synthesis penalty, T7-GG term dropped (real labs: locks and
    constraints decide the 5' end, not a promoter assumption)."""
    pen, run = 0.0, 1
    for i in range(1, len(seq)):
        if seq[i] == seq[i - 1]:
            run += 1
            if run == 4:
                pen += 2.5
            elif run >= 5:
                pen += 5.0
        else:
            run = 1
    gc = (seq.count('G') + seq.count('C')) / len(seq)
    if gc < 0.35:
        pen += 20.0 * (0.35 - gc)
    elif gc > 0.65:
        pen += 20.0 * (gc - 0.65)
    return pen


class RealCtx:
    """Real target + locks. Locks first, never moved."""
    def __init__(self, target):
        self.t = target
        self.struct = target['struct']
        self.p = pairs_of(self.struct)
        self.locks = target.get('locks') or 'o' * len(self.struct)
        self.begin = target.get('beginseq') or 'A' * len(self.struct)
        if len(self.locks) != len(self.struct) or \
                len(self.begin) != len(self.struct):
            raise ValueError('target length mismatch')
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
        for i, b in self.locked.items():
            s[i] = b
        for i, j in self.pairs:
            if (s[i], s[j]) not in PAIR:
                opts = self.allowed(i, j)
                if not opts:
                    continue
                keep = [o for o in opts
                        if (i in self.locked or o[0] == s[i])
                        and (j in self.locked or o[1] == s[j])]
                s[i], s[j] = (keep or opts)[0]
        for i, b in self.locked.items():
            s[i] = b
        return ''.join(s)

    def lock_viol(self, seq):
        return sum(1 for i, b in self.locked.items() if seq[i] != b)

    def components(self):
        adj = [set() for _ in self.struct]
        for i, j in self.pairs:
            adj[i].add(j); adj[j].add(i)
        seen, comps = [False] * len(self.struct), []
        for s0 in range(len(self.struct)):
            if seen[s0]:
                continue
            comp, stack = [], [s0]; seen[s0] = True
            while stack:
                u = stack.pop(); comp.append(u)
                for v in adj[u]:
                    if not seen[v]:
                        seen[v] = True; stack.append(v)
            if any(u not in self.locked for u in comp):
                comps.append(sorted(comp))
        return comps

    def tetraloop_blocks(self):
        """(i,j) closing pair with exactly 4 unpaired loop bases."""
        return [(i, j) for i, j in self.pairs
                if j - i - 1 == 4
                and all(k not in self.p for k in range(i + 1, j))]

    def internal_blocks(self):
        """2x2 internal loops: i+1,i+2 and j-2,j-1 unpaired,
        i+3 pairs j-3 (toy GA-motif geometry)."""
        out = []
        for i, j in self.pairs:
            if i + 3 < j - 3 and self.p.get(i + 3) == j - 3 and \
                    all(k not in self.p
                        for k in (i + 1, i + 2, j - 2, j - 1)):
                out.append((i, j))
        return out


class ExactEval:
    """Turner1999 dangles=1 evaluator: cost, rival margin, ED."""
    def __init__(self, ctx):
        vr.params_load_RNA_Turner1999()
        self.md = vr.md(); self.md.dangles = 1
        self.md.temperature = 37.0
        self.ctx = ctx; self.cache = {}

    def ensemble_defect(self, seq):
        ctx = self.ctx
        fc = vr.fold_compound(seq, self.md)
        fc.pf()
        bpp = fc.bpp()  # 1-indexed
        ed = 0.0
        for i in range(len(seq)):
            j = ctx.p.get(i)
            if j is not None:
                ed += 1.0 - bpp[i + 1][j + 1]
            else:
                ed += sum(bpp[i + 1][k + 1] for k in range(len(seq)))
        return round(ed, 4)

    def evaluate(self, seq, want_rival=False, want_ed=False):
        hit = self.cache.get(seq)
        if hit and (not want_rival or 'margin' in hit) and \
                (not want_ed or 'ed' in hit):
            return hit
        ctx = self.ctx
        fc = vr.fold_compound(seq, self.md)
        te = fc.eval_structure(ctx.struct)
        ns, ne = fc.mfe()
        np_ = pairs_of(ns)
        bp = sum(1 for i, j in ctx.pairs if np_.get(i) != j)
        extra = sum(1 for i, j in np_.items()
                    if i < j and ctx.p.get(i) != j)
        counts = {'GC': 0, 'GU': 0, 'AU': 0}
        for i, j in ctx.pairs:
            if ptype(seq[i], seq[j]) in counts:
                counts[ptype(seq[i], seq[j])] += 1
        viol, c = 0, ctx.cons
        if 'GC' in c and counts['GC'] > c['GC']:
            viol += counts['GC'] - c['GC']
        if 'GU' in c and counts['GU'] < c['GU']:
            viol += c['GU'] - counts['GU']
        if 'AU' in c and counts['AU'] < c['AU']:
            viol += c['AU'] - counts['AU']
        lv = ctx.lock_viol(seq)
        run, cur = 1, 1
        for i in range(1, len(seq)):
            cur = cur + 1 if seq[i] == seq[i - 1] else 1
            run = max(run, cur)
        delta = round(te - ne, 2)
        exact = (ns == ctx.struct and delta == 0.0 and bp == 0
                 and extra == 0 and viol == 0 and lv == 0)
        g = dict(seq=seq, delta=delta, target_e=round(te, 2),
                 natural_e=round(ne, 2), natural=ns, bp=bp,
                 extra=extra, viol=viol, lock_viol=lv, max_run=run,
                 exact=exact, syn_pen=round(synthesis_penalties(seq), 3),
                 submit=False)
        g['cost'] = round(max(0.0, te - ne) + 3 * bp + 1.0 * extra
                          + 8 * viol + 100 * lv, 3)
        frust = set()
        for i, j in ctx.pairs:
            if np_.get(i) != j:
                frust |= {i, j}
        for i, j in np_.items():
            if i < j and ctx.p.get(i) != j:
                frust |= {i, j}
        g['frustrated'] = sorted(frust)
        if want_ed:
            g['ed'] = self.ensemble_defect(seq)
        if want_rival or exact:
            margin, rival = None, None
            try:
                for x in fc.subopt(150):
                    if x.structure != ctx.struct:
                        margin = round(x.energy - te, 2)
                        rival = x.structure
                        break
                if margin is None:
                    margin = 1.5
            except Exception:
                margin = None
            g['margin'] = margin; g['rival'] = rival
            g['unique_exact'] = bool(
                exact and margin is not None and margin > 0
                and run < len(seq))
            if exact and not g['unique_exact']:
                g['cost'] = round(g['cost'] + 0.5, 3)
        self.cache[seq] = g
        return g


def rank_key(g):
    # cost primary after viol (Malcolm lesson from real-top2 run).
    return (g['viol'], g['cost'], g['delta'],
            -(g.get('margin') or -99))


def run_variant(target, variant, budget_s=20.0, seed=20261218):
    """Equal-budget real sampler. Floor-seeded, locks first.
    90% search + 10% unpaired single-site polish (v2 variants)."""
    assert variant in VARIANTS
    ctx = RealCtx(target); ev = ExactEval(ctx)
    rng = random.Random(seed + sum(map(ord, variant)))
    comps = ctx.components()
    tetra = ctx.tetraloop_blocks()
    internal = ctx.internal_blocks()
    use_ed = variant == 'combined_v2'
    cur = ctx.enforce(target['floor_seq'])
    cg = ev.evaluate(cur, want_ed=use_ed)
    best, bestg = cur, cg
    mass = [1.0] * len(ctx.struct)
    z = ((seed % 997) + 1.0) / 999.0
    if z in (0.25, 0.5, 0.75):
        z = 0.371
    stagnant, evals, moves = 0, 0, {}
    t0 = time.time()
    search_s = budget_s * 0.9 if variant != 'baseline' else budget_s

    def set_pair(s, i, j):
        opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
        if opts:
            s[i], s[j] = rng.choice(opts); return True
        return False

    def objective(g):
        o = g['cost'] + 0.1 * g['syn_pen']
        if g['delta'] <= 0.05 and (g['bp'] + g['extra']) > 0:
            o += 1.5  # tie-class penalty (toy combined_v2)
        if use_ed:
            o += W_ED * g.get('ed', 0.0)
        return o

    cur_obj = objective(cg)
    while time.time() - t0 < search_s:
        frac = (time.time() - t0) / budget_s
        z = 4.0 * z * (1.0 - z)
        if z < 1e-6 or z > 1 - 1e-6:
            z = 0.317
        s = list(cur)
        if variant == 'baseline':
            i, j = rng.choice(ctx.pairs); set_pair(s, i, j)
            temp = 0.35; move = 'pair'
        else:
            frust = set(cg['frustrated'])
            for i in range(len(s)):
                if i in ctx.locked:
                    continue
                mass[i] = max(0.2, mass[i] * 0.5) if i in frust \
                    else min(6.0, mass[i] + 0.4)
            roll = rng.random()
            if tetra and roll < 0.25:
                move = 'tetraloop'
                i, j = rng.choice(tetra)
                motif = rng.choice(TETRALOOPS)
                if all(i + k not in ctx.locked
                       or motif[k] == ctx.locked[i + k]
                       for k in range(6)) and \
                        (motif[0], motif[5]) in ctx.allowed(i, j):
                    for k in range(6):
                        if i + k not in ctx.locked:
                            s[i + k] = motif[k]
                else:
                    set_pair(s, i, j)
            elif internal and roll < 0.40:
                move = 'internal_ga'
                i, j = rng.choice(internal)
                if i + 1 not in ctx.locked and j - 1 not in ctx.locked \
                        and rng.random() < 0.6:
                    s[i + 1] = 'G'; s[j - 1] = 'A'
                else:
                    set_pair(s, i, j)
            else:
                move = 'component'
                cw = [max([1.0 / mass[u] for u in c
                           if u not in ctx.locked] or [0.1])
                      for c in comps]
                comp = rng.choices(comps, weights=cw, k=1)[0]
                chosen = [comp]
                adj_pos = {u + d for u in comp for d in (-1, 1)
                           if 0 <= u + d < len(s)}
                neigh = [c for c in comps if c is not comp
                         and any(u in adj_pos for u in c)]
                if neigh and (rng.random() < 0.65 or stagnant >= 300):
                    nw = [max([1.0 / mass[u] for u in c
                               if u not in ctx.locked] or [0.1])
                          for c in neigh]
                    chosen.append(rng.choices(neigh, weights=nw, k=1)[0])
                for comp in chosen:
                    for i in comp:
                        if i in ctx.p and i < ctx.p[i] \
                                and rng.random() < 0.7:
                            set_pair(s, i, ctx.p[i])
                        elif i not in ctx.locked and i not in ctx.p:
                            s[i] = rng.choice('AAAU')
                if stagnant >= 300:
                    move = 'chaos_burst'
                    burst = 1 + int(z * 3)
                    for i, j in rng.sample(
                            ctx.pairs, min(len(ctx.pairs), burst)):
                        set_pair(s, i, j)
            temp = (0.1 + 0.8 * z) if stagnant >= 300 \
                else max(0.05, 0.6 * (0.05 ** frac))
        cand = ctx.enforce(''.join(s))
        if cand == cur:
            continue
        g = ev.evaluate(cand, want_ed=use_ed); evals += 1
        moves[move] = moves.get(move, 0) + 1
        if g['viol'] > 0:
            continue  # hard constraint reject, all variants
        if g.get('exact'):
            gm = ev.evaluate(cand, want_rival=True, want_ed=use_ed)
            if gm.get('unique_exact'):
                best, bestg = cand, gm; break
        o = objective(g)
        if o <= cur_obj or rng.random() < math.exp(
                -(o - cur_obj) / max(temp, 0.01)):
            cur, cg, cur_obj = cand, g, o
        if rank_key(g) < rank_key(bestg):
            best, bestg, stagnant = cand, g, 0
        else:
            stagnant += 1

    # Final unpaired single-site polish (toy combined_v2), in-budget.
    if variant != 'baseline' and not bestg.get('unique_exact'):
        improved = True
        while improved and time.time() - t0 < budget_s:
            improved = False
            for i in ctx.unpaired:
                if time.time() - t0 >= budget_s:
                    break
                for b in 'ACGU':
                    if b == best[i]:
                        continue
                    cand = ctx.enforce(best[:i] + b + best[i + 1:])
                    g = ev.evaluate(cand, want_ed=use_ed); evals += 1
                    if g['viol'] > 0:
                        continue
                    if g.get('exact'):
                        g = ev.evaluate(cand, want_rival=True,
                                        want_ed=use_ed)
                    if rank_key(g) < rank_key(bestg):
                        best, bestg, improved = cand, g, True
                        if g.get('unique_exact'):
                            break
                if bestg.get('unique_exact'):
                    break

    final = ev.evaluate(best, want_rival=True, want_ed=True)
    return dict(id=target['id'], title=target['title'],
                variant=variant, floor_cost=target['floor_cost'],
                cost=final['cost'], delta=final['delta'],
                bp=final['bp'], extra=final['extra'],
                viol=final['viol'], lock_viol=final['lock_viol'],
                margin=final.get('margin'), ed=final.get('ed'),
                unique_exact=bool(final.get('unique_exact')),
                seq=best, evals=evals, moves=moves,
                tetraloop_blocks=len(tetra),
                internal_blocks=len(internal),
                seconds=round(time.time() - t0, 1), submit=False)


def load_targets(path=None):
    path = path or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'targets.json')
    return json.load(open(path))


if __name__ == '__main__':
    for t in load_targets():
        ctx = RealCtx(t)
        print(t['title'], t['len'], 'floor', t['floor_cost'],
              'tetraloop', len(ctx.tetraloop_blocks()),
              'internal', len(ctx.internal_blocks()))
