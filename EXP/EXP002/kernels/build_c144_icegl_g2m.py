"""child-144 and probe P144B (D-2026-12-01-09).

Base = the public 0.514 block notebook kozykappa/casmi26-0-514-exp355-ice-gl-guarded-h1n1 (code cells identical to ozertuu's
updated 0.511+ notebook): ishankarnick's 0.509 notebook with new pinned sources / NPF / kmax-1 tier cells (the "0.511 bedrock")
+ ICEBERG 2.1 + GLACIER same-formula re-rank of the final top 25 (exp355 v2, hardened). Pinned by sha256 in icegl514_src/.

  P144B     = base code cells unchanged; markdown cells -> one credit header; notebook-level metadata trimmed (no cell reads it).
  child-144 = P144B + child-116's g2m cell appended last (after the fusion cell). Its comments are stripped for the 1 MiB push
              limit; the build asserts the stripped cell parses to the same AST as child-116 cell 24 (same code, same strings).
              + dataset deepernet/casmi26-c3gen, + kernel source rafiurrahman01/enveda-exp223-gen100m-index (account 1 only).
usage: python build_c144_icegl_g2m.py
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
SRC = HERE / 'icegl514_src'
NB = SRC / 'casmi26-0-514-exp355-ice-gl-guarded-h1n1.ipynb'
SHA = '850f73b0a975bd1809452d66f85f8f1948ed1d49073998fff0e93c7dcd14c0fb'
C116 = HERE / 'enveda-exp002-v509-genmf-rank3'
C116_SHA = 'd8b6b55e62f9afcde58cb1002265a98a0134a4acc78a076e39a9567037e86e7b'
G2M_HEAD = '# ---- GEN-S G2M (expA225 PASS branch)'
FUSION_HEAD = '# ===== Forward MS/MS Isomer Fusion v2: ICEBERG 2.1 + GLACIER'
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
assert ''.join(code0[-1]['source']).startswith(FUSION_HEAD), 'the fusion cell is not the last code cell'
src_all = ''.join(''.join(c['source']) for c in code0)
assert '.ipynb' not in src_all or 'kernel-metadata' not in src_all

raw116 = (C116 / f'{C116.name}.ipynb').read_bytes()
assert hashlib.sha256(raw116).hexdigest() == C116_SHA, 'child-116 notebook changed'
g = [c for c in json.loads(raw116.decode('utf-8'))['cells'] if c['cell_type'] == 'code' and ''.join(c['source']).startswith(G2M_HEAD)]
assert len(g) == 1
g2m = copy.deepcopy(g[0])
g2m['outputs'] = []
g2m['execution_count'] = None
g2m['source'] = (G2M_HEAD + ' -- child-116 cell 24, comments stripped (D-2026-12-01-09)\n'
                 + strip_comments(''.join(g[0]['source']))).splitlines(keepends=True)
compile(''.join(g2m['source']), 'g2m', 'exec')
assert ast.dump(ast.parse(''.join(g2m['source']))) == ast.dump(ast.parse(''.join(g[0]['source'])))

meta0 = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
CREDIT = ('{slug}: built by EXP/EXP002/kernels/build_c144_icegl_g2m.py (D-2026-12-01-09) from the public notebook '
          'kozykappa/casmi26-0-514-exp355-ice-gl-guarded-h1n1 (sha256 850f73b0a975bd18; code cells identical to '
          'ozertuu/casmi26-0-511-from-peaks-to-structures). Credit: ozertuu (bedrock), adityaraj0612 (exp355 ICE+GL), kozykappa '
          '(hardened fusion cell), ishankarnick (0.509 notebook, virtual tier) and the authors they credit. Markdown dropped (push size). {extra}')


def build(slug, with_g2m, g2m_before_fusion=False):
    nb = copy.deepcopy(nb0)
    extra = ("+ our g2m cell (child-116 cell 24, Tay et al. 2023 generator CC0) appended last." if with_g2m else 'Code cells unchanged.')
    if g2m_before_fusion:
        extra = "+ our g2m cell (child-116 cell 24, Tay et al. 2023 generator CC0) after the tier cell, before the fusion cell."
    nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[CREDIT.format(slug=slug, extra=extra)])] + copy.deepcopy(code0)
    for k in ('casmi', 'papermill', 'kaggle'):
        nb['metadata'].pop(k, None)
    assert set(nb['metadata']) <= {'kernelspec', 'language_info'}, sorted(nb['metadata'])
    if with_g2m and g2m_before_fusion:   # child-146: g2m in child-116's position (right after the tier cell), fusion last
        nb['cells'].insert(len(nb['cells']) - 1, g2m)
        code = [c for c in nb['cells'] if c['cell_type'] == 'code']
        assert code[:-2] == code0[:-1] and code[-2] == g2m and code[-1] == code0[-1]
        assert ''.join(code[-3]['source']).startswith('# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) =====')
    elif with_g2m:
        nb['cells'].append(g2m)
        code = [c for c in nb['cells'] if c['cell_type'] == 'code']
        assert code[:len(code0)] == code0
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
        assert set(m116['dataset_sources']) <= set(meta['dataset_sources'])
        assert set(m116['kernel_sources']) <= set(meta['kernel_sources'])
    (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    if with_g2m:
        msg116 = (C116 / 'message.txt').read_text(encoding='utf-8').strip()
        tail = msg116.split(' + top 1 new MERGED', 1)[1]
        msg = ('exp002 child-144 = public 0.514 block notebook (0.511 bedrock + ICEBERG/GLACIER isomer fusion v2, kozykappa exp355) '
               'unchanged + child-116\'s g2m cell: top 1 new MERGED' + tail + ' (D-2026-12-01-09)')
        if g2m_before_fusion:
            msg = ('exp002 child-146 = public 0.514 block notebook (0.511 bedrock + ICEBERG/GLACIER isomer fusion v2, kozykappa exp355) '
                   '+ child-116\'s g2m cell after the tier cell, before the fusion cell: top 1 new MERGED' + tail + ' (D-2026-12-01-11)')
    else:
        msg = ('exp002 probe P144B = public 0.514 block notebook (kozykappa exp355 v2) unchanged; calibration probe for child-144, '
               'never a final pick (D-2026-12-01-09)')
    (dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
    b = (dst / f'{slug}.ipynb').read_bytes()
    cli = cli_size(json.loads(b.decode('utf-8')))
    print(slug, 'file', len(b), 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest())
    print('  message:', msg)
    assert cli < LIMIT, 'over the push limit'


build('enveda-exp002-p144b-icegl514', with_g2m=False)
build('enveda-exp002-c144-icegl514-g2m', with_g2m=True)
build('enveda-exp002-c146-icegl514-g2mpre', with_g2m=True, g2m_before_fusion=True)   # D-2026-12-01-11
