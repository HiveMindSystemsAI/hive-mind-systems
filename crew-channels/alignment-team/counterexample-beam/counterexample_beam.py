#!/usr/bin/env python3
"""Counterexample repair + beam diversity (playground strategy, Ray 2026-12-18).

Strategy, in plain English:
- A "counterexample" is a rival structure the sequence actually folds
  into (its MFE, plus near rivals from a subopt band) instead of the
  target. Repair moves aim exactly at the disagreement: flip missed
  target pairs, break rival-only pairs, mutate unpaired bases the rival
  is using, and coordinated pair+neighbour moves.
- "Beam diversity": keep a beam of candidates, not one trajectory, and
  select the next beam for low cost AND sequence diversity (greedy
  max-min Hamming), so the search does not collapse into one basin --
  the failure mode of every floor-seeded lane so far.

GATE INTERPRETATION (corrected, explicit):
- Floors are COSTS. Lower is better. Depth floor cost 2.2, Basic 2.7,
  Tesla 3.0, Malcolm 3.16. A candidate BEATS a floor iff
  cost < floor_cost (strictly, beyond 1e-9). A higher cost is worse,
  never "more margin". Delta/margin are separate quantities.
- Exact unique green (the only submittable class, and this module
  never submits, submit=False): natural MFE == target structure,
  delta 0, bp 0, extra 0, viol 0, lock_viol 0, rival margin > 0,
  max run < N, Turner1999 dangles=1. A tie (margin 0, e.g. Tesla
  floor) FAILS even at delta 0.
- Locks first, never mutated. Constraint violations hard-rejected in
  beam/repair lanes.

Falsifiers (stated before running):
- F1: if beam+counterexample beats no floor AND beats baseline on no
  closest target at equal budget, retire it as a Hard lane; keep the
  counterexample extractor / beam selector as infrastructure.
- F2: if counterexample-only is >= beam+counterexample on every
  target, beam diversity added nothing at this width/budget.
- F3: if beam-only >= beam+counterexample everywhere, counterexample
  targeting added nothing over diverse random moves.
"""
import json, math, os, random, re, time
import ViennaRNA as vr

PAIR = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
        ('G', 'U'), ('U', 'G')]
BASES = 'ACGU'
VARIANTS = ('baseline', 'counterexample', 'beam', 'beam_counterexample')


def pairs_of(s):
    st, p = [], {}
    for i, c in enumerate(s):
        if c == '(':
            st.append(i)
        elif c == ')':
            j = st.pop(); p[i] = j; p[j] = i
    return p


def ptype(a, b):
    s = {a, b}
    return 'GC' if s == {'G', 'C'} else 'GU' if s == {'G', 'U'} else \
        'AU' if s == {'A', 'U'} else 'XX'


def parse_cons(cons):
    return {k: int(v) for k, v in re.findall(r'([A-Z_]+),(\d+)', cons or '')}


class Ctx:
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


class ExactEval:
    """Turner1999 dangles=1 exact evaluator + counterexample rivals."""
    def __init__(self, ctx):
        vr.params_load_RNA_Turner1999()
        self.md = vr.md(); self.md.dangles = 1; self.md.temperature = 37.0
        self.ctx = ctx; self.cache = {}; self.rival_cache = {}

    def evaluate(self, seq, want_rival=False):
        if seq in self.cache and (not want_rival
                                  or 'margin' in self.cache[seq]):
            return self.cache[seq]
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
        exact = (ns == ctx.struct and abs(te - ne) <= 0.05
                 and viol == 0 and lv == 0)
        g = dict(seq=seq, delta=delta, target_e=round(te, 2),
                 natural_e=round(ne, 2), natural=ns, bp=bp, extra=extra,
                 viol=viol, lock_viol=lv, max_run=run, exact=exact,
                 submit=False)
        # COST: lower is better. Floor beat iff cost < floor_cost.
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
            g['unique_exact'] = bool(exact and margin is not None
                                     and margin > 0
                                     and run < len(seq))
            if exact and not g['unique_exact']:
                g['cost'] = round(g['cost'] + 0.5, 3)  # tie penalty
        self.cache[seq] = g
        return g

    def counterexamples(self, seq, band_dcal=150, limit=6):
        """Rival structures (counterexamples) for a sequence: its MFE
        plus near subopts that are not the target. Cached."""
        if seq in self.rival_cache:
            return self.rival_cache[seq]
        fc = vr.fold_compound(seq, self.md)
        out, seen = [], set()
        try:
            for x in fc.subopt(band_dcal):
                if x.structure != self.ctx.struct \
                        and x.structure not in seen:
                    seen.add(x.structure)
                    out.append(x.structure)
                    if len(out) >= limit:
                        break
        except Exception:
            pass
        g = self.evaluate(seq)
        if g['natural'] != self.ctx.struct \
                and g['natural'] not in seen:
            out.insert(0, g['natural'])
        self.rival_cache[seq] = out
        return out


def rank_key(g):
    """Lower tuple = better. Cost primary (lower cost wins)."""
    return (g['viol'], g['cost'], g['delta'],
            -(g.get('margin') or -99))


def beats_floor(g, floor_cost):
    """Floors are costs, lower better: strict improvement only."""
    return g['cost'] < floor_cost - 1e-9


def counterexample_positions(ctx, rival_structs):
    """Positions where rivals disagree with the target."""
    missed, rival_only, frust = set(), set(), set()
    for rs in rival_structs:
        rp = pairs_of(rs)
        for i, j in ctx.pairs:
            if rp.get(i) != j:
                missed.add((i, j)); frust |= {i, j}
        for i, j in rp.items():
            if i < j and ctx.p.get(i) != j:
                rival_only.add((i, j)); frust |= {i, j}
    return missed, rival_only, frust


def repair_candidates(ctx, seq, rival_structs, rng, limit=24):
    """Targeted repair moves against the counterexamples."""
    missed, rival_only, frust = counterexample_positions(
        ctx, rival_structs)
    out, seen = [], {seq}

    def add(s):
        s = ctx.enforce(''.join(s))
        if s not in seen:
            seen.add(s); out.append(s)

    # 1. flip missed target pairs (strengthen toward GC first)
    for i, j in missed:
        opts = [o for o in ctx.allowed(i, j) if o != (seq[i], seq[j])]
        opts.sort(key=lambda o: 0 if ptype(*o) == 'GC' else 1)
        for o in opts:
            s = list(seq); s[i], s[j] = o; add(s)
    # 2. break rival-only pairs: mutate a side that is target-unpaired,
    #    or flip the target pair overlapping a rival position
    for i, j in rival_only:
        for u in (i, j):
            if u in ctx.locked:
                continue
            if u not in ctx.p:
                for b in BASES:
                    if b != seq[u]:
                        s = list(seq); s[u] = b; add(s)
            else:
                v = ctx.p[u]
                for o in ctx.allowed(min(u, v), max(u, v)):
                    if o != (seq[min(u, v)], seq[max(u, v)]):
                        s = list(seq)
                        s[min(u, v)], s[max(u, v)] = o; add(s)
    # 3. unpaired neighbours of frustrated positions
    for u in frust:
        for d in (-2, -1, 1, 2):
            w = u + d
            if 0 <= w < len(seq) and w not in ctx.p \
                    and w not in ctx.locked:
                for b in 'AAU':
                    if b != seq[w]:
                        s = list(seq); s[w] = b; add(s)
    # 4. coordinated: missed-pair flip + adjacent unpaired mutation
    if missed and ctx.unpaired:
        for _ in range(8):
            i, j = rng.choice(sorted(missed))
            opts = [o for o in ctx.allowed(i, j)
                    if o != (seq[i], seq[j])]
            if not opts:
                continue
            s = list(seq); s[i], s[j] = rng.choice(opts)
            w = rng.choice(ctx.unpaired)
            s[w] = rng.choice([b for b in BASES if b != s[w]])
            add(s)
    rng.shuffle(out)
    return out[:limit]


def random_candidates(ctx, seq, rng, limit=24):
    out, seen = [], {seq}
    tries = 0
    while len(out) < limit and tries < limit * 8:
        tries += 1
        s = list(seq)
        if ctx.pairs and (not ctx.unpaired or rng.random() < 0.75):
            i, j = rng.choice(ctx.pairs)
            opts = [o for o in ctx.allowed(i, j)
                    if o != (s[i], s[j])]
            if not opts:
                continue
            s[i], s[j] = rng.choice(opts)
        else:
            w = rng.choice(ctx.unpaired)
            s[w] = rng.choice([b for b in BASES if b != s[w]])
        s = ctx.enforce(''.join(s))
        if s not in seen:
            seen.add(s); out.append(s)
    return out


def hamming(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def select_beam(cands, width, diversity_weight=2.0):
    """Greedy low-cost + max-min-Hamming diverse beam selection.
    cands: list of eval dicts (with 'seq','cost'). Distinct seqs."""
    pool, seen = [], set()
    for g in sorted(cands, key=rank_key):
        if g['seq'] not in seen:
            seen.add(g['seq']); pool.append(g)
    if len(pool) <= width:
        return pool
    # consider a quality window, then diversify inside it
    window = pool[:max(width * 6, width)]
    selected = [window[0]]  # elite always kept
    rest = window[1:]
    n = len(window[0]['seq'])
    while len(selected) < width and rest:
        best, best_score = None, None
        for g in rest:
            dmin = min(hamming(g['seq'], s['seq']) for s in selected)
            # cost is lower-better: subtract it; diversity adds
            score = diversity_weight * (dmin / max(n, 1)) - 0.15 * g['cost']
            if best_score is None or score > best_score:
                best, best_score = g, score
        selected.append(best); rest.remove(best)
    return selected


def _initial_beam(ctx, ev, floor_seq, rng, width):
    seqs = [ctx.enforce(floor_seq)]
    for _ in range(width * 4):
        s = list(seqs[0])
        for _ in range(rng.randint(1, 4)):
            c = random_candidates(ctx, ''.join(s), rng, limit=1)
            if c:
                s = list(c[0])
        seqs.append(ctx.enforce(''.join(s)))
    return select_beam([ev.evaluate(s) for s in seqs], width)


def run_variant(target, variant, budget_s=15.0, seed=20261218,
                beam_width=16, expand=14):
    assert variant in VARIANTS
    ctx = Ctx(target); ev = ExactEval(ctx)
    rng = random.Random(seed + sum(ord(c) for c in variant))
    floor = ctx.enforce(target['floor_seq'])
    best = ev.evaluate(floor)
    evals, gens, t0 = 0, 0, time.time()

    def consider(g):
        nonlocal best
        if rank_key(g) < rank_key(best):
            best = g
        return bool(g.get('exact')
                    and ev.evaluate(g['seq'], want_rival=True)
                    .get('unique_exact'))

    if variant in ('baseline', 'counterexample'):
        cur, cg, step = floor, best, 0
        while time.time() - t0 < budget_s:
            step += 1
            if variant == 'counterexample':
                # MFE rival most steps (cheap); subopt band periodically
                rivals = ev.counterexamples(cur, limit=4) \
                    if step % 25 == 1 else [cg['natural']]
                cands = repair_candidates(ctx, cur, rivals, rng,
                                          limit=expand)
                if not cands or rng.random() < 0.15:
                    cands = random_candidates(ctx, cur, rng,
                                              limit=expand)
            else:
                cands = random_candidates(ctx, cur, rng, limit=1)
            if not cands:
                continue
            cand = rng.choice(cands)
            g = ev.evaluate(cand); evals += 1
            if g['viol'] > 0:
                continue
            if consider(g):
                best = ev.evaluate(cand, want_rival=True); break
            o, co = g['cost'], cg['cost']
            if o <= co or rng.random() < math.exp(-(o - co) / 0.3):
                cur, cg = cand, g
    else:
        beam = _initial_beam(ctx, ev, floor, rng, beam_width)
        evals += beam_width * 4
        for g in beam:
            consider(g)
        while time.time() - t0 < budget_s:
            gens += 1
            pool = list(beam)
            for idx, g in enumerate(beam):
                if time.time() - t0 >= budget_s:
                    break
                if variant == 'beam_counterexample':
                    # subopt rivals for elites, MFE rival for the rest
                    rivals = ev.counterexamples(g['seq'], limit=4) \
                        if idx < 4 else [g['natural']]
                    cands = repair_candidates(ctx, g['seq'], rivals,
                                              rng, limit=expand)
                    if rng.random() < 0.2:  # escape slice
                        cands += random_candidates(
                            ctx, g['seq'], rng, limit=expand // 3)
                else:
                    cands = random_candidates(ctx, g['seq'], rng,
                                              limit=expand)
                for cand in cands:
                    cg = ev.evaluate(cand); evals += 1
                    if cg['viol'] > 0:
                        continue
                    pool.append(cg)
                    if consider(cg):
                        best = ev.evaluate(cand, want_rival=True)
                        pool = None
                        break
                if pool is None:
                    break
            if pool is None:
                break
            beam = select_beam(pool, beam_width)

    final = ev.evaluate(best['seq'], want_rival=True)
    return dict(id=target['id'], title=target['title'], variant=variant,
                floor_cost=target['floor_cost'], cost=final['cost'],
                delta=final['delta'], bp=final['bp'], extra=final['extra'],
                viol=final['viol'], lock_viol=final['lock_viol'],
                margin=final.get('margin'),
                unique_exact=bool(final.get('unique_exact')),
                beats_floor=beats_floor(final, target['floor_cost']),
                seq=best['seq'], evals=evals, generations=gens,
                seconds=round(time.time() - t0, 1), submit=False)


def load_targets(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'targets.json')
    return json.load(open(path))


if __name__ == '__main__':
    for t in load_targets():
        print(t['title'], t['len'], 'floor cost', t['floor_cost'],
              '(lower better)')
