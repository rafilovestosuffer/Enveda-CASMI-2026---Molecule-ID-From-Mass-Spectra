"""child-145 = child-146 with our own virtual-tier prior instead of ishankarnick/casmi26-vtlp (D-2026-12-01-10; base child-146 per D-2026-12-01-11).

The eligible twin of child-146 (0.514 block + g2m before the fusion) on the 0.514 block base, built the way child-119 / child-137 were built from the 0.509 / 0.512
lines: the tier reads vt_lp_own.npy (our prior, kernel rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0, public code
EXP/EXP002/vtlp) quantile-mapped onto the published prior's scale with child-119's knots, and the vtlp dataset is no longer
attached. Changes to child-146 (pinned by sha256), nothing else:
  1. tier cell VT_CFG: 'LP': 'vt_lp_e1.npy' -> 'LP': 'vt_lp_own.npy', 'LP_QMAP': child-119's knots (copied from child-119's
     VT_CFG line, byte-identical)
  2. tier cell: child-119's 9-line qmap block inserted right after the LP_PATH line (byte-identical)
  3. tier cell comments stripped for the 1 MiB push limit (the build asserts the stripped cell has the same AST as 1 + 2)
  4. metadata: - dataset ishankarnick/casmi26-vtlp, + kernel source rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0;
     new slug / title; message
usage: python build_c145_icegl_ownq.py
"""
import ast
import copy
import hashlib
import io
import json
import shutil
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
C144 = HERE / 'enveda-exp002-c146-icegl514-g2mpre'   # base = child-146 (D-2026-12-01-11)
C144_SHA = 'd486b90c91b2af95b931c749fc625a57bcf2b07d433a36d52fee8db49b80d533'
C119 = HERE / 'enveda-exp002-c119-ownq'
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='
OLD_LP = "'LP': 'vt_lp_e1.npy'}"
LP_LINE = "        cfg['LP_PATH'] = _vt_find(cfg.pop('LP')); print('[vt] prior', cfg['LP_PATH'], flush=True)"
OWN_KS = 'rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0'
SLUG = 'enveda-exp002-c145-icegl514-ownq'
LIMIT = 1_048_576


def tier_idx(nb):
    i = [k for k, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith(TIER_HEAD)]
    assert len(i) == 1
    return i[0]


def strip_comments(src):
    toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    out = tokenize.untokenize([t._replace(string='') if t.type == tokenize.COMMENT else t for t in toks])
    s = '\n'.join(l.rstrip() for l in out.split('\n') if l.strip())
    assert ast.dump(ast.parse(src)) == ast.dump(ast.parse(s)), 'comment strip changed the code'
    return s + '\n'


def cli_size(n):
    n = json.loads(json.dumps(n))
    for x in n['cells']:
        if x['cell_type'] == 'code' and 'outputs' in x:
            x['outputs'] = []
        if isinstance(x.get('source'), list):
            x['source'] = ''.join(x['source'])
    return len(json.dumps(n))


raw = (C144 / f'{C144.name}.ipynb').read_bytes()
assert hashlib.sha256(raw).hexdigest() == C144_SHA, 'child-146 notebook changed'
nb = json.loads(raw.decode('utf-8'))
nb0 = json.loads(raw.decode('utf-8'))
ti = tier_idx(nb)
t = ''.join(nb['cells'][ti]['source'])

nb119 = json.loads((C119 / f'{C119.name}.ipynb').read_text(encoding='utf-8'))
t119 = ''.join(nb119['cells'][tier_idx(nb119)]['source'])
l119 = [l for l in t119.splitlines() if l.startswith('VT_CFG =')][0]
qmap = l119[l119.index("'LP_QMAP'"):]
assert qmap.endswith(']]}') and "'LP': 'vt_lp_own.npy', " + qmap in l119
L119 = t119.splitlines()
j = L119.index(LP_LINE)
block = L119[j + 1:j + 10]
assert block[0].lstrip().startswith("if cfg.get('LP_QMAP'):") and "cfg['LP_PATH'] = _dst" in block[-1], block

lines = t.splitlines(keepends=True)
k = [i for i, l in enumerate(lines) if l.startswith('VT_CFG =')]
assert len(k) == 1 and lines[k[0]].rstrip('\n').endswith(OLD_LP) and t.count(OLD_LP) == 1
lines[k[0]] = lines[k[0]].rstrip('\n')[:-len(OLD_LP)] + "'LP': 'vt_lp_own.npy', " + qmap + '\n'
m = [i for i, l in enumerate(lines) if l.rstrip('\n') == LP_LINE]
assert len(m) == 1
lines[m[0] + 1:m[0] + 1] = [b + '\n' for b in block]
patched = ''.join(lines)
compile(patched, 'tier', 'exec')
stripped = strip_comments(patched)
assert ast.dump(ast.parse(stripped)) == ast.dump(ast.parse(patched))
nb['cells'][ti]['source'] = stripped.splitlines(keepends=True)
for i, (a, b) in enumerate(zip(nb0['cells'], nb['cells'])):
    if i != ti:
        assert a == b, i
nb['cells'][0]['source'] = [''.join(nb['cells'][0]['source']).replace('enveda-exp002-c146-icegl514-g2mpre', SLUG)
                            + ' child-145: + our own tier prior (vt_lp_own, child-119 quantile map) instead of ishankarnick/casmi26-vtlp.']

dst = HERE / SLUG
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir()
(dst / f'{SLUG}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
meta = json.loads((C144 / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'rafiurrahman01/{SLUG}'
meta['title'] = SLUG.replace('-', ' ')
meta['code_file'] = f'{SLUG}.ipynb'
assert 'ishankarnick/casmi26-vtlp' in meta['dataset_sources']
meta['dataset_sources'] = [d for d in meta['dataset_sources'] if d != 'ishankarnick/casmi26-vtlp']
meta['kernel_sources'] = meta['kernel_sources'] + [OWN_KS]
m119 = json.loads((C119 / 'kernel-metadata.json').read_text(encoding='utf-8'))
assert OWN_KS in m119['kernel_sources'] and 'ishankarnick/casmi26-vtlp' not in m119['dataset_sources']
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = ('exp002 child-145 = child-146 (0.514 block + g2m before the fusion) with our own virtual-tier prior (vt_lp_own, child-119 quantile map) '
       'instead of ishankarnick/casmi26-vtlp: eligible twin (D-2026-12-01-10 / -11)')
(dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
b = (dst / f'{SLUG}.ipynb').read_bytes()
cli = cli_size(json.loads(b.decode('utf-8')))
print(SLUG, 'file', len(b), 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest())
assert cli < LIMIT, 'over the push limit'
