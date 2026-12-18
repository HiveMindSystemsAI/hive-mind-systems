import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser('~/workspace/sandbox/combined-v2-20261218'))
import db_compare as dc, combined_v2 as cv
BUDGET = float(os.environ.get('BUDGET_S', '15'))
rows = []
for t in dc.load_targets():
    r = cv.run_variant(t, 'baseline', budget_s=BUDGET)
    r['variant'] = 'baseline'; rows.append(r)
    print(t['title'], 'baseline', r['cost'], 'floor', t['floor_cost'], flush=True)
    for v in ('db_profile', 'shuffled_profile'):
        r = dc.run_profile(t, v, budget_s=BUDGET)
        rows.append(r)
        print(t['title'], v, r['cost'], 'floor', t['floor_cost'],
              'bonus', r['profile_bonus'], 'exact', r['unique_exact'],
              'evals', r['evals'], flush=True)
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
          'results.json'), 'w'), indent=1)
print('DONE', len(rows))
