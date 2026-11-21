"""child-108 = child-106 with SPEC_W 0.12 -> 0.0 (compliance hedge, 21 Nov 2026).

child-106 (taeyangg4 public 0.495 notebook, unchanged) reorders ranks 2-25 with a "Documentation Prior" (cell 22) that adds
SPEC_W * src_spectral_library when the molecule has a library hit (LIB_HIT_GATE 0.78). The PubChem flag
src_spectral_library combines MassBank Europe, MoNA and NIST-MSDC depositors; participants asked the hosts twice whether
that counts as NIST-derived (threads 760328, 744470) and there is no ruling. NIST is banned, so a final pick that keeps the
flag carries a disqualification risk. child-108 sets SPEC_W = 0.0 in cell 6 (one literal, asserted to occur once); every
other cell is byte-identical. Rank 1 is not touched by this prior, so the expected score change is small.

    python EXP/EXP002/kernels/build_c108_specw0.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c106_taeyang_0495'
C106_SHA = '82a14431a2b4c59d9fe0f3d1423519747f9a77d8f8e2d5eb010aab7a6610152a'
OLD = 'POP_W, SPEC_W, NP_W = 0.12, 0.12, 0.12'
NEW = 'POP_W, SPEC_W, NP_W = 0.12, 0.0, 0.12   # child-108: SPEC_W 0.12 -> 0.0 (NIST-MSDC depositor flag unused)'
SLUG = 'enveda-exp002-c108-specw0'

src_nb = next(SRC_DIR.glob('*.ipynb'))
assert hashlib.sha256(src_nb.read_bytes()).hexdigest() == C106_SHA, 'child-106 notebook changed'
nb = json.loads(src_nb.read_text(encoding='utf-8'))
hits = [i for i, c in enumerate(nb['cells']) if OLD in ''.join(c['source'])]
assert hits == [6], f'SPEC_W literal expected only in cell 6, found in {hits}'
src = ''.join(nb['cells'][6]['source'])
assert src.count(OLD) == 1
src = src.replace(OLD, NEW)
compile(src, 'cell6', 'exec')
nb['cells'][6]['source'] = src.splitlines(keepends=True)
out = ROOT / f'EXP/EXP002/kernels/{SLUG}'
out.mkdir(parents=True, exist_ok=True)
(out / f'{SLUG}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
back = json.loads((out / f'{SLUG}.ipynb').read_text(encoding='utf-8'))
parent = json.loads(src_nb.read_text(encoding='utf-8'))
diff = [i for i, (a, b) in enumerate(zip(parent['cells'], back['cells'])) if ''.join(a['source']) != ''.join(b['source'])]
assert diff == [6] and len(back['cells']) == len(parent['cells']), diff
meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.update(id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
assert meta['enable_gpu'] and not meta['enable_internet']
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
(out / 'message.txt').write_text(
    'exp002 child-108 = child-106 with SPEC_W 0.12 -> 0.0: PubChem src_spectral_library flag (includes NIST-MSDC '
    'depositors, no host ruling) unused in the ranks 2-25 documentation prior; compliance hedge, rank 1 untouched.',
    encoding='utf-8')
print('built', out.relative_to(ROOT), 'changed cells', diff)
