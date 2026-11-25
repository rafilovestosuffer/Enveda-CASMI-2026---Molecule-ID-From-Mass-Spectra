"""child-117 = child-116 with our own virtual-tier prior instead of ishankarnick/casmi26-vtlp (D-2026-11-25-01/-02).

Changes to child-116 (EXP/EXP002/kernels/enveda-exp002-v509-genmf-rank3, pinned by sha256 below), nothing else:
  1. VT_CFG 'LP': 'vt_lp_e1.npy' -> 'vt_lp_own.npy' (stage B output, EXP/EXP002/vtlp/vtlp_train.py) + 'LP_AFFINE': [a, b]
  2. the VT cell maps our logit x to a * x + b (float16 copy in /kaggle/working/vt_channel) before the runner reads it, so the
     prior keeps the scale the merge margins were set on (tier score z + 0.25 * prior vs pipeline z + c)
  3. metadata: dataset ishankarnick/casmi26-vtlp removed; kernel source <stage B kernel> added; new slug / title
usage: python build_c117_ownlp.py --a A --b B --lp-kernel owner/slug [--slug enveda-exp002-c117-ownlp]
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-v509-genmf-rank3'
SRC_SHA = None   # filled from the first build; checked below if set

ap = argparse.ArgumentParser()
ap.add_argument('--a', type=float, required=True)
ap.add_argument('--b', type=float, required=True)
ap.add_argument('--lp-kernel', required=True)
ap.add_argument('--slug', default='enveda-exp002-c117-ownlp')
ap.add_argument('--lp-file', default='vt_lp_own.npy')
args = ap.parse_args()

nb_path = SRC / f'{SRC.name}.ipynb'
raw = nb_path.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
print('child-116 notebook sha256', sha)
if SRC_SHA:
    assert sha == SRC_SHA, 'child-116 notebook changed'
nb = json.loads(raw.decode('utf-8'))

OLD_CFG = "'W_LP': 0.25, 'LP': 'vt_lp_e1.npy'}"
NEW_CFG = f"'W_LP': 0.25, 'LP': '{args.lp_file}', 'LP_AFFINE': [{args.a!r}, {args.b!r}]}}"
OLD_LP = "        cfg['LP_PATH'] = _vt_find(cfg.pop('LP')); print('[vt] prior', cfg['LP_PATH'], flush=True)\n"
NEW_LP = OLD_LP + (
    "    if cfg.get('LP_AFFINE'):                   # child-117: our own prior (vt_lp_own.npy, EXP/EXP002/vtlp) on the tier prior's scale\n"
    "        _a, _b = map(float, cfg.pop('LP_AFFINE')); _src = np.load(cfg['LP_PATH'], mmap_mode='r')\n"
    "        _dst = os.path.join(vdir, 'vt_lp_affine.npy')\n"
    "        _o = np.lib.format.open_memmap(_dst, mode='w+', dtype=np.float16, shape=_src.shape)\n"
    "        for _i in range(0, len(_src), 4_000_000):\n"
    "            _o[_i:_i + 4_000_000] = (_a * np.asarray(_src[_i:_i + 4_000_000], np.float32) + _b).astype(np.float16)\n"
    "        _o.flush(); del _o\n"
    "        cfg['LP_PATH'] = _dst; print('[vt] prior affine', _a, _b, _dst, flush=True)\n")
hits_cfg = hits_lp = 0
for c in nb['cells']:
    if c['cell_type'] != 'code':
        continue
    src0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    src = src0
    if OLD_CFG in src:
        src = src.replace(OLD_CFG, NEW_CFG); hits_cfg += 1
    if OLD_LP in src:
        src = src.replace(OLD_LP, NEW_LP); hits_lp += 1
    if src != src0:                            # only the edited cell, in the source's own representation
        c['source'] = src if isinstance(c['source'], str) else src.splitlines(keepends=True)
assert hits_cfg == 1 and hits_lp == 1, (hits_cfg, hits_lp)
txt = json.dumps(nb, ensure_ascii=False, indent=1)
assert 'vt_lp_e1' not in txt, 'vt_lp_e1 still referenced'

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))   # bytes: no CRLF translation on Windows
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
assert 'ishankarnick/casmi26-vtlp' in meta['dataset_sources']
meta['dataset_sources'] = [d for d in meta['dataset_sources'] if d != 'ishankarnick/casmi26-vtlp']
meta['kernel_sources'] = sorted(set(meta['kernel_sources']) | {args.lp_kernel})
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
msg = msg.replace('exp002 child-116 = ', 'exp002 child-117 = child-116 with our own virtual-tier prior (vt_lp_own, public code '
                  f'EXP/EXP002/vtlp; affine {args.a:.4g}, {args.b:+.4g}) instead of casmi26-vtlp; child-116 = ', 1)
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; message:', msg[:200])
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
