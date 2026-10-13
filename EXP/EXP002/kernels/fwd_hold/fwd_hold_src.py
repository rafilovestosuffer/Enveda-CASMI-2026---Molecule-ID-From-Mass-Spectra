# %% [markdown]
# # EXP002 fwd-hold: forward-model value on HOLD-180 PubChem candidates
#
# Leak-free measurement of ICEBERG, GLACIER (pretrained) and GLACIER-E1 (timsTOF fine-tune) for ranking PubChem
# candidates. Molecules: fold-safe 'hold' structures (never seen by fpnet_fold0.pt, excluded from E1 training) whose
# InChIKey14 has spectra ONLY in ingest_lib 'enveda-180'. Candidates: top-25 PubChem rows by f.z (and by the
# production popularity order) from the S1 dump kernels in kernel_sources (pc_dump.py, population 'hold' or 'hold180');
# the truth is never injected. Query spectra: the exact spectra the dump used (same selection rule, re-derived per shard).
# Outputs (/kaggle/working): cands.parquet, mols.parquet, ice.json, gl.json, gl_e1.json (+ *_by_adduct.json), meta.json.
# Built by EXP/EXP002/kernels/fwd_hold/build.py from fwd_hold_src.py -- edit there. Prints counts and timings only.

# %%
SMOKE = False                     # builder: `build.py smoke` -> True (12 molecules, short budgets)
N_MOL = 12 if SMOKE else 1200     # molecules, deterministic: ascending crc32(ik14)
TOPK = 25                         # candidates per base order (f.z order and production popularity order)
DEPTH = 25                        # builder --depth: candidates = top-DEPTH by f.z U top-TOPK production order
ICE_DEPTH = 25                    # builder --ice-depth: ICEBERG scores top-ICE_DEPTH by f.z U top-TOPK production order
POP_LAM = 0.25                    # production PubChem channel: z(f.z) + 0.25 * (log1p SID + log1p PMID)
WALL_H = 5.75                     # whole notebook must finish inside this
CAP = dict(gl=600, e1=600, ice=900) if SMOKE else dict(gl=5400, e1=5400, ice=10800)   # per-model runner budgets (s)
MIN_LATER = 300 if SMOKE else 1800  # seconds kept back for every model still to run
DUMP = None  # <<DUMP>> replaced by build.py: exact constants of the pushed dump kernels

import os, sys, glob, json, time, zlib, subprocess, gc, ast, hashlib, shutil
T0 = time.time()
DEADLINE = T0 + WALL_H * 3600
WORK = '/kaggle/working'
TMP = '/tmp/fwd_hold'
os.makedirs(TMP, exist_ok=True)
os.makedirs(os.path.join(TMP, 'numba_cache'), exist_ok=True)
os.environ['NUMBA_CACHE_DIR'] = os.path.join(TMP, 'numba_cache')
assert TOPK <= ICE_DEPTH <= DEPTH
META = dict(smoke=SMOKE, n_mol_cap=N_MOL, topk=TOPK, depth=DEPTH, ice_depth=ICE_DEPTH, pop_lam=POP_LAM, wall_h=WALL_H,
            cap=CAP, status={}, timings={}, counts={}, runner={})


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


def find_all(pattern):
    return sorted(glob.glob(os.path.join('/kaggle/input', '**', pattern), recursive=True), key=len)


def find(pattern):
    hits = find_all(pattern)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]


def tick(name, t):
    META['timings'][name] = round(time.time() - t, 1)


tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w],
             key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]],
                   capture_output=True, text=True)
r.check_returncode()
import rdkit
assert rdkit.__version__ == '2026.03.3', 'metric keys are pinned to RDKit 2026.03.3'
assert DUMP is not None, 'build.py did not inject the dump constants'
log('rdkit', rdkit.__version__, '| smoke', SMOKE, '| N_MOL', N_MOL)

# %%
# Dump kernels (kernel_sources): per-molecule meta + candidate part files; cross-check the pushed constants.
import numpy as np
import pandas as pd
t = time.time()
runs = find_all('pc_dump_run.py')
chk = []
for p in runs:
    try:
        tree = ast.parse(open(p).read())
        c = {}
        for node in tree.body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id in ('_SHARD', '_NSHARD', 'EXCLUDE_IK14')):
                c[node.targets[0].id] = ast.literal_eval(node.value)
        chk.append(dict(shard=c.get('_SHARD'), nshard=c.get('_NSHARD'),
                        excl_equal=sorted(c.get('EXCLUDE_IK14', [])) == DUMP['exclude']))
    except Exception as e:
        chk.append(dict(error=repr(e)[:120]))
META['dump_run_files'] = chk
assert all(x.get('excl_equal', True) and x.get('nshard', DUMP['nshard']) == DUMP['nshard'] for x in chk), \
    'dump run file constants differ from the builder copy'
meta_files = [p for p in find_all('pc_groups_*_meta.parquet')]
M = pd.concat([pd.read_parquet(p).assign(_file=p) for p in meta_files], ignore_index=True)
M = M.drop_duplicates('mid', keep='first').reset_index(drop=True)
M['shard'] = [zlib.crc32(str(k).encode()) % DUMP['nshard'] for k in M.ik14]
META['counts'].update(dump_meta_files=len(meta_files), dump_run_files=len(runs), dump_molecules=int(len(M)),
                      dump_shards=sorted(int(s) for s in M.shard.unique()))
log('dump: meta files', len(meta_files), '| molecules', len(M), '| run files', len(runs))
tick('load_dump', t)

# %%
# train.parquet: (1) InChIKey14s whose spectra are ONLY enveda-180; (2) the dump's exact query spectra, re-derived per
# shard with pc_dump.main's rule (hold structures of the shard minus EXCLUDE_IK14 -> rows with a dump adduct ->
# base peak >= 1000 or NaN -> sample(frac=1, random_state=SEED) -> stable sort by inchikey14 -> head(MAX_SPEC)).
import pyarrow as pa
import pyarrow.compute as pc_
import pyarrow.parquet as pq
t = time.time()
hits = find_all('train.parquet')
TRAIN = ([h for h in hits if 'enveda' in h.lower()] or hits)[0]
lib = pd.read_parquet(TRAIN, columns=['inchikey14', 'ingest_lib'])
nlib = lib.groupby('inchikey14').ingest_lib.nunique()
only180 = set(nlib.index[nlib == 1]) & set(lib.inchikey14[lib.ingest_lib == 'enveda-180'].unique())
# pc_dump 'hold180' rule, exactly: drop structures with ANY spectrum whose ingest_lib is not null and != 'enveda-180'
non180 = set(lib.inchikey14[lib.ingest_lib.notna() & (lib.ingest_lib != 'enveda-180')].unique())
META['counts']['train_ik14_only_enveda180'] = len(only180)
del lib, nlib
gc.collect()

split = pd.read_parquet(find('casmi26-fold-safe-fpnet/**/split.parquet'))
excl = set(DUMP['exclude'])
h = split[(split.fold == 'hold') & ~split.inchikey14.isin(excl)]
h_shard = {ik: zlib.crc32(str(ik).encode()) % DUMP['nshard'] for ik in h.inchikey14}
want_by = {s: set(ik for ik, v in h_shard.items() if v == s) for s in DUMP['shards']}
want_all = pa.array(sorted(set().union(*want_by.values())))
cols = ['inchikey14', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'collision_energy_ev',
        'ionization_mode', 'base_peak_intensity', 'ingest_lib']
extra = ['instrument_type', 'collision_energy_orig', 'collision_energy_orig_units', 'normalized_smiles']
pf = pq.ParquetFile(TRAIN)
parts = []
for rg in range(pf.num_row_groups):
    tb = pf.read_row_group(rg, columns=cols + extra)
    m = pc_.and_(pc_.is_in(tb['inchikey14'], value_set=want_all),
                 pc_.is_in(tb['adduct'], value_set=pa.array(DUMP['adducts'])))
    tb = tb.filter(m)
    if tb.num_rows:
        parts.append(tb.to_pandas())
Qall = pd.concat(parts, ignore_index=True)
del parts
SPEC = {}                                  # ik14 -> DataFrame of the dump's query spectra, in the dump's order
for s in DUMP['shards']:
    q = Qall[Qall.inchikey14.isin(want_by[s])].reset_index(drop=True)
    if DUMP['population'] == 'hold180':      # pc_dump 'hold180' block: after concat, before base-peak / sample / head
        q = q[~q.inchikey14.isin(non180)]
    q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]
    q = q.sample(frac=1.0, random_state=DUMP['seed']).sort_values('inchikey14', kind='stable')
    q = q.groupby('inchikey14', group_keys=False).head(DUMP['max_spec']).reset_index(drop=True)
    for ik, sub in q.groupby('inchikey14', sort=True):
        SPEC[ik] = sub.reset_index(drop=True)
del Qall
gc.collect()
META['counts']['hold_structures_in_shards'] = int(sum(len(v) for v in want_by.values()))
META['counts']['hold_structures_with_spectra'] = len(SPEC)
log('train: only-enveda-180 ik14', len(only180), '| shard structures', META['counts']['hold_structures_in_shards'],
    '| with spectra', len(SPEC))

# selection: dump molecules whose ik14 is enveda-180-only (all query spectra then come from enveda-180)
M['only180'] = M.ik14.isin(only180)
M['has_spec'] = M.ik14.isin(set(SPEC))
pool = M[M.only180 & M.has_spec].copy()
pool['crc'] = [zlib.crc32(str(k).encode()) for k in pool.ik14]
pool = pool.sort_values(['crc', 'ik14'], kind='stable').reset_index(drop=True)
SEL = pool.head(N_MOL).copy().reset_index(drop=True)
SEL['sel_rank'] = np.arange(len(SEL))
META['counts'].update(dump_only180=int(M.only180.sum()), dump_only180_with_spec=int(len(pool)), selected=int(len(SEL)))

# verify the re-derived spectra against the dump meta (n_spec, adducts, n_timstof, target = median neutral mass)
try:
    v3code = os.path.dirname(os.path.dirname(find('casmi26-v3-models/**/casmi/chem.py')))
    sys.path.insert(0, v3code)
    from casmi import chem as _chem
except Exception as e:
    _chem = None
    META['status']['target_check'] = f'skipped: {e!r}'[:200]
rows_sel, chk_n, chk_ad, chk_tt, chk_tg = [], 0, 0, 0, 0
for r in SEL.itertuples():
    sub = SPEC[r.ik14]
    ok_n = len(sub) == int(r.n_spec)
    ok_ad = ';'.join(sorted(set(sub.adduct))) == str(r.adducts)
    ok_tt = int((sub.ingest_lib == 'enveda-180').sum()) == int(r.n_timstof) == len(sub)
    ok_tg = None
    if _chem is not None:
        nm = _chem.neutral_mass(sub.precursor_mz.values.astype(np.float64), sub.adduct.values)
        nm = nm[np.isfinite(nm)]
        ok_tg = bool(len(nm)) and abs(float(np.median(nm)) - float(r.target)) < 1e-6
    chk_n += ok_n; chk_ad += ok_ad; chk_tt += ok_tt; chk_tg += bool(ok_tg)
    ac = sub.adduct.value_counts().to_dict()
    pol = {'+' if a.endswith('+') else '-' for a in sub.adduct}
    rows_sel.append(dict(mid=r.mid, spec_match=bool(ok_n and ok_ad and ok_tt and (ok_tg is not False)),
                         target_match=ok_tg, n_spec_sel=len(sub), adduct_counts=json.dumps(ac, sort_keys=True),
                         polarity='pos' if pol == {'+'} else ('neg' if pol == {'-'} else 'mixed'),
                         n_lib_nonenveda=int((sub.ingest_lib != 'enveda-180').sum())))
SEL = SEL.merge(pd.DataFrame(rows_sel), on='mid', how='left')
META['counts'].update(check_n_spec=int(chk_n), check_adducts=int(chk_ad), check_timstof=int(chk_tt),
                      check_target=int(chk_tg), spec_match=int(SEL.spec_match.sum()),
                      nonenveda_spectra=int(SEL.n_lib_nonenveda.sum()))
log('selected', len(SEL), 'of', len(pool), '| spectra match dump: n', chk_n, 'adducts', chk_ad, 'timsTOF', chk_tt,
    'target', chk_tg, '| polarity', SEL.polarity.value_counts().to_dict())
tick('spectra', t)

# %%
# candidates: top-DEPTH by f.z (dump order, deduped by the dump key) U top-TOPK by the production popularity order
# z(f.z over the whole shortlist: dump fz_mean / fz_std) + POP_LAM * (lsid + lpmid). Truth never injected.
# Column 'ice': the subset ICEBERG scores (top-ICE_DEPTH by f.z U top-TOPK production order).
t = time.time()
mids = set(SEL.mid)
R = []
for p in meta_files:
    rp = p[:-len('_meta.parquet')] + '.parquet'
    if os.path.exists(rp):
        d = pd.read_parquet(rp)
        R.append(d[d.mid.isin(mids)])
R = pd.concat(R, ignore_index=True)
R = R.sort_values(['mid', 'fz'], ascending=[True, False], kind='stable').drop_duplicates(['mid', 'key'], keep='first')
st = SEL.set_index('mid')[['fz_mean', 'fz_std']]
R = R.join(st, on='mid')
R['prod'] = (R.fz - R.fz_mean) / (R.fz_std + 1e-9) + POP_LAM * (R.lsid + R.lpmid)
R['rank_fz'] = R.groupby('mid').fz.rank(method='first', ascending=False).astype(int) - 1
R['rank_prod'] = R.groupby('mid')['prod'].rank(method='first', ascending=False).astype(int) - 1
C = R[(R.rank_fz < DEPTH) | (R.rank_prod < TOPK)].copy()
C = C.sort_values(['mid', 'rank_fz'], kind='stable').reset_index(drop=True)
C['ice'] = (C.rank_fz < ICE_DEPTH) | (C.rank_prod < TOPK)

# metric key (= scripts/npx_harness.py::_taut_key: tautomer-canonical InChIKey14, RDKit 2026.03.3) and formula,
# computed in a plain-Python subprocess with a process pool (forking from the notebook kernel can deadlock);
# any failure there -> the same code in-process.
TAUT_SRC = """
import json, sys
from multiprocessing import Pool
_T = {}
def init():
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog('rdApp.*')
    _T.update(Chem=Chem, taut=rdMolStandardize.TautomerEnumerator(), cmf=CalcMolFormula)
def one(s):
    Chem = _T['Chem']
    try:
        f = _T['cmf'](Chem.MolFromSmiles(s))
    except Exception:
        f = None
    try:
        k = Chem.MolToInchiKey(_T['taut'].Canonicalize(Chem.MolFromSmiles(s)))[:14] or None
    except Exception:
        k = None
    return s, k, f
if __name__ == '__main__':
    smis = json.load(open(sys.argv[1]))
    if int(sys.argv[3]) <= 1:
        init(); out = {s: [k, f] for s, k, f in map(one, smis)}
    else:
        with Pool(int(sys.argv[3]), initializer=init) as P:
            out = {s: [k, f] for s, k, f in P.imap_unordered(one, smis, chunksize=64)}
    json.dump(out, open(sys.argv[2], 'w'))
"""
truth_smis = {ik: list(SPEC[ik].normalized_smiles.dropna().unique()) for ik in SEL.ik14}
todo = sorted(set(C.smiles) | {s for v in truth_smis.values() for s in v})
KF = {}
try:
    open(os.path.join(TMP, 'taut_run.py'), 'w').write(TAUT_SRC)
    json.dump(todo, open(os.path.join(TMP, 'taut_in.json'), 'w'))
    _r = subprocess.run([sys.executable, os.path.join(TMP, 'taut_run.py'), os.path.join(TMP, 'taut_in.json'),
                         os.path.join(TMP, 'taut_out.json'), str(max(1, os.cpu_count() or 1))],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if _r.returncode == 0:
        KF = json.load(open(os.path.join(TMP, 'taut_out.json')))
    META['status']['taut_pool'] = f'rc {_r.returncode}, workers {os.cpu_count()}'
except Exception as e:
    META['status']['taut_pool'] = f'failed: {e!r}'[:200]
if len(KF) != len(todo):                       # fallback: in-process, same code
    _g = {'__name__': 'taut_inline'}
    exec(TAUT_SRC, _g)
    _g['init']()
    KF = {s: [k, f] for s, k, f in map(_g['one'], todo)}
    META['status']['taut_pool'] = META['status'].get('taut_pool', '') + ' -> in-process fallback'


def taut_key(s):
    return KF[s][0]


def formula(s):
    return KF[s][1]


C['formula'] = [formula(s) for s in C.smiles]
C['taut_key'] = [taut_key(s) for s in C.smiles]
truth_taut = {}
for ik in SEL.ik14:
    ks = {taut_key(s) for s in truth_smis[ik]}
    truth_taut[ik] = sorted(k for k in ks if k)
SEL['truth_taut'] = [';'.join(truth_taut[ik]) for ik in SEL.ik14]
tmap = dict(zip(SEL.mid, SEL.ik14))
C['is_truth_taut'] = [k is not None and k in truth_taut[tmap[m]] for m, k in zip(C.mid, C.taut_key)]
C['is_truth'] = C.is_truth.astype(bool)
keep_cols = ['mid', 'rank_fz', 'rank_prod', 'key', 'taut_key', 'is_truth', 'is_truth_taut', 'fz', 'prod', 'fz_rank',
             'lsid', 'lpmid', 'lpatent', 'npbits', 'has_cid', 'part', 'formula', 'ice', 'smiles', 'ik14']
C = C[[c for c in keep_cols if c in C.columns]]
C.to_parquet(os.path.join(WORK, 'cands.parquet'), index=False)
g = C.groupby('mid')
t_fz = C[C.rank_fz < TOPK].groupby('mid').is_truth_taut.any()
t_pr = C[C.rank_prod < TOPK].groupby('mid').is_truth_taut.any()
SEL['n_cands'] = SEL.mid.map(g.size()).fillna(0).astype(int)
SEL['truth_in_top_fz'] = SEL.mid.map(t_fz).fillna(False).astype(bool)
SEL['truth_in_top_prod'] = SEL.mid.map(t_pr).fillna(False).astype(bool)
SEL.drop(columns=['_file']).to_parquet(os.path.join(WORK, 'mols.parquet'), index=False)
META['counts'].update(cand_rows=int(len(C)), cands_per_mol_mean=round(float(SEL.n_cands.mean()), 2),
                      truth_in_window=int(SEL.truth_in_window.sum()), truth_in_short=int(SEL.truth_in_short.sum()),
                      truth_in_top_fz=int(SEL.truth_in_top_fz.sum()), truth_in_top_prod=int(SEL.truth_in_top_prod.sum()),
                      truth_in_depth_fz=int(C[C.rank_fz < DEPTH].groupby('mid').is_truth_taut.any().sum()),
                      ice_cand_rows=int(C.ice.sum()),
                      dump_vs_taut_truth_rows_agree=int((C.is_truth == C.is_truth_taut).sum()),
                      taut_key_missing=int(C.taut_key.isna().sum()), formula_missing=int(C.formula.isna().sum()))
log('candidates', len(C), '| per molecule', META['counts']['cands_per_mol_mean'], '| truth in top fz',
    META['counts']['truth_in_top_fz'], '| in top prod', META['counts']['truth_in_top_prod'], '| of', len(SEL))
tick('candidates', t)

# %%
# runner inputs. One item per molecule (all its spectra, = production) plus one item per (molecule, adduct)
# keyed 'mid|adduct', so scores can be restricted to an adduct later. Prediction jobs are cached per
# (smiles, adduct, instrument, CE) inside one runner process, so the per-adduct items cost no extra predictions.
t = time.time()
ICE_PKG = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
GL_PKG = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))
E1_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))
sys.path.append(ICE_PKG)
import fuse as ice_fuse
sys.path.append(GL_PKG)
import gl_fuse
CANDS = {m: list(dict.fromkeys(sub.smiles)) for m, sub in C.groupby('mid', sort=False)}
CANDS_ICE = {m: list(dict.fromkeys(sub.smiles)) for m, sub in C[C.ice].groupby('mid', sort=False)}
frames, order = [], []
for r in SEL.itertuples():
    sub = SPEC[r.ik14]
    if r.mid not in CANDS:
        continue
    frames.append(sub.assign(molecule_id=r.mid)); order.append((r.mid, r.mid))
    for a in sorted(set(sub.adduct)):
        k = f'{r.mid}|{a}'
        frames.append(sub[sub.adduct == a].assign(molecule_id=k)); order.append((k, r.mid))
QD = pd.concat(frames, ignore_index=True)
cands_by = {k: CANDS[m] for k, m in order}
items_cov = [it for it in ice_fuse.build_ice_input(QD, cands_by, covered_only=True) if it['spectra']]
items_all = [it for it in ice_fuse.build_ice_input(QD, cands_by, covered_only=False) if it['spectra']]
cands_ice = {k: CANDS_ICE[m] for k, m in order if m in CANDS_ICE}
items_ice = [it for it in ice_fuse.build_ice_input(QD, cands_ice, covered_only=True) if it['spectra']]
META['counts'].update(items_cov=len(items_cov), items_all=len(items_all), items_ice=len(items_ice),
                      mols_ice_covered=sum(1 for it in items_ice if '|' not in it['mid']),
                      ice_cands=sum(len(it['cands']) for it in items_ice if '|' not in it['mid']),
                      gl_cands=sum(len(it['cands']) for it in items_cov if '|' not in it['mid']),
                      e1_cands=sum(len(it['cands']) for it in items_all if '|' not in it['mid']))


def simulator_rdkit_wheel(pkg):   # = c009 cell 6
    from pip._vendor.packaging.tags import sys_tags
    from pip._vendor.packaging.utils import parse_wheel_filename
    compatible = set(sys_tags())
    bundled = sorted(glob.glob(os.path.join(pkg, 'wheels', 'rdkit-2025.3.6-*.whl*')))
    external = sorted(glob.glob('/kaggle/input/**/rdkit-2025.3.6-*.whl', recursive=True))
    for path in bundled + external:
        name = os.path.basename(path).removesuffix('.ice')
        _, version, _, tags = parse_wheel_filename(name)
        if str(version) == '2025.3.6' and compatible.intersection(tags):
            return path
    raise FileNotFoundError('RDKit 2025.3.6 wheel for this interpreter not found')


def _claw_preseed_site(pkg, site):   # = c009 cell 19
    srcs = sorted(glob.glob(os.path.join(pkg, 'wheels', '*.whl.ice')) + glob.glob(os.path.join(pkg, 'wheels', '*.whl')))
    keep = [w for w in srcs if not os.path.basename(w).lower().startswith('rdkit')] + [simulator_rdkit_wheel(pkg)]
    os.makedirs(site, exist_ok=True)
    wdir = os.path.join(site, '.wheels')
    os.makedirs(wdir, exist_ok=True)
    whl = []
    for w in keep:
        dst = os.path.join(wdir, os.path.basename(w)[:-4] if w.endswith('.ice') else os.path.basename(w))
        shutil.copyfile(w, dst)
        whl.append(dst)
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', '--no-compile',
                        '--disable-pip-version-check', '--upgrade', '--target', site] + whl,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        raise RuntimeError('site preseed pip failed rc %d' % r.returncode)
    shutil.rmtree(wdir, ignore_errors=True)
    with open(os.path.join(site, '.ice_site_ok'), 'w') as f:
        f.write('\n'.join(os.path.basename(w) for w in srcs))


SITE = os.path.join(TMP, 'ice_site')
_claw_preseed_site(ICE_PKG, SITE)
log('runner input: candidates ICE', META['counts']['ice_cands'], '| GL', META['counts']['gl_cands'], '| E1',
    META['counts']['e1_cands'], '| items covered', len(items_cov), '| items all adducts', len(items_all),
    '| ICE-covered molecules', META['counts']['mols_ice_covered'])
tick('inputs', t)

# %%
# the three runners, each in its own subprocess, each with its own try/except; budgets from the global deadline


def quiet_log(x):
    """Runner logs may contain SMILES (featurisation / rejection messages): print status and chunk lines only."""
    if isinstance(x, dict):
        print({k: x.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored',
                                     'seconds', 'pred_per_s', 'device', 'rdkit', 'max_mem_gb')}, flush=True)
        return
    for line in str(x).splitlines():
        if line.startswith('[') and ('status' in line or 'chunk:' in line or 'model loaded' in line) \
                and 'fail' not in line and 'reject' not in line:
            print(line[:240], flush=True)


def budget_for(name, later):
    left = DEADLINE - time.time() - 600 - MIN_LATER * later
    return float(max(60.0, min(CAP[name], left)))


def split_out(out):
    comb, by = {}, {}
    for k, v in (out or {}).items():
        if '|' in k:
            m, a = k.split('|', 1)
            by.setdefault(m, {})[a] = v
        else:
            comb[k] = v
    return comb, by


def runner_meta(path):
    try:
        m = json.load(open(path))
    except Exception as e:
        return dict(meta_missing=repr(e)[:120])
    out = {k: m.get(k) for k in ('status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'n_pred',
                                 'n_pred_fail', 'n_feat_fail', 't_load', 't_pred', 'pred_per_s', 'seconds', 'device',
                                 'rdkit', 'torch', 'max_mem_gb', 'bs_final')}
    out['n_errors'] = len(m.get('errors') or [])
    return out


def run_model(name, fn, fname, meta_path, later):
    t = time.time()
    b = budget_for(name, later)
    try:
        out = fn(b)
        comb, by = split_out(out)
        json.dump(comb, open(os.path.join(WORK, f'{fname}.json'), 'w'))
        json.dump(by, open(os.path.join(WORK, f'{fname}_by_adduct.json'), 'w'))
        n_sc = sum(1 for d in comb.values() for v in d.values() if v is not None)
        META['status'][name] = 'ok'
        META['counts'][f'{name}_mols_scored'] = sum(1 for d in comb.values() if any(v is not None for v in d.values()))
        META['counts'][f'{name}_cands_scored'] = n_sc
    except Exception as e:
        META['status'][name] = f'FAILED: {e!r}'[:300]
        log(name, 'FAILED', repr(e)[:200])
    META['runner'][name] = dict(budget_s=round(b), **runner_meta(meta_path))
    tick(name, t)
    log(name, META['status'][name], '| budget', round(b), 's | took', META['timings'][name], 's',
        '| molecules scored', META['counts'].get(f'{name}_mols_scored'))


def _gl(pkg, b, name, items):
    os.environ['GL_COV_ALL'] = '1'                 # E1 runner: every mapped adduct (its default); ignored by pretrained
    return gl_fuse.run_gl(pkg, items, workdir=os.path.join(TMP, f'{name}_work'), device='cuda', budget_s=b, site=SITE,
                          wheels=os.path.join(ICE_PKG, 'wheels'), extra_args=['--any-rdkit'], log=quiet_log)


def _ice(b):
    return ice_fuse.run_ice(ICE_PKG, items_ice, workdir=os.path.join(TMP, 'ice_work'), device='cuda', budget_s=b,
                            site=SITE, extra_args=['--any-rdkit'], log=quiet_log)


# GLACIER pretrained: the runner covers positive [M+H]+ / [M+Na]+ only (other spectra are not in its input)
run_model('gl', lambda b: _gl(GL_PKG, b, 'gl', items_cov), 'gl', os.path.join(TMP, 'gl_work', 'gl_out.json.meta.json'), later=2)

# %%
# GLACIER-E1 (timsTOF fine-tune, ckpt in enveda-glacier-ft): every adduct its runner maps, negative mode included
run_model('e1', lambda b: _gl(E1_PKG, b, 'e1', items_all), 'gl_e1', os.path.join(TMP, 'e1_work', 'gl_out.json.meta.json'),
          later=1)

# %%
# ICEBERG (production runner, positive [M+H]+ / [M+Na]+) on the 'ice' candidate subset
run_model('ice', _ice, 'ice', os.path.join(TMP, 'ice_work', 'ice_out.json.meta.json'), later=0)

# %%
META['seconds_total'] = round(time.time() - T0, 1)
json.dump(META, open(os.path.join(WORK, 'meta.json'), 'w'), indent=1, default=str)
log('status', META['status'])
log('counts', {k: v for k, v in META['counts'].items() if not isinstance(v, list)})
log('timings', META['timings'], '| total', META['seconds_total'], 's')
