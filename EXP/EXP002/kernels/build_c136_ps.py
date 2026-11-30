"""child-136 / child-137 = our tier lineage + ishankarnick's parent-spectrum evidence (PS) in the virtual tier's ORDER only (D-2026-11-30-01).

Source of the change: public notebook ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence v1 (Apache 2.0, public 0.512; read
30 Nov 2026). Its tier cell is pinned in ps512_src/tier_cell_ps512.py (sha256 below). For each tier row's pool parent with
train.parquet spectra ([M+H]+ / [M-H]-, <= 6 rows, sqrt intensities, 0.01 Da bins, top 60 peaks, precursor region removed) it
takes the greedy modified cosine (0.02 Da, unshifted or shifted by the precursor difference, >= 4 matched peaks else 0) against
the query's consensus spectrum and adds w * evidence to the row's prior before the K cut. With gate False the runner subtracts
w * evidence from s again before the merge, so the comparison with the pipeline's answers is unchanged (ordering only).

Changes to the source notebook (child-116 or child-119, pinned by sha256), nothing else:
  1. tier cell: the embedded vt_core.py / vt_runner.py -> the ps512 versions (the only differences are the PS code paths, which
     are inert without cfg PS; checked by diff 30 Nov)
  2. tier cell: NEURAL path line -> ps512's (absolute paths pass through; ours are all globs, so no effect)
  3. tier cell: the ps512 'if cfg.get('PS')' block (vt_pid.npy + competition train.parquet)
  4. VT_CFG += 'PS': {'w': 1.0, 'minm': 4, 'gate': False}   (VT_RULE, scorers, prior unchanged: kmax 10, two scorers)
  5. metadata: + dataset ishankarnick/casmi26-vtpid; new slug / title; message
usage: python build_c136_ps.py --child 136 --src enveda-exp002-v509-genmf-rank3 --slug enveda-exp002-c136-ps-v509-genmf-rank3
       python build_c136_ps.py --child 137 --src enveda-exp002-c119-ownq --slug enveda-exp002-c137-ps-ownq
"""
import argparse
import ast
import base64
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
PS_CELL = HERE / 'ps512_src' / 'tier_cell_ps512.py'
PS_SHA = 'f9adc25c470147c56e5c1e6a362e57f63f84762c91e8c6e24fb00672ba0314e2'   # cell 52 of the v1 notebook, bytes as published (LF only)
SRC_SHA = {'enveda-exp002-v509-genmf-rank3': None, 'enveda-exp002-c119-ownq': None}   # printed, checked against the pushed bytes by the caller
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='
PS_CFG = "'PS': {'w': 1.0, 'minm': 4, 'gate': False}"

ap = argparse.ArgumentParser()
ap.add_argument('--child', type=int, required=True)
ap.add_argument('--src', required=True, choices=sorted(SRC_SHA))
ap.add_argument('--slug', required=True)
ap.add_argument('--owner', default='rafiurrahman01')
ap.add_argument('--wt', action='store_true', help='D-2026-11-30-03 pass branch: + within-test parents (p136_src files, PS wt True)')
args = ap.parse_args()
WT_SHA = {'vt_core.py': '08aa58da0d866cc13e8066f665f6036ec9accb1f104bdf23a08528492398c17b',
          'vt_runner.py': '81e5fcd60e9c86939010f5a32068462b529325411773c672a8b7b983de4dc2e1'}
if args.wt:
    PS_CFG = "'PS': {'w': 1.0, 'minm': 4, 'gate': False, 'wt': True}"

ps_raw = PS_CELL.read_bytes()
assert hashlib.sha256(ps_raw).hexdigest() == PS_SHA, 'ps512 tier cell changed'
ps = ps_raw.decode('utf-8')
assert '\r' not in ps, 'CR in the pinned cell'


def vt_files_line(s):
    ls = [l for l in s.split('\n') if l.startswith('_VT_FILES = ')]
    assert len(ls) == 1
    return ls[0]


def vt_files(s):
    d = ast.literal_eval(vt_files_line(s)[len('_VT_FILES = '):])
    return {k: base64.b64decode(v) for k, v in d.items()}


def one_line(s, prefix):
    ls = [l for l in s.split('\n') if l.startswith(prefix)]
    assert len(ls) == 1, (prefix, len(ls))
    return ls[0]


PS_FILES = vt_files(ps)
PS_FILES_LINE = vt_files_line(ps)
if args.wt:
    for k, h in WT_SHA.items():
        b = (HERE / 'p136_src' / k).read_bytes()
        assert hashlib.sha256(b).hexdigest() == h and b'\r' not in b, k
        PS_FILES[k] = b
    PS_FILES_LINE = '_VT_FILES = ' + repr({k: base64.b64encode(v).decode('ascii') for k, v in PS_FILES.items()})
PS_NEURAL = one_line(ps, "        cfg['NEURAL'] = ")
i0 = ps.index("    if cfg.get('PS'):")
i1 = ps.index("    if cfg.get('EXTRA'):")
PS_BLOCK = ps[i0:i1]
assert PS_BLOCK.count('\n') == 3, PS_BLOCK

SRC = HERE / args.src
raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
print('source', SRC.name, 'notebook sha256', hashlib.sha256(raw).hexdigest())
nb = json.loads(raw.decode('utf-8'))
idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith(TIER_HEAD)]
assert len(idx) == 1, idx
c = nb['cells'][idx[0]]
s0 = ''.join(c['source'])

# 1. embedded modules: the source must carry the published 0.509 versions; the ps512 versions add only the PS code paths
old = vt_files(s0)
assert set(old) == set(PS_FILES), (sorted(old), sorted(PS_FILES))
for k in ('vt_kit_features.py', 'vt_kit_model.py'):
    assert old[k] == PS_FILES[k], k
for k in ('vt_core.py', 'vt_runner.py'):
    assert old[k] != PS_FILES[k] and len(PS_FILES[k]) > len(old[k]), k
s = s0.replace(vt_files_line(s0), PS_FILES_LINE, 1)
# 2. NEURAL path line
OLD_NEURAL = "        cfg['NEURAL'] = [[_vt_find(pat), w] for pat, w in cfg['NEURAL']]"
assert s.count(OLD_NEURAL) == 1
s = s.replace(OLD_NEURAL, PS_NEURAL, 1)
# 3. PS block before the EXTRA block
ANCHOR = "    if cfg.get('EXTRA'):"
assert s.count(ANCHOR) == 1 and "cfg.get('PS')" not in s
s = s.replace(ANCHOR, PS_BLOCK + ANCHOR, 1)
# 4. VT_CFG += PS (VT_RULE untouched)
cfg_line = one_line(s, 'VT_CFG = ')
assert cfg_line.endswith('}') and "'PS'" not in cfg_line
new_cfg = cfg_line[:-1] + ', ' + PS_CFG + '}'
s = s.replace(cfg_line, new_cfg, 1)
rule_old, rule_new = one_line(s0, 'VT_RULE = '), one_line(s, 'VT_RULE = ')
assert rule_old == rule_new and "'kmax': 10" in rule_new, rule_new
cfg_eval = ast.literal_eval(new_cfg[len('VT_CFG = '):])
assert cfg_eval['PS'] == dict({'w': 1.0, 'minm': 4, 'gate': False}, **({'wt': True} if args.wt else {})) and len(cfg_eval['NEURAL']) == 2, cfg_eval['NEURAL']
compile(s, 'vt_cell', 'exec')
assert '\r' not in s
c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)

# every other cell byte-identical
nb0 = json.loads(raw.decode('utf-8'))
for j, (a, b) in enumerate(zip(nb0['cells'], nb['cells'])):
    if j != idx[0]:
        assert a == b, j

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
txt = json.dumps(nb, ensure_ascii=False, indent=1)
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'{args.owner}/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
assert 'ishankarnick/casmi26-vtpid' not in meta['dataset_sources']
meta['dataset_sources'] = sorted(meta['dataset_sources'] + ['ishankarnick/casmi26-vtpid'])
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg0 = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
src_child = 'child-116' if args.src == 'enveda-exp002-v509-genmf-rank3' else 'child-119'
wt_txt = (' + within-test parents (each test molecule\'s own query spectrum stands for its pipeline rank 1; P136W pass, '
          'D-2026-11-30-03)') if args.wt else ''
msg = (f'exp002 child-{args.child} = {src_child} + parent-spectrum evidence (public ishankarnick 0.512 notebook, casmi26-vtpid){wt_txt} '
       f'in the virtual tier ORDER only (PS w 1.0, minm 4, gate off; kmax 10 and both scorers unchanged; D-2026-11-30-01); '
       f'{msg0[len("exp002 "):] if msg0.startswith("exp002 ") else msg0}')
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; sha256', hashlib.sha256((DST / f'{args.slug}.ipynb').read_bytes()).hexdigest())
print('message:', msg[:400])
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
