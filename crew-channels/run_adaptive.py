"""Adaptive pathway round integrated with crew channel. Recommendation only."""
import argparse, json
from rsi_global.adaptive import PathwayChooser, default_registry, default_pathways, export_pathways
from rsi_global.crew_channel import CrewChannelBus, run_crew_evolution_round, export_bulletins

def main(argv=None):
    ap = argparse.ArgumentParser(description="Adaptive RSI pathway chooser (sandbox)")
    ap.add_argument("--out", default="out"); ap.add_argument("--rounds", type=int, default=3)
    args = ap.parse_args(argv)
    registry, pathways, bus = default_registry(), default_pathways(), CrewChannelBus()
    chooser = PathwayChooser(registry)
    result = None
    for _ in range(max(1, args.rounds)):  # adapt posterior each round
        result = chooser.run_round(pathways, bus=bus)
    files = export_pathways(result, registry, args.out)
    crew = run_crew_evolution_round()
    export_bulletins(crew, args.out)
    print(json.dumps({"recommendation": result["recommendation"]["pathway"],
                      "score": result["recommendation"]["score"],
                      "ranked": [(e["pathway"], e["score"], e["eligible"]) for e in result["ranked"]],
                      "ledger_valid": result["ledger_valid"],
                      "channel_messages": len(bus.messages),
                      "crew_ledger_valid": crew["ledger_valid"],
                      "files": files, "ray_gate_approved": False}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
