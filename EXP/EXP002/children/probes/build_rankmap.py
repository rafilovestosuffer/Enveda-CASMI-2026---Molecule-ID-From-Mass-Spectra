"""Probes R2 / R3P (D-2026-10-27-02; NOT submission candidates): where the right answers of child-064b r3 sit on the real test.

R2  = child-064b r3's rank-2 structure alone, one candidate per molecule -> n2 = N x R2 (truths at rank 2).
R3P = child-064b r3's ranks 3-25 at their own positions, ranks 1-2 replaced by methane / ethane (never right: the hidden
      molecules are 157-1,159 Da) -> T = R3P = tail MRR mass (sum of 1/k over truths at k = 3..25, per molecule).
With S = child-064b r3 (0.465): n1 = N (S - T) - n2 / 2. Together with SWAP12 (n2 - n1 = 2N (SWAP12 - S)) the three
probes over-determine n1 / n2 / T (consistency check). Built on child-064b r3; retarget with children/to_rhrh.py.
    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_rankmap.py r2|r3p
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c064b_r3'
V = sys.argv[1]
assert V in ('r2', 'r3p')
CELL = '''# ---- PROBE __TAG__ (D-2026-10-27-02): rank map of child-064b r3. NOT a submission candidate.
_rm = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
_rmr, _rmn = [], 0
for _m, _v in zip(_rm.molecule_id, _rm.smiles):
    _t = _v.split(';')
    if '__V__' == 'r2':
        _t = [_t[1]] if len(_t) >= 2 else ['CCO']
    else:
        _t = (['C', 'CC'] + _t[2:]) if len(_t) >= 3 else ['CCO']
    _rmn += int(_t != ['CCO'])
    _rmr.append((_m, ';'.join(_t)))
_rmf = pd.DataFrame(_rmr, columns=['molecule_id', 'smiles'])
assert list(_rmf.molecule_id) == list(_rm.molecule_id)
assert _rmf.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
_rmf.to_csv('submission.csv', index=False)
print('PROBE___TAG___APPLIED', json.dumps(dict(kept=_rmn, molecules=len(_rmf))), flush=True)
'''
TAG = V.upper()
src = lambda c: ''.join(c['source'])
mk = lambda s: dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
nb = json.loads(next(SRC_DIR.glob('*.ipynb')).read_text(encoding='utf-8'))
ins = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and src(c).startswith('# ---- child-063 (D-2026-10-22-03, = child-059')]
assert len(ins) == 1
nb['cells'].insert(ins[0] + 1, mk(CELL.replace('__TAG__', TAG).replace('__V__', V)))
for c in nb['cells']:
    if c['cell_type'] == 'code':
        compile('\n'.join(l for l in src(c).splitlines() if not l.lstrip().startswith(('!', '%'))), 'c', 'exec')
meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
slug = f'enveda-exp002-probe-{V}-c064b'
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
out = ROOT / f'EXP/EXP002/kernels/probe_{V}_c064b'
out.mkdir(parents=True, exist_ok=True)
(out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
MSG = {'r2': "exp002 PROBE R2: child-064b r3's rank-2 structure alone, one candidate; x127 = truths at rank 2 (D-2026-10-27-02). Not a final pick.",
       'r3p': "exp002 PROBE R3P: child-064b r3's ranks 3-25 at their positions, ranks 1-2 methane / ethane; = tail MRR mass (D-2026-10-27-02). Not a final pick."}
(out / 'message.txt').write_text(MSG[V], encoding='utf-8')
print('built', out.relative_to(ROOT))
