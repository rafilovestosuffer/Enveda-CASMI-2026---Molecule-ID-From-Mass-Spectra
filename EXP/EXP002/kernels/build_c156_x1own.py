"""child-156 (D-2026-12-03-06): eligibility twin of child-155 = child-155 with the virtual tier's second scorer x1full
(ishankarnick/casmi-scorer-x1full, run notebook 403) replaced by OUR retrain x1own (kernel rafiurrahman01/enveda-x1own-train,
D-2026-12-03-04 PASS). The only code change is one glob in the lzma-packed tier cell ('casmi-scorer-x1full/**/final_model.pt'
-> 'enveda-x1own-train/**/final_model.pt'), with the cell's own sha256 assert updated to the new body. The x1full dataset is
detached so the twin provably cannot read it. Commit only; submitted only if the host rules x1full ineligible.
usage: python build_c156_x1own.py
"""
import base64
import copy
import hashlib
import json
import lzma
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-c155-koz520-ownrank'
OLD_G, NEW_G = 'casmi-scorer-x1full/**/final_model.pt', 'enveda-x1own-train/**/final_model.pt'
LIMIT = 1_048_576
nb0 = json.loads((SRC / f'{SRC.name}.ipynb').read_bytes().decode('utf-8'))
cells = [c for c in nb0['cells'] if c['cell_type'] == 'code']
hits = []
for i, c in enumerate(cells):
    s = ''.join(c['source'])
    m = re.search(r"b85decode\('([^']+)'\)", s)
    body = lzma.decompress(base64.b85decode(m.group(1))).decode('utf-8') if (m and 'stored losslessly' in s[:100]) else s
    if 'x1full' in body:
        hits.append((i, s, m, body))
assert len(hits) == 1, [h[0] for h in hits]
i, s, m, body = hits[0]
assert body.count(OLD_G) == 1 and body.count('x1full') == 1
old_sha = hashlib.sha256(body.encode('utf-8')).hexdigest()
assert s.count(old_sha) == 1, 'sha assert not found'
nbody = body.replace(OLD_G, NEW_G)
new_sha = hashlib.sha256(nbody.encode('utf-8')).hexdigest()
payload = base64.b85encode(lzma.compress(nbody.encode('utf-8'))).decode('ascii')
ns = s.replace(m.group(1), payload).replace(old_sha, new_sha)
assert lzma.decompress(base64.b85decode(re.search(r"b85decode\('([^']+)'\)", ns).group(1))).decode('utf-8') == nbody

slug = 'enveda-exp002-c156-koz520-ownrank-x1own'
nb = copy.deepcopy(nb0)
code = [c for c in nb['cells'] if c['cell_type'] == 'code']
code[i]['source'] = ns.splitlines(keepends=True)
md = [c for c in nb['cells'] if c['cell_type'] == 'markdown']
md[0]['source'] = [''.join(md[0]['source']).replace(SRC.name, slug, 1) + ' child-156: + our x1own retrain in place of x1full '
                   '(kernel rafiurrahman01/enveda-x1own-train; x1full dataset detached; D-2026-12-03-06).']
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
msg = ((SRC / 'message.txt').read_text(encoding='utf-8').strip().replace('exp002 child-155 =', 'exp002 child-156 = child-155 with our x1own retrain in place of x1full (eligibility twin, D-2026-12-03-06); child-155 =', 1))
(dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
n = json.loads(json.dumps(nb))
for x in n['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []
    if isinstance(x.get('source'), list):
        x['source'] = ''.join(x['source'])
cli = len(json.dumps(n))
b = (dst / f'{slug}.ipynb').read_bytes()
print(slug, 'cell', i, 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest())
assert cli < LIMIT
