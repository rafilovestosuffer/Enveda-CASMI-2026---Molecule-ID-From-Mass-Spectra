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
