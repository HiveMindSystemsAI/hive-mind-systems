#!/usr/bin/env python3
"""Equal 15s x {baseline floor-seeded anneal, nemo_style,
sentrna_style, rnaifold_style} x 4 closest Hard. Exact gate."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generators as gen
import combined_v2 as cv

targets = json.load(open(os.path.join(HERE, 'targets.json')))
rows = []
for t in targets:
    r = cv.run_variant(t, 'baseline', budget_s=15.0)
    rows.append(r); print(r['title'], 'baseline', r['cost'],
                          'floor', r['floor_cost'], flush=True)
    for name in gen.GENERATORS:
        r = gen.run_generator(t, name, budget_s=15.0)
        rows.append(r); print(r['title'], name, r['cost'],
                              'floor', r['floor_cost'],
                              'evals', r['evals'], flush=True)
json.dump(rows, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
beats = [r for r in rows if r['cost'] < r['floor_cost']]
exact = [r for r in rows if r['unique_exact']]
print(f"TOTAL {len(rows)} beats {len(beats)} unique_exact {len(exact)}")
