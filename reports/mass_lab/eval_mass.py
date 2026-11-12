"""Offline lab: timsTOF mass-accuracy prior applied post hoc to labelled final-25 lists.
Panels: V = c084 full-size run on the 400 visible test molecules (truths = tmp/dummy_truth.parquet);
NPX lib / nospec / dbdrop = NP-example replays (250 molecules, truth = metric_key).
Arms: R1 = V22 rank-1 rule (leader |d|>5 -> first of ranks 2-3 with |d|<=3; library condition NOT applied, so an upper bound on firing);
S  = V22 soft ranks 2-25 penalty on a rank proxy score 1/(3+k) (approximation of _score_cand), plus R1;
H5 = hard: stable partition, all candidates with |d|<=5 before those with |d|>5 (all 25 slots incl. rank 1).
d = |ppm - (-1.5)|, ppm = (exact - neutral)/neutral * 1e6, neutral = median over spectra of precursor_mz - adduct shift."""
import sys, json, numpy as np, pandas as pd
from rdkit import Chem, RDLogger; from rdkit.Chem import Descriptors
RDLogger.DisableLog('rdApp.*')
R = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
sys.path.insert(0, R); sys.path.insert(0, R + '/EXP/EXP002/harness')
ADD = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823,
       '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201, '[M+Cl]-': 34.969402}
C, FREE, FULL, W, LEAD = -1.5, 3.0, 8.0, 0.15, 5.0
_ik, _mw = {}, {}
def ik14(s):
    if s not in _ik:
        m = Chem.MolFromSmiles(s); _ik[s] = Chem.MolToInchiKey(m)[:14] if m is not None else None
    return _ik[s]
def mw(s):
    if s not in _mw:
        m = Chem.MolFromSmiles(s); _mw[s] = Descriptors.ExactMolWt(m) if m is not None else None
    return _mw[s]
def rr(lst, key):
    for i, s in enumerate(lst[:25]):
        if ik14(s) == key: return 1.0 / (i + 1)
    return 0.0
def arms(lst, nm):
    d = {}
    for s in lst:
        m = mw(s)
        d[s] = abs((m - nm) / nm * 1e6 - C) if (m and nm) else None
    out = {'B': lst}
    r1 = list(lst)
    if len(r1) >= 2 and d.get(r1[0]) is not None and d[r1[0]] > LEAD:
        for s in r1[1:3]:
            if d.get(s) is not None and d[s] <= FREE:
                r1 = [s] + [x for x in r1 if x != s]; break
    out['R1'] = r1
    pen = lambda s: (-W * min(1.0, (d[s] - FREE) / (FULL - FREE))) if (d.get(s) is not None and d[s] > FREE) else 0.0
    rest = r1[1:]; pos = {s: k for k, s in enumerate(lst)}
    rest = sorted(rest, key=lambda s: 1.0 / (3 + pos[s] + 1) + pen(s), reverse=True)
    out['S'] = [r1[0]] + rest
    out['H5'] = [s for s in lst if not (d.get(s) is not None and d[s] > LEAD)] + [s for s in lst if d.get(s) is not None and d[s] > LEAD]
    return out, d
def panel(name, sub, truth, nm):
    res = {k: [] for k in ('B', 'R1', 'S', 'H5')}; fire = {'R1': 0, 'H5': 0, 'S': 0}; truth_far = 0; lead_far = 0; n = 0
    for mid, smi in zip(sub.molecule_id, sub.smiles):
        if mid not in truth: continue
        lst = [x for x in str(smi).split(';') if x][:25]; n += 1
        a, d = arms(lst, nm.get(mid))
        key = truth[mid]
        for k in res: res[k].append(rr(a[k], key))
        for k in fire: fire[k] += a[k] != lst
        tl = [s for s in lst if ik14(s) == key]
        if tl and d.get(tl[0]) is not None and d[tl[0]] > LEAD: truth_far += 1
        if lst and d.get(lst[0]) is not None and d[lst[0]] > LEAD: lead_far += 1
    b = np.array(res['B']); out = dict(panel=name, n=n, base=round(b.mean(), 4), truth_listed_far5=truth_far, leader_far5=lead_far)
    rng = np.random.default_rng(0)
    for k in ('R1', 'S', 'H5'):
        x = np.array(res[k]) - b
        bs = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(5000)]
        out[k] = dict(delta=round(x.mean(), 4), ci95=[round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
                      lists_changed=fire[k], top1_gain=int(((np.array(res[k]) == 1) & (b < 1)).sum()), top1_loss=int(((np.array(res[k]) < 1) & (b == 1)).sum()))
    print(json.dumps(out)); return out
def neutral(df, idcol):
    df = df.copy(); df['nm'] = pd.to_numeric(df.precursor_mz, errors='coerce') - df.adduct.map(ADD)
    df = df[np.isfinite(df.nm) & (df.nm > 50)]
    return {str(k): float(v) for k, v in df.groupby(idcol).nm.median().items()}
outs = []
# visible test panel
t = pd.read_parquet(R + '/data/raw/test.parquet', columns=['molecule_id', 'precursor_mz', 'adduct'])
truth = pd.read_parquet(R + '/tmp/dummy_truth.parquet').truth_key.to_dict()
for tag in ('enveda-exp002-c084-m1-pcn15k-full',):
    outs.append(panel('V:' + tag, pd.read_csv(f'{R}/reports/val/{tag}/submission.csv'), truth, neutral(t, 'molecule_id')))
# NPX panels
import pyarrow.dataset as ds
q = ds.dataset(R + '/data/raw/train.parquet', format='parquet').to_table(
    columns=['normalized_smiles', 'inchikey14', 'adduct', 'precursor_mz'], filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas()
from npx_validation import taut_key_nostrip
keys = {s: taut_key_nostrip(s) for s in q.normalized_smiles.unique()}
q['metric_key'] = q.normalized_smiles.map(keys)
mapping = {k: f'npx_{i:04d}' for i, k in enumerate(sorted(q.metric_key.unique()))}
q['molecule_id'] = q.metric_key.map(mapping)
ntruth = {m: ik14(s) for m, s in q.drop_duplicates('molecule_id')[['molecule_id', 'normalized_smiles']].values}
nnm = neutral(q, 'molecule_id')
for tag in ('enveda-exp002-npx-lib-full', 'enveda-exp002-npx-nospec', 'enveda-exp002-npx-dbdrop-full'):
    outs.append(panel('N:' + tag, pd.read_csv(f'{R}/reports/val/{tag}/submission.csv'), ntruth, nnm))
json.dump(outs, open(R + '/reports/mass_lab/eval_mass.json', 'w'), indent=1)
