"""expA226 (pre-registered in reports/expA226_prereg_2026-11-22.md): does merging DeeperNet's one-step transform products
(c3t, A128; deepernet/casmi26-c3gen, CC BY-NC-SA 4.0) with the Tay et al. 2023 RNN candidates raise the spectrum-scored
top-1 of an unseen NP-like structure? Class-3 simulation: the structure (and every pool row of the same tautomer) is removed
from the pool's formula index, from the database window and from every exclusion set. Honest scorer: fpnet_fold0.pt on
fold 'hold' structures. Identity everywhere = expA223/expA225's HetAtomTautomer hash of the stereo-free structure. CPU only.
Outputs (/kaggle/working): expA226.json (metrics + the rule's reading), expA226_ranks.csv (one row per structure).
"""
import glob
import hashlib
import importlib.util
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
from rdkit.Chem import Descriptors, rdMolDescriptors, rdMolHash
from rdkit.Chem.MolStandardize import rdMolStandardize
from multiprocessing import Pool

RDLogger.DisableLog('rdApp.*')
NCPU = os.cpu_count() or 4
K, BETA, PPM, NPER, MAX_SPEC, NDB = 500, 0.25, 10.0, 500, 16, 25
WORK_BUDGET_S = 7.5 * 3600
FAILFAST_N, FAILFAST_SHARE = 40, 0.2
ADD10 = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+CH2O2-H]-', '[M+Cl]-', '[M-H2O+H]+', '[M-2H2O+H]+',
         '[M-H2O-H]-'}
REPORT = {'rdkit': rdkit.__version__, 'K': K, 'beta': BETA, 'ppm': PPM, 'n_db': NDB, 'cpus': NCPU, 'stages': {}}


def save():
    with open(f'{W}/expA226.json', 'w') as f:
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
POOL_DIR = os.path.dirname(find('pool_fp.npy', 'casmi26-v2-pool'))
GEN = find('gen_index.parquet')
TG = find('truths_gen.csv')
TRAIN = find('train.parquet')
C3G = os.path.dirname(find('c3gen.py'))
for fn in ('pool_meta.parquet', 'fp_bits.npy', 'c3t_cell.py', 'rules.py'):
    assert os.path.exists(os.path.join(C3G if fn.endswith('.py') else POOL_DIR, fn)), fn
REPORT['paths'] = dict(code=CODE_DIR, fold0=FOLD0, split=SPLIT, pool=POOL_DIR, gen=GEN, truths=TG, train=TRAIN, c3gen=C3G)
log('rdkit', rdkit.__version__, 'cpus', NCPU, json.dumps(REPORT['paths']))
sys.path.insert(0, CODE_DIR)
from casmi import chem, fpnet  # noqa: E402
from casmi.spectra import merge_spectra  # noqa: E402

_spec = importlib.util.spec_from_file_location('c3gen_main', os.path.join(C3G, 'c3gen.py'))
G = importlib.util.module_from_spec(_spec)
sys.modules['c3gen_main'] = G
_spec.loader.exec_module(G)
C = G.C
C.C3T_TAU, C.C3T_MU = float('inf'), float('inf')   # ungated, as DeeperNet's probe generator (Gen.run)
_TE = rdMolStandardize.TautomerEnumerator()


def ident(s, full=True):
    """expA223/expA225 identity of the stereo-free structure: (canonical SMILES, formula, HetAtomTautomer hash, plain
    InChIKey14); full=False returns the hash only."""
    m = Chem.MolFromSmiles(s) if isinstance(s, str) and s else None
    if m is None:
        return None
    try:
        Chem.RemoveStereochemistry(m)
        h = rdMolHash.MolHash(Chem.Mol(m), rdMolHash.HashFunction.HetAtomTautomer)
        if not full:
            return h
        return Chem.MolToSmiles(m), rdMolDescriptors.CalcMolFormula(m), h, Chem.MolToInchiKey(m)[:14]
    except Exception:
        return None


def metric_key(s):
    """the competition scorer's key (stereo removed, canonical tautomer, InChIKey14), as the pool's 'key' column"""
    m = Chem.MolFromSmiles(s) if isinstance(s, str) and s else None
    if m is None:
        return None
    try:
        Chem.RemoveStereochemistry(m)
        return Chem.MolToInchiKey(_TE.Canonicalize(m))[:14]
    except Exception:
        return None


def molecule_logits(bank, spectra):
    """UNIQ 1.1 runner's molecule_logits, unchanged (as expA225)."""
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


# ------------------------------------------------------------------ 1. panel (two strata)
tg = pd.read_csv(TG)
sp = pd.read_parquet(SPLIT)
hold = set(sp.loc[sp['fold'] == 'hold', 'inchikey14'])
inr = tg['in_rnn_coconut'].astype(str).str.lower().eq('true')
pub = tg[~tg['libs'].str.contains('enveda-180') & ~tg['libs'].str.contains('enveda-np-examples') & ~inr]
popu = pub[pub['inchikey14'].isin(hold) & (pub['np_score'] > 0)].copy()
popu['contained'] = popu['gen_n'].notna()
c_share = float(popu['contained'].mean())
popu['h'] = popu['inchikey14'].map(lambda k: int(hashlib.md5(k.encode()).hexdigest(), 16))
pan = pd.concat([popu[popu['contained']].sort_values('h').head(NPER),
                 popu[~popu['contained']].sort_values('h').head(NPER)]).sort_values('h')
pan['split'] = np.where(pan['inchikey14'].map(lambda k: int(hashlib.md5(k.encode()).hexdigest()[-1], 16) % 2 == 0),
                        'dev', 'test')
REPORT['panel'] = dict(population=int(len(popu)), contained_share=c_share, used=int(len(pan)),
                       used_contained=int(pan['contained'].sum()))
log('panel', json.dumps(REPORT['panel']))
save()

# ------------------------------------------------------------------ 2. spectra, identity
keys = sorted(pan['inchikey14'])
tr = pds.dataset(TRAIN, format='parquet').to_table(
    columns=['inchikey14', 'normalized_smiles', 'ionization_mode', 'adduct', 'precursor_mz', 'ms2_mzs',
             'ms2_normalized_intensities', 'collision_energy_ev'],
    filter=pds.field('inchikey14').isin(keys)).to_pandas()
smi = tr.groupby('inchikey14')['normalized_smiles'].first()
info = {}
for k in keys:
    s = smi.get(k)
    idt = ident(s)
    m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
    info[k] = dict(formula=idt[1] if idt else None, taut=idt[2] if idt else None, pkey=idt[3] if idt else None,
                   mkey=metric_key(s), mass=float(Descriptors.ExactMolWt(m)) if m is not None else np.nan)
for col in ('formula', 'taut', 'pkey', 'mkey', 'mass'):
    pan[col] = pan['inchikey14'].map(lambda k: info[k][col])
pan = pan[pan['formula'].notna() & pan['taut'].notna() & np.isfinite(pan['mass'].astype(float))].copy()
REPORT['stages']['spectra_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 3. RNN candidates (top K tautomer groups per formula)
forms = sorted(set(pan['formula']))
gt = pds.dataset(GEN, format='parquet').to_table(columns=['canon', 'formula', 'taut', 'n'],
                                                 filter=pds.field('formula').isin(forms)).to_pandas()
gt = gt[gt['taut'].notna()]
agg = (gt.sort_values(['formula', 'taut', 'n', 'canon'], ascending=[True, True, False, True])
         .groupby(['formula', 'taut'], sort=False).agg(canon=('canon', 'first'), n=('n', 'sum')).reset_index()
         .sort_values(['formula', 'n', 'canon'], ascending=[True, False, True], kind='stable'))
agg['pos'] = agg.groupby('formula').cumcount() + 1
cand = agg[agg['pos'] <= K]
RNN = {f: (d['taut'].tolist(), d['canon'].tolist(), d['n'].to_numpy(dtype=np.float64)) for f, d in cand.groupby('formula', sort=False)}
del gt, agg, cand
log('RNN candidates for', len(RNN), 'formulas')
REPORT['stages']['rnn_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 4. FPNet logits (fold-safe checkpoint only)
import torch  # noqa: E402
torch.set_num_threads(NCPU)
bank = fpnet.ModelBank([FOLD0], device='cpu')
POOL_BITS = np.load(os.path.join(POOL_DIR, 'fp_bits.npy'))
assert bank.nbits == len(POOL_BITS), (bank.nbits, len(POOL_BITS))
Z, nolog = {}, 0
PANSET = set(pan['inchikey14'])
for k, sub in tr.groupby('inchikey14', sort=True):
    if k not in PANSET:
        continue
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
pan = pan[pan['inchikey14'].isin(set(Z))].copy()
del bank, tr
REPORT['logits'] = dict(structures=len(Z), no_logits=nolog)
REPORT['stages']['logits_s'] = time.time() - t0
log('logits', len(Z), 'none', nolog)
save()

# ------------------------------------------------------------------ 5. pool + generators (shared with the forked workers)
POOL = C.C3TPool(POOL_DIR)
_pm = pd.read_parquet(os.path.join(POOL_DIR, 'pool_meta.parquet'), columns=['mass'])
MASS = _pm['mass'].to_numpy(dtype=np.float64)
ORD = np.argsort(MASS, kind='stable')
MASS_S = MASS[ORD]
del _pm
RULES = G.rules_all()
log('pool', len(POOL.key), 'rules', len(RULES))


class Excl:
    """the pool's keys minus the simulated class-3 structure's keys"""
    def __init__(self, base, drop):
        self.base, self.drop = base, drop

    def __contains__(self, k):
        return k not in self.drop and k in self.base


def rank_of(vals, t):
    """1 + number strictly better + half the ties (expA225); non-finite scores rank last"""
    v = np.where(np.isfinite(vals), vals, -np.inf)
    x = v[t]
    return 1.0 + float((v > x).sum()) + 0.5 * float((v == x).sum() - 1)


def zstd(a):
    a = np.asarray(a, dtype=np.float64)
    fin = np.isfinite(a)
    if fin.sum() < 2:
        return np.where(fin, 0.0, np.nan)
    b = np.where(fin, a, np.nan)
    return np.where(fin, (a - np.nanmean(b)) / (np.nanstd(b) + 1e-9), np.nan)


def work(args):
    ik, formula, taut, pkey, mkey, mass, split, contained = args
    t1 = time.time()
    z = Z[ik]
    sc = C.C3TScorer(POOL.bits)
    row = dict(inchikey14=ik, formula=formula, split=split, contained=bool(contained))
    ids_f = list(POOL.by_f.get(formula, []))
    drop = {i for i in ids_f if POOL.key[i] in (pkey, mkey) or ident(POOL.smiles[i], full=False) == taut}
    row['pool_rows_dropped'] = len(drop)
    if drop:
        POOL.by_f[formula] = [i for i in ids_f if i not in drop]
    try:
        excl = Excl(POOL.keys, {POOL.key[i] for i in drop} | {pkey, mkey})
        # database list: top NDB pool structures within +-PPM of the target by f.z (the structure's rows removed)
        lo, hi = np.searchsorted(MASS_S, [mass * (1 - PPM * 1e-6), mass * (1 + PPM * 1e-6)])
        ids = [int(i) for i in ORD[lo:hi] if int(i) not in drop]
        db = []
        if ids:
            fz = POOL.fz(ids, z)
            db = [POOL.smiles[ids[j]] for j in np.argsort(-fz)[:NDB]]
        row['window_n'], row['db_n'] = len(ids), len(db)
        if db:
            c3 = C.c3t_molecule(z, db, -1.0, mass, POOL, sc, None, None, None, drop_key=mkey, exclude=excl)
            fa = G.db_forms(db, z, sc, G.A128['nform'])
            ka, _, sa = G.generate_a(fa, RULES, POOL, z, sc, mass, G.A128['sel'], G.A128['npar'], G.A128['b'], excl)
        else:
            c3, fa, ka, sa = {}, [], [], {}
        c3_smi = list(c3.get('top', []))
        a_smi = [sa[k_] for k_ in ka]
        row.update(c3t_fired=bool(c3.get('fire', False)), c3t_gen=int(c3.get('n_gen', 0)), c3t_kept=len(c3_smi),
                   a128_kept=len(a_smi), true_formula_in_db_forms=formula in fa, true_formula_in_db_top3=formula in fa[:3])
        # candidates keyed by the HetAtomTautomer hash; RNN groups keep their sampling count, transform products count 0
        rt, rc, rn = RNN.get(formula, ([], [], np.zeros(0)))
        cands = {}
        for h_, s_, n_ in zip(rt, rc, rn):
            if h_ not in cands:
                cands[h_] = [s_, float(n_), 'rnn']
        n_rnn = len(cands)
        trans = {}
        c3h, ah = set(), set()
        for src, lst, hs in (('c3t', c3_smi, c3h), ('a128', a_smi, ah)):
            for s_ in lst:
                h_ = ident(s_, full=False)
                if not h_:
                    continue
                hs.add(h_)
                trans.setdefault(h_, s_)
                if h_ not in cands:
                    cands[h_] = [s_, 0.0, src]
        hk = list(cands)
        scores = sc.fz([cands[h_][0] for h_ in hk], z)
        cnt = np.array([cands[h_][1] for h_ in hk], dtype=np.float64)
        row.update(n_rnn=n_rnn, n_trans=len(trans), n_merged=len(hk), t_in_rnn=taut in hk[:n_rnn],
                   t_in_c3t=taut in c3h, t_in_a128=taut in ah, t_src=cands[taut][2] if taut in cands else None)
        if taut in cands:
            ti = hk.index(taut)
            row['truth_fz_finite'] = bool(np.isfinite(scores[ti]))
            row['rank_merged'] = rank_of(zstd(scores) + BETA * np.log1p(cnt), ti)
            if ti < n_rnn:
                row['rank_rnn'] = rank_of(zstd(scores[:n_rnn]) + BETA * np.log1p(cnt[:n_rnn]), ti)
        if taut in trans:
            th = list(trans)
            row['rank_transforms_only'] = rank_of(sc.fz([trans[h_] for h_ in th], z), th.index(taut))
    except Exception as e:
        row['error'] = repr(e)[:300]
    finally:
        if drop:
            POOL.by_f[formula] = ids_f
    row['secs'] = round(time.time() - t1, 2)
    return row


# ------------------------------------------------------------------ 6. run (task order = md5, so a budget cut keeps both strata)
tasks = [(r_.inchikey14, r_.formula, r_.taut, r_.pkey, r_.mkey, float(r_.mass), r_.split, bool(r_.contained))
         for r_ in pan.itertuples()]
rows, t_w = [], time.time()
with Pool(NCPU) as pool:
    for i, row in enumerate(pool.imap_unordered(work, tasks, chunksize=1)):
        rows.append(row)
        if i % 50 == 0:
            log('structures', i, 'of', len(tasks), 'last secs', row.get('secs'), row.get('error', ''))
            pd.DataFrame(rows).to_csv(f'{W}/expA226_ranks.csv', index=False)
        if len(rows) == FAILFAST_N and sum('error' in x for x in rows) > FAILFAST_SHARE * FAILFAST_N:
            log('FAIL-FAST: errors in', sum('error' in x for x in rows), 'of', FAILFAST_N)
            REPORT['failfast'] = [x.get('error') for x in rows if 'error' in x][:5]
            pool.terminate()
            break
        if time.time() - t_w > WORK_BUDGET_S:
            log('work budget reached at', i)
            REPORT['budget_cut_at'] = i
            pool.terminate()
            break
R = pd.DataFrame(rows)
R.to_csv(f'{W}/expA226_ranks.csv', index=False)
REPORT['stages']['work_s'] = time.time() - t0
REPORT['errors'] = int(R['error'].notna().sum()) if 'error' in R else 0
REPORT['secs_per_structure'] = dict(median=float(R['secs'].median()), p90=float(R['secs'].quantile(0.9)))
save()


# ------------------------------------------------------------------ 7. metrics and the pre-registered reading
def rr_of(col, d):
    rk = d[col].astype(float).fillna(np.inf).to_numpy() if col in d else np.full(len(d), np.inf)
    return rk, np.where(rk <= 25, 1.0 / rk, 0.0)


def strat(d, col):
    if not len(d):
        return dict(n=0)
    rk, rr = rr_of(col, d)
    return dict(n=int(len(d)), top1=float((rk <= 1).mean()), top5=float((rk <= 5).mean()), top25=float((rk <= 25).mean()),
                mrr25=float(rr.mean()))


def share(d, col):
    return float(d[col].astype(float).mean()) if len(d) and col in d else None


ok = R[R['error'].isna()] if 'error' in R else R
out = {}
for sp_name in ('dev', 'test', 'all'):
    d0 = ok if sp_name == 'all' else ok[ok['split'] == sp_name]
    out[sp_name] = {}
    for stn, ds in (('contained', d0[d0['contained']]), ('not_contained', d0[~d0['contained']])):
        out[sp_name][stn] = {m: strat(ds, m) for m in ('rank_rnn', 'rank_merged', 'rank_transforms_only')}
        out[sp_name][stn]['containment'] = {c_: share(ds, c_) for c_ in ('t_in_rnn', 't_in_c3t', 't_in_a128',
                                                                        'true_formula_in_db_forms', 'true_formula_in_db_top3')}
REPORT['metrics'] = out
try:
    te = ok[ok['split'] == 'test']
    A, B = te[te['contained']], te[~te['contained']]
    c = c_share
    ra_m, rra_m = rr_of('rank_merged', A)
    ra_r, rra_r = rr_of('rank_rnn', A)
    rb_m, rrb_m = rr_of('rank_merged', B)
    rb_r, rrb_r = rr_of('rank_rnn', B)
    mean = lambda x: float(x.mean()) if len(x) else 0.0
    t1_m = c * mean((ra_m <= 1).astype(float)) + (1 - c) * mean((rb_m <= 1).astype(float))
    t1_r = c * mean((ra_r <= 1).astype(float)) + (1 - c) * mean((rb_r <= 1).astype(float))
    m_m = c * mean(rra_m) + (1 - c) * mean(rrb_m)
    m_r = c * mean(rra_r) + (1 - c) * mean(rrb_r)
    da, db_ = rra_m - rra_r, rrb_m - rrb_r
    rng = np.random.default_rng(0)
    diffs = []
    for _ in range(2000):
        xa = da[rng.integers(0, len(da), len(da))].mean() if len(da) else 0.0
        xb = db_[rng.integers(0, len(db_), len(db_))].mean() if len(db_) else 0.0
        diffs.append(c * xa + (1 - c) * xb)
    lo, hi = np.percentile(diffs, [5, 95])
    passed = bool(t1_m >= t1_r + 0.02 and lo > 0)
    REPORT['reading'] = dict(c=c, n_test_contained=int(len(A)), n_test_not=int(len(B)), top1_merged=t1_m, top1_rnn=t1_r,
                             top1_diff=t1_m - t1_r, mrr_merged=m_m, mrr_rnn=m_r, mrr_diff=m_m - m_r,
                             ci90=[float(lo), float(hi)], verdict='PASS' if passed else 'FAIL',
                             note='invalid if errors, fail-fast or a budget cut left a stratum under 100 test rows')
except Exception as e:
    REPORT['reading'] = dict(error=repr(e)[:300])
REPORT['stages']['total_s'] = time.time() - t0
save()
log('READING', json.dumps(REPORT['reading']))
log('done')
