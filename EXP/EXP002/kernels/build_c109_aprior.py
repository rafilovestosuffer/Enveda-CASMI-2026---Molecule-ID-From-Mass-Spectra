"""child-109 = public goodpjw2008/enveda-casmi-stack-aprior-uniq-lb-0-498 unchanged (attributed fork, 21 Nov 2026).

Source pulled with the official CLI (`kaggle kernels pull goodpjw2008/enveda-casmi-stack-aprior-uniq-lb-0-498 -m`) into
tmp/public_nb_1121b/. Its team best on the official leaderboard (17:17 UTC 21 Nov) is 0.498. Cell check against child-106
(taeyangg4 0.495, sha 82a14431...): every child-106 code cell is present byte-identical except the external-library overlay
cell, which carries the author's marked checks (InChIKey14 identity, exact-mass check, rank-2 hedge for cosine 0.72-0.80);
new cells: a figure cell (reads no input, writes no file), APRIOR (adduct-pattern prior, ranks 2-25 only) and UNIQ 1.1
(one structure per test molecule). Kernel metadata (datasets, kernel source, docker image, T4, internet off) is the
author's. Nothing is changed here; this is the calibration submit of the new public frontier on our team.

    python EXP/EXP002/kernels/build_c109_aprior.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MAIN = Path('C:/Users/Rafi/Desktop/ENVEDA-CASMI')
SRC = MAIN / 'tmp/public_nb_1121b/goodpjw2008_enveda-casmi-stack-aprior-uniq-lb-0-498'
SRC_NB = SRC / 'enveda-casmi-stack-aprior-uniq-lb-0-498.ipynb'
C106 = ROOT / 'EXP/EXP002/kernels/c106_taeyang_0495'
C106_SHA = '82a14431a2b4c59d9fe0f3d1423519747f9a77d8f8e2d5eb010aab7a6610152a'
SLUG = 'enveda-exp002-c109-aprior-uniq'
MSG = ('exp002 child-109 = public goodpjw2008/enveda-casmi-stack-aprior-uniq-lb-0-498 unchanged (taeyangg4 0.495 + UNIQ 1.1 '
       '+ overlay InChIKey14/mass checks + APRIOR adduct-pattern prior on ranks 2-25; author LB 0.498): calibration of the '
       'new public frontier on our team.')


def code_cells(nb):
    return [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']


def main():
    raw = SRC_NB.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    nb = json.loads(raw.decode('utf-8'))
    c106_nb = next(C106.glob('*.ipynb'))
    assert hashlib.sha256(c106_nb.read_bytes()).hexdigest() == C106_SHA, 'child-106 notebook changed'
    base = code_cells(json.loads(c106_nb.read_text(encoding='utf-8')))
    new = code_cells(nb)
    hb = {hashlib.md5(s.encode()).hexdigest() for s in new}
    missing = [i for i, s in enumerate(base) if hashlib.md5(s.encode()).hexdigest() not in hb]
    assert missing == [15], f'unexpected base cells changed: {missing}'          # only the overlay cell differs
    assert 'Ours: APRIOR' in new[20] and '_UNIQ_NOTEBOOK = True' in new[21], 'APRIOR / UNIQ cells not where expected'
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    base_meta = json.loads((C106 / 'kernel-metadata.json').read_text(encoding='utf-8'))
    for k in ('dataset_sources', 'kernel_sources', 'competition_sources', 'docker_image', 'machine_shape'):
        assert sorted(meta.get(k) or []) == sorted(base_meta.get(k) or []) if isinstance(meta.get(k), list) \
            else meta.get(k) == base_meta.get(k), f'metadata differs from child-106: {k}'
    assert meta['enable_gpu'] and not meta['enable_internet']
    out = ROOT / f'EXP/EXP002/kernels/{SLUG}'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{SLUG}.ipynb').write_bytes(raw)                                       # byte-identical copy
    for k in ('id_no',):
        meta.pop(k, None)
    meta.update(id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    (out / 'message.txt').write_text(MSG, encoding='utf-8')
    assert hashlib.sha256((out / f'{SLUG}.ipynb').read_bytes()).hexdigest() == sha
    print('built', out.relative_to(ROOT), 'source sha256', sha, 'code cells', len(new))


if __name__ == '__main__':
    main()
