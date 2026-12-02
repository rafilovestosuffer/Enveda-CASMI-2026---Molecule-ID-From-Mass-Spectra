"""Read the 3 Dec 2026 public scores and apply D-2026-12-02-05 (Pick A ladder). Official CLI only. Never submits or queues.

usage (hermes python, it has the kaggle package):  python scripts/read_1203.py
Exit 0 and writes reports/val/read_1203.json when P153B and child-153 are both scored (child-144 reported if scored);
exit 3 while any of them is pending.
Rule (pre-registered 2 Dec 17:25 Dhaka, before any number):
  P153B < 0.508            -> exp375 not reproduced on our account -> Pick A = child-146
  else c153 >= P153B-0.008 -> Pick A = child-153
  else                     -> Pick A = child-146
Pick B = child-113 (D-2026-12-02-06). child-144 is a sample only.
"""
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = 'enveda-CASMI26-molecule-id-mass-spectra'
TAGS = {'c144': 'exp002 child-144 ', 'p153b': 'exp002 probe P153B ', 'c153': 'exp002 child-153 '}

out = subprocess.run(['kaggle', 'competitions', 'submissions', '-c', C, '--csv'], capture_output=True, text=True,
                     encoding='utf-8', timeout=180).stdout
lines = out.splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith('ref,'))
rows = list(csv.DictReader(io.StringIO('\n'.join(lines[start:]))))
got = {}
for tag, pre in TAGS.items():
    m = [r for r in rows if r['description'].startswith(pre) and r['date'] >= '2026-12-03']
    if not m:
        got[tag] = ('missing', None, None)
        continue
    r = m[0]
    st = r['status'].split('.')[-1]
    sc = float(r['publicScore']) if st == 'COMPLETE' and r['publicScore'] not in ('', 'None') else None
    got[tag] = (st, sc, r['ref'])
print(json.dumps(got))
if got['p153b'][1] is None or got['c153'][1] is None:
    # pending / not yet submitted -> keep waiting; only a scored-as-ERROR control or child decides without a number
    if not any(got[t][0] == 'ERROR' for t in ('p153b', 'c153')):
        sys.exit(3)
p, c = got['p153b'][1], got['c153'][1]
if p is None:
    pick, why = 'child-146', f"P153B {got['p153b'][0]}: no control reading -> child-146"
elif p < 0.508:
    pick, why = 'child-146', f'P153B {p:.3f} < 0.508: exp375 not reproduced on our account'
elif c is not None and c >= p - 0.008:
    pick, why = 'child-153', f'c153 {c:.3f} >= P153B {p:.3f} - 0.008'
else:
    pick, why = 'child-146', f'c153 {c} < P153B {p:.3f} - 0.008 (or child-153 failed)'
res = {'scores': {k: v[1] for k, v in got.items()}, 'status': {k: v[0] for k, v in got.items()},
       'refs': {k: v[2] for k, v in got.items()}, 'pickA': pick, 'why': why, 'pickB': 'child-113 (ref 58801138)',
       'rule': 'D-2026-12-02-05'}
(ROOT / 'reports/val/read_1203.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
print(json.dumps(res, indent=1))
