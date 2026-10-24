"""expA172 relative-hidden lab v10 (D-2026-10-24-22): learned spectral similarity as the PARENT SELECTOR for class-3 generation.

Lab v9 (genlab_parents.py) verbatim for queries, hidden structures, generation and ranking: the 250 NP examples as class-3
queries, every NP-example spectrum hidden from engine 1 and every NP-example structure excluded as a parent; per selector six
parents, then engine 1's derive path (60 products per parent, production filters) plus SWAP (top 100 by D2 f.z); recall =
truth among the generated candidates, rank = truth's D2 f.z rank in each candidate set. Selectors:
  SPEC  engine 1's own spectral analogs (as lab v9 / production);
  FPT   the 6 library structures (|dm| <= 200 Da) with the highest soft Tanimoto between the A+B predicted bit
        probabilities and the structure's pool bits (lab v9's FP used the raw f.z dot product);
  FPD   the same with the D2 (DreamsFP) bit probabilities (reported, not gating);
  MS2   the 6 library structures (|dm| <= 200 Da) whose representative spectra have the highest MS2DeepScore cosine to
        any of the query's spectra (dual-mode model, Zenodo 17826815, CC BY 4.0; embeddings from the lab v10 stage-1
        kernel enveda-exp002-ms2ds-embed);
  MS2U  SPEC u MS2 (up to 12 parents);
  ORC   the 6 library structures most Tanimoto-similar (pool bits) to the TRUE structure (ceiling, as lab v9).
Diagnostics per selector: ORC parents recovered (of 6) and the best pool-bit Tanimoto of a selected parent to the truth.
usage: python genlab_parents2.py --cfg cfg.json  (lab v9 keys + ms2ds_dir)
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

# ---- lab v10: MS2DeepScore embeddings (stage-1 kernel output), soft-Tanimoto parents, parent diagnostics
MSD = C['ms2ds_dir']
MS_IDX = np.load(os.path.join(MSD, 'idx.npy'))
MS_EMB = np.load(os.path.join(MSD, 'emb.npy'), mmap_mode='r')
assert np.all(np.diff(MS_IDX) > 0) and len(MS_IDX) == MS_EMB.shape[0]
log('ms2ds embeddings', MS_EMB.shape, MS_EMB.dtype)


def ms_rows(ix):
    ix = np.asarray(ix, np.int64)
    p = np.clip(np.searchsorted(MS_IDX, ix), 0, len(MS_IDX) - 1)
    ok = MS_IDX[p] == ix
    return p, ok


R_IDX = np.asarray(rep['idx'], np.int64); R_SID = np.asarray(rep['sid'], np.int64); R_M = np.asarray(rep['mass'], np.float64)
rkeep = ~MASK[R_IDX] & ~np.isin(R_SID, HS)
R_IDX, R_SID, R_M = R_IDX[rkeep], R_SID[rkeep], R_M[rkeep]
_p, _ok = ms_rows(R_IDX)
log('library representatives', len(R_IDX), '| with an MS2DeepScore embedding', int(_ok.sum()))
assert _ok.mean() > 0.99, 'stage-1 embeddings do not cover the representatives'
R_IDX, R_SID, R_M, R_ROW = R_IDX[_ok], R_SID[_ok], R_M[_ok], _p[_ok]
R_EMB = np.asarray(MS_EMB[R_ROW], np.float16)                     # mass-sorted rows, as rep
log('representative embeddings in memory', R_EMB.shape, f'{R_EMB.nbytes / 1e9:.2f} GB')
QX = {int(r.sid): [int(x) for x in r.qidx][:E.cfg.max_query_spectra] for r in Q.itertuples(index=False)}


def ms2_parents(sid, target, k=6, chunk=40000):
    qp, qok = ms_rows(QX[sid])
    if not qok.any():
        return []
    qe = np.asarray(MS_EMB[qp[qok]], np.float32)
    lo = np.searchsorted(R_M, target - MAX_DM, 'left'); hi = np.searchsorted(R_M, target + MAX_DM, 'right')
    if hi <= lo:
        return []
    best = np.empty(hi - lo, np.float32)
    for a in range(lo, hi, chunk):
        b = min(hi, a + chunk)
        best[a - lo:b - lo] = (R_EMB[a:b].astype(np.float32) @ qe.T).max(1)
    s = R_SID[lo:hi]
    o = np.argsort(-best, kind='stable')
    out = []
    for j in o:
        v = int(s[j])
        if v not in out:
            out.append(v)
            if len(out) >= k:
                break
    return out


def pool_tanimoto(fa, sids):
    if not len(sids):
        return np.zeros(0, np.float32)
    U = np.unpackbits(E.train_fp[np.asarray(sids, np.int64)], axis=1)[:, :NB_].astype(np.float32)
    x = U @ fa
    return x / (U.sum(1) + fa.sum() - x + 1e-9)


SHARD, NSH = int(C.get('shard', 0)), int(C.get('n_shards', 1))
sids = [s for i, s in enumerate(D) if i % NSH == SHARD]
log('shard', SHARD, 'of', NSH, '| queries', len(sids))
NAMES = ('SPEC', 'FPT', 'FPD', 'MS2', 'MS2U', 'ORC')
rows = []
for qi, sid in enumerate(sids):
    t1 = time.time(); d = D[sid]; target, tk = d['target'], d['key']
    tpid = k2pid.get(tk, -1)
    win = P.window(target, E.cfg.ppm_win); win = win[win != tpid]
    excl = set(P.key[c] for c in win)                # pool-window structures are not new answers
    zab = mol_z(d['spectra'], bank_ab); zd2 = mol_z(d['spectra'], bank_d2)
    lo = np.searchsorted(LS_M, target - MAX_DM, 'left'); hi = np.searchsorted(LS_M, target + MAX_DM, 'right')
    cand = LS_SID[lo:hi]
    sel = {}
    analogs = E.analogs(d['spectra'], target, MASK, sid, -1)
    sel['SPEC'] = [a[0] for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
    tfp = P.fps([tpid])[0].astype(np.float32) if tpid >= 0 else None
    if len(cand):
        pab = (1.0 / (1.0 + np.exp(-zab.astype(np.float64)))).astype(np.float32)
        sel['FPT'] = [int(cand[i]) for i in np.argsort(-win_scores(lo, hi, pab, tanimoto=True), kind='stable')[:6]]
        pd2 = (1.0 / (1.0 + np.exp(-zd2.astype(np.float64)))).astype(np.float32)
        sel['FPD'] = [int(cand[i]) for i in np.argsort(-win_scores(lo, hi, pd2, tanimoto=True), kind='stable')[:6]]
        sel['ORC'] = ([int(cand[i]) for i in np.argsort(-win_scores(lo, hi, tfp, tanimoto=True), kind='stable')[:6]] if tfp is not None else [])
    else:
        sel['FPT'], sel['FPD'], sel['ORC'] = [], [], []
    sel['MS2'] = ms2_parents(sid, target)
    sel['MS2U'] = list(dict.fromkeys(sel['SPEC'] + sel['MS2']))
    out = dict(sid=sid, n_cand_lib=int(len(cand)), sec=0.0)
    orc = set(sel['ORC'])
    for name in NAMES:
        par = [L.struct_smiles[s] for s in sel[name]]
        g = gen_from_smiles(par, target, set(excl))
        keys = [x['key'] for x in g]; fps = [x['fp'] for x in g]
        sk, sf = swap_from_smiles(par, target, tk, zd2, set(excl) | set(keys)) if par else ([], [])
        keys += sk; fps += sf
        out[f'{name}_npar'] = len(par); out[f'{name}_n'] = len(keys); out[f'{name}_gen'] = int(tk in keys)
        out[f'{name}_orc_hits'] = len(orc & set(sel[name]))
        tt = pool_tanimoto(tfp, sel[name]) if tfp is not None else np.zeros(0, np.float32)
        out[f'{name}_best_tan'] = float(tt.max()) if len(tt) else 0.0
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
        R.to_parquet(os.path.join(C['out_dir'], f'parentlab2_{SHARD}.parquet'), index=False)
        log(f'{qi + 1}/{len(sids)}', {k: int(R[f'{k}_gen'].sum()) for k in NAMES}, f'{R.sec.mean():.1f}s/q')
log('done')
