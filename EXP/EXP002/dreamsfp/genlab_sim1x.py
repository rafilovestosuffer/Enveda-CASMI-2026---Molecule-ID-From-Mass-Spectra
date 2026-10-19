"""expA129 generator lab (D-2026-10-20-02): engine 1's class-3 generator on ahmedberatozer's sim1x class-3 queries.

Queries: sim1x (ahmedberatozer/casmi26-sim1x-oof) regime c3 = the truth structure removed from the pool and all its spectra
hidden from the library; fold nplib (fixed sample: seed 2026, the same 400 as expA128) and fold np (all 250). Folds are
held out of FPNet A / B and DreamsFP D2, so fingerprint parents are clean. Engine 1 = casmi26-v4b-models code
(Engine.analogs / Engine.generate, verbatim), library = the training spectrum cache, pool = casmi26-v2-pool.
Per query: spectral analogs as Engine.run sees them (exclude_sid = truth), then each generator config:
  A        production EngineCfg (6 parents, sim >= 0.3, <= 60 / parent, <= 150)
  D        30 parents, sim >= 0.15, <= 60 / parent, <= 600            (= expA86 D, our child-036 / c042 config)
  A+F6     A + 6 fingerprint parents (<= 150 extra)                    fingerprint parents: library structures whose
  D+F12    D + 12 fingerprint parents (<= 300 extra)                   mass gap is a <= 2-step rule combination, ranked
  D+F30    D + 30 fingerprint parents (<= 600 extra)                   by f.z with D2's molecule logits (PubChem recipe)
Recorded per query x config (no SMILES): truth generated, number generated, rank of the truth among the generated
candidates by D2 f.z. Sanity: A's truth-generated flag vs sim1x's own truth_gen (same engine, same protocol).
usage: python genlab_sim1x.py --cfg cfg.json  (keys: v4code, sc, pool, sim1x, d2, out_dir, shard, n_shards, folds)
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
log('engine ready; D2 bank', [type(m).__name__ for m in bank.models])
CFG0 = dict(gen_n_analog=E.cfg.gen_n_analog, gen_min_sim=E.cfg.gen_min_sim, gen_max_per_parent=E.cfg.gen_max_per_parent,
            gen_max_total=E.cfg.gen_max_total)
CONFIGS = {'A': (dict(), 0, 0), 'D': (dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600), 0, 0),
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


def mol_z(spectra):
    its, itm = items(spectra)
    zs, _ = bank.logits_el(its); zm, _ = bank.logits_el(itm)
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
    z = mol_z(spectra)
    fpp = None
    out = dict(ug=int(r.ug), fold=r.fold, sim1x_truth_gen=int(r.truth_gen), n_analogs=len(analogs),
               top_sim=float(analogs[0][1]) if analogs else 0.0)
    for name, (over, fk, fmax) in CONFIGS.items():
        for kk, v in CFG0.items():
            setattr(E.cfg, kk, over.get(kk, v))
        g = E.generate(analogs, target, set(excl)) if analogs else []
        keys = [x['key'] for x in g]; fps = [x['fp'] for x in g]
        if fk:
            if fpp is None:
                fpp = fp_parents(z, target, 30, tsid)
            used = {int(a[0]) for a in [a for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]}
            sel = [s for s in fpp if s not in used][:fk]
            asim = {int(a[0]): float(a[1]) for a in analogs}
            extra = gen_from(sel, [asim.get(s, 0.0) for s in sel], target, set(excl) | set(keys), fmax)
            keys += [x['key'] for x in extra]; fps += [x['fp'] for x in extra]
        hit = tk in keys
        rk = -1
        if hit and fps:
            fz = np.stack(fps) @ z
            rk = int(1 + (fz > fz[keys.index(tk)]).sum())
        out[f'{name}_gen'] = int(hit); out[f'{name}_n'] = len(keys); out[f'{name}_fzrank'] = rk
    for kk, v in CFG0.items():
        setattr(E.cfg, kk, v)
    out['sec'] = round(time.time() - t1, 1)
    rows.append(out)
    if (qi + 1) % 10 == 0 or qi == len(Q) - 1:
        R = pd.DataFrame(rows)
        R.to_parquet(os.path.join(C['out_dir'], f"genlab_{C.get('shard', 0)}.parquet"), index=False)
        log(f'{qi + 1}/{len(Q)}', {n: int(R[f'{n}_gen'].sum()) for n in CONFIGS}, 'sim1x', int(R.sim1x_truth_gen.sum()),
            f'{R.sec.mean():.1f}s/q')
R = pd.DataFrame(rows)
summ = {}
for fo, g in R.groupby('fold'):
    s = dict(n=len(g), sim1x_truth_gen=int(g.sim1x_truth_gen.sum()),
             A_agrees_with_sim1x=round(float((g.A_gen == g.sim1x_truth_gen).mean()), 4))
    for n in CONFIGS:
        s[n] = dict(gen=int(g[f'{n}_gen'].sum()), n_mean=round(float(g[f'{n}_n'].mean()), 1),
                    fzrank1=int((g[f'{n}_fzrank'] == 1).sum()), fzrank_le5=int(((g[f'{n}_fzrank'] >= 1) & (g[f'{n}_fzrank'] <= 5)).sum()))
    summ[fo] = s
json.dump(dict(summary=summ, seconds=round(time.time() - T0)), open(os.path.join(C['out_dir'], f"genlab_{C.get('shard', 0)}.json"), 'w'), indent=1)
log('SUMMARY', json.dumps(summ))
log('[dfp] ALL_DONE')
