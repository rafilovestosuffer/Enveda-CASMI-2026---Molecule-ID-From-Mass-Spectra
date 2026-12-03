"""PAT1 builder: child-155 (pinned built notebook) + one last code cell (pat1_cell.py).

usage: python build_pat1.py probe [T]     -> pat1/enveda-exp002-pat1-c155-analogtop1/   (one-candidate public probe)
       python build_pat1.py promote [T]   -> pat1/enveda-exp002-pat1p-c155-promote/     (rank-1 promotion child)
Both builds use the same selection function, so the probe reads exactly the hits of the child's promoted set.
Nothing is pushed or submitted by this script.
"""
import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_DIR = HERE.parents[1] / 'kernels' / 'enveda-exp002-c155-koz520-ownrank'
BASE_NB = BASE_DIR / 'enveda-exp002-c155-koz520-ownrank.ipynb'
BASE_SHA = '867cbb75136e69c654e2d5e3799bac178fca23fc002391d21bbb05857a45776d'
LIMIT = 1_048_576
mode = sys.argv[1]
T = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
assert mode in ('probe', 'promote')

raw = BASE_NB.read_bytes()
assert hashlib.sha256(raw).hexdigest() == BASE_SHA, 'pinned child-155 notebook changed'
nb0 = json.loads(raw.decode('utf-8'))
cell = (HERE / 'pat1_cell.py').read_text(encoding='utf-8')
assert cell.count("PAT1_MODE = 'probe'\n") == 1 and cell.count('PAT1_T = 1.5\n') == 1
cell = cell.replace("PAT1_MODE = 'probe'\n", f"PAT1_MODE = {mode!r}\n").replace('PAT1_T = 1.5\n', f'PAT1_T = {T!r}\n')
compile(cell, 'pat1_cell', 'exec')
last = ''.join([c for c in nb0['cells'] if c['cell_type'] == 'code'][-1]['source'])
assert '[icegl2]' in last, 'child-155 last cell is not the ICE/GL fusion cell'

slug = 'enveda-exp002-pat1-c155-analogtop1' if mode == 'probe' else 'enveda-exp002-pat1p-c155-promote'
nb = copy.deepcopy(nb0)
nb['cells'].append(dict(cell_type='code', execution_count=None, metadata={}, outputs=[],
                        source=cell.splitlines(keepends=True)))
md = nb['cells'][0]
assert md['cell_type'] == 'markdown'
what = ('one-candidate public probe: analog-channel top-1 alone for the promotion set, methane elsewhere'
        if mode == 'probe' else 'rank-1 promotion of the analog-channel top-1 for the promotion set')
md['source'] = [f'{slug}: child-155 (enveda-exp002-c155-koz520-ownrank, notebook sha256 {BASE_SHA[:16]}) + one last cell '
                f'(EXP/EXP002/analog_own/pat1/pat1_cell.py, mode {mode}, T {T}): {what}. ' + ''.join(md['source'])]
dst = HERE / slug
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir()
(dst / f'{slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
meta = json.loads((BASE_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
assert meta['enable_gpu'] is True and meta['enable_internet'] is False and meta['is_private'] is True
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
(dst / 'message.txt').write_text(f'exp002 PAT1 {mode} (T {T}) = child-155 + analog top-1 {mode} cell\n', encoding='utf-8')
# the built notebook differs from child-155 only in the first markdown cell and the appended code cell
a = [c for c in nb0['cells'][1:]]
b = [c for c in json.loads((dst / f'{slug}.ipynb').read_text(encoding='utf-8'))['cells'][1:-1]]
assert a == b, 'code cells changed'
n = json.loads(json.dumps(nb))
for x in n['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []
    if isinstance(x.get('source'), list):
        x['source'] = ''.join(x['source'])
cli = len(json.dumps(n))
out = (dst / f'{slug}.ipynb').read_bytes()
print(slug, 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(out).hexdigest())
assert cli < LIMIT, 'over the push limit'
