"""child-082 (expA182 PASS, D-2026-10-29-08): child-078b-a with the PubChem-only channel's pass-2 shortlist widened from
PC_N1 = 5,000 to 15,000 (arm A1: production z over its own shortlist, popularity union 200 unchanged). Nothing else
changes: the only edits are the PC_N1 literal inside cell 33's embedded probe module and one marker line (C82_PC_N1).
Built for rhrh (c078b-a's account and assets).
    python EXP/EXP002/children/child-082/build.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / 'EXP/EXP002/kernels/c078ba_c064b_nrr'
OUT = ROOT / 'EXP/EXP002/kernels/c082_c078ba_pcn15k'
SLUG = 'enveda-exp002-c082-c078ba-pcn15k'
CELL = 33
MSG = ("exp002 child-082 = child-078b-a (public 0.466) with the PubChem-only channel's pass-2 shortlist PC_N1 5,000 -> 15,000 "
       "(expA182 arm A1 PASS: NP panel +0.0076 [+0.0051, +0.0105], HOLD-180 +0.0215); D-2026-10-29-08")


def build():
    nb = json.loads((SRC / 'enveda-exp002-c078ba-c064b-nrr.ipynb').read_text(encoding='utf-8'))
    s = ''.join(nb['cells'][CELL]['source'])
    assert s.count('PC_N1 = 5000') == 1, s.count('PC_N1 = 5000')
    s = s.replace('PC_N1 = 5000', 'PC_N1 = 15000')
    s += "\nprint('C82_PC_N1 15000', flush=True)   # child-082 marker (expA182 A1)\n"
    nb['cells'][CELL]['source'] = s.splitlines(keepends=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{SLUG}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id=f'rhrhrhrhrh/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb')
    (OUT / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    (OUT / 'message.txt').write_text(MSG, encoding='utf-8')
    a = json.loads((SRC / 'enveda-exp002-c078ba-c064b-nrr.ipynb').read_text(encoding='utf-8'))['cells']
    diff = [i for i, (x, y) in enumerate(zip(a, nb['cells'])) if ''.join(x['source']) != ''.join(y['source'])]
    assert diff == [CELL] and len(a) == len(nb['cells']), diff
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), 'cell', 'exec')
    print('built', OUT.name, '| changed cells', diff, '| metadata', meta['id'], meta['machine_shape'])


if __name__ == '__main__':
    build()
