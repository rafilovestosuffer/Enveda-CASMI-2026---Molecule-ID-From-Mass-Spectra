"""Reproduce ishankarnick/casmi26-vt0 (47.7M one-step derivatives of ahmedberatozer/casmi26-v2-pool) with public code.

Why (D-2026-11-24-01): the host requires generating code for every intermediate dataset (discussion 753662). vt0 ships no
generator, only its description: "every single-step derivative of the 710,701 structures in casmi26-v2-pool, made with
the 45 transforms of the public pipeline's derive.py; structures already in the pool left out".

One shard (SEED = shard index of NSHARD) of the pool's rows: for every parent and every transform named in vt0's
vt_tf_names.json, apply_transform() of the pipeline's derive.py (RDKit RunReactants, default max_products 64), canonical
SMILES of each product. Each product string is hashed (blake2b, 8 bytes); vt0's 47.7M strings are hashed the same way.
Outputs (outputs/):
  shard{K}_summary.json  counts: products, unique, in vt0, in pool, neither; products with rank >= 32 in vt0 (cap check);
                         transform-bit violations (our bit not set in vt_tfmask for a matched entry)
  shard{K}_hit.npy       packed bitmap over vt0 rows: 1 = this shard produced the row (OR over shards -> vt0 coverage)
  shard{K}_extra.txt     up to 2,000 product SMILES that are in neither vt0 nor the pool (to see why)
usage: python vt_regen_shard.py NSHARD   (shard index from $SEED)
"""
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np

T0 = time.time()
NSHARD = int(sys.argv[1]) if len(sys.argv) > 1 else 4
K = int(os.environ.get('SEED', '0'))
OUT = os.environ.get('OUT_DIR', 'outputs')
os.makedirs(OUT, exist_ok=True)
INP = '/kaggle/input'
LIMIT_S = 10.5 * 3600


def find(pat):
    return sorted(glob.glob(os.path.join(INP, '**', pat), recursive=True))


_cp = f'cp{sys.version_info.major}{sys.version_info.minor}'
whl = [w for w in find('rdkit*.whl') if f'-{_cp}-' in os.path.basename(w)]
if whl:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', whl[0]], check=False)
import rdkit  # noqa: E402
from rdkit import Chem, RDLogger  # noqa: E402
RDLogger.DisableLog('rdApp.*')
import pandas as pd  # noqa: E402

info = dict(shard=K, nshard=NSHARD, rdkit=rdkit.__version__, wheel=whl[:1])
names = json.load(open(find('vt_tf_names.json')[0]))
info['n_transforms'] = len(names)

# derive.py: every copy found in the inputs; use the one whose transforms cover vt0's names (print all hashes)
cands = []
for p in find('derive.py'):
    src = open(p, encoding='utf-8').read()
    ns = {}
    try:
        exec(compile(src.replace('from . import chem', 'chem = None'), p, 'exec'), ns)
    except Exception as e:  # pragma: no cover
        print('derive.py failed to load', p, repr(e)[:200])
        continue
    cands.append((p, hashlib.sha256(src.encode('utf-8')).hexdigest()[:16], ns))
info['derive_files'] = [(p, h, all(n in ns['_TRANSFORMS'] for n in names)) for p, h, ns in cands]
print(json.dumps(info), flush=True)
ok = [c for c in cands if all(n in c[2]['_TRANSFORMS'] for n in names)]
assert ok, 'no derive.py covers vt_tf_names.json'
# all covering copies must agree on the SMARTS of vt0's transforms
smarts = {n: ok[0][2]['_TRANSFORMS'][n][0] for n in names}
for p, h, ns in ok[1:]:
    assert all(ns['_TRANSFORMS'][n][0] == smarts[n] for n in names), f'derive.py copies disagree: {p}'
D = ok[0][2]
info['derive_used'] = ok[0][:2]


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode('utf-8'), digest_size=8).digest(), 'little')


# vt0 hashes, sorted with their row index
vdir = os.path.dirname(find('vt_smiles.npy')[0])
vs = np.load(os.path.join(vdir, 'vt_smiles.npy'), mmap_mode='r')
vo = np.load(os.path.join(vdir, 'vt_off.npy'), mmap_mode='r')
vtf = np.load(os.path.join(vdir, 'vt_tfmask.npy'), mmap_mode='r')
NV = len(vo) - 1
info['vt_smiles_dtype'] = str(vs.dtype)
buf = np.asarray(vs).tobytes()
off = np.asarray(vo)
vh = np.fromiter((h64(buf[off[i]:off[i + 1]].decode('utf-8')) for i in range(NV)), dtype=np.uint64, count=NV)
del buf
order = np.argsort(vh, kind='stable')
vh_sorted = vh[order]
info['vt0_rows'] = int(NV)
info['vt0_hash_collisions'] = int(NV - len(np.unique(vh_sorted)))
print('vt0 hashed', NV, round(time.time() - T0), 's', flush=True)

pool = pd.read_parquet(find('pool_meta.parquet')[0], columns=['smiles'])
NP = len(pool)
info['pool_rows'] = int(NP)
ph = np.empty(NP, dtype=np.uint64)
for i, s in enumerate(pool.smiles.astype(str)):
    m = Chem.MolFromSmiles(s)
    ph[i] = h64(Chem.MolToSmiles(m)) if m is not None else 0
pool_h = np.unique(ph)
rows = np.array_split(np.arange(NP), NSHARD)[K]
SMI = pool.smiles.astype(str).values
print('pool hashed', NP, 'shard rows', len(rows), round(time.time() - T0), 's', flush=True)


def work(chunk):
    hs, tb, rk = [], [], []
    apply = D['apply_transform']
    for i in chunk:
        m = Chem.MolFromSmiles(SMI[i])
        if m is None:
            continue
        for b, name in enumerate(names):
            for r, p in enumerate(apply(m, name)):
                hs.append(h64(Chem.MolToSmiles(p))); tb.append(b); rk.append(r)
    return np.array(hs, np.uint64), np.array(tb, np.uint8), np.array(rk, np.uint8), len(chunk)


from multiprocessing import Pool  # noqa: E402
chunks = np.array_split(rows, max(1, len(rows) // 500))
H, TB, RK = [], [], []
done = 0
stopped = False
with Pool(os.cpu_count()) as pool_:
    for hs, tb, rk, n in pool_.imap_unordered(work, chunks):
        H.append(hs); TB.append(tb); RK.append(rk); done += n
        if len(H) % 40 == 0:
            print(f'{done}/{len(rows)} parents, {sum(len(x) for x in H)} products, {time.time() - T0:.0f} s', flush=True)
        if time.time() - T0 > LIMIT_S:
            stopped = True
            pool_.terminate()
            break
H = np.concatenate(H) if H else np.zeros(0, np.uint64)
TB = np.concatenate(TB) if TB else np.zeros(0, np.uint8)
RK = np.concatenate(RK) if RK else np.zeros(0, np.uint8)
info.update(parents_done=int(done), parents_shard=int(len(rows)), stopped_by_time=stopped, products=int(len(H)),
            unique=int(len(np.unique(H))))
pos = np.searchsorted(vh_sorted, H)
pos_c = np.minimum(pos, NV - 1)
in_vt = vh_sorted[pos_c] == H
in_pool = np.isin(H, pool_h)
info['in_vt0'] = int(in_vt.sum())
info['in_vt0_unique'] = int(len(np.unique(H[in_vt])))
info['in_pool'] = int(in_pool.sum())
info['in_both'] = int((in_vt & in_pool).sum())
info['neither'] = int((~in_vt & ~in_pool).sum())
info['neither_unique'] = int(len(np.unique(H[~in_vt & ~in_pool])))
info['rank_ge32'] = int((RK >= 32).sum())
info['rank_ge32_in_vt0'] = int(((RK >= 32) & in_vt).sum())
vrow = order[pos_c[in_vt]]
own = (np.uint64(1) << TB[in_vt].astype(np.uint64))
info['tf_bit_violations'] = int(((np.asarray(vtf)[vrow] & own) == 0).sum()) if len(vrow) else 0
hit = np.zeros(NV, dtype=bool)
hit[vrow] = True
info['vt0_rows_hit'] = int(hit.sum())
np.save(os.path.join(OUT, f'shard{K}_hit.npy'), np.packbits(hit))
# examples of products in neither set (recompute SMILES for a sample of parents)
ex = []
want = set(H[~in_vt & ~in_pool][:20000].tolist())
for i in rows[:3000]:
    m = Chem.MolFromSmiles(SMI[i])
    if m is None:
        continue
    for name in names:
        for p in D['apply_transform'](m, name):
            s = Chem.MolToSmiles(p)
            if h64(s) in want and len(ex) < 2000:
                ex.append(f'{name}\t{SMI[i]}\t{s}')
open(os.path.join(OUT, f'shard{K}_extra.txt'), 'w', encoding='utf-8').write('\n'.join(ex))
info['seconds'] = round(time.time() - T0)
json.dump(info, open(os.path.join(OUT, f'shard{K}_summary.json'), 'w'), indent=1)
json.dump(info, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(info), flush=True)
