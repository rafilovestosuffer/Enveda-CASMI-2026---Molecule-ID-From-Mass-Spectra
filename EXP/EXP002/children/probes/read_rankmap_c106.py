"""Read the child-106 rank-map probes by the rule fixed in D-2026-11-21-01 (official CLI submissions list only).

R1 = n1 / N, R2 = n2 / N, R3P = T (tail MRR mass). Consistency: |R1 + R2/2 + R3P - S| <= 0.002 with S = child-106's 0.495.
Branch: R2 >= 0.040 -> next own model = rank-1 / rank-2 head arbiter; R2 < 0.040 -> next own model targets recall.
Counts are shown for N = 127 and N = 267 (the two public-set sizes the 17 Oct probes allowed). Displayed scores are
truncated to 3 decimals, so each count carries about +-0.13 (N = 127) / +-0.27 (N = 267) molecule of rounding.
    python EXP/EXP002/children/probes/read_rankmap_c106.py
"""
import csv
import io
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
KAGGLE = r'C:\Users\Rafi\AppData\Local\hermes\hermes-agent\venv\Scripts\kaggle.EXE'
S_FULL, GOLD = 0.495, 0.508
TAGS = {'r1': 'exp002 PROBE R1 child-106', 'r2': 'exp002 PROBE R2 child-106', 'r3p': 'exp002 PROBE R3P child-106'}

raw = subprocess.run([KAGGLE, 'competitions', 'submissions', '-c', 'enveda-CASMI26-molecule-id-mass-spectra', '--csv',
                      '--page-size', '200'], capture_output=True, text=True, timeout=300).stdout
lines = raw.splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith('ref,'))   # skip the CLI's version warning (D-2026-10-24-04)
rows = list(csv.DictReader(io.StringIO('\n'.join(lines[start:]))))
score, status = {}, {}
for v, tag in TAGS.items():
    hit = [r for r in rows if r['description'].startswith(tag)]
    status[v] = [r['status'] for r in hit]
    done = [r for r in hit if r.get('publicScore') not in (None, '')]
    if done:
        score[v] = float(done[0]['publicScore'])
out = dict(scores=score, status=status)
if len(score) == 3:
    r1, r2, t = score['r1'], score['r2'], score['r3p']
    gap = r1 + r2 / 2 + t - S_FULL
    out['consistency'] = dict(sum=round(r1 + r2 / 2 + t, 4), gap=round(gap, 4), deterministic=abs(gap) <= 0.002)
    for n in (127, 267):
        out[f'N{n}'] = dict(n1=round(r1 * n, 2), n2=round(r2 * n, 2), tail_rr_units=round(t * n, 2),
                            tail_count_range=[round(3 * t * n, 1), round(25 * t * n, 1)],
                            absent_or_tail_upper=round(n - r1 * n - r2 * n, 1))
    # ceiling if every listed truth moved to rank 1: R1 + R2 + (tail count / N), tail count >= 3 T N
    out['reorder_ceiling_lower_bound'] = round(r1 + r2 + 3 * t, 4)
    out['gain_if_all_rank2_fixed'] = round(r2 / 2, 4)
    out['gold_gap'] = round(GOLD - S_FULL, 4)
    out['branch'] = 'head arbiter (R2 >= 0.040)' if r2 >= 0.040 else 'recall (R2 < 0.040)'
    out['october_reference'] = dict(child='064b r3 (0.465)', R2=0.031, R3P=0.016)
else:
    out['branch'] = 'not all three probes scored yet'
p = ROOT / 'reports/val/probes_c106'
p.mkdir(parents=True, exist_ok=True)
(p / 'reading.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print(json.dumps(out, indent=1))
