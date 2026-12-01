"""Read the 2 Dec 2026 public scores and apply the pre-registered rules (D-2026-12-01-11 / -13 / -17). Official CLI only.

usage (hermes python, it has the kaggle package):  python scripts/read_1202.py [--csv FILE]
Finds the newest scored submission whose description starts with 'exp002 child-NNN' (or 'exp002 P144B') for
NNN in 145..150, prints the readings and the decisions, and writes reports/val/read_1202.json. Never submits or queues.
"""
import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

C = 'enveda-CASMI26-molecule-id-mass-spectra'
WT = Path(__file__).resolve().parents[1]
BAND = (0.45, 0.60)
BLOCK_REF = 0.514   # D-2026-12-01-17: source notebook's published public score (not our own run), reference for D146

if '--csv' in sys.argv:
    text = Path(sys.argv[sys.argv.index('--csv') + 1]).read_text(encoding='utf-8')
else:
    text = subprocess.run(['kaggle', 'competitions', 'submissions', '-c', C, '--csv'], capture_output=True, text=True,
                          timeout=300).stdout
text = text[text.index('ref,'):]   # CLI warning lines come first (kaggle-cli-stdout-warning)
rows = list(csv.DictReader(io.StringIO(text)))
score = {}
for r in sorted(rows, key=lambda r: r.get('date', '')):
    d = (r.get('description') or '').strip()
    m = re.match(r'exp002 (?:probe )?(child-(\d+)|P144B)\b', d)
    s = (r.get('publicScore') or '').strip()
    if not m or not s:
        continue
    tag = 'P144B' if m.group(1) == 'P144B' else f'c{m.group(2)}'
    if tag in ('P144B', 'c145', 'c146', 'c147', 'c148', 'c149', 'c150'):
        score[tag] = (float(s), r.get('date'))
out = {'scores': {k: v[0] for k, v in score.items()}, 'dates': {k: v[1] for k, v in score.items()}}
print('scores', json.dumps(out['scores']))
valid = {k: BAND[0] <= v[0] <= BAND[1] for k, v in score.items()}
bad = [k for k, ok in valid.items() if not ok]
if bad:
    print('OUTSIDE THE VALID BAND (no reading from these):', bad)
g = lambda k: score[k][0] if k in score and valid[k] else None   # noqa: E731
c145, c146, c147, c148, c149 = (g(k) for k in ('c145', 'c146', 'c147', 'c148', 'c149'))
dec = {}
if c146 is not None:
    dec['D146_vs_block_0.514'] = round(c146 - BLOCK_REF, 4)
if None not in (c146, c147, c149):
    alive = max(c147, c149) - c146 >= -0.003
    dec['E1_line_alive'] = alive
    dec['D147'] = round(c147 - c146, 4)
    dec['D149_vs_c147'] = round(c149 - c147, 4)
    if alive:
        dec['pickA'] = 'child-149' if c149 - c147 >= -0.003 else 'child-147'
    else:
        dec['pickA'] = 'per D-2026-12-01-11 (child-146 if D146 >= 0, else child-138 / child-116); E1-in-fusion closed'
    dec['queue_child150_for_3Dec'] = bool(alive and dec['pickA'] == 'child-149')
    dec['push_child151_152_W15'] = bool(alive and dec['pickA'] == 'child-147')   # D-2026-12-02-01 hedge
else:
    dec['E1_line'] = 'incomplete: need c146, c147 and c149 scored'
if None not in (c145, c148):
    dec['D148'] = round(c148 - c145, 4)
    if c148 - c145 >= -0.003 and c148 >= 0.510:
        dec['pickB'] = 'child-148'
    else:
        dec['pickB'] = 'child-145' if c145 >= 0.510 else 'child-137 (per D-2026-12-01-10)'
out['decisions'] = dec
r150 = WT / 'reports' / 'val' / 'c150n' / 'READY'   # fresh v1 after the stuck-QUEUED reset (wait_final1201.sh)
if dec.get('queue_child150_for_3Dec'):
    out['child150_queue_line'] = r150.read_text().strip() if r150.exists() else 'child-150 not READY'
print(json.dumps(dec, indent=1))
(WT / 'reports' / 'val' / 'read_1202.json').write_text(json.dumps(out, indent=1))
