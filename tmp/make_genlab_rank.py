"""Writes EXP/EXP002/dreamsfp/genlab_rank.py (lab v12, expA174, D-2026-10-24-26) from genlab_parents2.py (lab v10): the same
setup, helpers, NP-example queries, mask, library arrays and MS2DeepScore embeddings (verbatim), plus NP-library class-3
queries and a candidate-level dump of SPEC u MS2 generation with ranking features."""
from pathlib import Path

src = Path('EXP/EXP002/dreamsfp/genlab_parents2.py').read_text(encoding='utf-8')
i0 = src.index('import os, sys, json')
i1 = src.index("SHARD, NSH = int(C.get('shard', 0))")
core = src[i0:i1]
assert 'def ms2_parents' in core and 'def win_scores' in core and 'QX = {' in core and 'def swap_from_smiles' in core
HEAD = '''"""expA174 lab v12 (D-2026-10-24-26): which signals rank engine 1's generated class-3 candidates best? A candidate-level dump.

Lab v10 (genlab_parents2.py) verbatim for setup, the 250 NP-example class-3 queries, their mask, the library arrays and the
MS2DeepScore embeddings; plus NP-library class-3 queries (sim1x fold nplib, regime c3, a seeded sample; never an NP-example
structure; the query structure is hidden from both parent searches). Parents = SPEC (engine 1's spectral analogs, six) u MS2
(six MS2DeepScore parents), as lab v10's MS2U. Every parent is expanded on its own (engine 1's derive path, 60 products per
parent; SWAP products per parent, then the 100 best SWAP products by D2 f.z over all parents), so each candidate records
WHICH parents produce it. Per candidate: D2 f.z, source (derive / SWAP), number of supporting parents (spectral / MS2),
best spectral similarity and best MS2DeepScore cosine of a supporting parent, best Tanimoto to a supporting parent, engine
1's fragment-explanation features (casmi.frag.frag_features on the query spectra), truth flag. No ranking decision is
made here; the rule is applied offline (EXP/EXP002/harness/rank_lab.py) with the NP-library queries for fitting and the
NP examples for testing.
usage: python genlab_rank.py --cfg cfg.json  (lab v10 keys + nplib_n)
"""
'''
BODY = r'''
from casmi import frag as fragmod                   # noqa: E402
# ---- NP-library class-3 queries (sim1x fold nplib, regime c3): seeded sample, never an NP-example structure
Qn = pd.read_parquet(C['sim1x'])
Qn = Qn[(Qn.fold == 'nplib') & (Qn.regime == 'c3') & (~Qn.sid.isin(HS))]
Qn = Qn.sample(n=min(int(C.get('nplib_n', 500)), len(Qn)), random_state=0).sort_values('sid').reset_index(drop=True)
FOLD = {int(s): 'np' for s in D}
MASK_IX = set(np.where(MASK)[0].tolist())
for r in Qn.itertuples(index=False):
    sid = int(r.sid)
    if sid in D:
        continue
    qidx = [int(x) for x in r.qidx][:E.cfg.max_query_spectra]
    if any(i in MASK_IX for i in qidx):
        continue
    spectra = [dict(mz=np.asarray(L.mz[L.off[i]:L.off[i + 1]], np.float64), it=np.asarray(L.it[L.off[i]:L.off[i + 1]], np.float64),
                    mode=int(L.mode[i]), adduct=meta.adduct.values[i], prec=float(L.prec[i]), ce=float(meta.ce_mean.values[i]),
                    ce_n=max(1, int(meta.ce_n.values[i]))) for i in qidx]
    nms = (meta.nm.values[qidx] if 'nm' in meta.columns else chem.neutral_mass(L.prec[qidx].astype(np.float64), meta.adduct.values[qidx]))
    nms = nms[np.isfinite(nms)]
    if not len(nms):
        continue
    D[sid] = dict(spectra=spectra, target=float(np.median(nms)), q=None, key=L.struct_key[sid], smiles=L.struct_smiles[sid])
    QX[sid] = qidx
    FOLD[sid] = 'nplib'
log('queries: np', sum(v == 'np' for v in FOLD.values()), '| nplib', sum(v == 'nplib' for v in FOLD.values()))


def ms2_parents_scored(sid, target, k=6, chunk=40000):
    """lab v10's ms2_parents with the cosine kept and the query structure itself excluded (nplib queries)."""
    qp, qok = ms_rows(QX[sid])
    if not qok.any():
        return [], 0
    qe = np.asarray(MS_EMB[qp[qok]], np.float32)
    lo = np.searchsorted(R_M, target - MAX_DM, 'left'); hi = np.searchsorted(R_M, target + MAX_DM, 'right')
    if hi <= lo:
        return [], int(qok.sum())
    best = np.empty(hi - lo, np.float32)
    for a in range(lo, hi, chunk):
        b = min(hi, a + chunk)
        best[a - lo:b - lo] = (R_EMB[a:b].astype(np.float32) @ qe.T).max(1)
    s = R_SID[lo:hi]
    out = {}
    for j in np.argsort(-best, kind='stable'):
        v = int(s[j])
        if v == sid or v in out:
            continue
        out[v] = float(best[j])
        if len(out) >= k:
            break
    return list(out.items()), int(qok.sum())


def derive_one(psmi, target, excl):
    """gen_from_smiles for ONE parent, keeping the standardised SMILES (same filters)."""
    cfg = E.cfg; out = []
    tol = max(cfg.gen_tol_da, target * cfg.ppm_win * 1e-6)
    pp = chem.mol_props(psmi)
    if pp is None:
        return out
    try:
        prods = derive.derive(psmi, target - float(pp[1]), tol=tol, max_steps=2, max_per_analog=cfg.gen_max_per_parent)
    except Exception:
        prods = []
    seen = set(excl)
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
        out.append((k, std, fp[P.bits].astype(np.float32)))
    return out


def swap_raw_one(psmi, target, tk):
    """swap_from_smiles' product enumeration for ONE parent (same caps per parent and leak guard); raw SMILES."""
    tol = max(0.004, target * 10e-6)
    prods = []
    pm = _Ch.MolFromSmiles(psmi)
    if pm is None:
        return prods
    try:
        frs = _MMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
    except Exception:
        return prods
    seen, n_p = set(), 0
    for core_, chains in frs:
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
                pz = _Ch.molzip(bm, sm)
                _Ch.SanitizeMol(pz)
                ps = _Ch.MolToSmiles(pz)
            except Exception:
                continue
            if ps in seen:
                continue
            seen.add(ps); prods.append(ps); used += 1; n_p += 1
            if used >= 40 or n_p >= 200:
                break
        if n_p >= 200:
            break
    return prods


SHARD, NSH = int(C.get('shard', 0)), int(C.get('n_shards', 1))
sids = [s for i, s in enumerate(sorted(D)) if i % NSH == SHARD]
log('shard', SHARD, 'of', NSH, '| queries', len(sids))
crow, qrow = [], []
for qi, sid in enumerate(sids):
    t1 = time.time(); d = D[sid]; target, tk = d['target'], d['key']
    tpid = k2pid.get(tk, -1)
    win = P.window(target, E.cfg.ppm_win); win = win[win != tpid]
    excl = set(P.key[c] for c in win)
    zd2 = mol_z(d['spectra'], bank_d2)
    analogs = E.analogs(d['spectra'], target, MASK, sid, -1)
    asim = {}
    for a in analogs:
        asim.setdefault(int(a[0]), float(a[1]))
    spec = [a[0] for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
    ms2, nq_ms2 = ms2_parents_scored(sid, target)
    mcos = dict(ms2)
    parents = list(dict.fromkeys([int(s) for s in spec] + [s for s, _ in ms2]))
    pfp = {p: np.unpackbits(E.train_fp[p])[:NB_].astype(np.float32) for p in parents}
    cand = {}
    for p in parents:
        for k, std, fp in derive_one(L.struct_smiles[p], target, excl):
            c = cand.setdefault(k, dict(smiles=std, fp=fp, der=set(), sw=set()))
            c['der'].add(p)
    swr = {}
    for p in parents:
        for ps in swap_raw_one(L.struct_smiles[p], target, tk):
            swr.setdefault(ps, set()).add(p)
    if swr:
        ps_ = list(swr)
        fps_, ok_ = [], []
        for s in ps_:
            f = chem.raw_fingerprint(s)
            if f is None:
                continue
            fps_.append(f[P.bits].astype(np.float32)); ok_.append(s)
        if ok_:
            fz = np.stack(fps_) @ zd2
            tol = max(0.004, target * 10e-6); n_sw = 0
            for i in np.argsort(-fz, kind='stable'):
                std = chem.standardize_smiles(ok_[i])
                if std is None:
                    continue
                k = chem.score_key(std)
                if k is None or k in excl:
                    continue
                pr = chem.mol_props(std)
                if pr is None or abs(pr[1] - target) > tol:
                    continue
                f2 = chem.raw_fingerprint(std)
                if f2 is None:
                    continue
                if k not in cand:
                    if n_sw >= 100:
                        continue
                    cand[k] = dict(smiles=std, fp=f2[P.bits].astype(np.float32), der=set(), sw=set())
                    n_sw += 1
                cand[k]['sw'] |= swr[ok_[i]]
    peaks = []
    for s in d['spectra']:
        m, v = spmod.prep_query(np.asarray(s['mz'], np.float64), np.asarray(s['it'], np.float64), 0.002, 128, 1.0, False)
        if len(m):
            peaks.append((m, v / v.max(), s['adduct']))
    for k, c in cand.items():
        sup = c['der'] | c['sw']
        fr = fragmod.frag_features(fragmod.fragments_for_smiles(c['smiles']), peaks) if peaks else np.zeros(5, np.float32)
        tans = []
        for p in sup:
            x = float(c['fp'] @ pfp[p]); tans.append(x / (c['fp'].sum() + pfp[p].sum() - x + 1e-9))
        crow.append(dict(qsid=sid, fold=FOLD[sid], key=k, smiles=c['smiles'], is_truth=int(k == tk), fz_d2=float(c['fp'] @ zd2),
                         src_der=int(bool(c['der'])), src_sw=int(bool(c['sw'])), n_par=len(sup),
                         n_par_spec=sum(1 for p in sup if p in spec), n_par_ms2=sum(1 for p in sup if p in mcos),
                         best_spec_sim=max((asim.get(p, 0.0) for p in sup), default=0.0),
                         best_ms2=max((mcos.get(p, 0.0) for p in sup), default=0.0), best_par_tan=max(tans, default=0.0),
                         fr_int=float(fr[0]), fr_int_mean=float(fr[1]), fr_cnt=float(fr[2]), fr_top10=float(fr[3]), fr_strict=float(fr[4])))
    qrow.append(dict(qsid=sid, fold=FOLD[sid], target=target, n_spec_par=len(spec), n_ms2_par=len(ms2), nq_ms2=nq_ms2,
                     n_cand=len(cand), truth_gen=int(tk in cand), sec=round(time.time() - t1, 1)))
    if (qi + 1) % 10 == 0 or qi == len(sids) - 1:
        os.makedirs(C['out_dir'], exist_ok=True)
        pd.DataFrame(crow).to_parquet(os.path.join(C['out_dir'], f'ranklab_cands_{SHARD}.parquet'), index=False)
        Rq = pd.DataFrame(qrow); Rq.to_parquet(os.path.join(C['out_dir'], f'ranklab_queries_{SHARD}.parquet'), index=False)
        log(f'{qi + 1}/{len(sids)}', 'truth generated', int(Rq.truth_gen.sum()), f'| cands / q {Rq.n_cand.mean():.0f}', f'{Rq.sec.mean():.1f}s/q')
log('done')
'''
code = HEAD + core + BODY
Path('EXP/EXP002/dreamsfp/genlab_rank.py').write_text(code, encoding='utf-8')
compile(code, 'genlab_rank.py', 'exec')
print('written', len(code))
