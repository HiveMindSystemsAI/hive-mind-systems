#!/usr/bin/env python3
"""Solved-solutions prior for Hard Eterna (Ray 2026-12-18).

Plain English: input all our solved solutions, learn what choices the
winners made (which pair type in which structural context, which base
in which loop context, tetraloop motifs, stacking transitions), build
a prior, and use it as a small bonus in the search objective on the
closest Hard puzzles.

Privacy: solved sequences stay home. Only AGGREGATE counts/frequencies
are ever written out (prior_counts.json) -- no sequence, structure, or
lock string leaves home in published files.

Gate (unchanged): Turner1999 dangles=1, delta0 bp0 extra0 viol0
lock0, rival margin >0, run<N, ties fail, candidate-only submit=False.
Floors are costs, lower better; beat iff cost < floor_cost strictly.

Falsifiers (stated before running):
- F1 (signal): held-out solved solutions must score higher under the
  prior than under a shuffled-context prior and uniform; else the
  learned patterns are noise.
- F2 (Hard): prior variant beats no floor AND beats baseline on no
  closest target at equal budget -> retire as Hard lane, keep prior
  as diagnostic / seeding.
- F3: shuffled prior >= real prior on every target -> context signal
  added nothing over a generic bonus.
"""
import json, math, os, random, re, time
from collections import Counter, defaultdict

PAIR = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
        ('G', 'U'), ('U', 'G')]
BASES = 'ACGU'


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


def contexts(struct):
    """Per-position structural context labels.
    Pair context (keyed by left index): closing_hairpin / stacked /
    junction / external. Unpaired: hairpin_loop / internal /
    junction_unpaired / external_unpaired."""
    p = pairs_of(struct)
    n = len(struct)
    parent = {}
    stack = []
    for i, c in enumerate(struct):
        if c == '(':
            parent[i] = stack[-1] if stack else None
            stack.append(i)
        elif c == ')':
            stack.pop()
    children = defaultdict(list)
    for i, par in parent.items():
        if par is not None:
            children[par].append(i)
    pair_ctx, unp_ctx = {}, {}
    for i, j in p.items():
        if i > j:
            continue
        kids = children.get(i, [])
        if not kids:
            pair_ctx[i] = 'closing_hairpin'
        elif len(kids) == 1 and kids[0] == i + 1 and p[kids[0]] == j - 1:
            pair_ctx[i] = 'stacked'
        elif parent.get(i) is None:
            pair_ctx[i] = 'external'
        else:
            pair_ctx[i] = 'junction'
    # unpaired: innermost enclosing pair decides
    enclosing = [None] * n
    stack = []
    for i, c in enumerate(struct):
        if c == '(':
            stack.append(i)
        elif c == ')':
            stack.pop()
        elif stack:
            enclosing[i] = stack[-1]
    for i in range(n):
        if i in p:
            continue
        par = enclosing[i]
        if par is None:
            unp_ctx[i] = 'external_unpaired'
        elif not children.get(par):
            unp_ctx[i] = 'hairpin_loop'
        elif len(children[par]) >= 2:
            unp_ctx[i] = 'junction_unpaired'
        else:
            unp_ctx[i] = 'internal'
    return p, pair_ctx, unp_ctx, parent


class SolvedPrior:
    """Aggregate counts only. No sequences stored in the prior object
    beyond what caller passes in; export() emits counts only."""

    def __init__(self, alpha=1.0):
        self.alpha = alpha
        self.pair_counts = defaultdict(Counter)   # ctx -> 'GC' ordered 'G-C'
        self.base_counts = defaultdict(Counter)   # ctx -> base
        self.stack_trans = defaultdict(Counter)   # outer ptype -> inner ptype
        self.tetraloops = Counter()               # 6-mer closing+loop
        self.n_solved = 0
        self.total_nt = 0
        self.gc_frac = []
        self.gu_frac = []

    def add(self, seq, struct):
        if len(seq) != len(struct) or any(b not in BASES for b in seq):
            return False
        p, pair_ctx, unp_ctx, parent = contexts(struct)
        self.n_solved += 1
        self.total_nt += len(seq)
        npairs = max(1, len(pair_ctx))
        self.gc_frac.append(
            sum(1 for i in pair_ctx if ptype(seq[i], seq[p[i]]) == 'GC')
            / npairs)
        self.gu_frac.append(
            sum(1 for i in pair_ctx if ptype(seq[i], seq[p[i]]) == 'GU')
            / npairs)
        for i, ctx in pair_ctx.items():
            j = p[i]
            self.pair_counts[ctx][seq[i] + seq[j]] += 1
            par = parent.get(i)
            if par is not None and par == i - 1 and p[par] == j + 1:
                self.stack_trans[ptype(seq[par], seq[p[par]])][
                    ptype(seq[i], seq[j])] += 1
            if ctx == 'closing_hairpin' and j - i - 1 == 4:
                self.tetraloops[seq[i:j + 1]] += 1
        for i, ctx in unp_ctx.items():
            self.base_counts[ctx][seq[i]] += 1
        return True

    def _logp(self, counter, key, k):
        tot = sum(counter.values())
        return math.log((counter.get(key, 0) + self.alpha)
                        / (tot + self.alpha * k))

    _ctx_cache = {}

    def gain(self, seq, struct):
        """Log-likelihood gain vs uniform (pairs 1/6, bases 1/4).
        Positive = looks like our solved solutions."""
        if struct not in SolvedPrior._ctx_cache:
            SolvedPrior._ctx_cache[struct] = contexts(struct)
        p, pair_ctx, unp_ctx, _ = SolvedPrior._ctx_cache[struct]
        g = 0.0
        for i, ctx in pair_ctx.items():
            g += self._logp(self.pair_counts[ctx], seq[i] + seq[p[i]], 6) \
                - math.log(1 / 6)
        for i, ctx in unp_ctx.items():
            g += self._logp(self.base_counts[ctx], seq[i], 4) \
                - math.log(1 / 4)
        return g

    def shuffled(self, seed=7):
        """Control: context labels permuted (same marginals, no signal)."""
        rng = random.Random(seed)
        other = SolvedPrior(self.alpha)
        other.n_solved, other.total_nt = self.n_solved, self.total_nt
        for src, dst in ((self.pair_counts, other.pair_counts),
                         (self.base_counts, other.base_counts)):
            keys = list(src)
            perm = keys[:]
            rng.shuffle(perm)
            if perm == keys and len(keys) > 1:
                perm = perm[1:] + perm[:1]
            for k, pk in zip(keys, perm):
                dst[k] = Counter(src[pk])
        other.tetraloops = Counter(self.tetraloops)
        other.stack_trans = defaultdict(Counter, {
            k: Counter(v) for k, v in self.stack_trans.items()})
        return other

    def export_counts(self):
        def freq(counter, keys):
            tot = sum(counter.values()) or 1
            return {k: round(counter.get(k, 0) / tot, 4) for k in keys}
        return {
            'n_solved': self.n_solved, 'total_nt': self.total_nt,
            'pair_freq_by_context': {
                c: freq(self.pair_counts[c], [a + b for a, b in PAIR])
                for c in sorted(self.pair_counts)},
            'base_freq_by_context': {
                c: freq(self.base_counts[c], list(BASES))
                for c in sorted(self.base_counts)},
            'stack_transition_freq': {
                c: freq(self.stack_trans[c], ['GC', 'AU', 'GU'])
                for c in sorted(self.stack_trans)},
            'top_tetraloop_motifs': [
                [m, n] for m, n in self.tetraloops.most_common(12)],
            'mean_gc_pair_frac': round(
                sum(self.gc_frac) / max(1, len(self.gc_frac)), 4),
            'mean_gu_pair_frac': round(
                sum(self.gu_frac) / max(1, len(self.gu_frac)), 4),
            'note': 'aggregate counts only; no sequences/structures',
        }


def load_solved_home():
    """Home solved records (exact lists). Sequences stay home."""
    root = os.path.expanduser('~/workspace/sandbox')
    solved, seen = [], set()
    files = [f'eterna-points{n}-20261216/candidates.json'
             for n in range(2, 8)] + [
        'eterna-all-20261216/verified_candidates.json',
        'eterna-round-20261217/verified_candidates.json']
    for rel in files:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        d = json.load(open(path))
        entries = d.get('exact', []) if isinstance(d, dict) else d
        for x in entries:
            seq, struct = x.get('seq'), x.get('struct')
            if not seq or not struct or len(seq) != len(struct):
                continue
            key = (str(x.get('id')), seq)
            if key in seen:
                continue
            seen.add(key)
            solved.append({'id': str(x.get('id')), 'title': x.get('title'),
                           'seq': seq, 'struct': struct})
    return solved


# ---- exact evaluator (Turner1999 dangles=1), candidate-only ----
def parse_cons(cons):
    return {k: int(v) for k, v in re.findall(r'([A-Z_]+),(\d+)', cons or '')}


class Ctx:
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
                if opts:
                    s[i], s[j] = opts[0]
        for i, b in self.locked.items():
            s[i] = b
        return ''.join(s)

    def lock_viol(self, seq):
        return sum(1 for i, b in self.locked.items() if seq[i] != b)


class ExactEval:
    def __init__(self, ctx):
        import ViennaRNA as vr
        self.vr = vr
        vr.params_load_RNA_Turner1999()
        self.md = vr.md(); self.md.dangles = 1; self.md.temperature = 37.0
        self.ctx = ctx; self.cache = {}

    def evaluate(self, seq):
        if seq in self.cache:
            return self.cache[seq]
        ctx = self.ctx
        fc = self.vr.fold_compound(seq, self.md)
        te = fc.eval_structure(ctx.struct)
        ns, ne = fc.mfe()
        np_ = pairs_of(ns)
        bp = sum(1 for i, j in ctx.pairs if np_.get(i) != j)
        extra = sum(1 for i, j in np_.items()
                    if i < j and ctx.p.get(i) != j)
        counts = Counter(ptype(seq[i], seq[j]) for i, j in ctx.pairs)
        viol, c = 0, ctx.cons
        if 'GC' in c and counts['GC'] > c['GC']:
            viol += counts['GC'] - c['GC']
        if 'GU' in c and counts['GU'] < c['GU']:
            viol += c['GU'] - counts['GU']
        if 'AU' in c and counts['AU'] < c['AU']:
            viol += c['AU'] - counts['AU']
        lv = ctx.lock_viol(seq)
        run = cur = 1
        for i in range(1, len(seq)):
            cur = cur + 1 if seq[i] == seq[i - 1] else 1
            run = max(run, cur)
        delta = round(te - ne, 2)
        exact = (ns == ctx.struct and abs(te - ne) <= 0.05
                 and viol == 0 and lv == 0)
        g = dict(delta=delta, bp=bp, extra=extra, viol=viol, lock_viol=lv,
                 max_run=run, exact=exact, submit=False)
        g['cost'] = round(max(0.0, te - ne) + 3 * bp + 1.0 * extra
                          + 8 * viol + 100 * lv, 3)
        if exact:
            margin = None
            for x in fc.subopt(150):
                if x.structure != ctx.struct:
                    margin = round(x.energy - te, 2)
                    break
            g['margin'] = 1.5 if margin is None else margin
            g['unique_exact'] = bool(g['margin'] > 0 and run < len(seq))
            if not g['unique_exact']:
                g['cost'] = round(g['cost'] + 0.5, 3)  # tie penalty
        else:
            g['margin'] = round(-(te - ne), 2) if bp == 0 else None
            g['unique_exact'] = False
        self.cache[seq] = g
        return g


def anneal(ctx, ev, seed_seq, prior, weight, budget_s, rng):
    """Floor-seeded anneal; objective cost - weight*prior_gain."""
    seq = ctx.enforce(seed_seq)
    g = ev.evaluate(seq)
    gain = prior.gain(seq, ctx.struct) if prior else 0.0
    cur_obj = g['cost'] - weight * gain
    best_seq, best = seq, g
    evals = 1
    t0 = time.time()
    while time.time() - t0 < budget_s:
        frac = (time.time() - t0) / budget_s
        temp = max(0.02, 0.6 * (0.03 ** frac))
        s = list(seq)
        if ctx.pairs and (not ctx.unpaired or rng.random() < 0.75):
            i, j = rng.choice(ctx.pairs)
            opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
            if not opts:
                continue
            s[i], s[j] = rng.choice(opts)
        else:
            w = rng.choice(ctx.unpaired)
            s[w] = rng.choice([b for b in BASES if b != s[w]])
        cand = ctx.enforce(''.join(s))
        if cand == seq:
            continue
        cg = ev.evaluate(cand); evals += 1
        cgain = prior.gain(cand, ctx.struct) if prior else 0.0
        obj = cg['cost'] - weight * cgain
        if obj <= cur_obj or rng.random() < math.exp(
                -(obj - cur_obj) / temp):
            seq, cur_obj = cand, obj
        if (cg['viol'], cg['cost']) < (best['viol'], best['cost']):
            best_seq, best = cand, cg
    return best_seq, best, evals
