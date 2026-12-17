import json, os
from rsi_global.balance import Proposal, cycle
props = [
    Proposal("prism", "mirror-lane candidate diversity screen", ["mirror", "rna", "screen"], value=7, risk=2, cost=3),
    Proposal("helix", "pair-aware grafting for Hard floors", ["rna", "graft", "botany"], value=8, risk=3, cost=4),
    Proposal("grok", "falsify diversity-collapse in crew rounds", ["audit", "falsify"], value=6, risk=1, cost=2),
    Proposal("gemini", "world-network healing connection app step", ["world", "design"], value=7, risk=2, cost=3),
    Proposal("phoenix", "publish evolve cycle to crew channels", ["publish"], value=9, risk=1, cost=1),
]
r = cycle(props)
os.makedirs("out", exist_ok=True)
open("out/cycle.json", "w").write(json.dumps(r, indent=2))
print(json.dumps({k: r[k] for k in ("diversity", "note", "reveal_order_junior_first",
      "recommendation", "ledger_valid", "ray_gate_approved", "submit")}, indent=2))
for s in r["ranked"]:
    print(s["score"], s["author"], s["title"], "BLOCKED" if s["blocked"] else "")
