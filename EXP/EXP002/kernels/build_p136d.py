"""Tier-only probe P136D (D-2026-12-01-01), account 1, measurement only.

P136D = P136P (rhrhrhrhrh/enveda-exp002-p136p-vnewps, public 0.023; built by build_p136.py, sha256 1b1487b1) with one change in its
virtual-tier cell: the tier runner's molecule logits become z = (2 z_bank + z_r2b) / 3 (our DreamsFP-v2 r2b, dfp_v2_r2b_s18000.pt
from the kernel output rafiurrahman01/enveda-exp002-dfp-v2-r2b). Embedded vt_runner.py = p136d_src/vt_runner.py (make_runner.py:
the public runner + three anchored insertions); vt_core.py and the other embedded files stay byte-identical to P136P's.
usage: python build_p136d.py [--tag P136D|P136R]
P136R (D-2026-12-01-02) = the same build with w = 1 (r2b alone replaces the FPNet bank in the tier logits).
"""
import argparse
import ast
import base64
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'rhrh-enveda-exp002-p136p-vnewps'
SRC_SHA = '1b1487b1bd3056686d38252f6a7ed9f37d4c041bb7fb88c0c9e8448a02c485a9'
RUNNER = HERE / 'p136d_src' / 'vt_runner.py'
RUNNER_SHA = '567b0d68b0a0ecb436f520fe6efdd539f94689dc7c12c861d6ae7e7fda217e52'
DM_SHA = '36a7f3451d60a5ca3057a64287c66003fc778d2398374537b534b7033473ded3'   # ahmedberatozer/casmi26-training-code dreams_ft/dreams_model.py
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='
ap = argparse.ArgumentParser(); ap.add_argument('--tag', default='P136D', choices=['P136D', 'P136R']); TAG = ap.parse_args().tag
OWNER = 'rafiurrahman01'
SLUG = {'P136D': 'enveda-exp002-p136d-vnewpsdfp', 'P136R': 'enveda-exp002-p136r-vnewpsdfp1'}[TAG]
W = {'P136D': 1.0 / 3.0, 'P136R': 1.0}[TAG]
DID = {'P136D': 'D-2026-12-01-01', 'P136R': 'D-2026-12-01-02'}[TAG]
DFP_KERNEL = 'rafiurrahman01/enveda-exp002-dfp-v2-r2b'
TC_DATASET = 'ahmedberatozer/casmi26-training-code'


def one_line(s, prefix):
    ls = [l for l in s.split('\n') if l.startswith(prefix)]
    assert len(ls) == 1, (prefix, len(ls))
    return ls[0]


raw = (SRC / 'enveda-exp002-p136p-vnewps.ipynb').read_bytes()
assert hashlib.sha256(raw).hexdigest() == SRC_SHA
nb0 = json.loads(raw.decode('utf-8'))
nb = json.loads(raw.decode('utf-8'))
idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith(TIER_HEAD)]
assert len(idx) == 1
c = nb['cells'][idx[0]]
s0 = ''.join(c['source'])
assert '\r' not in s0

# 1. embedded runner
run = RUNNER.read_bytes()
assert hashlib.sha256(run).hexdigest() == RUNNER_SHA and b'\r' not in run
fl = one_line(s0, '_VT_FILES = ')
files = {k: base64.b64decode(v) for k, v in ast.literal_eval(fl[len('_VT_FILES = '):]).items()}
assert set(files) == {'vt_core.py', 'vt_runner.py', 'vt_kit_features.py', 'vt_kit_model.py'}, set(files)
assert b'DFP' not in files['vt_runner.py'] and len(run) > len(files['vt_runner.py'])
files['vt_runner.py'] = run
s = s0.replace(fl, '_VT_FILES = ' + repr({k: base64.b64encode(v).decode('ascii') for k, v in files.items()}), 1)

# 2. config: DFP block (paths resolved in the cell, as PS)
cfg_line = one_line(s, 'VT_CFG = ')
assert cfg_line.endswith('}') and "'PS': {'w': 1.0, 'minm': 4, 'gate': False}" in cfg_line and 'DFP' not in cfg_line
dfp_cfg = "'DFP': {'ckpt': 'dfp_v2_r2b_s18000.pt', 'w': " + repr(W) + ", 'sha': '" + DM_SHA + "', 'loud': True}"
s = s.replace(cfg_line, cfg_line[:-1] + ', ' + dfp_cfg + '}', 1)
ANCHOR = "    if cfg.get('EXTRA'):"
assert s.count(ANCHOR) == 1
DFP_BLOCK = ("    if cfg.get('DFP'):                         # D-2026-12-01-01: our DreamsFP-v2 r2b in the molecule logits (checkpoint + pinned model code)\n"
             "        _d = dict(cfg['DFP']); _d['ckpt'] = _vt_find(_d['ckpt']); _d['dm'] = _vt_find('dreams_ft/dreams_model.py')\n"
             "        cfg['DFP'] = _d; print('[vt] dfp', _d, flush=True)\n")
s = s.replace(ANCHOR, DFP_BLOCK + ANCHOR, 1)
rule = one_line(s, 'VT_RULE = ')
assert "'mode': 'vnew'" in rule and '# probe P136P' in rule
s = s.replace(rule, rule.split('   # probe')[0] + ("   # probe P136D (D-2026-12-01-01): P136P + our r2b in the tier logits; the tier's new candidates alone (stratum only, 'C' elsewhere)" if TAG == 'P136D' else
                   f"   # probe {TAG} ({DID}): P136P + our r2b in the tier logits (w {W:.4f}); the tier's new candidates alone (stratum only, 'C' elsewhere)"), 1)
compile(s, 'vt_cell', 'exec')
assert '\r' not in s
c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
for j, (a, b) in enumerate(zip(nb0['cells'], nb['cells'])):
    if j != idx[0]:
        assert a == b, j
assert nb['cells'][0]['cell_type'] == 'markdown'
nb['cells'][0]['source'] = [f"{SLUG}: built by EXP/EXP002/kernels/build_p136d.py ({DID}) from rhrh-enveda-exp002-p136p-vnewps "
                            f"(sha256 {SRC_SHA[:16]}); only the virtual-tier cell differs (our r2b in the tier logits" + ('' if TAG == 'P136D' else f', w {W:.4f}') + ")."]

DST = HERE / f'{OWNER}-{SLUG}'
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
txt = json.dumps(nb, ensure_ascii=False, indent=1)
(DST / f'{SLUG}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'{OWNER}/{SLUG}'
meta['title'] = SLUG.replace('-', ' ')
meta['code_file'] = f'{SLUG}.ipynb'
meta['dataset_sources'] = sorted(set(meta['dataset_sources']) | {TC_DATASET})
meta['kernel_sources'] = sorted(set(meta['kernel_sources']) | {DFP_KERNEL})
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (f"exp002 PROBE {TAG} ({DID}): P136P (VNEWO + public parent-spectrum evidence, tier-only, public 0.023) with our "
       "DreamsFP-v2 r2b in the virtual tier's molecule logits, " + ("z = (2 z_FPNet-bank + z_r2b) / 3" if TAG == 'P136D' else "z = z_r2b alone") +
       "; everything else unchanged. Read against P136P. Not a final pick.")
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{SLUG}.ipynb').stat().st_size
cli = len(json.dumps(json.loads((DST / f'{SLUG}.ipynb').read_text(encoding='utf-8'))))   # the CLI uploads json.dumps (ASCII-escaped)
print('written', DST, size, 'bytes; CLI json', cli, '; sha256', hashlib.sha256((DST / f'{SLUG}.ipynb').read_bytes()).hexdigest())
assert size < 1_048_576
