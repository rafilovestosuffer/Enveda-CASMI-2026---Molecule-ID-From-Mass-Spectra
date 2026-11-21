"""expA225 (pre-registered in reports/expA225_prereg_2026-11-22.md): does the pipeline's fingerprint model order a held-out
structure higher among same-formula generated NP structures (Tay et al. 2023 RNN samples, index from expA223) than sampling
frequency does? Honest panel: expA223's P4 structures withheld from fpnet_fold0.pt (identity fold 'hold'). CPU only.
Outputs (/kaggle/working): expA225.json (all metrics + the rule's reading), expA225_ranks.csv (one row per structure).
"""
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

t0 = time.time()
W = '/kaggle/working'


def log(*a):
    print(f'[{time.time() - t0:7.0f}s]', *a, flush=True)


r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3'])
if r.returncode != 0:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit'], check=True)
import numpy as np
import pandas as pd
import pyarrow.dataset as pds
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors, rdMolHash
from multiprocessing import Pool

RDLogger.DisableLog('rdApp.*')
NCPU = os.cpu_count() or 4
K = 500
BETAS = [0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0]
MAX_PANEL = 3000
MAX_SPEC = 16
LOGIT_BUDGET_S = 3.0 * 3600
FP_BUDGET_S = 4.0 * 3600
ADD10 = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+CH2O2-H]-', '[M+Cl]-', '[M-H2O+H]+', '[M-2H2O+H]+',
         '[M-H2O-H]-'}
REPORT = {'rdkit': rdkit.__version__, 'K': K, 'betas': BETAS, 'cpus': NCPU, 'stages': {}}


def save():
    with open(f'{W}/expA225.json', 'w') as f:
        json.dump(REPORT, f, indent=1, default=float)


def find(pat, must=None):
    hits = sorted(glob.glob(f'/kaggle/input/**/{pat}', recursive=True), key=len)
    if must:
        hits = [h for h in hits if must in h]
    if not hits:
        raise FileNotFoundError(pat)
    return hits[0]


CODE_DIR = os.path.dirname(os.path.dirname(find('casmi/engine.py', 'casmi26-v3-models')))
FOLD0 = find('fpnet_fold0.pt')
SPLIT = find('split.parquet', 'fold-safe')
POOL_DIR = os.path.dirname(find('pool_meta.parquet'))
GEN = find('gen_index.parquet')
TG = find('truths_gen.csv')
TRAIN = find('train.parquet')
REPORT['paths'] = dict(code=CODE_DIR, fold0=FOLD0, split=SPLIT, pool=POOL_DIR, gen=GEN, truths=TG, train=TRAIN)
log('rdkit', rdkit.__version__, 'cpus', NCPU, json.dumps(REPORT['paths']))
sys.path.insert(0, CODE_DIR)
from casmi import chem, fpnet  # noqa: E402
from casmi.spectra import merge_spectra  # noqa: E402

BITS = np.load(os.path.join(POOL_DIR, 'fp_bits.npy'))


def canon_one(s):
    """expA223's identity: stereo removed, canonical SMILES, formula, HetAtomTautomer hash."""
    m = Chem.MolFromSmiles(s) if isinstance(s, str) and s else None
    if m is None:
        return None, None, None
    try:
        Chem.RemoveStereochemistry(m)
        return (Chem.MolToSmiles(m), rdMolDescriptors.CalcMolFormula(m),
                rdMolHash.MolHash(Chem.Mol(m), rdMolHash.HashFunction.HetAtomTautomer))
    except Exception:
        return None, None, None


def molecule_logits(bank, spectra):
    """The PubChem channel's probe_core2.molecule_logits (public pipeline; copied unchanged from UNIQ 1.1's runner)."""
    items_s = []
    for s in spectra:
        pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        items_s.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                            ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                            n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    items_m = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        adducts = [s['adduct'] for s in grp]
        ad = max(adducts, key=adducts.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    if not items_s:
        return None
    zs, _ = bank.logits_el(items_s)
    zm, _ = bank.logits_el(items_m)
    return (1.5 * 0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


def fp_task(args):
    """Fingerprint scores of one formula's candidates against the logits of every panel structure with that formula."""
    formula, cands, zmat = args
    rows, ok = [], []
    for c in cands:
        try:
            f = chem.raw_fingerprint(c)
        except Exception:
            f = None
        if f is None:
            rows.append(None)
        else:
            rows.append(np.asarray(f)[BITS].astype(np.float32))
    good = [i for i, x in enumerate(rows) if x is not None]
    F = np.stack([rows[i] for i in good]) if good else np.zeros((0, len(BITS)), np.float32)
    S = F @ zmat.T if len(good) else np.zeros((0, zmat.shape[0]), np.float32)   # (n_good, n_struct)
    full = np.full((len(cands), zmat.shape[0]), np.nan, np.float32)
    full[good] = S
    return formula, full


# ------------------------------------------------------------------ 1. panel
tg = pd.read_csv(TG)
sp = pd.read_parquet(SPLIT)
hold = set(sp.loc[sp['fold'] == 'hold', 'inchikey14'])
inr = tg['in_rnn_coconut'].astype(str).str.lower().eq('true')
pub = tg[~tg['libs'].str.contains('enveda-180') & ~tg['libs'].str.contains('enveda-np-examples') & ~inr]
pan = pub[pub['inchikey14'].isin(hold) & pub['gen_n'].notna()].copy()
REPORT['panel_counts'] = dict(p4=int(len(pub)), p4_hold=int(pub['inchikey14'].isin(hold).sum()), contained_hold=int(len(pan)),
                              contained_hold_np_like=int((pan['np_score'] > 0).sum()))
pan['h'] = pan['inchikey14'].map(lambda k: int(hashlib.md5(k.encode()).hexdigest(), 16))
pan = pan.sort_values('h').head(MAX_PANEL)
pan['split'] = np.where(pan['inchikey14'].map(lambda k: int(hashlib.md5(k.encode()).hexdigest()[-1], 16) % 2 == 0),
                        'dev', 'test')
log('panel', json.dumps(REPORT['panel_counts']), 'used', len(pan))
save()

# ------------------------------------------------------------------ 2. spectra + truth identity
keys = sorted(pan['inchikey14'])
tr = pds.dataset(TRAIN, format='parquet').to_table(
    columns=['inchikey14', 'normalized_smiles', 'ionization_mode', 'adduct', 'precursor_mz', 'ms2_mzs',
             'ms2_normalized_intensities', 'collision_energy_ev'],
    filter=pds.field('inchikey14').isin(keys)).to_pandas()
log('train rows for panel', len(tr))
smi = tr.groupby('inchikey14')['normalized_smiles'].first()
ident = {k: canon_one(smi.get(k)) for k in keys}
pan['taut'] = pan['inchikey14'].map(lambda k: ident[k][2])
pan['formula'] = pan['inchikey14'].map(lambda k: ident[k][1])
pan = pan[pan['taut'].notna() & pan['formula'].notna()].copy()
REPORT['stages']['spectra_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 3. candidates (top K tautomer groups per formula)
forms = sorted(set(pan['formula']))
gt = pds.dataset(GEN, format='parquet').to_table(columns=['canon', 'formula', 'taut', 'n'],
                                                 filter=pds.field('formula').isin(forms)).to_pandas()
gt = gt[gt['taut'].notna()]
agg = (gt.sort_values(['formula', 'taut', 'n', 'canon'], ascending=[True, True, False, True])
         .groupby(['formula', 'taut'], sort=False).agg(canon=('canon', 'first'), n=('n', 'sum')).reset_index())
agg = agg.sort_values(['formula', 'n', 'canon'], ascending=[True, False, True], kind='stable')
agg['pos'] = agg.groupby('formula').cumcount() + 1
cand = agg[agg['pos'] <= K]
cand_by = {f: d for f, d in cand.groupby('formula', sort=False)}
nf = agg.groupby('formula').size()
log('generated rows for panel formulas', len(gt), 'tautomer groups', len(agg), 'kept', len(cand))
del gt
REPORT['stages']['candidates_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 4. FPNet logits (fold-safe checkpoint only)
import torch  # noqa: E402
torch.set_num_threads(NCPU)
bank = fpnet.ModelBank([FOLD0], device='cpu')
assert bank.nbits == len(BITS), (bank.nbits, len(BITS))
Z = {}
nolog = 0
t_l = time.time()
PANSET = set(pan['inchikey14'])
for k, sub in tr.groupby('inchikey14', sort=True):
    if k not in PANSET:
        continue
    if time.time() - t_l > LOGIT_BUDGET_S:
        log('logit budget reached at', len(Z))
        break
    spectra = []
    for rr in sub.itertuples():
        if rr.adduct not in ADD10 or rr.ms2_mzs is None or len(rr.ms2_mzs) == 0:
            continue
        ce = rr.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        spectra.append(dict(mz=np.asarray(rr.ms2_mzs, np.float64), it=np.asarray(rr.ms2_normalized_intensities, np.float64),
                            mode=1 if str(rr.ionization_mode).lower().startswith('pos') else -1, adduct=rr.adduct,
                            prec=float(rr.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                            ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    try:
        z = molecule_logits(bank, spectra[:MAX_SPEC]) if spectra else None
    except Exception:
        z = None
    if z is None:
        nolog += 1
        continue
    Z[k] = np.asarray(z, np.float32)
    if len(Z) % 200 == 0:
        log('logits', len(Z))
pan = pan[pan['inchikey14'].isin(set(Z))].copy()
REPORT['logits'] = dict(structures=len(Z), no_logits=nolog)
REPORT['stages']['logits_s'] = time.time() - t0
log('logits done', len(Z), 'no logits', nolog)
save()

# ------------------------------------------------------------------ 5. candidate scores
tasks = []
for f, d in pan.groupby('formula'):
    if f not in cand_by:
        continue
    tasks.append((f, cand_by[f]['canon'].tolist(), np.stack([Z[k] for k in d['inchikey14']])))
scores = {}
t_f = time.time()
with Pool(NCPU) as pool:
    for i, (f, full) in enumerate(pool.imap_unordered(fp_task, tasks, chunksize=2)):
        scores[f] = full
        if i % 100 == 0:
            log('fingerprint formulas', i, 'of', len(tasks))
        if time.time() - t_f > FP_BUDGET_S:
            log('fingerprint budget reached at', i)
            pool.terminate()
            break
REPORT['stages']['fingerprints_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 6. ranks
def rank_of(vals, t):
    """1 + number strictly better + half the ties (expected rank under random tie order); nan scores rank last."""
    v = np.where(np.isfinite(vals), vals, -np.inf)
    x = v[t]
    return 1.0 + float((v > x).sum()) + 0.5 * float((v == x).sum() - 1)


rows = []
for f, d in pan.groupby('formula'):
    if f not in scores:
        continue
    cdf = cand_by[f]
    taut = cdf['taut'].tolist()
    cnt = cdf['n'].to_numpy(dtype=np.float64)
    full = scores[f]
    for j, rr in enumerate(d.itertuples()):
        base = dict(inchikey14=rr.inchikey14, split=rr.split, np_like=bool(rr.np_score > 0), formula=f,
                    n_cands=len(taut), isomers_in_formula=int(nf.get(f, 0)), gen_rank_expA223=rr.gen_rank_in_formula)
        if rr.taut not in taut:
            base.update(in_topk=False)
            rows.append(base)
            continue
        t = taut.index(rr.taut)
        s = full[:, j].astype(np.float64)
        fin = np.isfinite(s)
        zs = np.where(fin, (s - np.nanmean(s)) / (np.nanstd(s) + 1e-9), np.nan)
        base.update(in_topk=True, freq_rank=rank_of(cnt, t), fp_rank=rank_of(zs, t), truth_fp_ok=bool(fin[t]))
        for b in BETAS:
            base[f'combo_{b}'] = rank_of(zs + b * np.log1p(cnt), t)
        rows.append(base)
R = pd.DataFrame(rows)
R.to_csv(f'{W}/expA225_ranks.csv', index=False)
log('ranked structures', len(R), 'in top K', int(R['in_topk'].sum()) if len(R) else 0)


def metrics(df, col):
    if not len(df):
        return None
    rk = df[col].where(df['in_topk'], np.inf).astype(float)
    rr = np.where(rk <= 25, 1.0 / rk, 0.0)
    return dict(n=int(len(df)), top1=float((rk <= 1).mean()), top5=float((rk <= 5).mean()), top25=float((rk <= 25).mean()),
                mrr25=float(rr.mean()))


methods = ['freq_rank', 'fp_rank'] + [f'combo_{b}' for b in BETAS]
out = {}
for sub_name, sub in (('all', R), ('np_like', R[R['np_like']] if len(R) else R)):
    for sp_name in ('dev', 'test'):
        d = sub[sub['split'] == sp_name]
        out[f'{sub_name}_{sp_name}'] = {m: metrics(d, m) for m in methods}
REPORT['metrics'] = out

# ------------------------------------------------------------------ 7. the pre-registered reading
reading = {}
try:
    dev = out['np_like_dev']
    beta_star = max(BETAS, key=lambda b: dev[f'combo_{b}']['mrr25'])
    test = R[R['np_like'] & (R['split'] == 'test')]
    rk_c = test[f'combo_{beta_star}'].where(test['in_topk'], np.inf).astype(float).to_numpy()
    rk_f = test['freq_rank'].where(test['in_topk'], np.inf).astype(float).to_numpy()
    rr_c = np.where(rk_c <= 25, 1.0 / rk_c, 0.0)
    rr_f = np.where(rk_f <= 25, 1.0 / rk_f, 0.0)
    rng = np.random.default_rng(0)
    diffs = [float((rr_c[i] - rr_f[i]).mean()) for i in (rng.integers(0, len(rr_c), len(rr_c)) for _ in range(2000))]
    lo, hi = np.percentile(diffs, [5, 95])
    top1_c, top1_f = float((rk_c <= 1).mean()), float((rk_f <= 1).mean())
    passed = bool(top1_c >= top1_f + 0.05 and lo > 0)
    reading = dict(beta_star=beta_star, n_test=int(len(test)), top1_combo=top1_c, top1_freq=top1_f,
                   mrr_combo=float(rr_c.mean()), mrr_freq=float(rr_f.mean()), mrr_diff=float(rr_c.mean() - rr_f.mean()),
                   ci90=[float(lo), float(hi)], verdict='PASS' if passed else 'FAIL')
except Exception as e:
    reading = dict(error=repr(e)[:300])
REPORT['reading'] = reading
REPORT['stages']['total_s'] = time.time() - t0
save()
log('READING', json.dumps(reading))
log('done')
