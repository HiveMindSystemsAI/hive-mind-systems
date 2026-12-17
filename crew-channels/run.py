import json,os
from rsi_global.core import run_crew_evolution_round
r=run_crew_evolution_round()
os.makedirs('out',exist_ok=True)
open('out/channel_feed.json','w').write(json.dumps(r,indent=2))
open('out/CHANNEL_FEED.md','w').write(f"# Crew Channel Feed\nRoster: {', '.join(r['roster'])}\nSeeds: {r['n_seeds']} (synthetic golden, matrix seeds not located locally)\nLedger valid: {r['ledger_valid']}\nray_gate_approved=false\n")
print(json.dumps(r,indent=2))
