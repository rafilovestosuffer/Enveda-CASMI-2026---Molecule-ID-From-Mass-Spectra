"""expA188 SIM-FP, stages S0 + S1 (D-2026-11-01-05, amended D-2026-11-01-06): select COCONUT pool structures and
simulate their MS/MS spectra with E1 (GLACIER fine-tuned on enveda-180 timsTOF, rafiurrahman01/enveda-glacier-ft).

S0 selection (seed 188):
  eligible = pool src 2 (COCONUT-only), no training spectra (key not in train_structs), not a holdout-fold, NPX,
             frozen-CV novel-holdout or enveda-180 key, monoisotopic mass 150-1000 Da
  shuffled; the first N_DRAW are screened: Tanimoto >= 0.7 (10,226-bit pool fingerprint) to any np- or nplib-fold
  structure -> excluded; then gl_runner.smiles_ok (E1's canonicalisation) in order until N_STRUCT pass.
  Asserted: no selected key is an NPX truth, a holdout-fold key, a frozen-CV novel-holdout key or an enveda-180 key.
S1 simulation: [M+H]+ and [M-H]- for every structure, [M+Na]+ for a 20 % subset (seed 188); CE drawn from the
  enveda-180 (lib 0) ce_mean values of the same adduct, bucketed by gl_runner.ce_bucket (the bucket is stored as
  ce_mean); instrument token 'QTOF' (= gl_runner's token for timsTOF); peaks = gl_runner post() (top 100, max 1), then
  casmi.build.clean_block(0.001, 512, 2.0) exactly as the training cache. Store rows: lib 99 (simulated), instr 0.
  Abort rule: fewer than 90 % of the structures with >= 1 spectrum -> ABORT.txt, no store (not a reading).
Outputs ($OUT_DIR): sim_structs.parquet, sim_meta.parquet, sim_off.npy / sim_mz.npy / sim_it.npy, summary.json.
args / env: --n | SIMFP_N (structures, default 60000), --budget | SIMFP_BUDGET_S (prediction s, default 9000),
  --device | SIMFP_DEVICE (cuda | cpu)
"""
import os, sys, json, time, glob, shutil, types, importlib.util
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import numpy as np, pandas as pd
import torch

T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
OUT = os.environ.get('OUT_DIR', '/kaggle/working/outputs'); os.makedirs(OUT, exist_ok=True)
SEED = 188
_ARGS = dict(zip(sys.argv[1::2], sys.argv[2::2]))     # optional: --n N --device cpu --budget S (smoke runs)
N_STRUCT = int(_ARGS.get('--n', os.environ.get('SIMFP_N', '60000')))
N_DRAW = int(N_STRUCT * 4 // 3) + 100
BUDGET = float(_ARGS.get('--budget', os.environ.get('SIMFP_BUDGET_S', '9000')))
DEV = _ARGS.get('--device', os.environ.get('SIMFP_DEVICE', 'cuda'))
MASS_LO, MASS_HI, TANI, NA_FRAC, MIN_COVER = 150.0, 1000.0, 0.7, 0.2, 0.9
HOLD_FOLDS = ('np', 'nplib', 'syn', 'plusk', 'twin')
ANALOG_FOLDS = ('np', 'nplib')
SIM_LIB, SIM_INSTR = 99, 0
E1_MD5 = 'bbef7782fc3ce042f0416308538ac302'
summary = dict(stage='S0+S1', seed=SEED, n_struct_target=N_STRUCT, device=DEV)


def find_dir(marker):
    hits = sorted(glob.glob('/kaggle/input/**/' + marker, recursive=True), key=len)
    assert hits, f'not found: {marker}'
    return hits[0][:-len(marker)].rstrip('/')


def dump():
    summary['seconds'] = round(time.time() - T0, 1)
    json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)


# ------------------------------------------------------------------------------------------------ inputs ----------
TC = find_dir('casmi/traindata.py'); SC = find_dir('cache/spec_mz.npy') + '/cache'; PL = find_dir('pool_fp.npy')
GL = find_dir('ckpt/glacier.pt')
assert os.path.exists(os.path.join(GL, 'gl_runner.py')), GL
log('training code', TC, '| spec cache', SC, '| pool', PL, '| E1', GL)
shutil.copytree(os.path.join(TC, 'casmi'), '/tmp/tc/casmi', dirs_exist_ok=True)   # numba cache=True needs a writable dir
sys.path.insert(0, '/tmp/tc')
from casmi import chem                                # noqa: E402
from casmi.build import clean_block                   # noqa: E402

import hashlib                                        # noqa: E402
h = hashlib.md5()
with open(os.path.join(GL, 'ckpt', 'glacier.pt'), 'rb') as f:
    for b in iter(lambda: f.read(1 << 22), b''):
        h.update(b)
summary['e1_md5'] = h.hexdigest(); log('E1 checkpoint md5', summary['e1_md5'])
assert summary['e1_md5'] == E1_MD5, summary['e1_md5']

pool = pd.read_parquet(os.path.join(PL, 'pool_meta.parquet'), columns=['key', 'smiles', 'formula', 'mass', 'src'])
st_keys = set(pd.read_parquet(os.path.join(PL, 'train_structs.parquet'), columns=['key']).key.values)
split = pd.read_parquet(os.path.join(SC, 'split.parquet'), columns=['key', 'fold'])
meta = pd.read_parquet(os.path.join(SC, 'spec_meta.parquet'), columns=['sid', 'adduct', 'lib', 'ce_mean'])
st_all = pd.read_parquet(os.path.join(PL, 'train_structs.parquet'), columns=['sid', 'key'])
if 'NPX_KEYS' in globals():                           # Kaggle script kernel: key lists embedded by s01_build.py
    import base64, zlib
    npx = set(NPX_KEYS); novel = set(json.loads(zlib.decompress(base64.b64decode(NOVEL_Z))))
else:
    npx = set(json.load(open(os.path.join(HERE, 'npx_keys.json'))))
    novel = set(json.load(open(os.path.join(HERE, 'novel_keys.json'))))
_s0 = np.unique(meta.sid.values[meta.lib.values == 0]); e180 = set(st_all.key.values[_s0[_s0 >= 0]])
hold = set(split.key.values[split.fold.isin(HOLD_FOLDS)])
summary.update(n_pool=len(pool), n_train_structs=len(st_keys), n_hold_keys=len(hold), n_npx=len(npx),
               npx_in_np_fold=len(npx & set(split.key.values[split.fold == 'np'])), n_e180_keys=len(e180))
log('pool', len(pool), '| train structs', len(st_keys), '| holdout keys', len(hold), '| NPX in np fold',
    summary['npx_in_np_fold'], '/ 250')

# ------------------------------------------------------------------------------------------------ S0 --------------
k = pool.key.values
elig = ((pool.src.values == 2) & ~pool.key.isin(st_keys | hold | novel | npx | e180).values
        & (pool.mass.values >= MASS_LO) & (pool.mass.values <= MASS_HI))
summary['n_eligible'] = int(elig.sum()); log('eligible', summary['n_eligible'])
rng = np.random.default_rng(SEED)
draw = rng.permutation(np.flatnonzero(elig))[:N_DRAW]

fp = np.load(os.path.join(PL, 'pool_fp.npy'), mmap_mode='r')
k2p = dict(zip(k, np.arange(len(k))))
ana_keys = set(split.key.values[split.fold.isin(ANALOG_FOLDS)]) | npx
ana_pids = np.array(sorted(k2p[x] for x in ana_keys if x in k2p), np.int64)
summary.update(n_analog_ref=len(ana_keys), n_analog_ref_in_pool=len(ana_pids))
log('analog reference structures', len(ana_keys), 'in pool', len(ana_pids))
tdev = 'cuda' if (DEV == 'cuda' and torch.cuda.is_available()) else 'cpu'
torch.backends.cuda.matmul.allow_tf32 = False
SH = torch.arange(7, -1, -1, dtype=torch.uint8, device=tdev)


def unpack(rows):
    x = torch.from_numpy(np.ascontiguousarray(rows)).to(tdev)
    return ((x.unsqueeze(-1) >> SH) & 1).reshape(len(rows), -1).float()


E = unpack(fp[ana_pids]); pe = E.sum(1)
max_t = np.zeros(len(draw), np.float32)
for c0 in range(0, len(draw), 8000):
    C = unpack(fp[np.sort(draw[c0:c0 + 8000])]); pc = C.sum(1)
    order = np.argsort(draw[c0:c0 + 8000], kind='stable')
    best = torch.zeros(len(C), device=tdev)
    for e0 in range(0, len(E), 4000):
        inter = C @ E[e0:e0 + 4000].T
        t = inter / (pc[:, None] + pe[None, e0:e0 + 4000] - inter).clamp_min(1.0)
        best = torch.maximum(best, t.max(1).values)
    mt = np.empty(len(C), np.float32); mt[order] = best.cpu().numpy()
    max_t[c0:c0 + 8000] = mt
del E, C
keep = draw[max_t < TANI]
summary.update(n_drawn=len(draw), n_analog_excluded=int((max_t >= TANI).sum()),
               max_t_quantiles=[float(x) for x in np.quantile(max_t, [0.5, 0.9, 0.99])])
log('drawn', len(draw), '| analogs excluded', summary['n_analog_excluded'], '| max-Tanimoto q50/90/99',
    summary['max_t_quantiles'])

# E1 environment (RDKit 2025.03 from the casmi26-iceberg wheels, ms_pred shim), as gl_runner.main sets it up
spec = importlib.util.spec_from_file_location('gl_runner', os.path.join(GL, 'gl_runner.py'))
gl = importlib.util.module_from_spec(spec); sys.modules['gl_runner'] = gl; spec.loader.exec_module(gl)
assert gl.COV_ALL and all(a in gl.ADDUCT_MAP for a in ('[M+H]+', '[M-H]-', '[M+Na]+'))
glog = gl.Log()
# wheel set = casmi26-iceberg's; on a non-3.12 Python its cp312 RDKit 2025.3.6 wheel is replaced by the same release's
# wheel for this Python (dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets/rdkit-wheels), as the public
# pipeline's ICE / GLACIER runner does in our scoring kernels (child-084 log: 'substituted ... cp312 -> ... cp313')
WH = '/tmp/e1_wheels'; os.makedirs(WH, exist_ok=True)
src_wh = gl.find_wheels(GL); assert src_wh, 'casmi26-iceberg wheels not found'
tag = f'cp{sys.version_info[0]}{sys.version_info[1]}'
subst = []
for w in sorted(glob.glob(os.path.join(src_wh, '*.whl.ice')) + glob.glob(os.path.join(src_wh, '*.whl'))):
    b_ = os.path.basename(w)
    if b_.startswith('rdkit-') and f'-{tag}-' not in b_:
        rep = glob.glob(f'/kaggle/input/**/rdkit-wheels/rdkit-2025.3.6-{tag}-{tag}-*.whl', recursive=True)
        assert rep, f'no rdkit 2025.3.6 wheel for {tag}'
        shutil.copyfile(rep[0], os.path.join(WH, os.path.basename(rep[0]))); subst.append([b_, os.path.basename(rep[0])])
    else:
        shutil.copyfile(w, os.path.join(WH, b_))
summary['python'] = sys.version.split()[0]; summary['wheel_subst'] = subst
log('python', summary['python'], '| wheel substitutions', subst)
summary['rdkit'] = gl.setup_env(types.SimpleNamespace(pkg=GL, site='/tmp/ice_site', wheels=WH, any_rdkit=False), glog)
log('E1 environment rdkit', summary['rdkit'])
sel, n_bad = [], 0
smi = pool.smiles.values
for p in keep:
    ok, why = gl.smiles_ok(smi[p])
    if ok:
        sel.append(p)
        if len(sel) == N_STRUCT:
            break
    else:
        n_bad += 1
sel = np.array(sel, np.int64)
summary.update(n_smiles_rejected=n_bad, n_selected=len(sel))
log('selected', len(sel), '| E1-rejected SMILES', n_bad)
assert len(sel) == N_STRUCT, (len(sel), N_STRUCT)
sk = set(k[sel])
for name, s in (('npx', npx), ('holdout', hold), ('novel', novel), ('enveda180', e180), ('train', st_keys)):
    assert not (sk & s), (name, len(sk & s))
summary['exclusions_asserted'] = ['npx', 'holdout', 'novel', 'enveda180', 'train']

# ------------------------------------------------------------------------------------------------ S1 --------------
rng = np.random.default_rng(SEED + 1)
na = rng.random(len(sel)) < NA_FRAC
ce_pool = {}
for a in ('[M+H]+', '[M-H]-', '[M+Na]+'):
    v = meta.ce_mean.values[(meta.lib.values == 0) & (meta.adduct.values == a)]
    v = v[np.isfinite(v)]
    assert len(v) >= 100, (a, len(v))
    ce_pool[a] = v
summary['ce_source_n'] = {a: int(len(v)) for a, v in ce_pool.items()}
summary['ce_source_q'] = {a: [float(x) for x in np.quantile(v, [0.1, 0.5, 0.9])] for a, v in ce_pool.items()}
log('enveda-180 CE per adduct', summary['ce_source_n'], summary['ce_source_q'])
plan = []                                              # (struct index, adduct, ce bucket)
for j in range(len(sel)):
    for a in ('[M+H]+', '[M-H]-') + (('[M+Na]+',) if na[j] else ()):
        plan.append((j, a, gl.ce_bucket(float(rng.choice(ce_pool[a])))))
summary['n_jobs'] = len(plan)
summary['n_jobs_per_adduct'] = {a: sum(1 for x in plan if x[1] == a) for a in ('[M+H]+', '[M-H]-', '[M+Na]+')}
log('jobs', len(plan), summary['n_jobs_per_adduct'])
dump()

torch.use_deterministic_algorithms(True, warn_only=True); torch.backends.cudnn.benchmark = False
model = gl.load_model(GL, tdev, glog)
pred = gl.Predictor(model, tdev, 32, glog)
deadline = time.time() + BUDGET
CH = 6000
finished = True
t1 = time.time()
for c0 in range(0, len(plan), CH):
    jobs = {(smi[sel[j]], gl.ADDUCT_MAP[a], 'QTOF', ce) for j, a, ce in plan[c0:c0 + CH]}
    if not pred.predict(jobs, deadline):
        finished = False; log('budget reached at job', c0); break
    log(f'predicted {min(c0 + CH, len(plan))}/{len(plan)} jobs | fails {pred.n_fail} | '
        f'{pred.n_pred / max(time.time() - t1, 1e-9):.1f} pred/s')
summary.update(finished=finished, n_pred=pred.n_pred, n_pred_fail=pred.n_fail, n_feat_fail=pred.n_feat_fail,
               t_pred=round(time.time() - t1, 1))
if tdev == 'cuda':
    summary['max_mem_gb'] = round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)

rows, mzs, its, offs = [], [], [], [0]
for j, a, ce in plan:
    v = pred.cache.get((smi[sel[j]], gl.ADDUCT_MAP[a], 'QTOF', ce))
    if v is None or len(v[0]) == 0:
        continue
    p = sel[j]
    prec = float(chem.precursor_mz_from_mass(float(pool.mass.values[p]), a))
    mzs.append(v[0]); its.append(v[1]); offs.append(offs[-1] + len(v[0]))
    rows.append(dict(key=k[p], adduct=a, adduct_ix=chem.adduct_index(a), mode=1 if a.endswith('+') else -1,
                     precursor_mz=prec, ce_mean=float(ce), ce_min=float(ce), ce_max=float(ce), ce_n=1))
m = pd.DataFrame(rows)
o2, m2, i2 = clean_block(np.asarray(offs, np.int64), np.concatenate(mzs).astype(np.float64),
                         np.concatenate(its).astype(np.float64), m.precursor_mz.values.astype(np.float64),
                         0.001, 512, 2.0)
m['n_clean'] = np.diff(o2).astype(np.int32)
keep_spec = m.n_clean.values > 0
covered = len(set(m.key.values[keep_spec]))
summary.update(n_spectra_predicted=len(m), n_spectra_empty_after_clean=int((~keep_spec).sum()),
               n_struct_covered=covered, cover=round(covered / len(sel), 4))
log('spectra', len(m), '| empty after cleaning', summary['n_spectra_empty_after_clean'], '| structures covered',
    covered, f'({summary["cover"]:.3f})')
if covered < MIN_COVER * len(sel):
    summary['status'] = 'ABORT'; dump()
    open(os.path.join(OUT, 'ABORT.txt'), 'w').write(f'cover {covered}/{len(sel)} < {MIN_COVER}\n')
    log('ABORT (coverage rule)'); sys.exit(0)

idx = np.flatnonzero(keep_spec)
lo, hi = o2[idx], o2[idx + 1]
off = np.concatenate([[0], np.cumsum(hi - lo)]).astype(np.int64)
pk = np.concatenate([np.arange(a, b) for a, b in zip(lo, hi)])
m = m.iloc[idx].reset_index(drop=True)
m['lib'] = np.int8(SIM_LIB); m['instr'] = np.int8(SIM_INSTR)
m['adduct_ix'] = m.adduct_ix.astype(np.int16); m['mode'] = m['mode'].astype(np.int8)
assert off[-1] == len(pk) and (np.diff(off) == m.n_clean.values).all()
np.save(os.path.join(OUT, 'sim_off.npy'), off)
np.save(os.path.join(OUT, 'sim_mz.npy'), m2[pk].astype(np.float32))
np.save(os.path.join(OUT, 'sim_it.npy'), i2[pk].astype(np.float32))
m.to_parquet(os.path.join(OUT, 'sim_meta.parquet'), index=False)
ss = pool.iloc[sel][['key', 'smiles', 'formula', 'mass']].reset_index(drop=True)
ss['pid'] = sel; ss['na'] = na
ss.to_parquet(os.path.join(OUT, 'sim_structs.parquet'), index=False)
summary.update(status='OK', n_spectra=len(m), n_peaks=int(off[-1]),
               peaks_per_spectrum=round(float(np.diff(off).mean()), 1),
               spectra_per_mode={'pos': int((m['mode'] > 0).sum()), 'neg': int((m['mode'] < 0).sum())})
dump()
log('S0+S1 done', json.dumps({x: summary[x] for x in ('n_spectra', 'n_peaks', 'cover', 'n_pred_fail')}))
