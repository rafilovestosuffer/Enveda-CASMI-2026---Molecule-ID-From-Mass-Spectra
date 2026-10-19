"""D-2026-10-20-01: a fingerprint model's f.z as an extra term in engine 1's base-list re-rank, replayed on
ahmedberatozer's sim1x out-of-fold engine-1 lists (ahmedberatozer/casmi26-sim1x-oof: folds np / nplib = NP structures
held out of FPNet A / B, fe_D and D2; regimes c1 / c2 / c3 as the organizer's novelty classes).

Production base list (c053-c027 cell "all molecules -> base lists"): top ranker list, then
    f = z(ranker score) + 0.15 * pop      (pool structures only; generated candidates keep their slots).
Variant X, lam:   f = z(ranker score) + 0.15 * pop + lam * z_pool(FP . z_X)
with z_X the molecule logits of model X from the PubChem channel's recipe (probe_core2.molecule_logits: 0.5 * (mean
per-spectrum + mean per-mode merged logits)) on the query's own spectra (sim1x qidx = train rows, spectrum cache), FP the
candidate's 10,226-bit pool fingerprint (pool_fp.npy), z_pool a z-score over the list's pool candidates. X = D2 (primary,
lam 0.5), D2 lam 0.25 / 1.0, fe_D and A+B (controls). Generated candidates (and every c3 truth) keep their slots, so c3 is
unchanged by construction. Output: per-query reciprocal ranks (no identifiers beyond sim1x's own ug) + summary json.
usage: python dfp_sim1x_eval.py --cfg cfg.json  (keys: tc, sc, pool, sim1x, v3mod, fed, d2, lsid, lpmid, out_dir, fourier)
"""
import os, sys, json, time, math, glob, argparse, importlib.util
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); A = ap.parse_args()
C = json.load(open(A.cfg))
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)
sys.path.insert(0, C['tc'])
from casmi import chem, fpnet                      # noqa: E402
from casmi.spectra import merge_spectra             # noqa: E402
import torch                                        # noqa: E402
os.makedirs(C['out_dir'], exist_ok=True)

sp = importlib.util.spec_from_file_location('dreams_model', os.path.join(C['tc'], 'dreams_ft', 'dreams_model.py'))
dm = importlib.util.module_from_spec(sp); sys.modules['dreams_model'] = dm; sp.loader.exec_module(dm)
def _ff(self, x):
    with torch.autocast(device_type=x.device.type, enabled=False):
        t = dm._hi(x) * self.b; r = t - torch.round(t); a = (2 * math.pi) * r
        return torch.cat((torch.cos(a), torch.sin(a)), dim=-1)
if C.get('fourier', 'original') == 'exact':
    dm.FourierFeatures.forward = _ff
_orig = fpnet.load_model
def _load(path, device='cpu'):
    ck = torch.load(path, map_location='cpu', weights_only=False)
    if isinstance(ck, dict) and ck.get('arch') == 'dreams_fp':
        bc = dict(ck['bcfg']); bc['ssl_heads'] = False
        m = dm.DreamsFP(dm.FPCfg(**ck['fcfg']), dm.BackboneCfg(**bc))
        m.load_state_dict(ck['model']); return m.to(device).eval()
    return _orig(path, device)
fpnet.load_model = _load
torch.set_num_threads(os.cpu_count() or 4)
BANKS = {'AB': fpnet.ModelBank(sorted(glob.glob(os.path.join(C['v3mod'], 'fpnet_*.pt'))), device='cpu'),
         'feD': fpnet.ModelBank([C['fed']], device='cpu'), 'D2': fpnet.ModelBank([C['d2']], device='cpu')}
log('models', {k: [type(m).__name__ for m in b.models] for k, b in BANKS.items()})


def molecule_logits(bank, spectra):                # = the PubChem channel's probe_core2.molecule_logits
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
        adducts = [s['adduct'] for s in grp]; ad = max(adducts, key=adducts.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    zs, _ = bank.logits_el(items_s); zm, _ = bank.logits_el(items_m)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


# ---- queries, spectra, logits (one set per distinct spectrum tuple; regimes share spectra) ----
Q = pd.read_parquet(C['sim1x'])
if C.get('limit'):
    Q = Q.groupby(['fold', 'regime'], group_keys=False).head(int(C['limit'])).reset_index(drop=True)
meta = pd.read_parquet(os.path.join(C['sc'], 'spec_meta.parquet'), columns=['sid', 'lib', 'mode', 'precursor_mz', 'adduct', 'ce_mean', 'ce_n'])
off = np.load(os.path.join(C['sc'], 'spec_off.npy')); smz = np.load(os.path.join(C['sc'], 'spec_mz.npy'), mmap_mode='r')
sit = np.load(os.path.join(C['sc'], 'spec_it.npy'), mmap_mode='r')
Q['qkey'] = Q.qidx.map(lambda a: tuple(sorted(int(x) for x in a)))
uq = sorted(set(Q.qkey))
log('queries', len(Q), 'distinct spectrum sets', len(uq), Q.groupby(['fold', 'regime']).size().to_dict())
Z = {k: np.zeros((len(uq), BANKS['AB'].nbits), np.float32) for k in BANKS}
for j, qk in enumerate(uq):
    spectra = []
    for i in qk[:16]:
        r = meta.iloc[i]
        spectra.append(dict(mz=np.asarray(smz[off[i]:off[i + 1]], np.float64), it=np.asarray(sit[off[i]:off[i + 1]], np.float64),
                            mode=int(r['mode']), adduct=r['adduct'], prec=float(r['precursor_mz']), ce=float(r['ce_mean']),
                            ce_n=max(1, int(r['ce_n']))))
    for k, b in BANKS.items():
        Z[k][j] = molecule_logits(b, spectra)
    if (j + 1) % 250 == 0 or j == len(uq) - 1:
        log(f'logits {j + 1}/{len(uq)}')
qrow = {qk: j for j, qk in enumerate(uq)}

# ---- candidates: pool fingerprints + popularity ----
pm = pd.read_parquet(os.path.join(C['pool'], 'pool_meta.parquet'), columns=['key', 'pid'])
k2pid = dict(zip(pm.key.values, pm.pid.values.astype(np.int64)))
PFP = np.load(os.path.join(C['pool'], 'pool_fp.npy'), mmap_mode='r')
POP = np.load(C['lsid']).astype(np.float64) + np.load(C['lpmid']).astype(np.float64)
assert len(POP) == len(pm) == len(PFP), (len(POP), len(pm), len(PFP))
st = pd.read_parquet(os.path.join(C['pool'], 'train_structs.parquet'), columns=['sid', 'key']).sort_values('sid')
skey = st.key.values.astype(str)
NB = BANKS['AB'].nbits
VARIANTS = [('base', None, 0.0), ('D2_0.5', 'D2', 0.5), ('D2_0.25', 'D2', 0.25), ('D2_1.0', 'D2', 1.0),
            ('feD_0.5', 'feD', 0.5), ('AB_0.5', 'AB', 0.5)]
rows = []
for r in Q.itertuples(index=False):
    keys = [str(k) for k in r.keys50]; sc = np.asarray(r.scores50, np.float64)
    tk = skey[int(r.sid)]
    pid = np.array([k2pid.get(k, -1) for k in keys], np.int64)
    if r.regime == 'c3':
        pid[[i for i, k in enumerate(keys) if k == tk]] = -1      # the c3 truth left the pool: a generated candidate
    isg = pid < 0
    z = (sc - sc.mean()) / (sc.std() + 1e-9) if len(sc) > 1 else np.zeros_like(sc)
    f0 = z + 0.15 * np.where(isg, 0.0, POP[np.maximum(pid, 0)])
    pool_i = np.where(~isg)[0]
    fz = {}
    if len(pool_i):
        FPw = np.unpackbits(np.asarray(PFP[pid[pool_i]]), axis=1)[:, :NB].astype(np.float32)
        for k in BANKS:
            v = FPw @ Z[k][qrow[r.qkey]]
            fz[k] = (v - v.mean()) / (v.std() + 1e-9) if len(v) > 1 else np.zeros_like(v)
    out = dict(ug=int(r.ug), fold=r.fold, regime=r.regime, sid=int(r.sid), truth_rank0=int(r.truth_rank))
    for name, X, lam in VARIANTS:
        f = f0.copy()
        if X is not None and len(pool_i):
            f[pool_i] = f[pool_i] + lam * fz[X]
        o = np.empty(len(keys), np.int64); o[isg] = np.where(isg)[0]
        if len(pool_i):
            o[~isg] = pool_i[np.argsort(-f[pool_i], kind='stable')]
        lst = [keys[i] for i in o]
        rk = lst.index(tk) + 1 if tk in lst else 0
        out[f'rr_{name}'] = 1.0 / rk if 0 < rk <= 25 else 0.0
        out[f'rank_{name}'] = rk
    rr_sim = 1.0 / r.truth_rank if 0 < r.truth_rank <= 25 else 0.0
    out['rr_sim1x'] = rr_sim
    rows.append(out)
R = pd.DataFrame(rows)
R.to_parquet(os.path.join(C['out_dir'], 'sim1x_rerank.parquet'), index=False)


def boot(d, n=4000, seed=7):
    rng = np.random.default_rng(seed); m = len(d)
    if m == 0:
        return [0.0, 0.0]
    b = d[rng.integers(0, m, (n, m))].mean(1)
    return [float(np.quantile(b, 0.05)), float(np.quantile(b, 0.95))]


summ = {}
for (fo, rg), g in R.groupby(['fold', 'regime']):
    s = dict(n=len(g), mrr_sim1x=round(float(g.rr_sim1x.mean()), 4), mrr_base=round(float(g.rr_base.mean()), 4))
    for name, _, _ in VARIANTS[1:]:
        d = (g[f'rr_{name}'] - g.rr_base).values
        s[name] = dict(mrr=round(float(g[f'rr_{name}'].mean()), 4), delta=round(float(d.mean()), 4),
                       ci90=[round(x, 4) for x in boot(d)], wins=int((d > 0).sum()), losses=int((d < 0).sum()))
    summ[f'{fo}_{rg}'] = s
pr = summ.get('nplib_c2', {}).get('D2_0.5', {})
rule = dict(primary='nplib_c2 D2_0.5 CI90 low > 0', primary_ci=pr.get('ci90'),
            guards=dict(nplib_c1=summ.get('nplib_c1', {}).get('D2_0.5', {}).get('delta'),
                        np_c1=summ.get('np_c1', {}).get('D2_0.5', {}).get('delta'),
                        np_c2=summ.get('np_c2', {}).get('D2_0.5', {}).get('delta')))
ok = bool(pr and pr['ci90'][0] > 0 and rule['guards']['nplib_c1'] >= -0.002 and rule['guards']['np_c1'] >= -0.005
          and rule['guards']['np_c2'] >= -0.005)
rule['PASS'] = ok
check = float((R.rr_base - R.rr_sim1x).abs().mean())
out = dict(summary=summ, rule=rule, base_vs_sim1x_mean_abs_rr_diff=round(check, 4), seconds=round(time.time() - T0))
json.dump(out, open(os.path.join(C['out_dir'], 'sim1x_rerank.json'), 'w'), indent=1)
log('SUMMARY', json.dumps(out))
log('[dfp] ALL_DONE')
