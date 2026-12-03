"""child-155 (D-2026-12-03-03, built only after expA238 PASS): the public notebook kozykappa/casmi26-0-517-nlc-overlay-ice-gl
(pinned in koz520_src/, = V66AG 0.517 + overlay + ICE/GL) with the embedded analog_ranker3.txt replaced by OUR retrained
LightGBM ranker (expA238, public training code in EXP/EXP002/analog_own/). Every code line is unchanged: cell 30's embedded
file dict keeps the name 'analog_ranker3.txt'; only its (sha256, lzma+b85 payload) pair changes. All other embedded files
(analog_core.py, analog_gen.py, analog_fpnet.py, frag_rescore.py) stay byte-identical.
usage: python build_c155_koz520_own.py PATH/TO/analog_ranker_own.txt
"""
import ast
import base64
import copy
import hashlib
import json
import lzma
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'koz520_src'
NB = next(SRC.glob('*.ipynb'))
SHA = 'f7c0e515faacfb75'
LIMIT = 1_048_576
OLD_SHA = None
model = Path(sys.argv[1]).read_bytes()
assert model.startswith(b'tree') and b'objective=lambdarank' in model and b'feature_names=n_nb max_sc' in model, 'not a ranker'

raw = NB.read_bytes()
assert hashlib.sha256(raw).hexdigest().startswith(SHA), 'pinned base notebook changed'
nb0 = json.loads(raw.decode('utf-8'))
cells = [c for c in nb0['cells'] if c['cell_type'] == 'code']
idx = [i for i, c in enumerate(cells) if ''.join(c['source']).startswith("# Files published in the exact scored notebook's Output tab.")]
assert len(idx) == 1
src = ''.join(cells[idx[0]]['source'])
d = None
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Dict):
        d = ast.literal_eval(node.func.value)
        break
assert d and 'analog_ranker3.txt' in d
old_sha, old_payload = d['analog_ranker3.txt']
new_sha = hashlib.sha256(model).hexdigest()
new_payload = base64.b85encode(lzma.compress(model)).decode('ascii')
assert lzma.decompress(base64.b85decode(new_payload)) == model
assert src.count(old_sha) == 1 and src.count(old_payload) == 1
new_src = src.replace(old_sha, new_sha).replace(old_payload, new_payload)
# the edited cell must differ from the original only in that one dict value
d2 = None
for node in ast.walk(ast.parse(new_src)):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Dict):
        d2 = ast.literal_eval(node.func.value)
        break
assert set(d2) == set(d) and all(d2[k] == d[k] for k in d if k != 'analog_ranker3.txt')
assert d2['analog_ranker3.txt'] == (new_sha, new_payload)

# D-2026-12-03-05: feed the fp_ab channel from the fold-safe fold0 bank, as in expA238's training rows (z_ab = z_f0).
FP_OLD = "r = subprocess.run([sys.executable, os.path.join(dst, 'analog_fpnet.py'), src, dst_npz, code, fold0, *ab],"
FP_NEW = "r = subprocess.run([sys.executable, os.path.join(dst, 'analog_fpnet.py'), src, dst_npz, code, fold0, fold0],"
fi = [i for i, c in enumerate(cells) if ''.join(c['source']).count(FP_OLD) == 1]
assert len(fi) == 1, 'fpnet call line not found exactly once'

slug = 'enveda-exp002-c155-koz520-ownrank'
nb = copy.deepcopy(nb0)
code_cells = [c for c in nb['cells'] if c['cell_type'] == 'code']
code_cells[idx[0]]['source'] = new_src.splitlines(keepends=True)
fs = ''.join(code_cells[fi[0]]['source'])
code_cells[fi[0]]['source'] = fs.replace(FP_OLD, FP_NEW).splitlines(keepends=True)
assert ''.join(code_cells[fi[0]]['source']).count(FP_NEW) == 1
credit = (f'{slug}: built by EXP/EXP002/kernels/build_c155_koz520_own.py (D-2026-12-03-03) from the public notebook '
          'kozykappa/casmi26-0-517-nlc-overlay-ice-gl (sha256 f7c0e515faacfb75). Only change: the embedded analog_ranker3.txt '
          f'is our own retrain (expA238, sha256 {new_sha[:16]}; training code public in our repo, EXP/EXP002/analog_own/), and its fp_ab input comes from the fold-safe fold0 bank as in training (one argument in the fpnet call). '
          'Credit: kozykappa, josepedrosolano (V66AG analog channel code), dennis6886, adityaraj0612 (ICE+GL), shalukumari456 '
          '(overlay / exp375) and the authors they credit.')
nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[credit])] + code_cells
for k in ('casmi', 'papermill', 'kaggle'):
    nb['metadata'].pop(k, None)
dst = HERE / slug
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir()
(dst / f'{slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.pop('id_no', None)
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb', is_private=True, keywords=['gpu'])
assert meta['enable_gpu'] is True and meta['enable_internet'] is False and meta['machine_shape'] == 'NvidiaTeslaT4'
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = ('exp002 child-155 = public kozykappa casmi26-0-517-nlc-overlay-ice-gl (V66AG 0.517 + overlay + ICE/GL; team 0.520) with '
       f'the analog ranker replaced by our own retrain (expA238, public training code, model sha256 {new_sha[:12]}; fp_ab from fold0 as in training) '
       '(D-2026-12-03-03)')
(dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
n = json.loads(json.dumps(nb))
for x in n['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []
    if isinstance(x.get('source'), list):
        x['source'] = ''.join(x['source'])
cli = len(json.dumps(n))
b = (dst / f'{slug}.ipynb').read_bytes()
print(slug, 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest(), 'model', new_sha[:16])
assert cli < LIMIT, 'over the push limit'
