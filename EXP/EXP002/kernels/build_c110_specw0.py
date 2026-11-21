"""child-110 = child-109 with SPEC_W 0.12 -> 0.0 (compliance twin of child-109, 22 Nov 2026).

child-109 is the public goodpjw2008 0.498 notebook unchanged (D-2026-11-21-05). It inherits child-106's ranks 2-25
"Documentation Prior", which adds SPEC_W * src_spectral_library (PubChem flag whose depositors include NIST-MSDC; no host
ruling, threads 760328 / 744470). D-2026-11-21-02 makes the SPEC_W-0 version the base of every later child and of both
final picks unless the hosts rule the flag allowed; D-2026-11-21-05 says child-108's reading applies to the child-109 base
too. child-110 makes the same one-literal change as child-108 (build_c108_specw0.py), in the code cell that holds it
(asserted to occur once), every other cell byte-identical. Built now so it is ready if child-109's public reading makes
child-109 the base (>= 0.497) or keeps it a candidate (0.495-0.496).

    python EXP/EXP002/kernels/build_c110_specw0.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/enveda-exp002-c109-aprior-uniq'
C109_SHA = 'd368b1829f339d6d371698fa8057a9758ddd619401483f26e5802c67d7d004d8'
OLD = 'POP_W, SPEC_W, NP_W = 0.12, 0.12, 0.12'
NEW = 'POP_W, SPEC_W, NP_W = 0.12, 0.0, 0.12   # child-110: SPEC_W 0.12 -> 0.0 (NIST-MSDC depositor flag unused)'
SLUG = 'enveda-exp002-c110-c109-specw0'
MSG = ('exp002 child-110 = child-109 (public goodpjw2008 0.498, unchanged) with SPEC_W 0.12 -> 0.0: PubChem '
       'src_spectral_library flag (includes NIST-MSDC depositors, no host ruling) unused in the ranks 2-25 documentation '
       'prior; compliance twin of child-109 (same edit as child-108), rank 1 untouched.')

src_nb = next(SRC_DIR.glob('*.ipynb'))
assert hashlib.sha256(src_nb.read_bytes()).hexdigest() == C109_SHA, 'child-109 notebook changed'
nb = json.loads(src_nb.read_text(encoding='utf-8'))
hits = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and OLD in ''.join(c['source'])]
assert len(hits) == 1, f'SPEC_W literal expected in exactly one code cell, found in {hits}'
ci = hits[0]
src = ''.join(nb['cells'][ci]['source'])
assert src.count(OLD) == 1
src = src.replace(OLD, NEW)
compile(src, f'cell{ci}', 'exec')
nb['cells'][ci]['source'] = src.splitlines(keepends=True)
parent = json.loads(src_nb.read_text(encoding='utf-8'))
meta0 = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
assert meta0['enable_gpu'] and not meta0['enable_internet']
for owner, sub in (('rafiurrahman01', SLUG), ('rhrhrhrhrh', 'rhrh-' + SLUG)):
    out = ROOT / f'EXP/EXP002/kernels/{sub}'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{SLUG}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + chr(10), encoding='utf-8')
    back = json.loads((out / f'{SLUG}.ipynb').read_text(encoding='utf-8'))
    diff = [i for i, (a, b) in enumerate(zip(parent['cells'], back['cells'])) if ''.join(a['source']) != ''.join(b['source'])]
    assert diff == [ci] and len(back['cells']) == len(parent['cells']), diff
    meta = dict(meta0)
    meta.update(id=f'{owner}/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    (out / 'message.txt').write_text(MSG, encoding='utf-8')
    print('built', out.relative_to(ROOT), 'changed cell', diff)
