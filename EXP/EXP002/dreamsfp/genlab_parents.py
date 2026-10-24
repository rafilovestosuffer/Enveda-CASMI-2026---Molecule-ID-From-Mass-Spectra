"""expA171 relative-hidden lab v9 (D-2026-10-24-21): which PARENT SELECTOR feeds class-3 generation best?

Same queries, hidden structures and generator as lab v3 (genlab_net2.py, verbatim): the 250 NP examples as class-3 queries,
every NP-example spectrum hidden from engine 1 and every NP-example structure excluded as a parent. For each query, six
parents from each selector, then the SAME generation (engine 1's derive path, 60 products per parent, production filters)
plus SWAP (lab v3's swap_from_smiles, top 100 by D2 f.z):
  SPEC  engine 1's own spectral analogs (Engine.analogs, sim >= gen_min_sim, top gen_n_analog), as production;
  FP    the 6 library structures (|dm| <= 200 Da) with the highest A+B f.z = predicted-fingerprint match to the query;
  UNION SPEC u FP (up to 12 parents);
  ORC   the 6 library structures most Tanimoto-similar (pool bits) to the TRUE structure (ceiling, not realisable).
Recall = truth among the generated candidates; rank = truth's D2 f.z rank in each candidate set. PASS rule in the summary.
usage: python genlab_parents.py --cfg cfg.json  (keys: v4code, sc, pool, sim1x, d2, v3mod, swaplib, out_dir, shard, n_shards)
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
if os.path.basename(VC.rstrip('/')) == 'casmi':
    VC = os.path.dirname(VC.rstrip('/'))
sys.path.insert(0, VC)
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
from casmi import spectra as spmod                  # noqa: E402
from casmi.spectra import merge_spectra             # noqa: E402
import casmi.dreams_model as dm                     # noqa: E402
dm.patch_fpnet_load_model()
torch.set_num_threads(os.cpu_count() or 4)
L = Library(W); P = Pool(W)
tfp = np.load(f'{W}/train_fp_sel.npy')
E = Engine(L, P, tfp, EngineCfg(generate=True), None)
bank_d2 = fpnet.ModelBank([C['d2']], device='cpu')
bank_ab = fpnet.ModelBank(sorted(glob.glob(os.path.join(C['v3mod'], 'fpnet_*.pt'))), device='cpu')
log('engine ready; D2', [type(m).__name__ for m in bank_d2.models], '| A+B', len(bank_ab.models))
pm = pd.read_parquet(f'{W}/pool_meta.parquet', columns=['key', 'pid'])
k2pid = dict(zip(pm.key.values, pm.pid.values.astype(np.int64)))
derive.matching_transforms(0.0, 0.003, 2)
NCM = np.sort(np.array([m for _c, m in derive._COMBOS], np.float64))
MIN_SIM, MAX_DM = 0.3, 200.0


def rule_ok(dm_, tol):
    """dm_ = target - exact mass of the parent structure; tol = engine 1's generation tolerance (24 Oct fix)."""
    p = int(np.clip(np.searchsorted(NCM, dm_), 1, len(NCM) - 1))
    return min(abs(NCM[p] - dm_), abs(NCM[p - 1] - dm_)) <= tol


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


def mol_z(spectra, bank):
    its, itm = items(spectra)
    zs, _ = bank.logits_el(its); zm, _ = bank.logits_el(itm)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)



def gen_from_smiles(parents, target, seen):
    """Engine.generate's per-parent / per-product path for explicit parent SMILES (verbatim filters)."""
    cfg = E.cfg; out = []
    tol = max(cfg.gen_tol_da, target * cfg.ppm_win * 1e-6)
    for psmi in parents:
        pp = chem.mol_props(psmi)
        if pp is None:
            continue
        try:
            prods = derive.derive(psmi, target - float(pp[1]), tol=tol, max_steps=2, max_per_analog=cfg.gen_max_per_parent)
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
            out.append(dict(key=k, fp=fp[P.bits].astype(np.float32)))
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


def swap_from_smiles(parent_smiles, target, tk, z, seen):
    tol = max(0.004, target * 10e-6)
    prods = {}
    for sid in parent_smiles:
        pm = _Ch.MolFromSmiles(sid)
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




Q = pd.read_parquet(C['sim1x'])
Q = Q[(Q.fold == 'np') & (Q.regime == 'c3')].reset_index(drop=True)
HS = np.array(sorted(set(int(s) for s in Q.sid)), np.int64)
MASK = np.isin(L.sid, HS)
log('queries', len(Q), '| hidden structures', len(HS), '| hidden library spectra', int(MASK.sum()))
meta = L.meta
D = {}
for r in Q.itertuples(index=False):
    qidx = [int(x) for x in r.qidx][:E.cfg.max_query_spectra]
    spectra = [dict(mz=np.asarray(L.mz[L.off[i]:L.off[i + 1]], np.float64), it=np.asarray(L.it[L.off[i]:L.off[i + 1]], np.float64),
                    mode=int(L.mode[i]), adduct=meta.adduct.values[i], prec=float(L.prec[i]), ce=float(meta.ce_mean.values[i]),
                    ce_n=max(1, int(meta.ce_n.values[i]))) for i in qidx]
    nms = (meta.nm.values[qidx] if 'nm' in meta.columns else chem.neutral_mass(L.prec[qidx].astype(np.float64), meta.adduct.values[qidx]))
    nms = nms[np.isfinite(nms)]
    if not len(nms):
        continue
    q = {}
    for md in (1, -1):
        g = [s for s in spectra if s['mode'] == md]
        if g:
            mm, ii = merge_spectra([(s['mz'], s['it']) for s in g])
            qm, qp = spmod.prep_query(np.asarray(mm, np.float64), np.asarray(ii, np.float64), 0.002, 256, 1.0, True)
            q[md] = (qm, qp, float(np.median([s['prec'] for s in g])))
    sid = int(r.sid)
    D[sid] = dict(spectra=spectra, target=float(np.median(nms)), q=q, key=L.struct_key[sid], smiles=L.struct_smiles[sid])
log('query data', len(D))


# ---- library structures with a mass (from engine 1's representative spectra) and their pool-bit fingerprints
rep = E.rep
sid_all = np.asarray(rep['sid'], np.int64); mass_all = np.asarray(rep['mass'], np.float64)
_, first = np.unique(sid_all, return_index=True)
LS_SID = sid_all[first]; LS_M = mass_all[first]
o = np.argsort(LS_M); LS_SID, LS_M = LS_SID[o], LS_M[o]
keep = ~np.isin(LS_SID, HS)                          # NP-example structures are test molecules, never parents
LS_SID, LS_M = LS_SID[keep], LS_M[keep]
NB_ = P.nbits
log('library parent structures', len(LS_SID), '| fingerprint bits', NB_)
LS_U = np.unpackbits(E.train_fp[LS_SID], axis=1)[:, :NB_]          # uint8, unpacked once (row order = LS_SID)
LS_POP = LS_U.sum(1).astype(np.float32)
log('library fingerprints unpacked', LS_U.shape, f'{LS_U.nbytes / 1e9:.2f} GB')
def win_scores(lo, hi, vec, tanimoto=False, chunk=20000):
    out = np.empty(hi - lo, np.float32)
    for a in range(lo, hi, chunk):
        b = min(hi, a + chunk)
        x = LS_U[a:b].astype(np.float32) @ vec
        out[a - lo:b - lo] = x / (LS_POP[a:b] + float(vec.sum()) - x + 1e-9) if tanimoto else x
    return out
SHARD, NSH = int(C.get('shard', 0)), int(C.get('n_shards', 1))
sids = [s for i, s in enumerate(D) if i % NSH == SHARD]
log('shard', SHARD, 'of', NSH, '| queries', len(sids))
rows = []
for qi, sid in enumerate(sids):
    t1 = time.time(); d = D[sid]; target, tk = d['target'], d['key']
    tpid = k2pid.get(tk, -1)
    win = P.window(target, E.cfg.ppm_win); win = win[win != tpid]
    excl = set(P.key[c] for c in win)                # pool-window structures are not new answers
    zab = mol_z(d['spectra'], bank_ab); zd2 = mol_z(d['spectra'], bank_d2)
    lo = np.searchsorted(LS_M, target - 200.0, 'left'); hi = np.searchsorted(LS_M, target + 200.0, 'right')
    cand = LS_SID[lo:hi]
    sel = {}
    analogs = E.analogs(d['spectra'], target, MASK, sid, -1)
    sel['SPEC'] = [a[0] for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
    if len(cand):
        fz = win_scores(lo, hi, zab.astype(np.float32))
        sel['FP'] = [int(cand[i]) for i in np.argsort(-fz, kind='stable')[:6]]
        tfp = P.fps([tpid])[0].astype(np.float32) if tpid >= 0 else None
        sel['ORC'] = ([int(cand[i]) for i in np.argsort(-win_scores(lo, hi, tfp, tanimoto=True), kind='stable')[:6]] if tfp is not None else [])
    else:
        sel['FP'], sel['ORC'] = [], []
    sel['UNION'] = list(dict.fromkeys(sel['SPEC'] + sel['FP']))
    out = dict(sid=sid, n_cand_lib=int(len(cand)), sec=0.0)
    for name in ('SPEC', 'FP', 'UNION', 'ORC'):
        par = [L.struct_smiles[s] for s in sel[name]]
        g = gen_from_smiles(par, target, set(excl))
        keys = [x['key'] for x in g]; fps = [x['fp'] for x in g]
        sk, sf = swap_from_smiles(par, target, tk, zd2, set(excl) | set(keys)) if par else ([], [])
        keys += sk; fps += sf
        out[f'{name}_npar'] = len(par); out[f'{name}_n'] = len(keys); out[f'{name}_gen'] = int(tk in keys)
        if tk in keys:
            fzz = np.stack(fps) @ zd2
            out[f'{name}_rank'] = int(1 + (fzz > fzz[keys.index(tk)]).sum())
        else:
            out[f'{name}_rank'] = -1
    out['sec'] = round(time.time() - t1, 1)
    rows.append(out)
    if (qi + 1) % 10 == 0 or qi == len(sids) - 1:
        R = pd.DataFrame(rows)
        os.makedirs(C['out_dir'], exist_ok=True)
        R.to_parquet(os.path.join(C['out_dir'], f'parentlab_{SHARD}.parquet'), index=False)
        log(f'{qi + 1}/{len(sids)}', {k: int(R[f'{k}_gen'].sum()) for k in ('SPEC', 'FP', 'UNION', 'ORC')}, f'{R.sec.mean():.1f}s/q')
log('done')
