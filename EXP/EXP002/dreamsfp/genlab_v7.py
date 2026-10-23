"""Class-3 ranker lab v7 (D-2026-10-23-07, part 2) = genlab_v5 with a SECOND extra model C['x2'] ranked on the same
candidates in the same run (r1i key = r2d, x2 = r3h, the hard-negative recipe); new columns rank_x2; outputs v7lab_*.
Original v5 docstring:
expA143 class-3 ranker lab v5 (D-2026-10-22-05) = genlab_v4 with the extra model = our r2b (no instrument conditioning; the C['r1i'] key holds its path; columns keep the r1i names). Original v4 docstring:
expA141 class-3 ranker lab v4 (D-2026-10-21-02) = genlab_v3.py (expA135, D-2026-10-20-13) plus two rankers: our DreamsFP-v2 r1i
alone and the D2 + r1i logit mean (r1i run as timsTOF, family 0, exactly as child-054 runs it; exact-phase Fourier on
its own copy of the training-code dreams_model module, so D2 keeps the original features). Generation unchanged.
expA135 docstring:
, built on the expA131 SWAP lab (D-2026-10-20-07): a mass-constrained substituent-replacement generator on sim1x class 3.

Same queries, protocol and engine as expA129 (genlab_sim1x.py, whose setup is reused verbatim): sim1x c3 (truth removed
from the pool, its spectra hidden from the analog channel), nplib 400-sample (seed 2026) + np 250.
Reference = generator config D (Engine.generate). SWAP: for each of D's parents P (spectral analogs, sim >= 0.15, top 30)
and each single cut of P (rdMMPA maxCuts=1; the smaller side S, <= 30 heavy atoms, is replaced), every library
substituent S' != S (swaplib.parquet: smaller sides of all pool structures) whose capped mass puts the product within
max(0.004 Da, 10 ppm) of the target; substituents whose only sources are the truth's key are dropped (no leak); <= 40
substituents per cut, <= 200 products per parent, <= 1,500 per query; products ranked by D2 f.z, then the top 200 are
standardised / keyed (chem.standardize_smiles, chem.score_key), pool-window and D keys excluded, mass re-checked, top
100 kept. Recorded per query (no SMILES): truth in D, in SWAP top 100, in the union; counts; D2 f.z rank of the truth
among D U SWAP.
Added (expA135): ISO products (casmi.derive at delta = target - mass(P) ~ 0 and same-mass substituent swaps on the
top-5 pool candidates of engine 1's own sim1x list, truth excluded), and the truth's rank among D U SWAP U ISO under
three scores: D2 f.z, FPNet A+B f.z, and (2 A+B + D2) / 3 logits (child-054's zE).
usage: python genlab_v3.py --cfg cfg.json  (keys as genlab_swap.py + v3mod)
"""
import os, sys, json, time, glob, argparse, subprocess
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); A = ap.parse_args()
C = json.load(open(A.cfg))
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)
try:
    import rdkit
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
except (ImportError, AssertionError):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3'], check=True)
import rdkit                                        # noqa: E402
log('rdkit', rdkit.__version__)
VC = C['v4code']
if os.path.basename(VC.rstrip('/')) == 'casmi':      # resolved to the package dir: its parent goes on sys.path
    VC = os.path.dirname(VC.rstrip('/'))
sys.path.insert(0, VC)
log('v4 code', VC)
W = '/tmp/genlab_work'; os.makedirs(W, exist_ok=True)
for d, names in ((C['sc'], ['spec_mz.npy', 'spec_it.npy', 'spec_off.npy', 'spec_meta.parquet']),
                 (C['pool'], ['pool_meta.parquet', 'pool_fp.npy', 'pool_frag_off.npy', 'pool_frag_mass.npy', 'fp_bits.npy',
                              'train_structs.parquet', 'train_fp_sel.npy'])):
    for n in names:
        if not os.path.exists(f'{W}/{n}'):
            os.symlink(os.path.join(d, n), f'{W}/{n}')
import torch                                        # noqa: E402
from casmi.library import Library                   # noqa: E402
from casmi.pool import Pool                         # noqa: E402
from casmi.engine import Engine, EngineCfg          # noqa: E402
from casmi import fpnet, chem, derive               # noqa: E402
from casmi import frag as fragmod                   # noqa: E402
from casmi.spectra import merge_spectra             # noqa: E402
import casmi.dreams_model as dm                     # noqa: E402
dm.patch_fpnet_load_model()
torch.set_num_threads(os.cpu_count() or 4)
L = Library(W); P = Pool(W)
tfp = np.load(f'{W}/train_fp_sel.npy')
E = Engine(L, P, tfp, EngineCfg(generate=True), None)
bank = fpnet.ModelBank([C['d2']], device='cpu')
bank_ab = fpnet.ModelBank(sorted(glob.glob(os.path.join(C['v3mod'], 'fpnet_*.pt'))), device='cpu')
log('engine ready; D2 bank', [type(m).__name__ for m in bank.models])
# expA141: r1i from the training-code module (separate module object -> the exact-phase patch does not touch D2)
import importlib.util, math as _m
_sp = importlib.util.spec_from_file_location('dreams_model_tc', os.path.join(C['tc'], 'dreams_ft', 'dreams_model.py'))
tdm = importlib.util.module_from_spec(_sp); sys.modules['dreams_model_tc'] = tdm; _sp.loader.exec_module(tdm)
def _ffx(self, x):
    with torch.autocast(device_type=x.device.type, enabled=False):
        t = tdm._hi(x) * self.b; r = t - torch.round(t); a = (2 * _m.pi) * r
        return torch.cat((torch.cos(a), torch.sin(a)), dim=-1)
tdm.FourierFeatures.forward = _ffx
class DFPI(tdm.DreamsFP):
    def __init__(self, fcfg, bcfg):
        super().__init__(fcfg, bcfg); self.instr_emb = torch.nn.Embedding(6, self.backbone.d_model)
    def forward_spec(self, spec, ad, ce, ce_known, merged, mode, return_emb=False):
        cond, tok = self.condition(ad, ce, ce_known, merged, mode)
        cond = cond + self.instr_emb.weight[0].to(cond.dtype)
        x = self.backbone(spec, prec_add=cond, tok_add=tok)
        real = spec[..., 0] != 0; real = torch.cat([torch.zeros_like(real[:, :1]), real[:, 1:]], 1)
        mm = real.unsqueeze(-1).to(x.dtype)
        emb = torch.cat([x[:, 0], (x * mm).sum(1) / mm.sum(1).clamp(min=1.0)], -1)
        return self.head(emb), self.elem_head(emb)
_prev_load = fpnet.load_model
def _load_r(path, device='cpu'):
    ck = torch.load(path, map_location='cpu', weights_only=False)
    if isinstance(ck, dict) and ck.get('arch') in ('dreams_fp', 'dreams_fp_instr'):
        assert ck.get('fourier') == 'exact_phase', ck.get('fourier')
        bc = dict(ck['bcfg']); bc['ssl_heads'] = False
        cls = DFPI if ck['arch'] == 'dreams_fp_instr' else tdm.DreamsFP
        mdl = cls(tdm.FPCfg(**ck['fcfg']), tdm.BackboneCfg(**bc)); mdl.load_state_dict(ck['model'])
        return mdl.to(device).eval()
    del ck
    return _prev_load(path, device)
fpnet.load_model = _load_r
bank_r = fpnet.ModelBank([C['r1i']], device='cpu')
log('r1i bank', C['r1i'], [type(m).__name__ for m in bank_r.models])
bank_x2 = fpnet.ModelBank([C['x2']], device='cpu')
log('x2 bank', C['x2'], [type(m).__name__ for m in bank_x2.models])
CFG0 = dict(gen_n_analog=E.cfg.gen_n_analog, gen_min_sim=E.cfg.gen_min_sim, gen_max_per_parent=E.cfg.gen_max_per_parent,
            gen_max_total=E.cfg.gen_max_total)
CONFIGS = {'D': (dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600), 0, 0)}
_UNUSED = {
           'A+F6': (dict(), 6, 150), 'D+F12': (dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600), 12, 300),
           'D+F30': (dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600), 30, 600)}
FCM = np.asarray(sorted(m for c, m in derive._combos(2)))
SM = np.asarray(L.struct_mass, np.float64)
pm = pd.read_parquet(f'{W}/pool_meta.parquet', columns=['key', 'pid'])
k2pid = dict(zip(pm.key.values, pm.pid.values.astype(np.int64)))


def items(spectra):
    its = []
    for s in spectra:
        pmz, pit = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        its.append(dict(mz=pmz, it=pit, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                        ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                        n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    itm = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pmz, pit = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pmz, it=pit, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    return its, itm


def mol_z(spectra, b=None):
    b = bank if b is None else b
    its, itm = items(spectra)
    zs, _ = b.logits_el(its); zm, _ = b.logits_el(itm)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


def fp_parents(z, target, k, exclude_sid):
    if k <= 0:
        return []
    gap = target - SM
    cand = np.where((np.abs(gap) > 0.004) & (np.abs(gap) <= 450))[0]
    j = np.clip(np.searchsorted(FCM, gap[cand]), 1, len(FCM) - 1)
    near = np.minimum(np.abs(FCM[j] - gap[cand]), np.abs(FCM[j - 1] - gap[cand]))
    cand = cand[near <= max(E.cfg.gen_tol_da, target * E.cfg.ppm_win * 1e-6)]
    cand = cand[cand != exclude_sid]
    if not len(cand):
        return []
    fz = np.zeros(len(cand), np.float32)
    for s in range(0, len(cand), 20000):
        c = cand[s:s + 20000]
        fz[s:s + len(c)] = np.unpackbits(E.train_fp[c], axis=1)[:, :P.nbits].astype(np.float32) @ z
    return [int(cand[i]) for i in np.argsort(-fz, kind='stable')[:3 * k]]


def gen_from(parent_sids, sims, target, seen, cap):
    """Engine.generate's per-parent / per-product path for an explicit parent list (verbatim filters)."""
    cfg = E.cfg; out = []
    tol = max(cfg.gen_tol_da, target * cfg.ppm_win * 1e-6)
    for sid, sim in zip(parent_sids, sims):
        psmi = L.struct_smiles[sid]
        delta = target - float(L.struct_mass[sid])
        try:
            prods = derive.derive(psmi, delta, tol=tol, max_steps=2, max_per_analog=cfg.gen_max_per_parent)
        except Exception:
            prods = []
        for s in prods:
            std = chem.standardize_smiles(s)
            if std is None:
                continue
            k = chem.score_key(std)
            if k is None or k in seen:
                continue
            p = chem.mol_props(std)
            if p is None or abs(p[1] - target) > tol:
                continue
            fp = chem.raw_fingerprint(std)
            if fp is None:
                continue
            seen.add(k)
            out.append(dict(key=k, fp=fp[P.bits].astype(np.float32), parent=int(sid)))
            if len(out) >= cap:
                return out
    return out


from rdkit import Chem as _Ch, RDLogger as _RL
from rdkit.Chem import rdMMPA as _MMPA
from rdkit.Chem.Descriptors import ExactMolWt as _EMW
_RL.DisableLog('rdApp.*')
SL = pd.read_parquet(C['swaplib'])
LIBS = SL['sub'].values; LIBM = SL['mass'].values.astype(np.float64); LIBN = SL['n_src'].values
LIBK = SL['src_keys'].values
assert np.all(np.diff(LIBM) >= 0)
MH = 1.00782503207
log('swaplib', len(SL))
_CM = {}


def capped_mass(frag):
    v = _CM.get(frag)
    if v is None:
        m = _Ch.MolFromSmiles(frag.replace('[*:1]', '[H]'))
        v = _EMW(m) if m is not None else np.nan
        _CM[frag] = v
    return v


def heavy_of(smi):
    s = smi.replace('Cl', 'X').replace('Br', 'Y')
    return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')


def swap_products(parent_sids, target, tk, z, seen):
    tol = max(0.004, target * 10e-6)
    prods = {}
    for sid in parent_sids:
        pm = _Ch.MolFromSmiles(L.struct_smiles[sid])
        if pm is None:
            continue
        try:
            frs = _MMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        n_p = 0
        for core, chains in frs:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            a, b = parts
            big, small = (a, b) if heavy_of(a) >= heavy_of(b) else (b, a)
            if heavy_of(small) > 30:
                continue
            mb = capped_mass(big)
            if not np.isfinite(mb):
                continue
            need = target - mb + 2 * MH
            lo = np.searchsorted(LIBM, need - tol, 'left'); hi = np.searchsorted(LIBM, need + tol, 'right')
            used = 0
            bm = None
            for j in range(lo, hi):
                s2 = LIBS[j]
                if s2 == small:
                    continue
                ks = LIBK[j]
                if LIBN[j] <= len(ks) and all(k == tk for k in ks):
                    continue                      # only the truth carries this substituent: unavailable for a novel molecule
                if bm is None:
                    bm = _Ch.MolFromSmiles(big)
                    if bm is None:
                        break
                sm = _Ch.MolFromSmiles(s2)
                if sm is None:
                    continue
                try:
                    pz = _Ch.molzip(bm, sm)
                    _Ch.SanitizeMol(pz)
                    ps = _Ch.MolToSmiles(pz)
                except Exception:
                    continue
                if ps in prods:
                    continue
                prods[ps] = sid; used += 1; n_p += 1
                if used >= 40 or n_p >= 200:
                    break
            if n_p >= 200:
                break
        if len(prods) >= 1500:
            break
    if not prods:
        return [], []
    ps = list(prods)
    fps, ok = [], []
    for s in ps:
        f = chem.raw_fingerprint(s)
        if f is None:
            continue
        fps.append(f[P.bits].astype(np.float32)); ok.append(s)
    if not ok:
        return [], []
    fz = np.stack(fps) @ z
    out_k, out_f = [], []
    for i in np.argsort(-fz, kind='stable')[:200]:
        std = chem.standardize_smiles(ok[i])
        if std is None:
            continue
        k = chem.score_key(std)
        if k is None or k in seen:
            continue
        p = chem.mol_props(std)
        if p is None or abs(p[1] - target) > tol:
            continue
        seen.add(k); out_k.append(k); out_f.append(fps[i])
        if len(out_k) >= 100:
            break
    return out_k, out_f


PK2I = {k: i for i, k in enumerate(P.key)}


def iso_products(parent_smiles, target, tk, z, seen):
    tol = max(0.004, target * 10e-6)
    prods = {}
    for psmi in parent_smiles:
        pp = chem.mol_props(psmi)
        if pp is None:
            continue
        try:
            for x in derive.derive(psmi, target - float(pp[1]), tol=tol, max_steps=2, max_per_analog=300):
                prods.setdefault(x, 1)
        except Exception:
            pass
        pm = _Ch.MolFromSmiles(psmi)
        if pm is None:
            continue
        try:
            frs = _MMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        n_p = 0
        for core, chains in frs:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            a, b = parts
            big, small = (a, b) if heavy_of(a) >= heavy_of(b) else (b, a)
            if heavy_of(small) > 30:
                continue
            mb = capped_mass(big)
            if not np.isfinite(mb):
                continue
            need = target - mb + 2 * MH
            lo = np.searchsorted(LIBM, need - tol, 'left'); hi = np.searchsorted(LIBM, need + tol, 'right')
            used, bm = 0, None
            for j in range(lo, hi):
                s2 = LIBS[j]
                if s2 == small:
                    continue
                ks = LIBK[j]
                if LIBN[j] <= len(ks) and all(k == tk for k in ks):
                    continue
                if bm is None:
                    bm = _Ch.MolFromSmiles(big)
                    if bm is None:
                        break
                sm = _Ch.MolFromSmiles(s2)
                if sm is None:
                    continue
                try:
                    pz = _Ch.molzip(bm, sm); _Ch.SanitizeMol(pz); ps = _Ch.MolToSmiles(pz)
                except Exception:
                    continue
                if ps not in prods:
                    prods[ps] = 1; used += 1; n_p += 1
                if used >= 40 or n_p >= 300:
                    break
            if n_p >= 300:
                break
    if not prods:
        return [], []
    ps = list(prods); fps, ok = [], []
    for s in ps:
        f = chem.raw_fingerprint(s)
        if f is None:
            continue
        fps.append(f[P.bits].astype(np.float32)); ok.append(s)
    if not ok:
        return [], []
    fz = np.stack(fps) @ z
    out_k, out_f = [], []
    for i in np.argsort(-fz, kind='stable')[:200]:
        std = chem.standardize_smiles(ok[i])
        if std is None:
            continue
        k = chem.score_key(std)
        if k is None or k in seen:
            continue
        p = chem.mol_props(std)
        if p is None or abs(p[1] - target) > tol:
            continue
        seen.add(k); out_k.append(k); out_f.append(fps[i])
        if len(out_k) >= 100:
            break
    return out_k, out_f


def trank(keys, fps, zz, tk):
    if tk not in keys:
        return -1
    fz = np.stack(fps) @ zz
    return int(1 + (fz > fz[keys.index(tk)]).sum())


Q = pd.read_parquet(C['sim1x'])
parts = []
for fo in C.get('folds', ['nplib', 'np']):
    q = Q[(Q.fold == fo) & (Q.regime == 'c3')].reset_index(drop=True)
    if fo == 'nplib':
        rng = np.random.default_rng(2026)
        q = q.iloc[np.sort(rng.choice(len(q), size=min(400, len(q)), replace=False))].reset_index(drop=True)
    parts.append(q)
Q = pd.concat(parts, ignore_index=True)
Q = Q.iloc[int(C.get('shard', 0))::int(C.get('n_shards', 1))].reset_index(drop=True)
log('queries', len(Q), Q.groupby('fold').size().to_dict())
meta = L.meta
over = CONFIGS['D'][0]
rows = []
for qi, r in enumerate(Q.itertuples(index=False)):
    t1 = time.time()
    qidx = [int(x) for x in r.qidx][:E.cfg.max_query_spectra]
    spectra = [dict(mz=np.asarray(L.mz[L.off[i]:L.off[i + 1]], np.float64), it=np.asarray(L.it[L.off[i]:L.off[i + 1]], np.float64),
                    mode=int(L.mode[i]), adduct=meta.adduct.values[i], prec=float(L.prec[i]), ce=float(meta.ce_mean.values[i]),
                    ce_n=max(1, int(meta.ce_n.values[i]))) for i in qidx]
    nms = (meta.nm.values[qidx] if 'nm' in meta.columns else
           chem.neutral_mass(L.prec[qidx].astype(np.float64), meta.adduct.values[qidx]))
    nms = nms[np.isfinite(nms)]
    target = float(np.median(nms))
    tsid = int(r.sid); tk = L.struct_key[tsid]; tpid = k2pid.get(tk, -1)
    analogs = E.analogs(spectra, target, None, tsid, -1)
    win = P.window(target, E.cfg.ppm_win)
    win = win[win != tpid]
    excl = set(P.key[c] for c in win)
    z = mol_z(spectra); z_ab = mol_z(spectra, bank_ab); z_e = (2 * z_ab + z) / 3
    z_r = mol_z(spectra, bank_r); z_dr = (z + z_r) / 2
    z_x2 = mol_z(spectra, bank_x2)
    for kk, v in CFG0.items():
        setattr(E.cfg, kk, over.get(kk, v))
    g = E.generate(analogs, target, set(excl)) if analogs else []
    dk = [x['key'] for x in g]; dfp = [x['fp'] for x in g]
    t2 = time.time()
    parents = [int(a[0]) for a in [a for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]]
    for kk, v in CFG0.items():
        setattr(E.cfg, kk, v)
    sk, sfp = swap_products(parents, target, tk, z, set(excl) | set(dk))
    t3 = time.time()
    ipar = []
    for kk in r.keys50:
        if kk == tk or kk not in PK2I:
            continue
        ipar.append(P.smiles[PK2I[kk]])
        if len(ipar) >= 5:
            break
    ik, ifp = iso_products(ipar, target, tk, z, set(excl) | set(dk) | set(sk))
    uk = dk + sk + ik; ufp = dfp + sfp + ifp
    rk = -1
    if tk in uk:
        fz = np.stack(ufp) @ z
        rk = int(1 + (fz > fz[uk.index(tk)]).sum())
    out = dict(ug=int(r.ug), fold=r.fold, sim1x_truth_gen=int(r.truth_gen), n_parents=len(parents),
               D_gen=int(tk in dk), SWAP_gen=int(tk in sk), U_gen=int(tk in uk), D_n=len(dk), SWAP_n=len(sk), U_fzrank=rk,
               sec_d=round(t2 - t1, 1), sec_swap=round(t3 - t2, 1), sec_iso=round(time.time() - t3, 1),
               ISO_gen=int(tk in ik), ISO_n=len(ik), rank_d2=trank(uk, ufp, z, tk), rank_ab=trank(uk, ufp, z_ab, tk),
               rank_e=trank(uk, ufp, z_e, tk), rank_r1i=trank(uk, ufp, z_r, tk), rank_dr=trank(uk, ufp, z_dr, tk),
               rank_x2=trank(uk, ufp, z_x2, tk))
    rows.append(out)
    if (qi + 1) % 10 == 0 or qi == len(Q) - 1:
        R = pd.DataFrame(rows)
        R.to_parquet(os.path.join(C['out_dir'], f"v7lab_{C.get('shard', 0)}.parquet"), index=False)
        log(f'{qi + 1}/{len(Q)}', dict(D=int(R.D_gen.sum()), SWAP=int(R.SWAP_gen.sum()), ISO=int(R.ISO_gen.sum()), U=int(R.U_gen.sum())),
            f'D {R.sec_d.mean():.1f}s swap {R.sec_swap.mean():.1f}s per query')
R = pd.DataFrame(rows)
summ = {}
for fo, g in R.groupby('fold'):
    summ[fo] = dict(n=len(g), D=int(g.D_gen.sum()), SWAP=int(g.SWAP_gen.sum()), union=int(g.U_gen.sum()),
                    D_n=round(float(g.D_n.mean()), 1), SWAP_n=round(float(g.SWAP_n.mean()), 1),
                    U_fzrank1=int((g.U_fzrank == 1).sum()), U_fzrank_le3=int(((g.U_fzrank >= 1) & (g.U_fzrank <= 3)).sum()),
                    ISO=int(g.ISO_gen.sum()), ISO_n=round(float(g.ISO_n.mean()), 1),
                    rank1_d2=int((g.rank_d2 == 1).sum()), rank1_ab=int((g.rank_ab == 1).sum()), rank1_e=int((g.rank_e == 1).sum()),
                    rank1_r1i=int((g.rank_r1i == 1).sum()), rank1_dr=int((g.rank_dr == 1).sum()),
                    top3_d2=int(((g.rank_d2 >= 1) & (g.rank_d2 <= 3)).sum()), top3_r1i=int(((g.rank_r1i >= 1) & (g.rank_r1i <= 3)).sum()),
                    top3_dr=int(((g.rank_dr >= 1) & (g.rank_dr <= 3)).sum()),
                    rank1_x2=int((g.rank_x2 == 1).sum()), top3_x2=int(((g.rank_x2 >= 1) & (g.rank_x2 <= 3)).sum()))
json.dump(dict(summary=summ, seconds=round(time.time() - T0)), open(os.path.join(C['out_dir'], f"v7lab_{C.get('shard', 0)}.json"), 'w'), indent=1)
log('SUMMARY', json.dumps(summ))
log('[dfp] ALL_DONE')
