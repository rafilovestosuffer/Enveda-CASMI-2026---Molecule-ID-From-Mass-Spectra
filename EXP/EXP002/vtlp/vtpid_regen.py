"""Reproduce ishankarnick/casmi26-vtpid (vt_pid.npy: one parent pool pid per vt0 row, no generating code published) from our own
public route enumeration (stage A2, EXP/EXP002/vtlp/vtlp_route_shard.py -> rafiurrahman01/enveda-vtlp-routes), 30 Nov 2026.

Compliance follow-up of D-2026-11-30-01: if parent-spectrum evidence enters the eligible own-prior line (child-137), every input
of that line must be reproducible by public code. For each vt0 row we have the set of (pool row, transform) routes that produce
it; vt_pid.npy holds one 'pool pid'. This job
  1. maps pool rows to pool_meta 'pid' (pool_meta.parquet row order = the pool row index the routes use),
  2. checks vt_pid[row] is one of our parents for every row (coverage),
  3. tries simple choice rules for rows with several parents (min pid, max pid, first route by transform order, min pool row)
     and reports the share of rows each rule reproduces exactly,
  4. writes outputs/vt_pid_own.npy with the best rule (int32, -1 where we have no route) and metrics.json.
usage: python vtpid_regen.py
"""
import glob
import json
import os
import time

import numpy as np
import pandas as pd

T0 = time.time()
OUT = os.environ.get('OUT_DIR', 'outputs')
os.makedirs(OUT, exist_ok=True)
INP = os.environ.get('KAGGLE_INPUT', '/kaggle/input')


def find(pat):
    return sorted(glob.glob(os.path.join(INP, '**', pat), recursive=True))


vtp = np.load(find('vt_pid.npy')[0], mmap_mode='r', allow_pickle=False)
N = len(vtp)
pms = {}
for f in find('pool_meta.parquet'):            # the routes use the v2-pool row order; the tier runner reads 'pid' from its pool_meta
    import pyarrow.parquet as pq
    cols = pq.ParquetFile(f).schema_arrow.names
    pms[f] = dict(rows=pq.ParquetFile(f).metadata.num_rows, cols=cols[:12])
print(pms, flush=True)
f_pid = [f for f in pms if 'pid' in pms[f]['cols']]
f_rows = sorted(pms)[0]                         # = find('pool_meta.parquet')[0] in vtlp_route_shard.py (same dataset list order)
assert f_pid, 'no pool_meta with a pid column'
pm = pd.read_parquet(f_pid[0], columns=['pid'])
row2pid = pm.pid.values.astype(np.int64)
info = dict(rows=int(N), pool_meta=pms, pid_file=f_pid[0], route_row_file=f_rows, pool_rows=int(len(row2pid)),
            same_rows=bool(pms[f_pid[0]]['rows'] == pms[f_rows]['rows']),
            pid_is_row=bool((row2pid == np.arange(len(row2pid))).all()))
if f_pid[0] != f_rows:                          # rows must line up: same SMILES in the same order
    s1 = pd.read_parquet(f_rows, columns=['smiles']).smiles.values; s2 = pd.read_parquet(f_pid[0], columns=['smiles']).smiles.values
    info['same_smiles_order'] = bool(len(s1) == len(s2) and (s1 == s2).all())
print(info, flush=True)

vr, pr, tf = [], [], []
for f in find('routes*.npz'):
    z = np.load(f, allow_pickle=False)
    vr.append(z['vrow'].astype(np.int64)); pr.append(z['par'].astype(np.int64)); tf.append(z['tf'].astype(np.int64))
vr = np.concatenate(vr); pr = np.concatenate(pr); tf = np.concatenate(tf)
pp = row2pid[pr]
info['routes'] = int(len(vr))
order = np.lexsort((pp, vr)); vr, pr, tf, pp = vr[order], pr[order], tf[order], pp[order]
starts = np.flatnonzero(np.r_[True, vr[1:] != vr[:-1]])
rows = vr[starts]
npar = np.diff(np.r_[starts, len(vr)])
info['rows_with_route'] = int(len(rows))
truth = np.asarray(vtp[rows]).astype(np.int64)
# coverage: truth among our parents of that row
seg = np.repeat(np.arange(len(rows)), npar)
hit = np.zeros(len(rows), bool)
np.logical_or.at(hit, seg, pp == truth[seg])
info['truth_in_our_parents'] = float(hit.mean())
info['single_parent_rows'] = float((npar == 1).mean())
cand = {}
cand['min_pid'] = pp[starts]                                       # sorted by pp within row
cand['max_pid'] = pp[np.r_[starts[1:], len(vr)] - 1]
o2 = np.lexsort((tf, vr)); s2 = np.flatnonzero(np.r_[True, vr[o2][1:] != vr[o2][:-1]])
cand['first_transform'] = row2pid[pr[o2][s2]]
o3 = np.lexsort((pr, vr)); s3 = np.flatnonzero(np.r_[True, vr[o3][1:] != vr[o3][:-1]])
cand['min_pool_row'] = row2pid[pr[o3][s3]]
info['rule_exact'] = {k: float((v == truth).mean()) for k, v in cand.items()}
best = max(info['rule_exact'], key=info['rule_exact'].get)
own = np.full(N, -1, np.int32)
own[rows] = cand[best].astype(np.int32)
np.save(os.path.join(OUT, 'vt_pid_own.npy'), own)
info['best_rule'] = best
info['rows_exact_all'] = float((own == np.asarray(vtp)).mean())
info['seconds'] = round(time.time() - T0, 1)
print(json.dumps(info, indent=1), flush=True)
json.dump(info, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
