"""Run one botany RSI round on a small RNA target + synthetic check."""
import json
import pathlib

from rsi_global.botany import exact_gate, run_botany_round, structure_objective

OUT = pathlib.Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)

result = {"hypothesis_label": "design analogy, not biological claim",
          "ray_gate_approved": False, "submit": False}
try:
    target = "(((...)))"
    obj = structure_objective(target)
    result["rna_round"] = run_botany_round(obj, "AAAAAAAAA", rounds=30,
                                           rng_seed=11)
    result["gate"] = exact_gate(result["rna_round"]["best_seq"], target)
except Exception as exc:  # fail-closed, honest
    result["rna_round"] = {"error": f"ViennaRNA unavailable: {exc}"}

(OUT / "botany_round.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2)[:2000])
