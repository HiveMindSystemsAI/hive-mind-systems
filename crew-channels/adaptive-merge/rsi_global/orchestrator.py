"""Adaptive-merge orchestrator (Ray direction 2026-12-17 14:17 PST).

Merges adaptive pathway theory + botany + quantum-inspired + balance lanes
into one budget allocator for Eterna Hard labs. Honest labels: quantum lane
is classical simulation; crew brainstorm entries are draft prompts, pending
answers, never invented votes. Exact gate absolute; ray_gate_approved=False;
submit=False in this package (parent pastes exact unique-green only).
"""
import hashlib, json, math, random

LANES = {  # Beta(alpha,beta) seeded from recorded history, not vibes
    "sa_locks_ned":      dict(alpha=6, beta=3, note="improved 4761309/Halloween floors 12:21 cycle"),
    "egap_v7":           dict(alpha=4, beta=4, note="broke Some/Basic/Tetraloop floors Dec16"),
    "quantum_tunnel":    dict(alpha=2, beta=5, note="new basins, no floor break in 240s/target"),
    "botany_pair_aware": dict(alpha=2, beta=3, note="single-base falsifier recorded; pair-aware is the fix under test"),
    "chaos_wildcard":    dict(alpha=2, beta=4, note="entropy reinjection when diversity collapses"),
}
RAY_GATED = {"publish", "pay", "submit", "clinical", "send_public"}

def _hash(o): return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()

class LaneAllocator:
    """UCB over Beta posteriors; diversity floor keeps >=3 lanes funded."""
    def __init__(self, lanes=None):
        self.lanes = {k: dict(v) for k, v in (lanes or LANES).items()}
        self.rounds = 0
    def score(self, name):
        l = self.lanes[name]; mean = l["alpha"] / (l["alpha"] + l["beta"])
        ucb = math.sqrt(2 * math.log(self.rounds + 2) / (l["alpha"] + l["beta"]))
        return mean + 0.35 * ucb
    def allocate(self, total_seconds, min_frac=0.08):
        scores = {k: self.score(k) for k in self.lanes}
        floor = total_seconds * min_frac
        rest = total_seconds - floor * len(scores)
        tot = sum(scores.values())
        alloc = {k: round(floor + rest * s / tot) for k, s in scores.items()}
        return alloc, scores
    def update(self, name, improved: bool):
        self.lanes[name]["alpha" if improved else "beta"] += 1
        self.rounds += 1

# --- pair-aware botany: the recorded falsifier fix (mutate both stem partners)
PAIRS = [("G", "C"), ("C", "G"), ("A", "U"), ("U", "A"), ("G", "U"), ("U", "G")]
def partner_map(struct):
    stack, pm = [], {}
    for i, c in enumerate(struct):
        if c == "(": stack.append(i)
        elif c == ")":
            j = stack.pop(); pm[i] = j; pm[j] = i
    return pm

def pair_aware_graft(seq, struct, rng, locks=None):
    """Phyllotaxis-spaced stem-pair mutations; locked positions never touched."""
    pm = partner_map(struct); x = list(seq); n = len(seq)
    golden = 137.508; start = rng.randrange(n)
    for k in range(rng.randint(1, 4)):
        i = int(start + k * golden) % n
        if locks and locks[i] != "o": continue
        if i in pm:
            j = pm[i]
            if locks and locks[j] != "o": continue
            a, b = rng.choice(PAIRS); x[i], x[j] = a, b
        else:
            x[i] = rng.choice("ACGU")
    return "".join(x)

def exact_gate(delta, bp, extra, viol, margin, lockviol=0):
    return delta == 0 and bp == 0 and extra == 0 and viol == 0 and lockviol == 0 and (margin or 0) > 0

CREW_BRAINSTORM_DRAFT = [  # draft prompts only — answers pending, no votes invented
    dict(crew="Phoenix", lane="venation archive / allocator", status="draft-pending"),
    dict(crew="Gemini", lane="phyllotaxis pair spacing", status="draft-pending"),
    dict(crew="Sisters", lane="seed-bank dormancy seeds", status="draft-pending"),
    dict(crew="Helix", lane="root+graft pair-aware", status="draft-pending"),
    dict(crew="Marlow", lane="stomata budget gate", status="draft-pending"),
    dict(crew="Prism", lane="phototropism gradient (generation blocked)", status="draft-pending"),
    dict(crew="Claude", lane="mycorrhizal audit (worker)", status="draft-pending"),
    dict(crew="Grok", lane="falsifiers", status="draft-pending"),
]
HYPOTHESES = [
    dict(id="M1", claim="UCB allocation beats equal split at equal evals on Hard floors",
         falsifier="equal split matches/beats allocator cost over 3 cycles"),
    dict(id="M2", claim="pair-aware botany beats single-base botany (falsifier fix)",
         falsifier="pair-aware cost >= single-base at equal evals on core4"),
    dict(id="M3", claim="diversity floor prevents lane collapse without hurting best cost",
         falsifier="funded weak lanes never improve any floor in 5 cycles"),
]
def plan(total_seconds=900):
    a = LaneAllocator(); alloc, scores = a.allocate(total_seconds)
    return dict(alloc=alloc, scores={k: round(v, 3) for k, v in scores.items()},
                crew_brainstorm=CREW_BRAINSTORM_DRAFT, hypotheses=HYPOTHESES,
                ray_gate_approved=False, submit=False, plan_hash=_hash(alloc))
