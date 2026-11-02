# expA192 lab (D-2026-11-02-10), CPU: how often heliosli's r3p library-analog edit fires on held-out molecules and how
# often its top product is the truth. The edit site is ranked by (i) his evidence site_score, (ii) the public kit
# scorers' holdout-stage models (public v1 + bgunshui A, z-mean), (iii) (ii) + 2 x (i). Leak-free for (ii): queries are
# kit-validation molecules (never trained on by those holdout models); every query's own spectra are removed from the
# analog library (leave-one-out). His LightGBM site model is private and is not used.
import os, sys, json, time, glob, shutil, threading
from itertools import combinations
from pathlib import Path
T0 = time.time()
def log(*a): print(*a, flush=True)
def _hb():
    while True:
        time.sleep(60); log('HEARTBEAT', round(time.time() - T0))
threading.Thread(target=_hb, daemon=True).start()
import subprocess
import numpy as np, pandas as pd, numba, pyarrow.parquet as pq, torch
try:
    from rdkit import rdBase
except ImportError:
    _wh = sorted(Path('/kaggle/input').rglob('rdkit-*.whl')); assert _wh, 'rdkit wheel dataset not attached'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--find-links', str(_wh[0].parent), 'rdkit==2026.03.3'], check=True)
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, Descriptors
RDLogger.DisableLog('rdApp.*')
NQ = int(os.environ.get('NQ', '1500')); OUT = Path('/kaggle/working')

# ---- verbatim from heliosli/casmi26-0-481 cell 24
R3P_MODS = {
    'CH2': (14.015650, [('[OX2H:1]', 'C'), ('[NX3;H1,H2;!$(NC=O):1]', 'C'), ('[c;H1:1]', 'C'), ('[CX4;H3:1]', 'C')]),
    'O': (15.994915, [('[c;H1:1]', 'O'), ('[CX4;H1,H2,H3:1]', 'O')]),
    'CH2O': (30.010565, [('[c;H1:1]', 'OC')]),
    'C2H2O': (42.010565, [('[OX2H:1]', 'C(C)=O'), ('[NX3;H1,H2:1]', 'C(C)=O')]),
    'CO2': (43.989829, [('[c;H1:1]', 'C(=O)O')]),
    'C5H8': (68.062600, [('[c;H1:1]', 'CC=C(C)C'), ('[OX2H:1]', 'CC=C(C)C')]),
    'SO3': (79.956815, [('[OX2H:1]', 'S(=O)(=O)O')]),
    'C3H2O3': (86.000394, [('[OX2H:1]', 'C(=O)CC(=O)O')]),
    'C7H4O': (104.026215, [('[OX2H:1]', 'C(=O)c1ccccc1')]),
    'C5H8O4': (132.042259, [('[OX2H:1]', 'C1OCC(O)C(O)C1O')]),
    'C6H10O4': (146.057909, [('[OX2H:1]', 'C1OC(C)C(O)C(O)C1O')]),
    'C9H6O2': (146.036779, [('[OX2H:1]', 'C(=O)C=Cc1ccc(O)cc1')]),
    'C7H4O4': (152.010959, [('[OX2H:1]', 'C(=O)c1cc(O)c(O)c(O)c1')]),
    'C6H10O5': (162.052824, [('[OX2H:1]', 'C1OC(CO)C(O)C(O)C1O'), ('[c;H1:1]', 'C1OC(CO)C(O)C(O)C1O')]),
    'C9H6O3': (162.031694, [('[OX2H:1]', 'C(=O)C=Cc1ccc(O)c(O)c1')]),
    'C6H8O6': (176.032088, [('[OX2H:1]', 'C1OC(C(=O)O)C(O)C(O)C1O')]),
    'C10H8O3': (176.047344, [('[OX2H:1]', 'C(=O)C=Cc1ccc(O)c(OC)c1')]),
    'C11H10O4': (206.057909, [('[OX2H:1]', 'C(=O)C=Cc1cc(OC)c(O)c(OC)c1')]),
    'C12H20O10': (324.105647, [('[OX2H:1]', 'C1OC(COC2OC(CO)C(O)C(O)C2O)C(O)C(O)C1O')]),
}

@numba.njit(cache=False)
def modcos(qm, qi, nq, lm, li, nl, shift, tol):
    if nq == 0 or nl == 0:
        return 0.0
    cs = np.empty(nq * nl, np.float64)
    ci = np.empty(nq * nl, np.int64)
    cj = np.empty(nq * nl, np.int64)
    c = 0
    for i in range(nq):
        for j in range(nl):
            if abs(qm[i] - lm[j]) <= tol or (shift != 0.0 and abs(qm[i] - lm[j] - shift) <= tol):
                cs[c] = qi[i] * li[j]
                ci[c] = i
                cj[c] = j
                c += 1
    if c == 0:
        return 0.0
    order = np.argsort(-cs[:c])
    ui = np.zeros(nq, np.bool_)
    uj = np.zeros(nl, np.bool_)
    num = 0.0
    for k in range(c):
        o = order[k]
        i, j = ci[o], cj[o]
        if ui[i] or uj[j]:
            continue
        ui[i] = True
        uj[j] = True
        num += cs[o]
    a = 0.0
    for i in range(nq):
        a += qi[i] * qi[i]
    b = 0.0
    for j in range(nl):
        b += li[j] * li[j]
    return num / np.sqrt(a * b) if a > 0 and b > 0 else 0.0


rxn = {k: [AllChem.ReactionFromSmarts(f"{s}>>[*:1]{g}") for s, g in v[1]] for k, v in R3P_MODS.items()}
HM, EM, NA = 1.00782503207, 0.00054858, 22.98976928
PT = Chem.GetPeriodicTable()
def site_edits(smiles, kind, direction):
    m = Chem.MolFromSmiles(smiles)
    out = {}
    if m is None:
        return out
    if direction == "add":
        for r in rxn[kind]:
            try:
                prods = r.RunReactants((m,))
            except Exception:
                continue
            for (p,) in prods[:400]:
                try:
                    s = next(a.GetIntProp("react_atom_idx") for a in p.GetAtoms() if a.HasProp("old_mapno") and a.GetIntProp("old_mapno") == 1)
                    Chem.SanitizeMol(p)
                    k = Chem.MolToInchiKey(p)[:14]
                    if k not in out:
                        out[k] = (Chem.MolToSmiles(p), [])
                    out[k][1].append(("a", s))
                except Exception:
                    pass
    else:
        n = m.GetNumAtoms()
        mass = R3P_MODS[kind][0]
        mw = Descriptors.ExactMolWt(m)
        mh = Chem.AddHs(m)
        for b in mh.GetBonds():
            if b.IsInRing() or b.GetBondType() != Chem.BondType.SINGLE:
                continue
            if b.GetBeginAtom().GetAtomicNum() == 1 or b.GetEndAtom().GetAtomicNum() == 1:
                continue
            frag = Chem.FragmentOnBonds(mh, [b.GetIdx()], addDummies=True, dummyLabels=[(0, 0)])
            amap = []
            pieces = Chem.GetMolFrags(frag, asMols=True, sanitizeFrags=False, fragsMolAtomMapping=amap)
            for piece, idxs in zip(pieces, amap):
                try:
                    rw = Chem.RWMol(piece)
                    for at in rw.GetAtoms():
                        if at.GetAtomicNum() == 0:
                            at.SetAtomicNum(1)
                            at.SetIsotope(0)
                    p = rw.GetMol()
                    Chem.SanitizeMol(p)
                    p = Chem.RemoveHs(p)
                    if abs((mw - Descriptors.ExactMolWt(p)) - mass) <= 0.002:
                        kept = {i for i in idxs if i < n}
                        gm = 0
                        for a in range(n):
                            if a not in kept:
                                gm |= 1 << a
                        k = Chem.MolToInchiKey(p)[:14]
                        if k not in out:
                            out[k] = (Chem.MolToSmiles(p), [])
                        out[k][1].append(("r", gm))
                except Exception:
                    pass
    return out

def frags(m):
    n = m.GetNumAtoms()
    am = [PT.GetMostCommonIsotopeMass(a.GetAtomicNum()) + a.GetTotalNumHs() * HM for a in m.GetAtoms()]
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in m.GetBonds()]
    res = {(1 << n) - 1: (sum(am), 0)}
    for k in (1, 2):
        for rem in combinations(range(len(bonds)), k):
            parent = list(range(n))

            def fnd(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            for bi, (a, b) in enumerate(bonds):
                if bi in rem:
                    continue
                ra, rb = fnd(a), fnd(b)
                if ra != rb:
                    parent[ra] = rb
            comp = {}
            for a in range(n):
                comp.setdefault(fnd(a), []).append(a)
            if len(comp) == 1:
                continue
            for c in comp.values():
                mask = 0
                for a in c:
                    mask |= 1 << a
                if mask not in res:
                    res[mask] = (sum(am[a] for a in c), k)
    masks = list(res)
    return masks, np.array([res[x][0] for x in masks]), np.array([res[x][1] for x in masks])

def annotate(peaks, fr, group):
    masks, mass, brk = fr
    mode, adduct = group.split("|", 1)
    sign = 1 if mode == "positive" else -1
    offs = [h * HM - sign * EM for h in range(-3, 4)]
    if "Na" in adduct:
        offs += [NA + h * HM - EM for h in range(-3, 2)]
    res = []
    for mz in peaks:
        best, hit = 99, []
        for o in offs:
            for i in np.flatnonzero(np.abs(mass + o - mz) <= 0.01):
                if brk[i] < best:
                    best, hit = brk[i], [masks[i]]
                elif brk[i] == best:
                    hit.append(masks[i])
        res.append(hit)
    return res

def align(qm, qi, pm, pi, delta):
    cand = []
    for i in range(len(qm)):
        for j in range(len(pm)):
            w = float(qi[i] * pi[j])
            if abs(qm[i] - pm[j]) <= 0.01:
                cand.append((w, i, j, False))
            if abs(qm[i] - pm[j] - delta) <= 0.01:
                cand.append((w, i, j, True))
    cand.sort(key=lambda x: -x[0])
    ui, uj, out = set(), set(), []
    for w, i, j, sh in cand:
        if i in ui or j in uj:
            continue
        ui.add(i)
        uj.add(j)
        out.append((j, sh, w))
    return out

def evid_feats(site, pairs, ann):
    sh_in = sh_tot = un_out = un_tot = 0.0
    for j, sh, w in pairs:
        F = ann[j]
        if not F:
            continue
        if site[0] == "a":
            bit = 1 << site[1]
            inside = sum(1 for f in F if f & bit) / len(F)
            outside = 1.0 - inside
        else:
            gm = site[1]
            inside = sum(1 for f in F if f & gm == gm) / len(F)
            outside = sum(1 for f in F if f & gm == 0) / len(F)
        if sh:
            sh_in += w * inside
            sh_tot += w
        else:
            un_out += w * outside
            un_tot += w
    tot = sh_tot + un_tot
    return dict(site_score=(sh_in + un_out) / tot if tot > 0 else 0.5, sh_support=sh_in / sh_tot if sh_tot > 0 else 0.5,
                un_support=un_out / un_tot if un_tot > 0 else 0.5, sh_w=sh_tot, un_w=un_tot)

# ---- end of verbatim block

TRAIN = [p for p in glob.glob('/kaggle/input/**/train.parquet', recursive=True) if 'competitions' in p][0]
GRPS = ['positive|[M+H]+', 'negative|[M-H]-', 'positive|[M+Na]+']; gid_of = {g: i for i, g in enumerate(GRPS)}
cols = ['normalized_smiles', 'inchikey14', 'ingest_lib', 'adduct', 'ionization_mode', 'precursor_mz',
        'ms2_mzs', 'ms2_normalized_intensities', 'collision_energy_ev']
n_all = pq.ParquetFile(TRAIN).metadata.num_rows
LM = np.zeros((n_all, 32), np.float32); LI = np.zeros((n_all, 32), np.float32)
LN, LP, LG, LE = np.zeros(n_all, np.int16), np.zeros(n_all), np.zeros(n_all, np.int8), np.full(n_all, np.nan)
LK, LS, LL = [], [], []
n = 0
for b in pq.ParquetFile(TRAIN).iter_batches(batch_size=50000, columns=cols):
    d = b.to_pandas()
    for r in d.itertuples(index=False):
        g = gid_of.get(f'{r.ionization_mode}|{r.adduct}')
        if g is None:
            continue
        mz = np.asarray(r.ms2_mzs, np.float32); it = np.asarray(r.ms2_normalized_intensities, np.float32); prec = float(r.precursor_mz)
        idx = np.flatnonzero((mz <= prec + 1.0) & (it > 0))
        if not len(idx):
            continue
        o = np.argsort(-it[idx])[:32]; k = len(o)
        LM[n, :k] = mz[idx[o]]; LI[n, :k] = np.sqrt(it[idx[o]] / it[idx[o[0]]]); LN[n] = k; LP[n] = prec; LG[n] = g
        cev = r.collision_energy_ev
        try:
            LE[n] = float(np.nanmean(np.asarray(cev, np.float64))) if cev is not None and np.size(cev) else np.nan
        except Exception:
            pass
        LK.append(str(r.inchikey14)); LS.append(str(r.normalized_smiles)); LL.append(str(r.ingest_lib)); n += 1
LM, LI, LN, LP, LG, LE = LM[:n], LI[:n], LN[:n], LP[:n], LG[:n], LE[:n]
LK, LS, LL = np.array(LK), np.array(LS), np.array(LL)
log('LIBRARY', n, 'spectra', len(set(LK)), 'structures', round(time.time() - T0), 's')
groups = {}
for g in range(len(GRPS)):
    rows = np.flatnonzero(LG == g); o = np.argsort(LP[rows], kind='stable'); groups[g] = (rows[o], LP[rows[o]])
targets = [(k, v[0], 'add') for k, v in R3P_MODS.items()] + [(k, -v[0], 'remove') for k, v in R3P_MODS.items()]
rows_of = pd.Series(np.arange(n)).groupby(LK).apply(lambda s: s.values).to_dict()

# ---- queries: timsTOF enveda keys whose kit key is in the kit-validation split (holdout of A and of public v1)
KIT = [p.parent for p in Path('/kaggle/input').rglob('casmi_spectrum_model_v1/inference.py') if 'kit_staged' not in str(p)][0]
sys.path.insert(0, str(KIT))
from features import structure  # noqa: E402
import inference  # noqa: E402
mol = pd.read_parquet(glob.glob('/kaggle/input/**/cache_sim/molecules.parquet', recursive=True)[0], columns=['key', 'split'])
val_keys = set(mol.key[mol.split == 'validation'])
keysmi = {k: LS[v[0]] for k, v in rows_of.items()}
def kitkey(k):
    try:
        return structure(keysmi[k], 2048)[0]
    except Exception:
        return None
env_keys = sorted(set(LK[np.isin(LL, ['enveda-180'])])); npx_keys = sorted(set(LK[LL == 'enveda-np-examples']))
rng = np.random.default_rng(192); rng.shuffle(env_keys)
qsel = []
for k in env_keys:
    if kitkey(k) in val_keys:
        qsel.append(k)
    if len(qsel) >= NQ:
        break
qnpx = [k for k in npx_keys if kitkey(k) in val_keys]
log('QUERIES', len(qsel), 'enveda-180 validation keys;', len(qnpx), 'of', len(npx_keys), 'NPX keys in the validation split')
QK = list(dict.fromkeys(qsel + qnpx)); is_npx = set(qnpx)
b_pub = KIT
b_A = [p.parent for p in Path('/kaggle/input').rglob('best_validation_model.pt') if 'casmi_spectrum_model_ours_v2' in str(p)][0]
SA = OUT / 'bundle_A'; SA.mkdir(exist_ok=True)
for nm in ('model.py', 'features.py', 'config.json', 'inference.py'):
    shutil.copy2(b_pub / nm, SA / nm)
shutil.copy2(b_A / 'best_validation_model.pt', SA / 'best_validation_model.pt')
scorers = [inference.Scorer(str(b_pub), 'best_validation_model.pt', 'cpu'), inference.Scorer(str(SA), 'best_validation_model.pt', 'cpu')]
V2 = True; V2_KINDS = {'CH2', 'CH2O'}
def v2_eval(k, qrows, cands):
    """b1: best analog among the restricted kinds; b3: products of the top-3 analogs (distinct analog structures) pooled,
    each product scored by its best site_score + 0.5 x its analog's modified cosine."""
    res = {}
    cs = sorted(cands, key=lambda x: -x[0]); seen = set(); top = []
    for c in cs:
        if LK[c[1]] in seen:
            continue
        seen.add(LK[c[1]]); top.append(c)
        if len(top) == 3:
            break
    for v, use in (('b1', top[:1]), ('b3', top)):
        pool = {}
        for s, row, kind, direction, qr in use:
            sp = site_edits(LS[row], kind, direction)
            if not sp:
                continue
            m = Chem.MolFromSmiles(LS[row]); g, prec, nq, nl = int(LG[qr]), float(LP[qr]), int(LN[qr]), int(LN[row])
            qm, qv = LM[qr, :nq].astype(np.float64), LI[qr, :nq].astype(np.float64)
            lm, li = LM[row, :nl].astype(np.float64), LI[row, :nl].astype(np.float64)
            pairs = align(qm, qv, lm, li, prec - float(LP[row])); ann = annotate(lm, frags(m), GRPS[g])
            for kk, (psmi, sites) in sp.items():
                sc = max(evid_feats(x, pairs, ann)['site_score'] for x in sites) + 0.5 * s
                pool[kk] = max(pool.get(kk, -9), sc)
        res[v + '_fired'] = bool(use); res[v + '_n'] = len(pool); res[v + '_truth_in'] = k in pool
        res[v + '_rank'] = (1 + sum(1 for x in pool.values() if x > pool[k])) if k in pool else 0
    return res
modcos(np.zeros(1), np.zeros(1), 0, np.zeros(1), np.zeros(1), 0, 0.0, 0.01)
out = []
for qi_, k in enumerate(QK):
    qrows = rows_of[k][:4]
    best = None; cands = []
    for qr in qrows:
        g, prec, nq = int(LG[qr]), float(LP[qr]), int(LN[qr])
        qm, qv = LM[qr, :nq].astype(np.float64), LI[qr, :nq].astype(np.float64)
        rows_g, precs = groups[g]
        for kind, dlt, direction in targets:
            lo, hi = np.searchsorted(precs, prec - dlt - 0.005), np.searchsorted(precs, prec - dlt + 0.005)
            for t in range(lo, hi):
                row = rows_g[t]
                if LK[row] == k:
                    continue                     # leave-one-out: the query's own spectra are not library entries
                nl = int(LN[row])
                s = modcos(qm, qv, nq, LM[row, :nl].astype(np.float64), LI[row, :nl].astype(np.float64), nl, float(prec - LP[row]), 0.01)
                if best is None or s > best[0]:
                    best = (s, row, kind, direction, qr)
                if V2 and s >= 0.85 and kind in V2_KINDS:
                    cands.append((s, row, kind, direction, qr))
    rec = dict(key=k, npx=k in is_npx, best_modcos=best[0] if best else 0.0)
    if V2:
        rec.update(v2_eval(k, qrows, cands))
    if best is not None and best[0] >= 0.85:
        s, row, kind, direction, qr = best
        sp = site_edits(LS[row], kind, direction)
        rec.update(kind=kind, direction=direction, analog=LK[row], n_products=len(sp), truth_in=k in sp)
        if sp:
            try:
                m = Chem.MolFromSmiles(LS[row]); g, prec, nq, nl = int(LG[qr]), float(LP[qr]), int(LN[qr]), int(LN[row])
                qm, qv = LM[qr, :nq].astype(np.float64), LI[qr, :nq].astype(np.float64)
                lm, li = LM[row, :nl].astype(np.float64), LI[row, :nl].astype(np.float64)
                pairs = align(qm, qv, lm, li, prec - float(LP[row])); ann = annotate(lm, frags(m), GRPS[g])
                keys = list(sp); smis = [sp[x][0] for x in keys]
                ss = np.array([max(evid_feats(x, pairs, ann)['site_score'] for x in sp[kk][1]) for kk in keys])
                spectra = [dict(mzs=LM[r_, :LN[r_]].tolist(), intensities=(LI[r_, :LN[r_]].astype(np.float64) ** 2).tolist(),
                                precursor_mz=float(LP[r_]), adduct=GRPS[int(LG[r_])].split('|')[1],
                                ionization_mode=GRPS[int(LG[r_])].split('|')[0],
                                collision_energy=None if np.isnan(LE[r_]) else float(LE[r_])) for r_ in qrows]
                zs = []
                for sc in scorers:
                    v = np.asarray(sc.score_candidates(spectra, smis), np.float64); v[~np.isfinite(v)] = np.nan
                    zs.append((v - np.nanmean(v)) / (np.nanstd(v) + 1e-6) if np.isfinite(v).sum() > 1 else np.zeros(len(v)))
                nz = np.nan_to_num(np.mean(zs, 0), nan=-9.0)
                def rank_of(score):
                    if k not in sp:
                        return 0
                    t = keys.index(k)
                    return 1 + int(np.sum(score > score[t]))
                rec.update(rank_site=rank_of(ss), rank_neural=rank_of(nz), rank_sum=rank_of(nz + 2 * ss))
            except Exception as e:
                rec.update(error=f'{type(e).__name__}: {str(e)[:120]}')
    out.append(rec)
    if qi_ % 100 == 0:
        log('Q', qi_, len(QK), round(time.time() - T0), 's')
Rr = pd.DataFrame(out)
if V2:
    for v in ('b1', 'b3'):
        f = Rr[Rr.get(v + '_fired', False) == True]
        log('V2', v, 'fired', len(f), 'truth_in', int(f[v + '_truth_in'].sum()), 'top1', int((f[v + '_rank'] == 1).sum())); Rr.to_csv(OUT / 'exp192_lab.csv', index=False)
def summ(D):
    f = D[D.best_modcos >= 0.85]
    o = dict(n=int(len(D)), fired=int(len(f)), fire_rate=float(len(f) / max(1, len(D))),
             truth_in=int(f['truth_in'].fillna(False).astype(bool).sum()) if 'truth_in' in f and len(f) else 0)
    for c in ('rank_site', 'rank_neural', 'rank_sum'):
        if c in f:
            o[c + '_top1'] = int((f[c] == 1).sum())
    return o
S = dict(all=summ(Rr), enveda=summ(Rr[~Rr.npx]), npx=summ(Rr[Rr.npx]), seconds=round(time.time() - T0))
json.dump(S, open(OUT / 'exp192_lab.json', 'w'), indent=1)
log('LAB', json.dumps(S))
