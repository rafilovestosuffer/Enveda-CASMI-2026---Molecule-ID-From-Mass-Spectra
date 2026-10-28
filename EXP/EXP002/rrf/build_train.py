"""expA181 training set (D-2026-10-28-02): frozen-CV non-holdout molecules with enveda-180 spectra, each with <= 24
same-formula decoys from the engine pool (12 Morgan-nearest + 12 random). HOLD-180 truths / candidates and
enveda-np-examples structures are excluded as positives and decoys (asserted). Resumable: features are written in
chunks to reports/val/rrf/train_chunks/.

    python EXP/EXP002/rrf/build_train.py [--n 5000] [--chunk 250]
"""
import argparse
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as pds

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('feats', ROOT / 'EXP/EXP002/rrf/feats.py')
F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
TRAIN = ROOT / 'data/raw/train.parquet'
H_DIR = ROOT / 'reports/val/enveda-exp002-fwd-hold-h180'
OUT = ROOT / 'reports/val/rrf'
SEED = 181
N_NEAR, N_RAND = 12, 12


def excluded_keys():
    C = pd.read_parquet(H_DIR / 'cands.parquet', columns=['key', 'taut_key', 'ik14'])
    M = pd.read_parquet(H_DIR / 'mols.parquet', columns=['ik14'])
    np_ex = pds.dataset(str(TRAIN)).to_table(filter=pc.field('ingest_lib') == 'enveda-np-examples',
                                             columns=['inchikey14']).column(0).to_pylist()
    ex = set(C.key.dropna()) | set(C.taut_key.dropna()) | set(C.ik14.dropna()) | set(M.ik14) | set(np_ex)
    return ex


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=5000); ap.add_argument('--chunk', type=int, default=250)
    a = ap.parse_args()
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import AllChem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog('rdApp.*')
    (OUT / 'train_chunks').mkdir(parents=True, exist_ok=True)
    ex = excluded_keys()
    hold = set(json.load(open(ROOT / 'splits/cv_v1.json'))['novel_holdout_inchikey14'])
    pool = pd.read_parquet(ROOT / 'data/external/v2pool/pool_meta.parquet', columns=['key', 'smiles', 'formula'])
    pool = pool[~pool.key.isin(ex)].drop_duplicates('key')
    by_f = {f: g for f, g in pool.groupby('formula', sort=False) if len(g) >= 7}
    mp = OUT / 'train_mols.parquet'
    if mp.exists():
        mols = pd.read_parquet(mp)
    else:
        t = pds.dataset(str(TRAIN)).to_table(filter=pc.field('ingest_lib') == 'enveda-180',
                                             columns=['inchikey14', 'normalized_smiles']).to_pandas()
        t = t.drop_duplicates('inchikey14')
        t = t[~t.inchikey14.isin(ex) & ~t.inchikey14.isin(hold)]
        t = t.sample(frac=1.0, random_state=SEED)
        rows = []
        for ik, smi in zip(t.inchikey14, t.normalized_smiles):
            m = Chem.MolFromSmiles(smi)
            if m is None:
                continue
            f = CalcMolFormula(m)
            if f in by_f and (by_f[f].key != ik).sum() >= 6:
                rows.append((ik, smi, f))
            if len(rows) == a.n:
                break
        mols = pd.DataFrame(rows, columns=['ik14', 'smiles', 'formula'])
        mols.to_parquet(mp)
    assert not set(mols.ik14) & ex and not set(mols.ik14) & hold
    print('molecules', len(mols), flush=True)
    rng = np.random.default_rng(SEED)
    cache, t0 = {}, time.time()
    for c0 in range(0, len(mols), a.chunk):
        cp = OUT / 'train_chunks' / f'c{c0:05d}.parquet'
        if cp.exists():
            continue
        part = mols.iloc[c0:c0 + a.chunk]
        spec = {k: g for k, g in pds.dataset(str(TRAIN)).to_table(
            filter=pc.field('inchikey14').isin(sorted(part.ik14)) & (pc.field('ingest_lib') == 'enveda-180'),
            columns=['inchikey14', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode']
        ).to_pandas().groupby('inchikey14', sort=False)}
        recs = []
        for ik, smi, f in zip(part.ik14, part.smiles, part.formula):
            g = by_f[f]; g = g[g.key != ik]
            if len(g) > 300:
                g = g.iloc[rng.choice(len(g), 300, replace=False)]
            fp0 = AllChem.GetMorganFingerprintAsBitVect(Chem.MolFromSmiles(smi), 2, 2048)
            ms = [Chem.MolFromSmiles(s) for s in g.smiles]
            ok = np.array([m is not None for m in ms])
            g = g[ok]; ms = [m for m in ms if m is not None]
            if len(g) < 6:
                continue
            sim = np.array(DataStructs.BulkTanimotoSimilarity(fp0, [AllChem.GetMorganFingerprintAsBitVect(m, 2, 2048) for m in ms]))
            near = list(np.argsort(-sim)[:N_NEAR])
            rest = [i for i in range(len(g)) if i not in set(near)]
            rnd = list(rng.choice(rest, min(N_RAND, len(rest)), replace=False)) if rest else []
            d = g.iloc[near + rnd]
            sd = F.spec_dicts(spec[ik]) if ik in spec else []
            if not sd:
                continue
            smis = [smi] + d.smiles.tolist(); keys = [ik] + d.key.tolist()
            X = F.molecule_feats(sd, smis, cache)
            ok = np.isfinite(X[:, -1])
            if ok.sum() < 2 or not ok[0]:
                continue
            X = F.zq(X[ok]); keys = [k for k, o in zip(keys, ok) if o]
            df = pd.DataFrame(X, columns=F.ALL_NAMES)
            df.insert(0, 'label', [1] + [0] * (len(keys) - 1)); df.insert(0, 'key', keys); df.insert(0, 'mol', ik)
            df['n_spec'] = len(sd); df['pos_mode'] = float(np.mean([s['mode'] > 0 for s in sd]))
            recs.append(df)
        pd.concat(recs).to_parquet(cp)
        cache.clear()
        print(f'chunk {c0} done {time.time() - t0:.0f}s', flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    main()
