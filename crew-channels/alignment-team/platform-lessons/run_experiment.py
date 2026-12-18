#!/usr/bin/env python3
import json, os
from lesson_solver import run_variant, VARIANTS

here = os.path.dirname(__file__)
targets = json.load(open(os.path.join(here, 'targets.json')))
results = []
for t in targets:
    for v in VARIANTS:
        r = run_variant(t, v, budget_s=12.0)
        results.append(r)
        print(f"{r['title']:20s} {v:16s} floor={r['floor_cost']} "
              f"best={r['best_cost']} delta={r['delta']} bp={r['bp']} "
              f"extra={r['extra']} margin={r['margin']} "
              f"exact={r['unique_exact']} beats={r['beats_floor']} "
              f"evals={r['evals']}", flush=True)
json.dump(results, open(os.path.join(here, 'results.json'), 'w'), indent=1)
print('beats:', sum(r['beats_floor'] for r in results),
      'exact:', sum(r['unique_exact'] for r in results))
