"""Local timing of child-071 / lean-NETSW's SWAP-on-network block on the dummy network of t-leannet-full (net_diag.json)."""
import sys, json, time, importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, 'external/v4b_pkg/code')
from casmi import chem
s = importlib.util.spec_from_file_location('b71', 'EXP/EXP002/children/child-071/build.py'); b71 = importlib.util.module_from_spec(s); s.loader.exec_module(b71)
src = b71.NETSW
head = src[:src.index('_ns_t0 = time.time()')]          # imports, swaplib load, helpers (no main loop)
g = dict(np=np, pd=pd, json=json, time=time, chem=chem, find=lambda p: 'tmp/ds_swaplib/swaplib.parquet')
exec(compile(head, 'netsw_head', 'exec'), g)
diag = json.load(open('reports/val/enveda-exp002-t-leannet-full/net_diag.json'))
truth = pd.read_parquet('tmp/dummy_truth.parquet').truth_key.to_dict()
tr = pd.read_parquet('data/raw/train.parquet', columns=['inchikey14', 'normalized_smiles']).drop_duplicates('inchikey14').set_index('inchikey14').normalized_smiles
smi = {m: tr[truth[m]] for m in diag}
mass = {m: chem.mol_props(smi[m])[1] for m in diag}
rng = np.random.default_rng(0)
rows = []
T0 = time.time()
for m, v in diag.items():
    if not v['edges']:
        continue
    t1 = time.time()
    par = list(dict.fromkeys(smi[j] for j, s_ in sorted(v['edges'], key=lambda e: -e[1])))
    tol = max(0.004, mass[m] * 10e-6)
    ps = g['_ns_products'](par, mass[m], tol)
    t2 = time.time()
    fps = [(p, chem.raw_fingerprint(p)) for p in ps]
    t3 = time.time()
    order = rng.permutation(len(fps))[:200]
    kept = 0; slow = 0.0
    for i in order:
        a = time.time()
        std = chem.standardize_smiles(fps[i][0])
        k = chem.score_key(std) if std else None
        p = chem.mol_props(std) if std else None
        f = chem.raw_fingerprint(std) if std else None
        slow = max(slow, time.time() - a); kept += int(bool(k and p) and f is not None)
    t4 = time.time()
    rows.append(dict(m=m, parents=len(par), products=len(ps), gen_s=t2 - t1, fp_s=t3 - t2, screen_s=t4 - t3, max_one_s=slow, total_s=t4 - t1))
    if len(rows) % 25 == 0:
        R = pd.DataFrame(rows); print(len(rows), f'{time.time() - T0:.0f}s', R[['gen_s', 'fp_s', 'screen_s', 'total_s']].mean().round(2).to_dict(), 'max_one', round(R.max_one_s.max(), 2), flush=True)
R = pd.DataFrame(rows); R.to_parquet('tmp/profile_netsw.parquet', index=False)
print('molecules', len(R), '| total', round(R.total_s.sum()), 's | per molecule mean', round(R.total_s.mean(), 2), 'max', round(R.total_s.max(), 1),
      '| products mean', round(R.products.mean()), '| slowest single standardize+key', round(R.max_one_s.max(), 2))
print(R.sort_values('total_s', ascending=False).head(5)[['m', 'parents', 'products', 'gen_s', 'fp_s', 'screen_s', 'max_one_s']].round(2).to_string())
