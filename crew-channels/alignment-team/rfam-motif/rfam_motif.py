#!/usr/bin/env python3
"""Rfam public-motif graft lane for real Hard Eterna targets.

Ray direction 2026-12-18: use virus/RNA database research to generate
solving codes. Safety scope, stated plainly:
- Source is ONLY the home matrix-library Rfam seed pack
  (rfam_seeds_v1, Rfam 15.1 seed alignments, CC0): 5S rRNA (RF00001),
  hammerhead ribozyme type III (RF00008), tRNA (RF00005), purine
  riboswitch aptamer (RF00167). No pathogen/virus sequences, no
  pathogen engineering, no medical claims. Motifs are short unpaired
  loop/bulge/junction runs from natural non-coding RNA consensus.
- Grafts touch UNPAIRED positions only; target pairs and locks are
  never mutated by a graft. Candidate-only, submit=False.
- Exact gate unchanged: ViennaRNA Turner1999, dangles=1, 37C;
  unique green = delta0 bp0 extra0 viol0 lock_viol0 margin>0
  (real rival subopt) run<N. Ties never pass.
- Control lane `shuffled_motif` grafts the same motifs with bases
  shuffled, so motif *content* is separated from "any unpaired
  change". Baseline is pair-flip annealing (combined-v2 baseline).

Falsifiers (stated before running):
F1: if rfam_graft beats no prior floor at equal budget vs baseline,
    retire it as a Hard lane (keep motif extractor as infrastructure).
F2: if rfam_graft does not beat shuffled_motif on any target,
    motif content carries no signal here; do not claim database
    research helped the solver.
"""
import json, math, os, random, re, time
import ViennaRNA as vr

PAIR = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
        ('G', 'U'), ('U', 'G')]
VARIANTS = ('baseline', 'rfam_graft', 'shuffled_motif')
HERE = os.path.dirname(os.path.abspath(__file__))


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


# ---- Rfam motif extraction (safe public motifs only) ----

def unpaired_runs(struct):
    """[(start, length)] of maximal '.' runs."""
    runs, i, n = [], 0, len(struct)
    while i < n:
        if struct[i] == '.':
            j = i
            while j < n and struct[j] == '.':
                j += 1
            runs.append((i, j - i)); i = j
        else:
            i += 1
    return runs


def extract_motifs(seeds):
    """Motif bank: {length: [seq,...]} from unpaired consensus runs,
    length 1..8, AUGC only. Provenance kept per motif source family."""
    bank = {}
    for rec in seeds:
        seq, db = rec['consensus_sequence'], rec['dotbracket_a']
        if len(seq) != len(db):
            continue
        for start, ln in unpaired_runs(db):
            if 1 <= ln <= 8:
                m = seq[start:start + ln]
                if set(m) <= set('AUGC'):
                    bank.setdefault(ln, []).append(
                        (m, rec['family_accession']))
    return bank


def load_bank(path=None):
    seeds = json.load(open(path or os.path.join(HERE, 'rfam_seeds.json')))
    return extract_motifs(seeds), seeds


# ---- Real target context + exact evaluator (combined-v2 logic) ----

class RealCtx:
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
        # contiguous unpaired runs (graft landing pads), locks excluded
        self.runs = [(s, ln) for s, ln in unpaired_runs(self.struct)
                     if all(s + k not in self.locked for k in range(ln))]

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
    """Turner1999 dangles=1 evaluator: cost, rival margin."""
    def __init__(self, ctx):
        vr.params_load_RNA_Turner1999()
        self.md = vr.md(); self.md.dangles = 1
        self.md.temperature = 37.0
        self.ctx = ctx; self.cache = {}

    def evaluate(self, seq, want_rival=False):
        hit = self.cache.get(seq)
        if hit and (not want_rival or 'margin' in hit):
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
                 exact=exact, submit=False)
        g['cost'] = round(max(0.0, te - ne) + 3 * bp + 1.0 * extra
                          + 8 * viol + 100 * lv, 3)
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
    return (g['viol'], g['cost'], g['delta'],
            -(g.get('margin') or -99))


def graft(seq, ctx, bank, rng, shuffle=False):
    """Graft one Rfam unpaired motif onto a same-length unpaired run.
    Pairs/locks untouched. Returns (new_seq, family) or (seq, None)."""
    pads = [(s, ln) for s, ln in ctx.runs if bank.get(ln)]
    if not pads:
        return seq, None
    s0, ln = rng.choice(pads)
    motif, fam = rng.choice(bank[ln])
    if shuffle:
        m = list(motif); rng.shuffle(m); motif = ''.join(m)
    out = list(seq)
    out[s0:s0 + ln] = list(motif)
    return ''.join(out), fam


def run_variant(target, variant, budget_s=20.0, seed=20261218):
    assert variant in VARIANTS
    ctx = RealCtx(target); ev = ExactEval(ctx)
    bank, _ = load_bank()
    rng = random.Random(seed + sum(map(ord, variant)))
    cur = ctx.enforce(target['floor_seq'])
    cg = ev.evaluate(cur)
    best, bestg = cur, cg
    evals, moves = 0, {}
    t0 = time.time()

    def set_pair(s, i, j):
        opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
        if opts:
            s[i], s[j] = rng.choice(opts); return True
        return False

    while time.time() - t0 < budget_s:
        s = list(cur); move = 'pair'
        if variant != 'baseline' and rng.random() < 0.5:
            cand, fam = graft(cur, ctx, bank, rng,
                              shuffle=(variant == 'shuffled_motif'))
            if fam is not None and cand != cur:
                s = list(cand); move = 'graft:' + fam
            else:
                i, j = rng.choice(ctx.pairs); set_pair(s, i, j)
        else:
            i, j = rng.choice(ctx.pairs); set_pair(s, i, j)
        cand = ctx.enforce(''.join(s))
        g = ev.evaluate(cand); evals += 1
        moves[move] = moves.get(move, 0) + 1
        if g['viol'] == 0 and (g['cost'] <= cg['cost'] or
                rng.random() < math.exp(-(g['cost'] - cg['cost']) / 0.35)):
            cur, cg = cand, g
        if rank_key(g) < rank_key(bestg):
            best, bestg = cand, g
    bg = ev.evaluate(best, want_rival=True)
    return dict(title=target['title'], id=target['id'], variant=variant,
                floor_cost=target['floor_cost'], cost=bg['cost'],
                delta=bg['delta'], bp=bg['bp'], extra=bg['extra'],
                viol=bg['viol'], lock_viol=bg['lock_viol'],
                margin=bg.get('margin'), exact=bg['exact'],
                unique_exact=bg.get('unique_exact', False),
                seq=best, evals=evals, moves=moves, submit=False)


def load_targets(path=None):
    return json.load(open(path or os.path.join(HERE, 'targets.json')))
