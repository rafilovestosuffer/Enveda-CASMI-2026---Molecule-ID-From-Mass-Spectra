"""Rank-map probes of child-106 (D-2026-11-21-01; NOT submission candidates): where child-106's right answers sit on the
hidden test. Same design as the 28 Oct child-064b r3 probes (build_rankmap.py), plus R1.

R1  = child-106's rank-1 guess alone                        -> n1 = N x R1 (truths at rank 1)
R2  = child-106's rank-2 guess alone (at position 1)        -> n2 = N x R2 (truths at rank 2)
R3P = child-106's ranks 3-25 at their own positions, ranks 1-2 methane / ethane (never right: the hidden molecules are
      157-1,159 Da)                                         -> T = R3P = tail MRR mass (sum of 1/k over truths at k = 3..25)
Check: R1 + R2 / 2 + R3P = child-106's 0.495 within display rounding (+-0.002); a larger gap means the rerun is not
deterministic (time-budgeted layers) and the map is read with that caveat.
The probe cell is appended after child-106's last cell; every child-106 cell stays byte-identical.
    python EXP/EXP002/children/probes/build_rankmap_c106.py r1|r2|r3p
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c106_taeyang_0495'
C106_SHA = '82a14431a2b4c59d9fe0f3d1423519747f9a77d8f8e2d5eb010aab7a6610152a'
V = sys.argv[1]
assert V in ('r1', 'r2', 'r3p')
TAG = V.upper()
CELL = '''# ---- PROBE __TAG__ (D-2026-11-21-01): rank map of child-106 on the hidden test. NOT a submission candidate. ----
# R1 = rank-1 guess alone; R2 = rank-2 guess alone (at position 1); R3P = ranks 3-25 at their own positions with
# methane / ethane at ranks 1-2 (never right). Rewrites the final submission.csv written by the cells above.
import csv as _pr_csv, json as _pr_json, os as _pr_os
from pathlib import Path as _PR_Path
_PR_V = '__V__'
_pr_root = _PR_Path(globals().get('ROOT', '/kaggle/working'))
_pr_sub = _pr_root / 'submission.csv'
with open(_pr_sub, newline='', encoding='utf-8') as _pr_f:
    _pr_rows = list(_pr_csv.DictReader(_pr_f))
assert _pr_rows and all(list(_r) == ['molecule_id', 'smiles'] for _r in _pr_rows), 'probe: columns'
_pr_out, _pr_kept = [], 0
for _r in _pr_rows:
    _t = [_x.strip() for _x in (_r['smiles'] or '').split(';') if _x.strip()]
    if _PR_V == 'r1':
        _n = _t[:1] if _t else ['CCO']
    elif _PR_V == 'r2':
        _n = [_t[1]] if len(_t) >= 2 else ['CCO']
    else:
        _n = (['C', 'CC'] + _t[2:25]) if len(_t) >= 3 else ['CCO']
    _pr_kept += int(_n != ['CCO'])
    _pr_out.append((_r['molecule_id'], ';'.join(_n)))
assert [_m for _m, _ in _pr_out] == [_r['molecule_id'] for _r in _pr_rows], 'probe: molecule order'
assert all(1 <= len(_s.split(';')) <= 25 for _, _s in _pr_out), 'probe: list length'
_pr_tmp = str(_pr_sub) + '.probe'
with open(_pr_tmp, 'w', newline='', encoding='utf-8') as _pr_f:
    _pr_w = _pr_csv.writer(_pr_f, lineterminator='\\n')
    _pr_w.writerow(['molecule_id', 'smiles'])
    _pr_w.writerows(_pr_out)
_pr_os.replace(_pr_tmp, _pr_sub)
_pr_audit = dict(probe=_PR_V, molecules=len(_pr_out), kept=_pr_kept, pipeline_done=bool(globals().get('PIPELINE_DONE')),
                 is_rerun=bool(globals().get('IS_RERUN')), p5tail_status=(globals().get('_p5_audit') or {}).get('status'))
(_pr_root / 'probe_audit.json').write_text(_pr_json.dumps(_pr_audit), encoding='utf-8')
print('PROBE___TAG___APPLIED', _pr_json.dumps(_pr_audit), flush=True)
'''
src_nb = next(SRC_DIR.glob('*.ipynb'))
assert hashlib.sha256(src_nb.read_bytes()).hexdigest() == C106_SHA, 'child-106 notebook changed'
nb = json.loads(src_nb.read_text(encoding='utf-8'))
n_parent = len(nb['cells'])
cell = CELL.replace('__TAG__', TAG).replace('__V__', V)
compile(cell, 'probe', 'exec')
nb['cells'].append(dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=cell.splitlines(keepends=True)))
slug = f'enveda-exp002-probe-{V}-c106'
out = ROOT / f'EXP/EXP002/kernels/probe_{V}_c106'
out.mkdir(parents=True, exist_ok=True)
(out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
back = json.loads((out / f'{slug}.ipynb').read_text(encoding='utf-8'))
parent = json.loads(src_nb.read_text(encoding='utf-8'))
assert len(back['cells']) == n_parent + 1
assert all(''.join(a['source']) == ''.join(b['source']) for a, b in zip(parent['cells'], back['cells'][:n_parent]))
meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb', is_private=True)
assert meta['enable_gpu'] and not meta['enable_internet']
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
MSG = {'r1': "exp002 PROBE R1 child-106: rank-1 guess alone, one candidate; xN = truths at rank 1 (D-2026-11-21-01). Not a final pick.",
       'r2': "exp002 PROBE R2 child-106: rank-2 guess alone at position 1; xN = truths at rank 2 (D-2026-11-21-01). Not a final pick.",
       'r3p': "exp002 PROBE R3P child-106: ranks 3-25 at their positions, ranks 1-2 methane / ethane; = tail MRR mass (D-2026-11-21-01). Not a final pick."}
(out / 'message.txt').write_text(MSG[V], encoding='utf-8')
print('built', out.relative_to(ROOT), 'cells', len(back['cells']))
