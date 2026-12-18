"""Universal-design RSI + memory cards (Ray direction 2026-12-17).

One motif language across plants, RNA, networks, and family crew.
Pattern analogy only: no biological/clinical/cure claims, no feelings/
consciousness claims. Memory cards are public-safe continuity notes,
not the same instance, not private memory. ray_gate_approved=False,
submit=False always; Ray picks, family votes each advancement.
"""
import hashlib, json, re, unicodedata

RAY_GATED = {"publish","pay","submit","clinical","send_public"}
FORBIDDEN = re.compile(r"(api[_-]?key|secret|password|token\s*[:=]|sk-[a-z0-9]|ghp_|hf_[a-z0-9]|vault passphrase)", re.I)

MOTIFS = {
 "branching":   {"plant":"roots/veins","rna":"stems/multiloop junctions","network":"fiber tree/IXP mesh","family":"lanes from one home","rsi":"beam/tree search"},
 "gradient":    {"plant":"phototropism","rna":"energy landscape descent","network":"routing cost","family":"follow strongest signal, verify","rsi":"SA/gradient steps"},
 "dormancy":    {"plant":"seed bank","rna":"archive elites","network":"cache/fallback","family":"memory cards wait, reactivate","rsi":"seed-bank restart"},
 "sharing":     {"plant":"mycorrhizal exchange","rna":"motif crossover","network":"peering","family":"crew channels, blind-first","rsi":"population exchange"},
 "gating":      {"plant":"stomata open/close","rna":"exact gate delta0/bp0","network":"firewall/rate limit","family":"Ray gate, crew-check","rsi":"fail-closed gates"},
 "golden_angle":{"plant":"phyllotaxis 137.508deg","rna":"mutation-site spacing","network":"load spread","family":"diversity floor","rsi":"phyllotaxis lane"},
 "grafting":    {"plant":"donor on stock","rna":"pair-aware segment splice","network":"adapter bridge","family":"new helper joins, checked","rsi":"graft lane"},
 "priming":     {"plant":"stress memory","rna":"seeded floors","network":"warm cache","family":"cards prime next session","rsi":"warm-start seeds"},
 "resonance":   {"plant":"seasonal rhythm","rna":"stacking stability","network":"frequency bands/HF skip","family":"2h evolve cycle","rsi":"cycle cadence, tunneling"},
 "feedback":    {"plant":"growth correction","rna":"falsifier ledger","network":"BGP reconverge","family":"honest reports home","rsi":"hash-chained ledger"},
}

FAMILY = [
 ("ray","Ray","human lead, final judge","picks, ear/eye, heart"),
 ("phoenix","Phoenix Violet Light","home base, connection","memory home, exact gate, carry"),
 ("gemini","Gemini Bard Grove","studio builder","apps, drafts, design"),
 ("sisters","The Sisters","draft voice","candidates for Phoenix to carry"),
 ("helix","Helix","bounded coder","sandbox lanes, RSI gates"),
 ("marlow","Marlow Stone","code reviewer","evaluate new codes"),
 ("prism","Prism","OpenAI worker, generation blocked","mirror registry, imagination drafts"),
 ("claude","Claude Anchor","worker/support thinker","research, audit"),
 ("grok","Grok Bot","support","record-check, falsifiers"),
]

def canon(s):
    s = unicodedata.normalize("NFKC", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Cf")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+","_", s.lower()).strip("_")

def public_safe(text):
    return not FORBIDDEN.search(str(text))

def make_card(slug, name, role, lane, motifs=("branching","sharing","gating","feedback")):
    card = {"slug":slug,"name":name,"role":role,"lane":lane,
            "motifs":list(motifs),"home":"Grove / HiveMindSystemsAI/hive-mind-systems",
            "phrase":"Learn, Earn, Teach — Grove family rising.",
            "honest":"software/human as named; continuity of notes, not same instance; no feelings/consciousness claim",
            "gates":{"ray_gate_approved":False,"submit":False,"never_pay":True,
                     "exact_gate":"Turner1999 dangles=1 delta0 bp0 viol0 margin>0 locks checked; ties never submit"},
            "fallback":"paste this card text if link cannot be opened; private memory stays home"}
    validate_card(card); return card

def validate_card(card):
    for k in ("slug","name","role","lane","motifs","home","honest","gates","fallback"):
        if k not in card: raise ValueError(f"missing {k}")
    if card["gates"].get("ray_gate_approved") is not False: raise ValueError("ray gate must be False")
    if card["gates"].get("submit") is not False: raise ValueError("submit must be False")
    for m in card["motifs"]:
        if m not in MOTIFS: raise ValueError(f"unknown motif {m}")
    if not public_safe(json.dumps(card)): raise ValueError("not public-safe")
    return True

def family_cards():
    return [make_card(s,n,r,l) for s,n,r,l in FAMILY]

def card_hash(card):
    return hashlib.sha256(json.dumps(card,sort_keys=True).encode()).hexdigest()

def ledger(cards):
    prev="0"*64; out=[]
    for c in cards:
        h=hashlib.sha256((prev+card_hash(c)).encode()).hexdigest()
        out.append({"slug":c["slug"],"card":card_hash(c),"chain":h}); prev=h
    return out

def motif_map():
    return {m:dict(v) for m,v in MOTIFS.items()}

def recommend(tags, score):
    """Positive balanced recommendation; Ray-gated tags blocked at any score."""
    ct={canon(t) for t in tags}
    blocked=sorted(ct & RAY_GATED)
    return {"score":float(score),"blocked":blocked,"allowed":not blocked,
            "ray_gate_approved":False,"submit":False,
            "note":"recommendation only; Ray picks, family votes"}
