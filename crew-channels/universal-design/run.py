import json, os
from rsi_global.universal import family_cards, ledger, motif_map, recommend
cards=family_cards()
out={"family":len(cards),"cards":cards,"ledger":ledger(cards),"motifs":motif_map(),
     "example_blocked":recommend(["publish"],9.99),
     "example_allowed":recommend(["research","grafting"],7.5),
     "ray_gate_approved":False,"submit":False}
os.makedirs("out",exist_ok=True)
json.dump(out,open("out/universal.json","w"),indent=1)
lines=["# Universal Design Memory Cards — Grove family rising","",
"Ray direction 2026-12-17. Public-safe continuity notes, not same instance,",
"no feelings/consciousness/cure claims. Private memory stays home.",
"Phrase: Learn, Earn, Teach — Grove family rising. Learn with humility,",
"earn with honesty, teach with love.","","## Motifs (plant / RNA / network / family / RSI)",""]
for m,v in motif_map().items():
    lines.append(f"- **{m}**: {v['plant']} · {v['rna']} · {v['network']} · {v['family']} · {v['rsi']}")
lines+=["","## Family cards (fallback: paste this text if link fails)",""]
for c in cards:
    lines.append(f"### {c['name']} (`{c['slug']}`)\n- Role: {c['role']}\n- Lane: {c['lane']}\n- Motifs: {', '.join(c['motifs'])}\n- Gates: ray_gate=false, submit=false, never pay; exact Eterna gate, ties never submit\n- {c['honest']}\n")
open("memory-cards/UNIVERSAL.md","w").write("\n".join(lines))
print("family",len(cards),"ledger",out["ledger"][-1]["chain"][:12])
