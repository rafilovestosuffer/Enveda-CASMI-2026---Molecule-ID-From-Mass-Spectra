"""DFZ children (pass branch of D-2026-12-01-01 / -02): a built child whose virtual-tier cell embeds the public ps512 runner
(sha256 0e55f149...) + our DreamsFP-v2 r2b in the tier runner's molecule logits, z = (1 - w) z_bank + w z_r2b.
Changes in the tier cell only: embedded vt_runner.py -> p136d_src/vt_runner.py (the P136D runner), VT_CFG += DFP (loud False:
in a child a DFP failure keeps the plain logits, i.e. the base child's tier), the DFP path block before EXTRA. Metadata: + the r2b
kernel output and the training-code dataset (pinned dreams_model.py). Account 1 (the checkpoint is a private kernel output there).
Each child needs its own D-entry before it is pushed.
usage: python build_dfz.py --base enveda-exp002-c138-ps512-genmf-rank3 --base-sha <sha256> --slug enveda-exp002-c146-dfz-c138 --w 0.3333333333333333 --did D-...
"""
import argparse
import ast
import base64
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = HERE / 'p136d_src' / 'vt_runner.py'
RUNNER_SHA = '567b0d68b0a0ecb436f520fe6efdd539f94689dc7c12c861d6ae7e7fda217e52'
PS512_RUNNER_SHA = '0e55f149'
DM_SHA = '36a7f3451d60a5ca3057a64287c66003fc778d2398374537b534b7033473ded3'
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='
DFP_KERNEL = 'rafiurrahman01/enveda-exp002-dfp-v2-r2b'
TC_DATASET = 'ahmedberatozer/casmi26-training-code'

ap = argparse.ArgumentParser()
ap.add_argument('--base', required=True); ap.add_argument('--base-sha', required=True); ap.add_argument('--slug', required=True)
ap.add_argument('--w', type=float, required=True); ap.add_argument('--did', required=True)
ap.add_argument('--drop-md', action='store_true', help='replace the markdown cells by one short header (push limit; no effect on execution)')
ap.add_argument('--trim-meta', action='store_true', help='drop notebook-level metadata no cell reads (as build_i1.py)')
a = ap.parse_args()
assert 0.0 < a.w <= 1.0


def one_line(s, prefix):
    ls = [l for l in s.split('\n') if l.startswith(prefix)]
    assert len(ls) == 1, (prefix, len(ls))
    return ls[0]


SRC = HERE / a.base
raw = (SRC / f'{a.base}.ipynb').read_bytes()
assert hashlib.sha256(raw).hexdigest() == a.base_sha, hashlib.sha256(raw).hexdigest()
nb0 = json.loads(raw.decode('utf-8')); nb = json.loads(raw.decode('utf-8'))
idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith(TIER_HEAD)]
assert len(idx) == 1
c = nb['cells'][idx[0]]; s0 = ''.join(c['source']); assert '\r' not in s0 and 'DFP' not in s0
run = RUNNER.read_bytes(); assert hashlib.sha256(run).hexdigest() == RUNNER_SHA and b'\r' not in run
fl = one_line(s0, '_VT_FILES = ')
files = {k: base64.b64decode(v) for k, v in ast.literal_eval(fl[len('_VT_FILES = '):]).items()}
assert hashlib.sha256(files['vt_runner.py']).hexdigest().startswith(PS512_RUNNER_SHA), 'base tier runner is not the ps512 runner'
files['vt_runner.py'] = run
s = s0.replace(fl, '_VT_FILES = ' + repr({k: base64.b64encode(v).decode('ascii') for k, v in files.items()}), 1)
cfg_line = one_line(s, 'VT_CFG = '); assert cfg_line.endswith('}')
s = s.replace(cfg_line, cfg_line[:-1] + ", 'DFP': {'ckpt': 'dfp_v2_r2b_s18000.pt', 'w': " + repr(a.w) + ", 'sha': '" + DM_SHA + "', 'loud': False}}", 1)
ANCHOR = "    if cfg.get('EXTRA'):"; assert s.count(ANCHOR) == 1
s = s.replace(ANCHOR, ("    if cfg.get('DFP'):                         # " + a.did + ": our DreamsFP-v2 r2b in the molecule logits (checkpoint + pinned model code)\n"
                       "        _d = dict(cfg['DFP']); _d['ckpt'] = _vt_find(_d['ckpt']); _d['dm'] = _vt_find('dreams_ft/dreams_model.py')\n"
                       "        cfg['DFP'] = _d; print('[vt] dfp', _d, flush=True)\n") + ANCHOR, 1)
compile(s, 'vt_cell', 'exec'); assert '\r' not in s
c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
for j, (x, y) in enumerate(zip(nb0['cells'], nb['cells'])):
    if j != idx[0]:
        assert x == y, j
if a.drop_md:
    code0 = [x for x in nb['cells'] if x['cell_type'] == 'code']
    nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[f'{a.slug}: built by EXP/EXP002/kernels/build_dfz.py ({a.did}) from {a.base} '
                                                              f'(sha256 {a.base_sha[:16]}); only the virtual-tier cell differs; markdown dropped.'])] + code0
    assert [x for x in nb['cells'] if x['cell_type'] == 'code'] == code0
if a.trim_meta:   # notebook-level metadata no cell reads: provenance record, papermill run record, stale Kaggle UI block
    for k in ('casmi', 'papermill', 'kaggle'):
        nb['metadata'].pop(k, None)
    assert set(nb['metadata']) <= {'kernelspec', 'language_info'}, sorted(nb['metadata'])
DST = HERE / a.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{a.slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'rafiurrahman01/{a.slug}'; meta['title'] = a.slug.replace('-', ' '); meta['code_file'] = f'{a.slug}.ipynb'
meta['dataset_sources'] = sorted(set(meta['dataset_sources']) | {TC_DATASET})
meta['kernel_sources'] = sorted(set(meta.get('kernel_sources') or []) | {DFP_KERNEL})
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
base_msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
msg = (f"exp002 {a.slug} ({a.did}) = {a.base} + our DreamsFP-v2 r2b in the virtual tier's molecule logits (w {a.w:.4f}). Base: " + base_msg)[:1000]
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{a.slug}.ipynb').stat().st_size
def cli_size(n):
    """What the Kaggle CLI uploads (as build_i1.py: code outputs cleared, sources joined, json.dumps ASCII-escaped)."""
    n = json.loads(json.dumps(n))
    for x in n['cells']:
        if x['cell_type'] == 'code' and 'outputs' in x:
            x['outputs'] = []
        if isinstance(x.get('source'), list):
            x['source'] = ''.join(x['source'])
    return len(json.dumps(n))


cli = cli_size(json.loads((DST / f'{a.slug}.ipynb').read_text(encoding='utf-8')))
print('written', DST, size, 'bytes; CLI json', cli, '; sha256', hashlib.sha256((DST / f'{a.slug}.ipynb').read_bytes()).hexdigest())
assert cli < 1_048_576, f'over the push limit: {cli}'
