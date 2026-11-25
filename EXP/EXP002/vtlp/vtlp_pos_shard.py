"""Stage A of our own virtual-tier prior (replaces ishankarnick/casmi26-vtlp, which ships no training code; D-2026-11-25-01).

The tier prior is the log-odds that a one-step derivative is a real, reported structure. Its training labels come from
the pool itself: a derivative of a pool structure that is itself a pool structure is a positive; derivatives that are
not in the pool (the 47.7M vt0 rows) are negatives. This stage finds the positives with the same enumeration that
reproduces vt0 (EXP/EXP002/vtregen/vt_regen_shard.py: 100 % of vt0's 47,702,392 rows): the 45 transforms of the
public pipeline's derive.py (apply_transform, RDKit 2026.03.3 wheel) on every pool parent of this shard.

Shard = seed K of NSHARD; parents i with i % NSHARD == K (interleaved: the pool is mass-sorted, so this balances work).
Outputs (outputs/):
  pos{K}.npz      one record per (parent, transform, product) where the product's canonical SMILES is a pool structure
                  other than the parent: par (int32 pool row), tf (uint8 transform index in vt_tf_names.json order),
                  prod_h (uint64 blake2b-8 hash of the product's canonical SMILES)
  par{K}.npz      per parent of this shard: row, n_products, n_unique, n_in_vt0, n_in_pool, n_neither (unique products;
                  explains which products vt0's builder left out)
  tf{K}.json      per transform: products, products in the pool, products in vt0 (for the per-transform log-odds table)
  pool_h.npy      (shard 0 only) blake2b-8 hash of every pool row's canonical SMILES (0 = unparsable)
usage: python vtlp_pos_shard.py NSHARD   (shard index from $SEED)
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
NSHARD = int(sys.argv[1]) if len(sys.argv) > 1 else 8
K = int(os.environ.get('SEED', '0'))
OUT = os.environ.get('OUT_DIR', 'outputs')
os.makedirs(OUT, exist_ok=True)
INP = os.environ.get('KAGGLE_INPUT', '/kaggle/input')   # override only for a local smoke test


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
ok = [c for c in cands if all(n in c[2]['_TRANSFORMS'] for n in names)]
assert ok, 'no derive.py covers vt_tf_names.json'
smarts = {n: ok[0][2]['_TRANSFORMS'][n][0] for n in names}
for p, h, ns in ok[1:]:
    assert all(ns['_TRANSFORMS'][n][0] == smarts[n] for n in names), f'derive.py copies disagree: {p}'
D = ok[0][2]
info['derive_used'] = ok[0][:2]
print(json.dumps(info), flush=True)


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode('utf-8'), digest_size=8).digest(), 'little')


vdir = os.path.dirname(find('vt_smiles.npy')[0])
vs = np.load(os.path.join(vdir, 'vt_smiles.npy'), mmap_mode='r')
vo = np.load(os.path.join(vdir, 'vt_off.npy'), mmap_mode='r')
NV = len(vo) - 1
buf = np.asarray(vs).tobytes()
off = np.asarray(vo)
vh = np.fromiter((h64(buf[off[i]:off[i + 1]].decode('utf-8')) for i in range(NV)), dtype=np.uint64, count=NV)
del buf
vh_sorted = np.sort(vh)
del vh
print('vt0 hashed', NV, round(time.time() - T0), 's', flush=True)

pool = pd.read_parquet(find('pool_meta.parquet')[0], columns=['smiles'])
NP = len(pool)
SMI = pool.smiles.astype(str).values
ph = np.empty(NP, dtype=np.uint64)
for i, s in enumerate(SMI):
    m = Chem.MolFromSmiles(s)
    ph[i] = h64(Chem.MolToSmiles(m)) if m is not None else 0
if K == 0:
    np.save(os.path.join(OUT, 'pool_h.npy'), ph)
pool_sorted = np.unique(ph[ph != 0])
rows = np.arange(K, NP, NSHARD)
info.update(pool_rows=int(NP), vt0_rows=int(NV), shard_parents=int(len(rows)))
print('pool hashed', NP, 'shard parents', len(rows), round(time.time() - T0), 's', flush=True)


def _member(sorted_arr, h):
    pos = np.minimum(np.searchsorted(sorted_arr, h), len(sorted_arr) - 1)
    return sorted_arr[pos] == h


def work(chunk):
    apply = D['apply_transform']
    P_par, P_tf, P_h = [], [], []
    per = []
    tf_tot = np.zeros(len(names), np.int64)
    tf_pool = np.zeros(len(names), np.int64)
    tf_vt = np.zeros(len(names), np.int64)
    for i in chunk:
        m = Chem.MolFromSmiles(SMI[i])
        if m is None:
            per.append((i, 0, 0, 0, 0, 0))
            continue
        hs, tb = [], []
        for b, name in enumerate(names):
            for p in apply(m, name):
                hs.append(h64(Chem.MolToSmiles(p))); tb.append(b)
        if not hs:
            per.append((i, 0, 0, 0, 0, 0))
            continue
        H = np.array(hs, np.uint64); TB = np.array(tb, np.int64)
        inp = _member(pool_sorted, H) & (H != ph[i])
        inv = _member(vh_sorted, H)
        np.add.at(tf_tot, TB, 1); np.add.at(tf_pool, TB[inp], 1); np.add.at(tf_vt, TB[inv], 1)
        if inp.any():
            P_par.append(np.full(int(inp.sum()), i, np.int32)); P_tf.append(TB[inp].astype(np.uint8)); P_h.append(H[inp])
        u, first = np.unique(H, return_index=True)
        ui, uv = inp[first], inv[first]
        per.append((i, len(H), len(u), int(uv.sum()), int(ui.sum()), int((~ui & ~uv & (u != ph[i])).sum())))
    cat = lambda L, dt: np.concatenate(L) if L else np.zeros(0, dt)  # noqa: E731
    return (cat(P_par, np.int32), cat(P_tf, np.uint8), cat(P_h, np.uint64), np.array(per, np.int64).reshape(-1, 6),
            tf_tot, tf_pool, tf_vt)


from multiprocessing import Pool  # noqa: E402
chunks = np.array_split(rows, max(1, len(rows) // 400))
A_par, A_tf, A_h, A_per = [], [], [], []
TT = np.zeros(len(names), np.int64); TP = TT.copy(); TV = TT.copy()
done = 0
SERIAL = bool(os.environ.get('VTLP_SERIAL'))   # local smoke test (Windows has no fork)
with (Pool(os.cpu_count()) if not SERIAL else open(os.devnull)) as pool_:
    for par, tf, hh, per, a, b, c in (map(work, chunks) if SERIAL else pool_.imap_unordered(work, chunks)):
        A_par.append(par); A_tf.append(tf); A_h.append(hh); A_per.append(per); TT += a; TP += b; TV += c
        done += len(per)
        if len(A_per) % 50 == 0:
            print(f'{done}/{len(rows)} parents, {sum(len(x) for x in A_par)} in-pool records, {time.time() - T0:.0f} s', flush=True)
par = np.concatenate(A_par); tf = np.concatenate(A_tf); hh = np.concatenate(A_h); per = np.concatenate(A_per)
per = per[np.argsort(per[:, 0], kind='stable')]
np.savez_compressed(os.path.join(OUT, f'pos{K}.npz'), par=par, tf=tf, prod_h=hh)
np.savez_compressed(os.path.join(OUT, f'par{K}.npz'), row=per[:, 0].astype(np.int32), n_products=per[:, 1].astype(np.int32),
                    n_unique=per[:, 2].astype(np.int32), n_in_vt0=per[:, 3].astype(np.int32),
                    n_in_pool=per[:, 4].astype(np.int32), n_neither=per[:, 5].astype(np.int32))
json.dump({'names': names, 'products': TT.tolist(), 'in_pool': TP.tolist(), 'in_vt0': TV.tolist()},
          open(os.path.join(OUT, f'tf{K}.json'), 'w'))
info.update(parents_done=int(done), pos_records=int(len(par)), pos_unique_products=int(len(np.unique(hh))),
            products=int(TT.sum()), in_pool=int(TP.sum()), in_vt0=int(TV.sum()), seconds=round(time.time() - T0))
json.dump(info, open(os.path.join(OUT, f'shard{K}_summary.json'), 'w'), indent=1)
json.dump(info, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(info), flush=True)
