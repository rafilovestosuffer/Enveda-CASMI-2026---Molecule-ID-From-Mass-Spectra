"""expA157 relative-hidden NPX lab v3 (D-2026-10-24-05) = genlab_net.py (expA154) + variant RSW: SWAP products
(genlab_v5.swap_products, verbatim filters and leak guard) from the same realistic network parents.
Original docstring:
expA154 relative-hidden NPX lab (D-2026-10-24-01): does test-set molecular networking add class-3 recall when a
molecule's relatives exist only as other test molecules?

Queries: sim1x (ahmedberatozer/casmi26-sim1x-oof) fold np, regime c3 = the 250 organizer NP examples, each with its own
query spectra. Setup is genlab_sim1x.py's (casmi26-v4b-models engine code, training spectrum cache, casmi26-v2-pool).
  * hidden library: every spectrum of all 250 NP-example structures is masked out of engine 1's analog channel, so no
    sibling can be a library parent;
  * pass 1: each NP example Y is identified as a class-2 molecule (Y in the pool): top-1 of its +-10 ppm pool window by
    FPNet A+B f.z (molecule logits as genlab_sim1x.mol_z) -> pred(Y);
  * network: X <- Y when |m_X - m_Y| <= 200 Da, the mass difference matches a <= 2-step casmi.derive rule combination
    (tol 0.003) and engine 1's hybrid_sim on their merged query spectra (best ionisation mode) is >= 0.3;
  * pass 2, each X as class 3 (X out of the pool): G_A = Engine.generate (production config) from the masked analogs;
    G_NET = casmi.derive from the neighbours' structures with Engine.generate's product filters and the pool-window keys
    excluded, oracle (true structures) and realistic (pred(Y)) variants; the truth's D2 f.z rank in each union.
usage: python genlab_net.py --cfg cfg.json  (keys: v4code, sc, pool, sim1x, d2, v3mod, out_dir)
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
# ---- pass 1: identification of every NP example as a class-2 molecule (its own pool window, A+B f.z top-1)
n_ok = 0
for sid, d in D.items():
    win = P.window(d['target'], E.cfg.ppm_win)
    if not len(win):
        d['pred'] = None; continue
    z = mol_z(d['spectra'], bank_ab)
    fz = P.fps(win).astype(np.float32) @ z
    top = int(win[int(np.argmax(fz))])
    d['pred'] = P.smiles[top]; d['pred_ok'] = bool(P.key[top] == d['key']); n_ok += int(d['pred_ok'])
log(f'pass 1: A+B top-1 correct {n_ok} / {len(D)}')
# ---- spectral network over the query set (similarity only; the rule-mass check is applied per parent structure below)
sids = list(D); T = np.array([D[s]['target'] for s in sids])
NB = {s: [] for s in sids}
for a, sa in enumerate(sids):
    for b, sb in enumerate(sids):
        if a == b or abs(T[a] - T[b]) > MAX_DM + 1.0:
            continue
        qa, qb = D[sa]['q'], D[sb]['q']; s = 0.0
        for md in (1, -1):
            if md in qa and md in qb:
                s = max(s, float(spmod.hybrid_sim(qa[md][0], qa[md][1], qb[md][0], qb[md][1], 0.01, 20.0, qa[md][2] - qb[md][2])))
        if s >= MIN_SIM:
            NB[sa].append((sb, round(s, 3)))
log('spectral edges', sum(len(v) for v in NB.values()), '| queries with spectral neighbours', sum(1 for v in NB.values() if v))


def net_parents(sid, var, target):
    """Neighbours' structures (true for ORC, pass-1 prediction for REAL) whose exact mass is a <= 2-step rule step away."""
    tol = max(E.cfg.gen_tol_da, target * E.cfg.ppm_win * 1e-6)
    out = []
    for s, _sim in NB[sid]:
        psmi = D[s]['smiles'] if var == 'ORC' else D[s].get('pred')
        pp = chem.mol_props(psmi) if psmi else None
        if pp is None:
            continue
        dm_ = target - float(pp[1])
        if abs(dm_) <= MAX_DM and rule_ok(dm_, tol):
            out.append(psmi)
    return out
# ---- pass 2: each X as class 3
rows = []
for qi, sid in enumerate(sids):
    t1 = time.time(); d = D[sid]; target, tk = d['target'], d['key']
    tpid = k2pid.get(tk, -1)
    analogs = E.analogs(d['spectra'], target, MASK, sid, -1)
    win = P.window(target, E.cfg.ppm_win); win = win[win != tpid]
    excl = set(P.key[c] for c in win)
    g = E.generate(analogs, target, set(excl)) if analogs else []
    kA = [x['key'] for x in g]; fA = [x['fp'] for x in g]
    z = mol_z(d['spectra'], bank_d2)
    def rank(keys, fps):
        if tk not in keys:
            return -1
        fz = np.stack(fps) @ z
        return int(1 + (fz > fz[keys.index(tk)]).sum())
    out = dict(sid=sid, n_analogs=len(analogs), n_nb=len(NB[sid]), A_gen=int(tk in kA), A_n=len(kA), A_rank=rank(kA, fA))
    for var in ('ORC', 'REAL'):
        par = net_parents(sid, var, target)
        out[f'{var}_npar'] = len(par)
        ex = gen_from_smiles(par, target, set(excl) | set(kA))
        kU = kA + [x['key'] for x in ex]; fU = fA + [x['fp'] for x in ex]
        out[f'{var}_gen'] = int(tk in kU); out[f'{var}_new'] = int(tk in [x['key'] for x in ex])
        out[f'{var}_n'] = len(kU); out[f'{var}_rank'] = rank(kU, fU)
    # RSW (expA157): SWAP products from the realistic network parents, on top of A u REAL
    parR = net_parents(sid, 'REAL', target)
    exR = gen_from_smiles(parR, target, set(excl) | set(kA))
    kR = kA + [x['key'] for x in exR]; fR = fA + [x['fp'] for x in exR]
    sk, sf = swap_from_smiles(parR, target, tk, z, set(excl) | set(kR)) if parR else ([], [])
    kS = kR + sk; fS = fR + sf
    out['RSW_gen'] = int(tk in kS); out['RSW_new'] = int(tk in sk); out['RSW_n'] = len(kS); out['RSW_rank'] = rank(kS, fS)
    out['sec'] = round(time.time() - t1, 1)
    rows.append(out)
    if (qi + 1) % 25 == 0 or qi == len(sids) - 1:
        R = pd.DataFrame(rows)
        R.to_parquet(os.path.join(C['out_dir'], 'netlab2.parquet'), index=False)
        log(f'{qi + 1}/{len(sids)}', {k: int(R[k].sum()) for k in ('A_gen', 'ORC_gen', 'REAL_gen', 'RSW_gen')}, f'{R.sec.mean():.1f}s/q')
R = pd.DataFrame(rows)
n = len(R)
summ = dict(n=n, pass1_ab_top1=round(n_ok / max(1, len(D)), 4), queries_with_neighbours=int((R.n_nb > 0).sum()),
            recall_A=round(R.A_gen.mean(), 4), recall_A_ORC=round(R.ORC_gen.mean(), 4), recall_A_REAL=round(R.REAL_gen.mean(), 4),
            gain_ORC=round(R.ORC_gen.mean() - R.A_gen.mean(), 4), gain_REAL=round(R.REAL_gen.mean() - R.A_gen.mean(), 4),
            rank1_A=int((R.A_rank == 1).sum()), rank1_ORC=int((R.ORC_rank == 1).sum()), rank1_REAL=int((R.REAL_rank == 1).sum()),
            n_mean_A=round(float(R.A_n.mean()), 1), n_mean_REAL=round(float(R.REAL_n.mean()), 1))
summ['track_A_continues'] = bool(summ['gain_REAL'] >= 0.03)
summ.update(recall_A_RSW=round(R.RSW_gen.mean(), 4), gain_RSW_over_REAL=round(R.RSW_gen.mean() - R.REAL_gen.mean(), 4),
            rank1_RSW=int((R.RSW_rank == 1).sum()), n_mean_RSW=round(float(R.RSW_n.mean()), 1), swap_new=int(R.RSW_new.sum()),
            mrr_REAL=round(float((1.0 / R.REAL_rank.where(R.REAL_rank >= 1)).fillna(0).mean()), 4),
            mrr_RSW=round(float((1.0 / R.RSW_rank.where(R.RSW_rank >= 1)).fillna(0).mean()), 4))
summ['swap_on_network_adopted'] = bool(summ['gain_RSW_over_REAL'] >= 0.03 and summ['mrr_RSW'] >= summ['mrr_REAL'])
json.dump(dict(summary=summ, seconds=round(time.time() - T0)), open(os.path.join(C['out_dir'], 'netlab2.json'), 'w'), indent=1)
log('SUMMARY', json.dumps(summ))
log('[dfp] ALL_DONE')
