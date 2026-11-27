"""Stage A2 of our own virtual-tier prior v2 (D-2026-11-27-11): every (vt0 row, pool parent, transform) route.

Same enumeration as stage A (vtlp_pos_shard.py) and the vt0 regeneration (EXP/EXP002/vtregen/vt_regen_shard.py, 100 % of
vt0's 47,702,392 rows): the 45 transforms of the public pipeline's derive.py (apply_transform, RDKit 2026.03.3 wheel) on
every pool parent of this shard. Stage A kept only products that are pool structures (the positives); this stage also
keeps the products that are vt0 rows, with the vt0 row index, so stage B2 can give every row features of its parents.

Shard = seed K of NSHARD; parents i with i % NSHARD == K (interleaved: the pool is mass-sorted, so this balances work).
Outputs (outputs/):
  routes{K}.npz   one record per distinct (vt0 row, parent, transform): vrow (int32 vt0 row), par (int32 pool row),
                  tf (uint8 transform index in vt_tf_names.json order)
  pos{K}.npz      as stage A: one record per (parent, transform, product) where the product is a pool structure other
                  than the parent: par, tf, prod_h (uint64 blake2b-8 hash of the canonical SMILES)
  par{K}.npz      per parent: row, n_products, n_unique, n_in_vt0, n_in_pool, n_neither (unique products)
  pool_h.npy      (shard 0 only) blake2b-8 hash of every pool row's canonical SMILES (0 = unparsable)
  shard{K}_summary.json / metrics.json
usage: python vtlp_route_shard.py NSHARD   (shard index from $SEED)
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
MAXPAR = int(os.environ.get('VTLP_MAXPAR', '0'))       # local smoke test: only the first MAXPAR parents of the shard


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
v_order = np.argsort(vh, kind='stable').astype(np.int64)   # sorted position -> vt0 row
vh_sorted = vh[v_order]
del vh
n_dup = int((vh_sorted[1:] == vh_sorted[:-1]).sum())
info['vt0_hash_collisions'] = n_dup
assert n_dup == 0, 'vt0 hash collision: row lookup would be ambiguous'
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
if MAXPAR:
    rows = rows[:MAXPAR]
info.update(pool_rows=int(NP), vt0_rows=int(NV), shard_parents=int(len(rows)))
print('pool hashed', NP, 'shard parents', len(rows), round(time.time() - T0), 's', flush=True)


def _lookup(sorted_arr, h):
    pos = np.minimum(np.searchsorted(sorted_arr, h), len(sorted_arr) - 1)
    return pos, sorted_arr[pos] == h


def work(chunk):
    apply = D['apply_transform']
    P_par, P_tf, P_h = [], [], []
    R_v, R_par, R_tf = [], [], []
    per = []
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
        _, inp = _lookup(pool_sorted, H)
        inp &= H != ph[i]
        vpos, inv = _lookup(vh_sorted, H)
        if inp.any():
            P_par.append(np.full(int(inp.sum()), i, np.int32)); P_tf.append(TB[inp].astype(np.uint8)); P_h.append(H[inp])
        if inv.any():
            key = np.unique(v_order[vpos[inv]] * 64 + TB[inv])        # distinct (vt0 row, transform) for this parent
            R_v.append((key // 64).astype(np.int32)); R_tf.append((key % 64).astype(np.uint8))
            R_par.append(np.full(len(key), i, np.int32))
        u, first = np.unique(H, return_index=True)
        ui, uv = inp[first], inv[first]
        per.append((i, len(H), len(u), int(uv.sum()), int(ui.sum()), int((~ui & ~uv & (u != ph[i])).sum())))
    cat = lambda L, dt: np.concatenate(L) if L else np.zeros(0, dt)  # noqa: E731
    return (cat(P_par, np.int32), cat(P_tf, np.uint8), cat(P_h, np.uint64),
            cat(R_v, np.int32), cat(R_par, np.int32), cat(R_tf, np.uint8), np.array(per, np.int64).reshape(-1, 6))


from multiprocessing import Pool  # noqa: E402
chunks = np.array_split(rows, max(1, len(rows) // 400))
A = {k: [] for k in ('par', 'tf', 'h', 'rv', 'rpar', 'rtf', 'per')}
done = 0
SERIAL = bool(os.environ.get('VTLP_SERIAL'))   # local smoke test (Windows has no fork)
with (Pool(os.cpu_count()) if not SERIAL else open(os.devnull)) as pool_:
    for res in (map(work, chunks) if SERIAL else pool_.imap_unordered(work, chunks)):
        for k, v in zip(('par', 'tf', 'h', 'rv', 'rpar', 'rtf', 'per'), res):
            A[k].append(v)
        done += len(res[-1])
        if len(A['per']) % 50 == 0:
            print(f'{done}/{len(rows)} parents, {sum(len(x) for x in A["rv"])} vt0 routes, '
                  f'{sum(len(x) for x in A["par"])} in-pool records, {time.time() - T0:.0f} s', flush=True)
C = {k: np.concatenate(v) for k, v in A.items()}
per = C['per'][np.argsort(C['per'][:, 0], kind='stable')]
np.savez_compressed(os.path.join(OUT, f'routes{K}.npz'), vrow=C['rv'], par=C['rpar'], tf=C['rtf'])
np.savez_compressed(os.path.join(OUT, f'pos{K}.npz'), par=C['par'], tf=C['tf'], prod_h=C['h'])
np.savez_compressed(os.path.join(OUT, f'par{K}.npz'), row=per[:, 0].astype(np.int32), n_products=per[:, 1].astype(np.int32),
                    n_unique=per[:, 2].astype(np.int32), n_in_vt0=per[:, 3].astype(np.int32),
                    n_in_pool=per[:, 4].astype(np.int32), n_neither=per[:, 5].astype(np.int32))
info.update(parents_done=int(done), routes=int(len(C['rv'])), routes_vt0_rows=int(len(np.unique(C['rv']))),
            pos_records=int(len(C['par'])), pos_unique_products=int(len(np.unique(C['h']))),
            seconds=round(time.time() - T0))
json.dump(info, open(os.path.join(OUT, f'shard{K}_summary.json'), 'w'), indent=1)
json.dump(info, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(info), flush=True)
