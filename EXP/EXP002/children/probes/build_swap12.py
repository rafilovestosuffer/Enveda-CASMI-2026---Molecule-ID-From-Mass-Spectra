"""Probe SWAP12 (D-2026-10-26-07; NOT a submission candidate): child-064b r3's final lists with ranks 1 and 2 swapped.

Every molecule with the truth at rank 1 loses 0.5, every molecule with the truth at rank 2 gains 0.5, nothing else moves,
so n2 = n1 + 2 N (SWAP12 - c064b), with N = 127 public molecules and n1 = the right top-1s. n2 sizes the reservoir any
rank-1 / rank-2 isomer arbiter can reach on the real test. Built on child-064b r3 (rhrh after children/to_rhrh.py).
    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_swap12.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c064b_r3'
CELL = '''# ---- PROBE SWAP12 (D-2026-10-26-07): ranks 1 and 2 swapped in every final list. NOT a submission candidate.
_s12 = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
_s12r, _s12n = [], 0
for _m, _v in zip(_s12.molecule_id, _s12.smiles):
    _t = _v.split(';')
    if len(_t) >= 2:
        _t = [_t[1], _t[0]] + _t[2:]; _s12n += 1
    _s12r.append((_m, ';'.join(_t)))
_s12f = pd.DataFrame(_s12r, columns=['molecule_id', 'smiles'])
assert list(_s12f.molecule_id) == list(_s12.molecule_id)
_s12f.to_csv('submission.csv', index=False)
print('PROBE_SWAP12_APPLIED', json.dumps(dict(swapped=_s12n, molecules=len(_s12f))), flush=True)
'''
src = lambda c: ''.join(c['source'])
mk = lambda s: dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
nb = json.loads(next(SRC_DIR.glob('*.ipynb')).read_text(encoding='utf-8'))
ins = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and src(c).startswith('# ---- child-063 (D-2026-10-22-03, = child-059')]
assert len(ins) == 1
nb['cells'].insert(ins[0] + 1, mk(CELL))
for c in nb['cells']:
    if c['cell_type'] == 'code':
        compile('\n'.join(l for l in src(c).splitlines() if not l.lstrip().startswith(('!', '%'))), 'c', 'exec')
meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
slug = 'enveda-exp002-probe-swap12-c064b'
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
out = ROOT / 'EXP/EXP002/kernels/probe_swap12_c064b'
out.mkdir(parents=True, exist_ok=True)
(out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
(out / 'message.txt').write_text("exp002 PROBE SWAP12: child-064b r3 with ranks 1 and 2 swapped; n2 = n1 + 2N (SWAP12 - 0.465) = molecules with the truth at rank 2 (D-2026-10-26-07). Not a final pick.", encoding='utf-8')
print('built', out.relative_to(ROOT))
