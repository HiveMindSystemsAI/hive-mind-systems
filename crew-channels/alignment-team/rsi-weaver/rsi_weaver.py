#!/usr/bin/env python3
"""RSI Weaver — weight learning on top of the Weaver/combined-v2 codes.

Ray direction 2026-12-18: improve RSI on top of code Weaver, after
combined-v2. Capability/chaos/woven/Higgs lane weights LEARN from real
outcomes only; anti-stuck kicks; exact Turner1999 gate decides.

What is new vs combined-v2 / capability_matrix / chaos / woven / Higgs:
- One shared candidate, lanes woven step-by-step: each step Thompson-
  samples a lane (pair / chaos / woven-component / higgs-mass /
  tetraloop / internal-GA / anti-tie / combined_v2 composite) from
  Beta posteriors, applies that lane's move, Metropolis-accepts.
- Posteriors are seeded ONLY from observed real result rows
  (learn_from_rows: cost vs prior floor, equal-budget runs). No
  invented outcomes. Tying the floor is weak-negative evidence
  (beta += 0.5), worse is beta += 1, improving is alpha += 1+gain.
- Online learning inside a run: a lane that produces a new best is
  credited; lanes used through a stuck window are debited and the
  anti-stuck detector fires a logistic-chaos kick whose amplitude
  grows with stuck depth, with weight forgetting (decay to prior)
  and raised exploration. Stuck cycling is the enemy (Ray).
- Higgs analogy weight (objective term) starts at 0 — the real
  ablation falsifier triggered (on/off/shuffled all tied) — and can
  only rise, capped, when the higgs lane records a REAL floor
  improvement. Analogy never softens the gate.
- Exact gate unchanged: ViennaRNA Turner1999, dangles=1, 37C;
  unique_exact = delta0 bp0 extra0 viol0 lock_viol0 margin>0
  (real rival subopt) run<N. Ties never pass. Candidate-only,
  submit=False; this module never submits.

Falsifiers (stated before running):
F1: rsi_weaver beats no prior floor at equal budget vs baseline and
    fixed combined_v2 -> weight learning is not earning its keep;
    keep anti-stuck detector + evaluator, retire Thompson weaving.
F2: learned weights collapse to one lane (>90% of steps) with no
    floor beat -> exploration floor failed; retune epsilon/decay.
F3: higgs analogy_weight > 0 without a recorded real improvement
    -> bug, gate-adjacent; must never happen (tested).
"""
import json, math, os, random, re, time
import ViennaRNA as vr

PAIR = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
        ('G', 'U'), ('U', 'G')]
TETRALOOPS = ["CGAAAG", "CGAGAG", "CGAUAG", "CGCUAG", "CUUCGG",
              "UUUCGG", "GGGGAC", "GUGAAC", "GGAAAC", "GGAGAC",
              "UGAAAG"]
LANES = ('pair', 'chaos', 'woven', 'higgs', 'tetraloop',
         'internal_ga', 'anti_tie', 'combined_v2')
# Historical variant names -> weaver lanes (observed rows only).
LANE_ALIASES = {'baseline': 'pair', 'baseline-anneal': 'pair',
                'chaos': 'chaos', 'woven': 'woven',
                'weaver-dream': 'woven', 'higgs': 'higgs',
                'combined': 'combined_v2',
                'combined_v2': 'combined_v2',
                'combined_v2_noed': 'combined_v2',
                'anti-tie': 'anti_tie', 'riemann-stride': 'chaos',
                'locks-first': 'pair', 'basin-escape': 'chaos'}
EPSILON = 0.02          # exploration floor per lane
STUCK_EVALS = 300       # evals without new best -> anti-stuck kick
ANALOGY_CAP = 0.25
ANALOGY_STEP = 0.05
PRIOR_ALPHA, PRIOR_BETA = 1.0, 3.0  # skeptical prior: tied-best mean 0.25
# Known prior floors for closest Hard targets (observed, Dec 18 cycles);
# lets history rows without floor_cost still teach honestly.
FLOOR_BY_ID = {6503087: 2.2, 6262199: 2.7, 7080667: 3.0,
               6338461: 3.16, 7995534: 3.6}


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
        return [(i, j) for i, j in self.pairs
                if j - i - 1 == 4
                and all(k not in self.p for k in range(i + 1, j))]

    def internal_blocks(self):
        out = []
        for i, j in self.pairs:
            if i + 3 < j - 3 and self.p.get(i + 3) == j - 3 and \
                    all(k not in self.p
                        for k in (i + 1, i + 2, j - 2, j - 1)):
                out.append((i, j))
        return out


class ExactEval:
    """Turner1999 dangles=1 evaluator: cost + real rival margin."""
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


class LaneWeights:
    """Beta posteriors per lane, learned from real outcomes only."""
    def __init__(self, lanes=LANES):
        self.stats = {l: dict(alpha=PRIOR_ALPHA, beta=PRIOR_BETA, improved=0, tied=0,
                              worse=0, evals=0, steps=0, kicks=0)
                      for l in lanes}
        self.analogy_weight = 0.0   # Higgs objective weight; earns up
        self.history_rows = 0

    def record(self, lane, outcome, gain=0.0, evals=0):
        if lane not in self.stats:
            raise ValueError(f'unknown lane {lane}')
        if outcome not in ('improved', 'tied', 'worse'):
            raise ValueError(f'bad outcome {outcome}')
        s = self.stats[lane]
        s[outcome] += 1
        s['evals'] += int(evals)
        if outcome == 'improved':
            s['alpha'] += 1.0 + min(2.0, max(0.0, gain))
            if lane == 'higgs':
                self.analogy_weight = min(
                    ANALOGY_CAP, self.analogy_weight + ANALOGY_STEP)
        elif outcome == 'tied':
            s['beta'] += 0.5
        else:
            s['beta'] += 1.0
            if lane == 'higgs':
                self.analogy_weight = max(
                    0.0, self.analogy_weight - ANALOGY_STEP)
        return s

    def learn_from_rows(self, rows):
        """Rows: observed result dicts with variant/lane, cost,
        floor_cost (equal-budget real runs). Anything else refused."""
        learned = 0
        for r in rows:
            name = r.get('variant') or r.get('lane') or r.get('strategy')
            lane = LANE_ALIASES.get(name)
            floor = r.get('floor_cost', FLOOR_BY_ID.get(r.get('id')))
            if lane is None or 'cost' not in r or floor is None:
                continue
            r = dict(r, floor_cost=floor)
            if r['cost'] < r['floor_cost'] - 1e-9:
                outcome, gain = 'improved', r['floor_cost'] - r['cost']
            elif r['cost'] > r['floor_cost'] + 1e-9:
                outcome, gain = 'worse', 0.0
            else:
                outcome, gain = 'tied', 0.0
            self.record(lane, outcome, gain=gain,
                        evals=r.get('evals', 0))
            learned += 1
        self.history_rows += learned
        return learned

    def mean(self, lane):
        s = self.stats[lane]
        return s['alpha'] / (s['alpha'] + s['beta'])

    def sample_lane(self, rng, epsilon=EPSILON):
        """Thompson sample with an exploration floor: no lane ever
        starves, no lane collapses the weave (F2)."""
        if rng.random() < epsilon * len(self.stats):
            return rng.choice(list(self.stats))
        best, best_v = None, -1.0
        for lane, s in self.stats.items():
            v = rng.betavariate(s['alpha'], s['beta'])
            if v > best_v:
                best, best_v = lane, v
        return best

    def decay_to_prior(self, keep=0.98):
        """Forgetting on anti-stuck kick: stale certainty loosens."""
        for s in self.stats.values():
            s['alpha'] = PRIOR_ALPHA + (s['alpha'] - PRIOR_ALPHA) * keep
            s['beta'] = PRIOR_BETA + (s['beta'] - PRIOR_BETA) * keep

    def snapshot(self):
        return {l: dict(s, mean=round(self.mean(l), 4))
                for l, s in self.stats.items()}


class AntiStuck:
    """Detector: no new best for STUCK_EVALS evals -> kick, amplitude
    grows with stuck depth. Logistic-map deterministic chaos."""
    def __init__(self, threshold=STUCK_EVALS, seed=20261218):
        self.threshold = threshold
        self.since_best = 0
        self.kicks = 0
        self.z = ((seed % 997) + 1.0) / 999.0
        if self.z in (0.25, 0.5, 0.75):
            self.z = 0.371

    def step(self, improved_best):
        self.z = 4.0 * self.z * (1.0 - self.z)
        if self.z < 1e-6 or self.z > 1.0 - 1e-6:
            self.z = 0.317
        if improved_best:
            self.since_best = 0
            return None
        self.since_best += 1
        if self.since_best >= self.threshold:
            self.kicks += 1
            depth = self.kicks
            self.since_best = 0
            burst = 1 + int(self.z * (3 + depth))
            return dict(kick=self.kicks, burst=burst,
                        temp=0.1 + 0.2 * self.z + 0.15 * depth)
        return None


def run_weaver(target, budget_s=15.0, seed=20261218, weights=None):
    """RSI Weaver run: Thompson-woven lanes on one shared candidate,
    online weight learning, anti-stuck kicks. Floor-seeded, locks
    first, candidate-only."""
    ctx = RealCtx(target); ev = ExactEval(ctx)
    rng = random.Random(seed + 777)
    w = weights or LaneWeights()
    comps = ctx.components()
    tetra = ctx.tetraloop_blocks()
    internal = ctx.internal_blocks()
    cur = ctx.enforce(target['floor_seq'])
    cg = ev.evaluate(cur)
    best, bestg = cur, cg
    mass = [1.0] * len(ctx.struct)
    stuck = AntiStuck(seed=seed)
    evals, lane_steps, window_lanes = 0, {}, {}
    t0 = time.time()

    def set_pair(s, i, j):
        opts = [o for o in ctx.allowed(i, j) if o != (s[i], s[j])]
        if opts:
            s[i], s[j] = rng.choice(opts); return True
        return False

    def objective(g):
        o = g['cost'] + 0.1 * g['syn_pen']
        if g['delta'] <= 0.05 and (g['bp'] + g['extra']) > 0:
            o += 1.5  # tie-class penalty: delta0 alone is not progress
        if w.analogy_weight > 0 and g.get('margin') is not None:
            o += w.analogy_weight * max(0.0, -g['margin'])
        return o

    def apply_lane(s, lane, frac, kick):
        """One lane move on list s. Returns temperature."""
        frust = set(cg['frustrated'])
        if lane == 'pair':
            i, j = rng.choice(ctx.pairs); set_pair(s, i, j)
            return 0.35
        if lane == 'chaos' or kick:
            burst = kick['burst'] if kick else 1 + int(stuck.z * 3)
            for i, j in rng.sample(ctx.pairs,
                                   min(len(ctx.pairs), burst)):
                set_pair(s, i, j)
            return kick['temp'] if kick else 0.15 + 1.2 * stuck.z
        if lane == 'anti_tie':
            cand = [(i, j) for i, j in ctx.pairs
                    if i in frust or j in frust] or ctx.pairs
            i, j = rng.choice(cand); set_pair(s, i, j)
            return 0.2
        if lane == 'higgs':
            for i in range(len(s)):
                if i in ctx.locked:
                    continue
                mass[i] = max(0.2, mass[i] * 0.55) if i in frust \
                    else min(6.0, mass[i] + 0.35)
            cand_pos = [i for i, j in ctx.pairs]
            i = rng.choices(cand_pos,
                            weights=[1.0 / mass[i] for i in cand_pos],
                            k=1)[0]
            set_pair(s, i, ctx.p[i])
            return max(0.05, 0.6 * (0.05 ** frac))
        if lane == 'tetraloop' and tetra:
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
            return max(0.05, 0.6 * (0.05 ** frac))
        if lane == 'internal_ga' and internal:
            i, j = rng.choice(internal)
            if i + 1 not in ctx.locked and j - 1 not in ctx.locked \
                    and rng.random() < 0.6:
                s[i + 1] = 'G'; s[j - 1] = 'A'
            else:
                set_pair(s, i, j)
            return max(0.05, 0.6 * (0.05 ** frac))
        # woven / combined_v2: mass-weighted component + neighbour
        for i in range(len(s)):
            if i in ctx.locked:
                continue
            mass[i] = max(0.2, mass[i] * 0.5) if i in frust \
                else min(6.0, mass[i] + 0.4)
        cw = [max([1.0 / mass[u] for u in c if u not in ctx.locked]
                  or [0.1]) for c in comps]
        comp = rng.choices(comps, weights=cw, k=1)[0]
        chosen = [comp]
        adj_pos = {u + d for u in comp for d in (-1, 1)
                   if 0 <= u + d < len(s)}
        neigh = [c for c in comps if c is not comp
                 and any(u in adj_pos for u in c)]
        if neigh and rng.random() < 0.65:
            nw = [max([1.0 / mass[u] for u in c
                       if u not in ctx.locked] or [0.1])
                  for c in neigh]
            chosen.append(rng.choices(neigh, weights=nw, k=1)[0])
        for comp in chosen:
            for i in comp:
                if i in ctx.p and i < ctx.p[i] and rng.random() < 0.7:
                    set_pair(s, i, ctx.p[i])
                elif i not in ctx.locked and i not in ctx.p:
                    s[i] = rng.choice('AAAU')
        if lane == 'combined_v2' and rng.random() < 0.25 and tetra:
            i, j = rng.choice(tetra); set_pair(s, i, j)
        return max(0.05, 0.6 * (0.05 ** frac))

    cur_obj = objective(cg)
    while time.time() - t0 < budget_s:
        frac = (time.time() - t0) / budget_s
        lane = w.sample_lane(rng)
        s = list(cur)
        temp = apply_lane(s, lane, frac, None)
        cand = ctx.enforce(''.join(s))
        if cand == cur:
            continue
        g = ev.evaluate(cand); evals += 1
        lane_steps[lane] = lane_steps.get(lane, 0) + 1
        w.stats[lane]['steps'] += 1
        window_lanes[lane] = window_lanes.get(lane, 0) + 1
        if g['viol'] > 0:
            continue  # hard constraint reject, all lanes
        if g.get('exact'):
            gm = ev.evaluate(cand, want_rival=True)
            if gm.get('unique_exact'):
                best, bestg = cand, gm
                w.record(lane, 'improved',
                         gain=max(0.0, target['floor_cost'] - gm['cost']))
                break
        o = objective(g)
        if o <= cur_obj or rng.random() < math.exp(
                -(o - cur_obj) / max(temp, 0.01)):
            cur, cg, cur_obj = cand, g, o
        improved = rank_key(g) < rank_key(bestg)
        if improved:
            gain = max(0.0, bestg['cost'] - g['cost'])
            best, bestg = cand, g
            w.record(lane, 'improved', gain=gain)
            window_lanes = {}
        kick = stuck.step(improved)
        if kick:
            # Debit lanes that cycled stuck, loosen certainty, kick.
            for l in window_lanes:
                w.stats[l]['beta'] += 0.25
                w.stats[l]['kicks'] += 1
            window_lanes = {}
            w.decay_to_prior()
            s = list(best)
            ktemp = apply_lane(s, 'chaos', frac, kick)
            cand = ctx.enforce(''.join(s))
            if cand != cur:
                g = ev.evaluate(cand); evals += 1
                if g['viol'] == 0:
                    if g.get('exact'):
                        gm = ev.evaluate(cand, want_rival=True)
                        if gm.get('unique_exact'):
                            best, bestg = cand, gm; break
                    cur, cg = cand, g
                    cur_obj = objective(g)
                    if rank_key(g) < rank_key(bestg):
                        best, bestg = cand, g

    final = ev.evaluate(best, want_rival=True)
    total_steps = max(1, sum(lane_steps.values()))
    return dict(id=target['id'], title=target['title'],
                variant='rsi_weaver', floor_cost=target['floor_cost'],
                cost=final['cost'], delta=final['delta'],
                bp=final['bp'], extra=final['extra'],
                viol=final['viol'], lock_viol=final['lock_viol'],
                margin=final.get('margin'),
                unique_exact=bool(final.get('unique_exact')),
                seq=best, evals=evals, lane_steps=lane_steps,
                lane_share={l: round(n / total_steps, 4)
                            for l, n in lane_steps.items()},
                kicks=stuck.kicks,
                analogy_weight=w.analogy_weight,
                weights=w.snapshot(),
                seconds=round(time.time() - t0, 1), submit=False)


def load_targets(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'targets.json')
    return json.load(open(path))


if __name__ == '__main__':
    for t in load_targets():
        print(t['title'], t['len'], 'floor', t['floor_cost'])
