"""expA169 (local): ceiling of class-3 generation if engine 1 picked the RIGHT library parents.
For each of the 250 NP examples (truth hidden: NP-example structures excluded from the library), parents = the K library
structures most Tanimoto-similar to the TRUTH (oracle analog choice), |dm| <= 200 Da; generation = casmi.derive (<= 2 steps)
+ production SWAP, tolerance max(0.004 Da, 10 ppm). Recall of the truth key vs K."""
import sys, time, json
import numpy as np, pandas as pd
sys.path.insert(0, 'external/v4b_pkg/code')
from casmi import chem, derive as D
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import AllChem
from rdkit.Chem.Descriptors import ExactMolWt
RDLogger.DisableLog('rdApp.*')
exec(open('tmp/np_edit_types.py', encoding='utf-8').read().split("rows = pd.read_parquet")[0].split("tr = pd.read_parquet")[0])  # imports only
import importlib.util
spec = importlib.util.spec_from_file_location('npe', 'tmp/np_edit_types.py')
src = open('tmp/np_edit_types.py', encoding='utf-8').read()
helpers = src[src.index('SL = pd.read_parquet'):src.index('rows = ')]
g = dict(np=np, pd=pd, Chem=Chem, chem=chem, ExactMolWt=ExactMolWt, rdMMPA=__import__('rdkit.Chem.rdMMPA', fromlist=['x']))
exec(helpers, g)
swap_keys = g['swap_keys']
tr = pd.read_parquet('data/raw/train.parquet', columns=['ingest_lib', 'normalized_smiles', 'inchikey14'])
npx = tr[tr.ingest_lib == 'enveda-np-examples'].drop_duplicates('inchikey14').reset_index(drop=True)
npkeys = set(npx.inchikey14)
lib = tr[~tr.inchikey14.isin(npkeys)].drop_duplicates('inchikey14').reset_index(drop=True)
print('NP examples', len(npx), '| library structures (NP structures excluded)', len(lib), flush=True)
t0 = time.time()
lm, lmass, lfp, lsmi = [], [], [], []
for s in lib.normalized_smiles:
    m = Chem.MolFromSmiles(s)
    if m is None:
        continue
    lmass.append(ExactMolWt(m)); lfp.append(AllChem.GetMorganFingerprintAsBitVect(m, 2, 2048)); lsmi.append(s)
lmass = np.array(lmass); print('library fingerprints', len(lfp), f'{time.time() - t0:.0f}s', flush=True)
KS = (1, 3, 10)
def one(args):
    qi, smi_t, tk = args
    tm = Chem.MolFromSmiles(smi_t); tmass = ExactMolWt(tm)
    sims = np.array(DataStructs.BulkTanimotoSimilarity(AllChem.GetMorganFingerprintAsBitVect(tm, 2, 2048), lfp))
    sims[np.abs(lmass - tmass) > 200] = -1
    order = np.argsort(-sims)[:max(KS)]
    tol = max(0.004, tmass * 10e-6)
    found_at = None
    for rank, j in enumerate(order, 1):
        ks = set()
        try:
            for s2 in D.derive(lsmi[j], tmass - lmass[j], tol=tol, max_steps=2, max_per_analog=300):
                st = chem.standardize_smiles(s2); k = chem.score_key(st) if st else None
                if k: ks.add(k[:14])
        except Exception:
            pass
        if tk not in ks:
            ks |= swap_keys(lsmi[j], tmass, tol)
        if tk in ks:
            found_at = rank; break
    return dict(q=qi, top_sim=float(sims[order[0]]), found_at=found_at)
if __name__ == '__main__':
    jobs = [(qi, r.normalized_smiles, r.inchikey14) for qi, r in npx.iterrows()]
    jobs = [jobs[i] for i in sorted(np.random.default_rng(0).choice(len(jobs), 100, replace=False))]   # 100 sampled queries
    rows = []
    if True:
        for k_, row in enumerate(map(one, jobs), 1):
            rows.append(row)
            if k_ % 25 == 0:
                R = pd.DataFrame(rows)
                print(k_, f'{time.time() - t0:.0f}s', {f'K{k}': int((R.found_at.notna() & (R.found_at <= k)).sum()) for k in KS}, flush=True)
    R = pd.DataFrame(rows); R.to_parquet('tmp/oracle_parents.parquet', index=False)
    print(json.dumps({f'recall_K{k}': round(float((R.found_at.notna() & (R.found_at <= k)).mean()), 4) for k in KS}),
          '| top-sim median', round(float(R.top_sim.median()), 3))
