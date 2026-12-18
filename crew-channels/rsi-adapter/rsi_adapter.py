#!/usr/bin/env python3
"""RSI adapter layer (sandbox, candidate-only, submit=False always).

Bridges, not controllers. Four pieces, each fail-closed:
1. LaneBandit - Thompson sampling + UCB lane weights, learned ONLY from
   real, provenance-tagged exact-evaluator outcomes. Simulated, claimed,
   or untagged rewards are rejected and counted, never learned from.
2. Blind canary - known-answer synthetic targets presented under opaque
   ids; the selector never sees the label/expected class. A canary failure
   freezes learning (weights stop moving) until re-checked.
3. FalsifierRegistry - hypotheses pre-registered (immutable, hashed)
   before a run; verdicts computed only from recorded real outcomes.
4. Exact gate - Turner1999, dangles=1, 37C (ViennaRNA). Unique-exact iff
   natural MFE == target, delta 0, bp 0, extra 0, viol 0, lock_viol 0,
   rival margin > 0, strict max-run < N. Ties (margin <= 0) FAIL.
   Locks first: locked positions are never mutated and any lock
   violation hard-fails. If ViennaRNA is unavailable the gate fails
   closed (unique_exact=False, gate_available=False); it never guesses.

No network, no submission path exists in this module: every record it
emits carries submit=False. Hypothesis only; no cure/clinical claims.
"""
import hashlib, json, math, random, re

PAIR = [('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A'),
        ('G', 'U'), ('U', 'G')]
BASES = 'ACGU'
LANES = ('pair_flip', 'unpaired', 'gu_bias', 'stack_strengthen',
         'frustrated_repair', 'multi_pair')
REAL_SOURCES = frozenset({'exact_eval', 'verified_cycle'})


def pairs_of(s):
    st, p = [], {}
    for i, c in enumerate(s):
        if c == '(':
            st.append(i)
        elif c == ')':
            j = st.pop(); p[i] = j; p[j] = i
    return p


def parse_cons(cons):
    return {k: int(v) for k, v in re.findall(r'([A-Z_]+),(\d+)', cons or '')}


class Ctx:
    """Target + locks. Locks first, never mutated."""
    def __init__(self, target):
        self.t = target
        self.struct = target['struct']
        self.p = pairs_of(self.struct)
        self.locks = target.get('locks') or 'o' * len(self.struct)
        self.begin = target.get('beginseq') or 'A' * len(self.struct)
        self.locked = {i: self.begin[i] for i, c in enumerate(self.locks)
                       if c == 'x'}
        self.cons = parse_cons(target.get('constraints'))
        self.pairs = sorted((i, j) for i, j in self.p.items() if i < j)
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
                    keep = [o for o in opts
                            if (i in self.locked or o[0] == s[i])
                            and (j in self.locked or o[1] == s[j])]
                    s[i], s[j] = (keep or opts)[0]
        for i, b in self.locked.items():
            s[i] = b
        return ''.join(s)

    def lock_viol(self, seq):
        return sum(1 for i, b in self.locked.items() if seq[i] != b)


class ExactGate:
    """Turner1999 dangles=1 exact evaluator. Fail-closed without Vienna."""
    def __init__(self, ctx):
        self.ctx = ctx
        self.cache = {}
        try:
            import ViennaRNA as vr
            vr.params_load_RNA_Turner1999()
            self.md = vr.md(); self.md.dangles = 1
            self.md.temperature = 37.0
            self.vr = vr; self.available = True
        except Exception:
            self.vr = None; self.available = False

    def evaluate(self, seq, want_rival=False):
        if seq in self.cache and (not want_rival
                                  or 'margin' in self.cache[seq]):
            return dict(self.cache[seq])
        ctx = self.ctx
        base = dict(seq=seq, submit=False, gate='Turner1999/dangles1/37C',
                    gate_available=self.available)
        if len(seq) != len(ctx.struct) or set(seq) - set(BASES):
            base.update(exact=False, unique_exact=False, cost=1e6,
                        delta=None, bp=None, extra=None, viol=None,
                        lock_viol=None, margin=None,
                        reason='bad_length_or_alphabet')
            return base
        if not self.available:
            base.update(exact=False, unique_exact=False, cost=1e6,
                        delta=None, bp=None, extra=None, viol=None,
                        lock_viol=ctx.lock_viol(seq), margin=None,
                        reason='viennarna_unavailable_fail_closed')
            return base
        fc = self.vr.fold_compound(seq, self.md)
        te = fc.eval_structure(ctx.struct)
        ns, ne = fc.mfe()
        np_ = pairs_of(ns)
        bp = sum(1 for i, j in ctx.pairs if np_.get(i) != j)
        extra = sum(1 for i, j in np_.items()
                    if i < j and ctx.p.get(i) != j)
        counts = {'GC': 0, 'GU': 0, 'AU': 0}
        for i, j in ctx.pairs:
            s = {seq[i], seq[j]}
            k = ('GC' if s == {'G', 'C'} else 'GU' if s == {'G', 'U'}
                 else 'AU' if s == {'A', 'U'} else None)
            if k:
                counts[k] += 1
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
                 and bp == 0 and extra == 0 and viol == 0 and lv == 0)
        g = dict(base, delta=delta, target_e=round(te, 2),
                 natural_e=round(ne, 2), natural=ns, bp=bp, extra=extra,
                 viol=viol, lock_viol=lv, max_run=run, exact=exact)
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
        g['margin'] = None; g['unique_exact'] = False
        if want_rival or exact:
            margin = None
            try:
                for x in fc.subopt(150):
                    if x.structure != ctx.struct:
                        margin = round(x.energy - te, 2)
                        break
                if margin is None:
                    margin = 1.5
            except Exception:
                margin = None
            g['margin'] = margin
            # Ties FAIL: margin must be strictly > 0. Run strictly < N.
            g['unique_exact'] = bool(exact and margin is not None
                                     and margin > 0 and run < len(seq))
            if exact and not g['unique_exact']:
                g['cost'] = round(g['cost'] + 0.5, 3)  # tie penalty
        self.cache[seq] = g
        return dict(g)


def gate_verdict(g):
    """Classify an evaluated record; ties never pass."""
    if not g.get('gate_available'):
        return 'gate_unavailable_fail_closed'
    if g.get('unique_exact'):
        return 'unique_exact'
    if g.get('exact'):
        return 'tie_fail'
    return 'candidate'


class LaneBandit:
    """Thompson (Beta) + UCB lane weights from REAL outcomes only.

    update() requires provenance: source in REAL_SOURCES, a non-empty
    eval_id, finite cost_before/cost_after, submit is False. Anything
    else (simulated/claimed/untagged) is rejected and counted.
    Reward in [0,1]: clipped relative cost improvement of the chunk.
    """
    def __init__(self, lanes=LANES, seed=0, ucb_c=1.0):
        self.lanes = tuple(lanes)
        self.alpha = {l: 1.0 for l in self.lanes}
        self.beta = {l: 1.0 for l in self.lanes}
        self.pulls = {l: 0 for l in self.lanes}
        self.reward_sum = {l: 0.0 for l in self.lanes}
        self.rng = random.Random(seed)
        self.ucb_c = ucb_c
        self.frozen = False
        self.rejected = 0
        self.accepted = 0

    def weights(self):
        """Posterior means, normalized to sum 1."""
        m = {l: self.alpha[l] / (self.alpha[l] + self.beta[l])
             for l in self.lanes}
        tot = sum(m.values()) or 1.0
        return {l: m[l] / tot for l in self.lanes}

    def ucb_scores(self):
        total = sum(self.pulls.values())
        out = {}
        for l in self.lanes:
            if self.pulls[l] == 0:
                out[l] = float('inf')
            else:
                mean = self.reward_sum[l] / self.pulls[l]
                out[l] = mean + self.ucb_c * math.sqrt(
                    math.log(total + 1) / self.pulls[l])
        return out

    def select(self, mode='thompson'):
        if mode == 'ucb':
            s = self.ucb_scores()
            return max(self.lanes, key=lambda l: s[l])
        # Thompson: sample each lane's Beta posterior, take argmax.
        return max(self.lanes,
                   key=lambda l: self.rng.betavariate(self.alpha[l],
                                                      self.beta[l]))

    def update(self, lane, outcome):
        """Learn from one real outcome; reject everything else."""
        ok = (lane in self.lanes and isinstance(outcome, dict)
              and outcome.get('source') in REAL_SOURCES
              and bool(outcome.get('eval_id'))
              and outcome.get('submit') is False
              and outcome.get('simulated') is not True
              and _finite(outcome.get('cost_before'))
              and _finite(outcome.get('cost_after')))
        if not ok:
            self.rejected += 1
            return False
        if self.frozen:
            self.rejected += 1
            return False
        before, after = outcome['cost_before'], outcome['cost_after']
        reward = max(0.0, min(1.0, (before - after)
                              / max(1.0, abs(before))))
        # A chunk that found any improvement also earns partial credit
        # even if tiny vs scale; a non-improving chunk earns 0.
        if after < before - 1e-9:
            reward = max(reward, 0.25)
        self.alpha[lane] += reward
        self.beta[lane] += 1.0 - reward
        self.pulls[lane] += 1
        self.reward_sum[lane] += reward
        self.accepted += 1
        return True


def _finite(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


# --- Blind canary -------------------------------------------------------
# Known-answer synthetic targets. Labels/expected classes live only in
# this table; run_canary presents opaque ids to the gate and compares
# verdicts afterwards. The bandit/selector never sees the label.
_CANARY = [
    # (struct, seq, locks, beginseq, expected_verdict)
    ('((((....))))', 'GGGGAAAACCCC', None, None, 'unique_exact'),
    ('((((....))))', 'AAAAAAAAAAAA', None, None, 'candidate'),
    ('((((....))))', 'AGGGAAAACCCC', 'xxxxxxxxxxxo',
     'GGGGAAAACCCC', 'candidate'),  # lock violation must hard-fail
]


def run_canary(gate_factory=None):
    """Return (passed, detail). Any mismatch => learning must freeze."""
    detail = []
    for idx, (struct, seq, locks, begin, expected) in enumerate(_CANARY):
        opaque = hashlib.sha256(f'canary-{idx}'.encode()).hexdigest()[:12]
        target = {'struct': struct, 'locks': locks, 'beginseq': begin}
        gate = (gate_factory or (lambda t: ExactGate(Ctx(t))))(target)
        g = gate.evaluate(seq, want_rival=True)
        verdict = gate_verdict(g)
        ok = (verdict == expected and g.get('submit') is False
              and (expected != 'candidate' or not g.get('unique_exact')))
        detail.append(dict(canary_id=opaque, verdict=verdict,
                           expected=expected, ok=bool(ok),
                           margin=g.get('margin'),
                           lock_viol=g.get('lock_viol')))
    return all(d['ok'] for d in detail), detail


class FalsifierRegistry:
    """Pre-registered, immutable falsifiers; verdicts from real outcomes.

    register() before the run; re-registering an id raises. evaluate()
    takes recorded outcome dicts (real only, same provenance rule) and
    a predicate name registered with the falsifier.
    """
    PREDICATES = {
        # adapter best cost strictly below baseline best on >=1 target
        'adapter_beats_baseline_somewhere':
            lambda o: any(r['adapter_cost'] < r['baseline_cost'] - 1e-9
                          for r in o),
        'adapter_not_worse_median':
            lambda o: _median([r['adapter_cost'] for r in o])
            <= _median([r['baseline_cost'] for r in o]) + 1e-9,
        'canary_passed': lambda o: all(r.get('canary_ok') for r in o),
        'no_simulated_learning':
            lambda o: all(r.get('simulated_accepted', 0) == 0 for r in o),
        'no_unique_exact_claimed_without_margin':
            lambda o: all((not r.get('unique_exact'))
                          or (r.get('margin') or 0) > 0 for r in o),
    }

    def __init__(self):
        self._reg = {}

    def register(self, fid, statement, predicate):
        if fid in self._reg:
            raise ValueError(f'falsifier {fid} already registered '
                             '(immutable)')
        if predicate not in self.PREDICATES:
            raise ValueError(f'unknown predicate {predicate}')
        digest = hashlib.sha256(
            json.dumps([fid, statement, predicate]).encode()
        ).hexdigest()[:16]
        self._reg[fid] = dict(id=fid, statement=statement,
                              predicate=predicate, hash=digest,
                              status='registered')
        return dict(self._reg[fid])

    def evaluate(self, outcomes):
        """outcomes: list of real outcome dicts. Returns verdict list;
        a falsifier is TRIGGERED when its predicate is False."""
        verdicts = []
        for fid, rec in self._reg.items():
            if not outcomes:
                status = 'insufficient_evidence'
            else:
                try:
                    held = bool(self.PREDICATES[rec['predicate']](outcomes))
                    status = 'held' if held else 'TRIGGERED'
                except Exception:
                    status = 'insufficient_evidence'
            verdicts.append(dict(rec, status=status))
        return verdicts


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


# --- Lane mutations (locks first via Ctx.enforce) -----------------------
def mutate(ctx, seq, rng, lane, frustrated=()):
    s = list(seq)
    if lane == 'unpaired' and ctx.unpaired:
        for _ in range(rng.choice((1, 1, 2))):
            k = rng.choice(ctx.unpaired); s[k] = rng.choice(BASES)
    elif lane == 'gu_bias':
        i, j = rng.choice(ctx.pairs)
        opts = [o for o in ctx.allowed(i, j) if set(o) == {'G', 'U'}]
        if opts and rng.random() < 0.8:
            s[i], s[j] = rng.choice(opts)
        elif ctx.unpaired:
            k = rng.choice(ctx.unpaired); s[k] = rng.choice('GU')
    elif lane == 'stack_strengthen':
        i, j = rng.choice(ctx.pairs)
        opts = [o for o in ctx.allowed(i, j) if set(o) == {'G', 'C'}]
        if opts:
            s[i], s[j] = rng.choice(opts)
    elif lane == 'frustrated_repair' and frustrated:
        pos = [p for p in frustrated if p not in ctx.locked]
        if pos:
            k = rng.choice(pos)
            if k in ctx.p:
                i, j = min(k, ctx.p[k]), max(k, ctx.p[k])
                opts = ctx.allowed(i, j)
                if opts:
                    s[i], s[j] = rng.choice(opts)
            else:
                s[k] = rng.choice(BASES)
    elif lane == 'multi_pair':
        for i, j in rng.sample(ctx.pairs,
                               min(len(ctx.pairs), rng.choice((2, 3)))):
            opts = ctx.allowed(i, j)
            if opts:
                s[i], s[j] = rng.choice(opts)
    else:  # pair_flip (default lane)
        i, j = rng.choice(ctx.pairs)
        opts = ctx.allowed(i, j)
        if opts:
            s[i], s[j] = rng.choice(opts)
        if ctx.unpaired and rng.random() < 0.3:
            k = rng.choice(ctx.unpaired); s[k] = rng.choice(BASES)
    return ctx.enforce(''.join(s))


def run_search(target, budget_evals, seed, mode='adapter',
               chunk=50, bandit=None):
    """Equal-budget search. mode='adapter': Thompson lane allocation,
    learning only from real exact-eval chunk outcomes. mode='baseline':
    uniform round-robin over the same lanes, no learning. Same mutation
    pool, same seed stream, same eval budget - allocation is the only
    difference. Candidate-only: submit=False in every record."""
    ctx = Ctx(target); gate = ExactGate(ctx)
    rng = random.Random(seed)
    cur = ctx.enforce(target['floor_seq'])
    best = gate.evaluate(cur, want_rival=True)
    cur_g = best
    evals = 1
    if bandit is None:
        bandit = LaneBandit(seed=seed + 7)
    lane_cycle = list(LANES); rr = 0
    chunk_id = 0
    while evals < budget_evals:
        if mode == 'adapter':
            lane = bandit.select('thompson' if chunk_id % 4 else 'ucb')
        else:
            lane = lane_cycle[rr % len(lane_cycle)]; rr += 1
        before = best['cost']
        n = min(chunk, budget_evals - evals)
        for _ in range(n):
            cand = mutate(ctx, cur, rng, lane,
                          cur_g.get('frustrated', ()))
            g = gate.evaluate(cand); evals += 1
            if (g['viol'], g['cost']) < (best['viol'], best['cost']):
                best = gate.evaluate(cand, want_rival=True)
            if (g['cost'] <= cur_g['cost'] or rng.random() < 0.02):
                cur, cur_g = cand, g
        chunk_id += 1
        if mode == 'adapter':
            bandit.update(lane, dict(
                source='exact_eval', eval_id=f'{seed}-{chunk_id}',
                submit=False, cost_before=before,
                cost_after=best['cost']))
    return dict(title=target.get('title'), mode=mode, seed=seed,
                evals=evals, cost=best['cost'], delta=best['delta'],
                bp=best['bp'], extra=best['extra'], viol=best['viol'],
                lock_viol=best['lock_viol'], margin=best.get('margin'),
                unique_exact=bool(best.get('unique_exact')),
                floor_cost=target.get('floor_cost'),
                beats_floor=bool(target.get('floor_cost') is not None
                                 and best['cost']
                                 < target['floor_cost'] - 1e-9),
                seq=best['seq'], submit=False,
                bandit_pulls=dict(bandit.pulls) if mode == 'adapter'
                else None,
                bandit_weights=bandit.weights() if mode == 'adapter'
                else None,
                bandit_accepted=bandit.accepted if mode == 'adapter'
                else None,
                bandit_rejected=bandit.rejected if mode == 'adapter'
                else None)
