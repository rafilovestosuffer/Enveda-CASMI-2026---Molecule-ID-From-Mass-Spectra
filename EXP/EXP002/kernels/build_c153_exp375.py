"""child-153 and probe P153B (D-2026-12-02-04).

Base = public notebook shalukumari456/casmi26-exp375-parent512-0516-h1n1 (team best 0.516, official LB 2 Dec 10:57 UTC), pinned
by sha256 in exp375_src/. Its code cells equal our child-138 base (ps512_src) except three added layers (cell 21 names NPX_LAM 0.38 only as a fallback; cell 0 sets 0.35 and the logs print lam 0.35, D-2026-12-02-07):
NLC (neutral-loss consistency), bounded shortlist rerankers, ICEBERG/GLACIER v2 guarded fusion (audit 2 Dec, celldiff).

  P153B     = base code cells unchanged; markdown -> one credit header; notebook metadata trimmed. Same-day control, never a pick.
  child-153 = P153B + child-116's g2m cell (comments stripped, AST-equal to child-116 cell 24) right after the tier cell,
              before the shortlist rerankers and the fusion (child-146's position: the fusion runs last under the time guard).
              + dataset deepernet/casmi26-c3gen, + kernel source rafiurrahman01/enveda-exp223-gen100m-index (account 1 only).
usage: python build_c153_exp375.py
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
SRC = HERE / 'exp375_src'
NB = SRC / 'casmi26-exp375-parent512-0516-h1n1.ipynb'
SHA = 'ad9f8aae6412f12e3a4f73a5bd549af7a5f01879e9a287fc9271e2ba6f3e394e'
C116 = HERE / 'enveda-exp002-v509-genmf-rank3'
C116_SHA = 'd8b6b55e62f9afcde58cb1002265a98a0134a4acc78a076e39a9567037e86e7b'
G2M_HEAD = '# ---- GEN-S G2M (expA225 PASS branch)'
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='
SHORT_HEAD = '"""Bounded shortlist rerankers'
FUSION_HEAD = '# ===== Forward MS/MS Isomer Fusion v2 (guarded)'
LIMIT = 1_048_576


def cli_size(n):
    """What the Kaggle CLI uploads (code outputs cleared, sources joined, json.dumps ASCII-escaped)."""
    n = json.loads(json.dumps(n))
    for x in n['cells']:
        if x['cell_type'] == 'code' and 'outputs' in x:
            x['outputs'] = []
        if isinstance(x.get('source'), list):
            x['source'] = ''.join(x['source'])
    return len(json.dumps(n))


def strip_comments(src):
    toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    out = tokenize.untokenize([t._replace(string='') if t.type == tokenize.COMMENT else t for t in toks])
    s = '\n'.join(l.rstrip() for l in out.split('\n') if l.strip())
    assert ast.dump(ast.parse(src)) == ast.dump(ast.parse(s)), 'comment strip changed the code'
    return s + '\n'


raw = NB.read_bytes()
assert hashlib.sha256(raw).hexdigest() == SHA, 'pinned base notebook changed'
nb0 = json.loads(raw.decode('utf-8'))
code0 = [c for c in nb0['cells'] if c['cell_type'] == 'code']
heads = [''.join(c['source']).lstrip() for c in code0]
assert heads[-1].startswith(FUSION_HEAD) and heads[-2].startswith(SHORT_HEAD) and heads[-3].startswith(TIER_HEAD), \
    'exp375 tail is not tier -> shortlist -> fusion'
src_all = ''.join(heads)

raw116 = (C116 / f'{C116.name}.ipynb').read_bytes()
assert hashlib.sha256(raw116).hexdigest() == C116_SHA, 'child-116 notebook changed'
g = [c for c in json.loads(raw116.decode('utf-8'))['cells'] if c['cell_type'] == 'code' and ''.join(c['source']).startswith(G2M_HEAD)]
assert len(g) == 1
g2m = copy.deepcopy(g[0])
g2m['outputs'] = []
g2m['execution_count'] = None
g2m['source'] = (G2M_HEAD + ' -- child-116 cell 24, comments stripped (D-2026-12-02-04)\n'
                 + strip_comments(''.join(g[0]['source']))).splitlines(keepends=True)
compile(''.join(g2m['source']), 'g2m', 'exec')
assert ast.dump(ast.parse(''.join(g2m['source']))) == ast.dump(ast.parse(''.join(g[0]['source'])))

meta0 = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
CREDIT = ('{slug}: built by EXP/EXP002/kernels/build_c153_exp375.py (D-2026-12-02-04) from the public notebook '
          'shalukumari456/casmi26-exp375-parent512-0516-h1n1 (sha256 ad9f8aae6412f12e). Credit: shalukumari456 (exp375), '
          'adityaraj0612 (exp355/365 ICE+GL), kozykappa (hardened fusion), dennis6886 (NLC, shortlist rerankers), ishankarnick '
          '(parent512 notebook, virtual tier) and the authors they credit. Markdown dropped (push size). {extra}')


def build(slug, with_g2m):
    nb = copy.deepcopy(nb0)
    extra = ("+ our g2m cell (child-116 cell 24, Tay et al. 2023 generator CC0) after the tier cell, before the shortlist "
             "rerankers and the fusion." if with_g2m else 'Code cells unchanged.')
    nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[CREDIT.format(slug=slug, extra=extra)])] + copy.deepcopy(code0)
    for k in ('casmi', 'papermill', 'kaggle'):
        nb['metadata'].pop(k, None)
    assert set(nb['metadata']) <= {'kernelspec', 'language_info'}, sorted(nb['metadata'])
    if with_g2m:
        nb['cells'].insert(len(nb['cells']) - 2, g2m)
        code = [c for c in nb['cells'] if c['cell_type'] == 'code']
        assert code[:-3] == code0[:-2] and code[-3] == g2m and code[-2:] == code0[-2:]
        assert ''.join(code[-4]['source']).lstrip().startswith(TIER_HEAD)
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    assert len(code) == len(code0) + int(with_g2m)
    assert '\r' not in ''.join(''.join(c['source']) for c in code)
    dst = HERE / slug
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir()
    (dst / f'{slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
    meta = copy.deepcopy(meta0)
    meta.pop('id_no', None)
    meta['id'] = f'rafiurrahman01/{slug}'
    meta['title'] = slug.replace('-', ' ')
    meta['code_file'] = f'{slug}.ipynb'
    meta['is_private'] = True
    meta['keywords'] = ['gpu']
    assert meta['enable_gpu'] is True and meta['enable_internet'] is False and meta['machine_shape'] == 'NvidiaTeslaT4'
    if with_g2m:
        meta['dataset_sources'] = meta['dataset_sources'] + ['deepernet/casmi26-c3gen']
        meta['kernel_sources'] = meta['kernel_sources'] + ['rafiurrahman01/enveda-exp223-gen100m-index']
        m116 = json.loads((C116 / 'kernel-metadata.json').read_text(encoding='utf-8'))
        assert set(m116['dataset_sources']) <= set(meta['dataset_sources']), set(m116['dataset_sources']) - set(meta['dataset_sources'])
        assert set(m116['kernel_sources']) <= set(meta['kernel_sources'])
    (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    if with_g2m:
        msg116 = (C116 / 'message.txt').read_text(encoding='utf-8').strip()
        tail = msg116.split(' + top 1 new MERGED', 1)[1]
        msg = ('exp002 child-153 = public exp375 notebook (shalukumari456, parent512 + NLC + shortlist rerankers + ICE/GL v2; team '
               '0.516) + child-116\'s g2m cell after the tier cell: top 1 new MERGED' + tail + ' (D-2026-12-02-04)')
    else:
        msg = ('exp002 probe P153B = public exp375 notebook (shalukumari456) unchanged; same-day control for child-153, never a '
               'final pick (D-2026-12-02-04)')
    (dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
    b = (dst / f'{slug}.ipynb').read_bytes()
    cli = cli_size(json.loads(b.decode('utf-8')))
    print(slug, 'file', len(b), 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest())
    print('  message:', msg)
    assert cli < LIMIT, 'over the push limit'


build('enveda-exp002-p153b-exp375', with_g2m=False)
build('enveda-exp002-c153-exp375-g2m', with_g2m=True)
