"""Commit checks for the tier-only probes P136D / P136R (D-2026-12-01-01 / -02), against P136P's commit outputs.
usage: python scripts/p136dr_commit_check.py reports/val/p136d [reports/val/p136p]
Checks: log lines 'dfp: r2b loaded on' and 'dfp: r2b logits for 12 of 12', 'parent-spectrum evidence non-zero', 'vt_runner done 12 failed 0',
no Traceback; vt_lists.json for the same 12 molecules; how many tier lists changed vs P136P (r2b must move the order somewhere)."""
import glob
import json
import os
import sys

d = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else 'reports/val/p136p'
logs = [p for p in glob.glob(os.path.join(d, '*.log')) if 'enveda-exp002-p136' in p]
assert len(logs) == 1, logs
recs = json.load(open(logs[0], encoding='utf-8'))
txt = ''.join(r.get('data', '') for r in recs if isinstance(r, dict))
ok = {}
ok['dfp loaded'] = 'dfp: r2b loaded on' in txt
ok['dfp 12/12'] = 'dfp: r2b logits for 12 of 12 molecules' in txt
ok['ps non-zero'] = 'parent-spectrum evidence non-zero for 12/12' in txt
ok['runner done 12 failed 0'] = 'vt_runner done 12 failed 0' in txt
ok['no Traceback'] = 'Traceback' not in txt
for line in txt.split('\n'):
    if 'dfp' in line or 'vt_runner done' in line or 'logits for' in line:
        print('  log:', line.strip()[:220])
A = json.load(open(os.path.join(base, 'vt_lists.json'))); B = json.load(open(os.path.join(d, 'vt_lists.json')))
ok['same molecules'] = set(A) == set(B) and len(B) == 12
ch1 = sum(1 for m in A if A[m]['smiles'][:1] != B.get(m, {}).get('smiles', [])[:1])
ch25 = sum(1 for m in A if A[m]['smiles'][:25] != B.get(m, {}).get('smiles', [])[:25])
ov = [len(set(A[m]['keys'][:25]) & set(B[m]['keys'][:25])) / max(1, min(25, len(A[m]['keys']))) for m in A if m in B]
print(f'  tier lists vs {base}: top-1 changed {ch1}/12, top-25 order changed {ch25}/12, mean top-25 key overlap {sum(ov) / max(1, len(ov)):.2f}')
ok['order moved'] = ch25 >= 1
for k, v in ok.items():
    print(('OK  ' if v else 'FAIL'), k)
print('ALL OK' if all(ok.values()) else 'CHECK FAILED')
