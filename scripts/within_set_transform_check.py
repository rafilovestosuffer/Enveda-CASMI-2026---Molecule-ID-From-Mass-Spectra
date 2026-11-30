"""Quick look (30 Nov 2026, not pre-registered, no child): how often is one molecule of a same-campaign set a one-step
derivative (public derive.py 45 transforms) of another molecule of the same set, and would a within-set parent-spectrum
match see it?

Sets: enveda-np-examples (250 structures from the hidden test's timsTOF campaign), and as controls the visible test's
enveda-180 molecules and random same-size samples of other libraries. For each structure every transform product is
keyed by InChIKey-14 and looked up among the set's own structures. A related pair (A -> B) is then scored with the same
consensus + greedy modified cosine as the public 0.512 notebook's parent-spectrum evidence (0.02 Da, >= 4 matched peaks).
Output: reports/val/within_set/within_set.json (+ printed summary).
usage: .venv/Scripts/python.exe scripts/within_set_transform_check.py [--n-ctrl 250] [--seeds 3]
"""
import argparse
import importlib.util
import json
import os
import sys
from collections import defaultdict

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

RDLogger.DisableLog('rdApp.*')
ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
TRAIN = f'{ROOT}/data/raw/train.parquet'
WT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--n-ctrl', type=int, default=250)
ap.add_argument('--seeds', type=int, default=3)
args = ap.parse_args()

# derive.py transform table (exec without the package import)
src = open(f'{ROOT}/tmp/casmi_code/casmi/derive.py', encoding='utf-8').read().replace('from . import chem', 'chem = None')
ns = {}
exec(compile(src, 'derive.py', 'exec'), ns)
TF = ns['_TRANSFORMS']
RXN = {k: AllChem.ReactionFromSmarts(v[0]) for k, v in TF.items()}

# PS functions from the pinned public tier cell's vt_core (byte-identical copy decoded earlier)
spec = importlib.util.spec_from_file_location('vtc', f'{WT}/tmp/psport/ps512/vt_core.py')
vtc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vtc)


def ik14(m):
    try:
        return Chem.MolToInchiKey(m)[:14]
    except Exception:
        return None


def products(smi):
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return {}
    out = defaultdict(set)
    for name, rx in RXN.items():
        try:
            ps = rx.RunReactants((m,), maxProducts=200)
        except Exception:
            continue
        for tup in ps:
            p = tup[0]
            try:
                Chem.SanitizeMol(p)
            except Exception:
                continue
            k = ik14(p)
            if k:
                out[k].add(name)
    return out


cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'instrument_type']
pf = pq.ParquetFile(TRAIN)
libs = pf.read(columns=['ingest_lib', 'inchikey14']).to_pandas()
print('libraries:', libs.groupby('ingest_lib').inchikey14.nunique().sort_values(ascending=False).head(15).to_dict(), flush=True)


def load_set(keys):
    t = pq.read_table(TRAIN, columns=cols, filters=[('inchikey14', 'in', list(keys))])
    return t.to_pandas()


def analyse(name, df):
    st = df.drop_duplicates('inchikey14')[['inchikey14', 'normalized_smiles']]
    keys = set(st.inchikey14)
    edges = []
    for k, smi in zip(st.inchikey14, st.normalized_smiles):
        for pk, tfs in products(smi).items():
            if pk != k and pk in keys:
                edges.append((k, pk, sorted(tfs)))
    rel = set([a for a, _, _ in edges] + [b for _, b, _ in edges])
    # consensus spectra per (structure, adduct)
    cons = {}
    for (k, ad), g in df[df.adduct.isin(vtc.PS_ADD)].groupby(['inchikey14', 'adduct']):
        c = vtc.ps_consensus([(float(r.precursor_mz), r.ms2_mzs, r.ms2_normalized_intensities) for r in g.head(6).itertuples()])
        if c is not None:
            cons[(k, ad)] = c
    ev = []
    for a, b, tfs in edges:
        best, nb = 0.0, 0
        for ad in vtc.PS_ADD:
            if (a, ad) in cons and (b, ad) in cons:
                s, n = vtc.ps_modcos(cons[(b, ad)], cons[(a, ad)])
                if n >= 4 and s > best:
                    best, nb = s, n
        ev.append(best)
    # control for the evidence: random non-related pairs of the same set with the same adduct
    rng = np.random.default_rng(0)
    kl = sorted(keys); rnd = []
    for _ in range(min(400, len(kl) * 2)):
        a, b = rng.choice(kl, 2, replace=False)
        best = 0.0
        for ad in vtc.PS_ADD:
            if (a, ad) in cons and (b, ad) in cons:
                s, n = vtc.ps_modcos(cons[(b, ad)], cons[(a, ad)])
                if n >= 4 and s > best:
                    best = s
        rnd.append(best)
    tfc = defaultdict(int)
    for _, _, tfs in edges:
        for t in tfs:
            tfc[t] += 1
    r = dict(set=name, structures=len(keys), spectra=len(df), directed_edges=len(edges), related_structures=len(rel),
             related_share=round(len(rel) / max(len(keys), 1), 4),
             edge_ps_median=round(float(np.median(ev)), 3) if ev else None,
             edge_ps_gt0=round(float(np.mean(np.array(ev) > 0)), 3) if ev else None,
             random_ps_median=round(float(np.median(rnd)), 3) if rnd else None,
             random_ps_gt0=round(float(np.mean(np.array(rnd) > 0)), 3) if rnd else None,
             transforms=dict(sorted(tfc.items(), key=lambda x: -x[1])[:12]),
             instruments=df.instrument_type.value_counts().head(3).to_dict())
    print(json.dumps(r), flush=True)
    return r


res = []
npx = libs[libs.ingest_lib == 'enveda-np-examples'].inchikey14.unique()
res.append(analyse('enveda-np-examples', load_set(npx)))
e180 = libs[libs.ingest_lib == 'enveda-180'].inchikey14.unique()
rng = np.random.default_rng(1)
res.append(analyse('enveda-180 sample', load_set(rng.choice(e180, min(len(e180), args.n_ctrl), replace=False))))
other = libs[~libs.ingest_lib.isin(['enveda-np-examples', 'enveda-180'])].inchikey14.unique()
for s in range(args.seeds):
    rng = np.random.default_rng(100 + s)
    res.append(analyse(f'random other libs seed {s}', load_set(rng.choice(other, args.n_ctrl, replace=False))))
os.makedirs(f'{WT}/reports/val/within_set', exist_ok=True)
json.dump(res, open(f'{WT}/reports/val/within_set/within_set.json', 'w'), indent=1)
