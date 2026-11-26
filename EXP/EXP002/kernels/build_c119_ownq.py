"""child-119 = child-117 with the moment-matched affine replaced by a quantile map (D-2026-11-26-01).

child-118 (child-117 + MetFrag term) read 0.445 against child-116's 0.513. The tier score is z(f.z) + 0.25 * prior and is
compared with the pipeline answer's z(f.z) + c (c1 1.5 for rank 1), so the prior's upper tail sets how often a tier
structure takes rank 1. child-117's affine made our tail far heavier than the published prior's (q0.99 +1.51 vs +0.12,
q0.999 +5.59 vs +2.38). child-119 maps our logit through a monotone piecewise-linear map whose knots are (our quantile,
published-prior quantile) at the same probabilities (EXP/EXP002/vtlp/vtlp_qmap.py, kernel rafiurrahman01/enveda-vtlp-qmap-1126):
our ordering of tier rows is unchanged, the marginal matches the scale the margins were set on. The knots are constants in
the notebook; no third-party file is read at scoring time. No MetFrag term (child-118's change is not carried).

Changes to child-117 (pinned by sha256 below), nothing else:
  1. VT_CFG 'LP_AFFINE': [a, b] -> 'LP_QMAP': [[x knots], [y knots]]
  2. the VT cell's affine block -> np.interp through the knots (float16 copy vt_lp_qmap.npy in /kaggle/working/vt_channel)
  3. metadata: new slug / title; message
usage: python build_c119_ownq.py --qmap PATH/qmap.json [--slug enveda-exp002-c119-ownq]
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-c117-ownlp'

ap = argparse.ArgumentParser()
ap.add_argument('--qmap', required=True)
ap.add_argument('--slug', default='enveda-exp002-c119-ownq')
args = ap.parse_args()

Q = json.load(open(args.qmap, encoding='utf-8'))
xk, yk = [round(float(v), 4) for v in Q['x']], [round(float(v), 4) for v in Q['y']]
assert len(xk) == len(yk) >= 50
assert all(b > a for a, b in zip(xk, xk[1:])) and all(b >= a for a, b in zip(yk, yk[1:]))

raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
sha = hashlib.sha256(raw).hexdigest()
print('child-117 notebook sha256', sha)
nb = json.loads(raw.decode('utf-8'))

OLD_CFG = "'LP_AFFINE': [2.00577755567526, 7.233194821769319]}"
NEW_CFG = "'LP_QMAP': [" + repr(xk) + ", " + repr(yk) + "]}"
OLD_BLK = (
    "    if cfg.get('LP_AFFINE'):                   # child-117: our own prior (vt_lp_own.npy, EXP/EXP002/vtlp) on the tier prior's scale\n"
    "        _a, _b = map(float, cfg.pop('LP_AFFINE')); _src = np.load(cfg['LP_PATH'], mmap_mode='r')\n"
    "        _dst = os.path.join(vdir, 'vt_lp_affine.npy')\n"
    "        _o = np.lib.format.open_memmap(_dst, mode='w+', dtype=np.float16, shape=_src.shape)\n"
    "        for _i in range(0, len(_src), 4_000_000):\n"
    "            _o[_i:_i + 4_000_000] = (_a * np.asarray(_src[_i:_i + 4_000_000], np.float32) + _b).astype(np.float16)\n"
    "        _o.flush(); del _o\n"
    "        cfg['LP_PATH'] = _dst; print('[vt] prior affine', _a, _b, _dst, flush=True)\n")
NEW_BLK = (
    "    if cfg.get('LP_QMAP'):                     # child-119: our own prior (vt_lp_own.npy) quantile-mapped onto the tier prior's scale (EXP/EXP002/vtlp/vtlp_qmap.py)\n"
    "        _xk, _yk = (np.asarray(_v, np.float64) for _v in cfg.pop('LP_QMAP')); _src = np.load(cfg['LP_PATH'], mmap_mode='r')\n"
    "        assert len(_xk) == len(_yk) and np.all(np.diff(_xk) > 0) and np.all(np.diff(_yk) >= 0)\n"
    "        _dst = os.path.join(vdir, 'vt_lp_qmap.npy')\n"
    "        _o = np.lib.format.open_memmap(_dst, mode='w+', dtype=np.float16, shape=_src.shape)\n"
    "        for _i in range(0, len(_src), 4_000_000):\n"
    "            _o[_i:_i + 4_000_000] = np.interp(np.asarray(_src[_i:_i + 4_000_000], np.float64), _xk, _yk).astype(np.float16)\n"
    "        _o.flush(); _qs = np.quantile(np.asarray(_o[::97], np.float32), [0.5, 0.99, 0.999]); del _o\n"
    "        cfg['LP_PATH'] = _dst; print('[vt] prior qmap', len(_xk), 'knots, q50/q99/q999', np.round(_qs, 3).tolist(), _dst, flush=True)\n")
hits = 0
for c in nb['cells']:
    if c['cell_type'] != 'code':
        continue
    s0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    if OLD_CFG not in s0 and OLD_BLK not in s0:
        continue
    assert s0.count(OLD_CFG) == 1 and s0.count(OLD_BLK) == 1
    s = s0.replace(OLD_CFG, NEW_CFG).replace(OLD_BLK, NEW_BLK)
    compile(s, 'vt_cell', 'exec')
    c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
    hits += 1
assert hits == 1, hits
txt = json.dumps(nb, ensure_ascii=False, indent=1)
assert 'LP_AFFINE' not in txt and 'vt_lp_e1' not in txt

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
assert 'ishankarnick/casmi26-vtlp' not in meta['dataset_sources']
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
old = 'affine 2.006, +7.233) instead of casmi26-vtlp'
assert old in msg, msg[:300]
msg = msg.replace('exp002 child-117 = child-116 with our own virtual-tier prior', 'exp002 child-119 = child-116 with our own virtual-tier prior', 1)
msg = msg.replace(old, f'quantile-mapped onto the tier prior scale, {len(xk)} knots) instead of casmi26-vtlp', 1)
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; message:', msg[:240])
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
