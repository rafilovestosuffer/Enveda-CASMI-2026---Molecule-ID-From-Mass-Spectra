"""child-157 (D-2026-12-03-07): eligibility twin of child-153 (exp375 + g2m, public 0.518) = child-153 with the tier's x1full
scorer glob replaced by our x1own retrain (kernel rafiurrahman01/enveda-x1own-train, D-2026-12-03-04 PASS); x1full dataset
detached. One glob changed in one plain code cell. Commit only; submitted only if the host rules x1full ineligible.
usage: python build_c157_x1own.py
"""
import copy, hashlib, json, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-c153-exp375-g2m'
OLD_G, NEW_G = 'casmi-scorer-x1full/**/final_model.pt', 'enveda-x1own-train/**/final_model.pt'
LIMIT = 1_048_576
nb0 = json.loads((SRC / f'{SRC.name}.ipynb').read_bytes().decode('utf-8'))
nb = copy.deepcopy(nb0)
code = [c for c in nb['cells'] if c['cell_type'] == 'code']
hits = [i for i, c in enumerate(code) if 'x1full' in ''.join(c['source'])]
assert len(hits) == 1, hits
s = ''.join(code[hits[0]]['source'])
assert s.count(OLD_G) == 1 and s.count('x1full') == 1
code[hits[0]]['source'] = s.replace(OLD_G, NEW_G).splitlines(keepends=True)
slug = 'enveda-exp002-c157-exp375-g2m-x1own'
md = [c for c in nb['cells'] if c['cell_type'] == 'markdown']
md[0]['source'] = [''.join(md[0]['source']).replace(SRC.name, slug, 1) + ' child-157: + our x1own retrain in place of x1full '
                   '(kernel rafiurrahman01/enveda-x1own-train; x1full dataset detached; D-2026-12-03-07).']
dst = HERE / slug
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir()
(dst / f'{slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
assert 'ishankarnick/casmi-scorer-x1full' in meta['dataset_sources']
meta['dataset_sources'] = [d for d in meta['dataset_sources'] if d != 'ishankarnick/casmi-scorer-x1full']
meta['kernel_sources'] = meta['kernel_sources'] + ['rafiurrahman01/enveda-x1own-train']
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip().replace(
    'exp002 child-153 =', 'exp002 child-157 = child-153 with our x1own retrain in place of x1full (eligibility twin, D-2026-12-03-07); child-153 =', 1)
(dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
n = json.loads(json.dumps(nb))
for x in n['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []
    if isinstance(x.get('source'), list):
        x['source'] = ''.join(x['source'])
cli = len(json.dumps(n))
print(slug, 'cell', hits[0], 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256((dst / f'{slug}.ipynb').read_bytes()).hexdigest())
assert cli < LIMIT
