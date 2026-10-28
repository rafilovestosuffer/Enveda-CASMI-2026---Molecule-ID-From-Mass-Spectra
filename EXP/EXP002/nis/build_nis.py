"""expA184 S0 builder (D-2026-10-28-05; plan reports/NEURAL_ISOMER_PLAN_2026-10-28.md sec. 3.2, kernel K1).

What: the FRAGX training population and its packed arrays.
- Positives: enveda-180 molecules, written as the pool structure of their train identity (pool SMILES / formula, so a
  positive looks exactly like a train-identity decoy), with >= 7 same-formula pool decoys after the exclusions.
- Exclusions, as positive AND decoy: rrf/build_train.excluded_keys() (imported unchanged: HOLD-180 truths + candidates by
  key / taut_key / ik14, HOLD mols ik14, all enveda-np-examples ik14) + NPX metric_key. Frozen-CV novel_holdout ik14:
  excluded as positive only. A pool structure is excluded when its key or its train-identity ik14 is excluded.
- Dedup: ik14 is unique by construction (asserted); two ik14 with one tautomer key are one pool structure, the first
  ik14 (sorted) is kept. Then the Murcko-scaffold 5 % dev split (seed 184; acyclic molecules form their own group each).
- Decoy pools per query: train identities (pool src & 1) and non-train pool structures (src == 2), the query itself
  removed, and for TRAIN queries the dev positives removed too (a dev truth is then never seen in training, as H truths
  are not). The 6 Morgan-nearest (r 2, 2048 bits) of each class are fixed here; `sample_decoys` draws the rest per
  epoch (train_fragx) and once with seed (184, qid) for the fixed dev lists (truth in column 0).
- Every valid pool structure of a formula group that holds a positive is featurized once (frag_atoms.fragments).
- Dev MFL baseline: frag_v7c.score_molecule (default cfg) on the same packed spectra the model sees.
Why packed arrays here (plan 3.2): the 4-vCPU loader must not enumerate fragments. Tokens are stored as (cut bond 1, cut
bond 2, root atom) and their atom sets are a flood fill in the collate (numba, a few ms per batch). That keeps the store
near 1 GB instead of ~4 GB of explicit atom lists, so it fits a Kaggle GPU session (~30 GB RAM, forked loader workers
sharing memory-mapped .npy files). Spectra: first <= 8 valid enveda-180 spectra per molecule in file order, top 64
peaks (kept sorted by m/z), intensity / max. m/z is float32, NOT float16 as the plan says: float16 steps are ~0.5 Da at
m/z 1000 and would erase the 2-20 mDa delta bins (float32: < 0.1 mDa).
Asserts (any failure = STOP; plan sec. 6 checks 1-3, 7 and the S0 rule): no positive / decoy key or ik14 excluded; no
positive in novel_holdout; ik14 unique; dev / train disjoint by ik14 and scaffold; spectra enveda-180 only; every adduct
with >= 0.5 % of the positives' spectra or in the visible test has an explicit frag_atoms carrier entry.
Resumable: phases and Phase-B chunks already in --out (or in --resume-from) are skipped.
    python EXP/EXP002/nis/build_nis.py --out DIR [--limit 50] [--workers 4] [--resume-from DIR] [--budget-h 11]
Outputs: manifest.parquet, structs.parquet, store_*.npy, spec_*.npy, dec_*.npy, dev_*.npy, s0_counts.json, S0_DONE.
"""
import argparse
import importlib.util
import json
import pickle
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as pds

ROOT = Path(__file__).resolve().parents[3]


def _load(name, rel):
    m = sys.modules.get(name)
    if m is not None and Path(getattr(m, '__file__', '') or '.').resolve() == (ROOT / rel).resolve():
        return m
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s)
    sys.modules[name] = m; s.loader.exec_module(m)
    return m


FA = _load('frag_atoms', 'EXP/EXP002/nis/frag_atoms.py')
FR = FA.FR
TRAIN = ROOT / 'data/raw/train.parquet'
TEST = ROOT / 'data/raw/test.parquet'
POOL = ROOT / 'data/external/v2pool/pool_meta.parquet'
TSTRUCT = ROOT / 'data/external/v2pool/train_structs.parquet'
NPX_LAB = ROOT / 'reports/val/npx_contract/val_labels.csv'
SEED, DEV_FRAC, N_DEC, MIN_DEC, NEAR = 184, 0.05, 24, 7, 6
MAX_SPEC, MAX_PEAKS = 8, 64
ADDUCT_MIN_SHARE = 0.005
CHUNK_STRUCTS = 4000
T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


# ------------------------------------------------------------------------------------------------ shared helpers ----
def pack_spectrum(mz, it):
    """Top MAX_PEAKS peaks by intensity (stable), sorted by m/z, intensity / max; None if no valid peak."""
    mz = np.asarray(mz, np.float64).ravel(); it = np.asarray(it, np.float64).ravel()
    n = min(len(mz), len(it)); mz, it = mz[:n], it[:n]
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0)
    if not ok.any():
        return None
    mz, it = mz[ok], it[ok]
    top = np.argsort(-it, kind='stable')[:MAX_PEAKS]
    top = top[np.argsort(mz[top], kind='stable')]
    return mz[top], it[top] / it[top].max()


def spec_record(mz, it, prec, adduct, mode, ce):
    p = pack_spectrum(mz, it)
    if p is None or not np.isfinite(prec):
        return None
    ce = np.asarray(ce if ce is not None else [], np.float64).ravel(); ce = ce[np.isfinite(ce)]
    pol = 1 if str(mode).lower().startswith('pos') else -1
    return (p[0], p[1], float(prec), float(ce.mean()) if len(ce) else 0.0, int(len(ce) > 0), pol, FA.adduct_id(adduct))


def spec_arrays(recs):
    S = len(recs); mz = np.zeros((S, MAX_PEAKS), np.float32); it = np.zeros((S, MAX_PEAKS), np.float16)
    npk = np.zeros(S, np.int16)
    for i, r in enumerate(recs):
        n = len(r[0]); mz[i, :n] = r[0]; it[i, :n] = r[1]; npk[i] = n
    col = lambda j, t: np.array([r[j] for r in recs], t)
    return dict(mz=mz, it=it, npk=npk, prec=col(2, np.float32), ce=col(3, np.float32), cek=col(4, np.int8),
                pol=col(5, np.int8), add=col(6, np.int16))


def spec_dicts_packed(sp, ids):
    """frag_v7c-style spectrum dicts from packed arrays (for the MFL baseline)."""
    out = []
    for i in ids:
        n = int(sp['npk'][i]); a = int(sp['add'][i])
        out.append(dict(mz=np.asarray(sp['mz'][i, :n], np.float64), it=np.asarray(sp['it'][i, :n], np.float64),
                        adduct=FA.ADDUCTS[a - 1] if a > 0 else None, prec=float(sp['prec'][i]), mode=int(sp['pol'][i])))
    return out


def sample_decoys(rng, near_t, near_n, pool_t, pool_n, n=N_DEC):
    """n // 2 train identities + the rest non-train pool structures; inside a class the Morgan-nearest fill half the
    quota (at most the NEAR stored ones), random members of the class the rest; a class with fewer members than its
    quota hands the shortfall to the other class (plan 3.2)."""
    near_t = near_t[near_t >= 0]; near_n = near_n[near_n >= 0]
    qt = min(n // 2, len(pool_t)); qn = min(n - qt, len(pool_n)); qt = min(n - qn, len(pool_t))
    out = []
    for near, pool, q in ((near_t, pool_t, qt), (near_n, pool_n, qn)):
        k = min(len(near), q - q // 2)
        rest = np.setdiff1d(pool, near[:k])
        out += [near[:k], rng.choice(rest, q - k, replace=False) if q > k else np.zeros(0, np.int64)]
    return np.concatenate(out).astype(np.int32)


def top1_expected(s):
    """Top-1 of the truth (column 0) with ties broken at random (expected value); NaN = lowest."""
    s = np.where(np.isfinite(s), s, -np.inf); m = s.max()
    return float(s[0] == m) / float((s == m).sum())


def load_arrays(d, prefix):
    return {p.stem[len(prefix):]: np.load(p, mmap_mode='r') for p in sorted(Path(d).glob(prefix + '*.npy'))}


def featurize_many(smiles):
    """frag_atoms.fragments for a list of SMILES (None = unparsable), then the CSR store arrays (same layout as S0)."""
    frs = []
    for s in smiles:
        try:
            frs.append(FA.fragments(s) if isinstance(s, str) and s else None)
        except Exception:
            frs.append(None)
    return frs


def store_arrays(frs):
    def csr(key, dtype, width=None):
        parts = [f[key] if f is not None else np.zeros((0,) + ((width,) if width else ()), dtype) for f in frs]
        off = np.zeros(len(frs) + 1, np.int64); off[1:] = np.cumsum([len(p) for p in parts])
        return off, (np.concatenate(parts).astype(dtype) if parts else np.zeros((0,) + ((width,) if width else ()), dtype))
    a_off, atom_x = csr('atom_x', np.int8, 6); b_off, bond_ab = csr('bond_ab', np.int16, 2); _, bond_x = csr('bond_x', np.int8, 3)
    t_off, t_mass = csr('t_mass', np.float32); _, t_lvl = csr('t_lvl', np.int8); _, t_cut = csr('t_cut', np.int16, 3)
    f_off, f_mass = csr('f_mass', np.float32); _, f_lvl = csr('f_lvl', np.int8)
    return dict(valid=np.array([f is not None for f in frs], np.int8), a_off=a_off, atom_x=atom_x, b_off=b_off,
                bond_ab=bond_ab, bond_x=bond_x, t_off=t_off, t_mass=t_mass, t_lvl=t_lvl, t_cut=t_cut, f_off=f_off,
                f_mass=f_mass, f_lvl=f_lvl)


def _save(out, prefix, arrs):
    for k, v in arrs.items():
        np.save(out / f'{prefix}{k}.npy', np.ascontiguousarray(v))


# ------------------------------------------------------------------------------------------------ phase A ----------
def phase_a(out, limit):
    p = out / 'pos_a.parquet'
    if p.exists():
        return pd.read_parquet(p), json.loads((out / 'counts_a.json').read_text())
    BT = _load('build_train', 'EXP/EXP002/rrf/build_train.py')
    ex = BT.excluded_keys() | set(pd.read_csv(NPX_LAB).metric_key.dropna())
    hold = set(json.load(open(ROOT / 'splits/cv_v1.json'))['novel_holdout_inchikey14'])
    ts = pd.read_parquet(TSTRUCT, columns=['inchikey14', 'sid'])
    pool = pd.read_parquet(POOL, columns=['key', 'smiles', 'formula', 'src', 'train_sid'])
    pool['ik14'] = pool.train_sid.map(dict(zip(ts.sid, ts.inchikey14)))          # NaN for non-train structures
    pool['prov'] = np.where((pool.src.values & 1) > 0, 1, 2).astype(np.int8)    # 1 train identity, 2 non-train pool
    bad = pool.key.isin(ex) | pool.ik14.isin(ex)
    ok = pool[~bad]
    e180 = set(pds.dataset(str(TRAIN)).to_table(filter=pc.field('ingest_lib') == 'enveda-180',
                                                columns=['inchikey14']).column(0).to_pylist())
    c = dict(n_enveda180_ik14=len(e180), n_excluded_keys=len(ex), n_holdout_ik14=len(hold), n_pool=len(pool),
             n_pool_excluded=int(bad.sum()))
    pos = ts[ts.inchikey14.isin(e180)].rename(columns={'inchikey14': 'ik14'}).merge(
        pool[(pool.src & 1) > 0][['train_sid', 'key', 'smiles', 'formula']], left_on='sid', right_on='train_sid')
    c['n_with_pool_row'] = len(pos)
    m = pos.ik14.isin(ex) | pos.key.isin(ex) | ~pos.key.isin(set(ok.key)); c['drop_excluded'] = int(m.sum()); pos = pos[~m]
    m = pos.ik14.isin(hold); c['drop_novel_holdout'] = int(m.sum()); pos = pos[~m]
    assert pos.ik14.is_unique, 'ik14 not unique'
    pos = pos.sort_values('ik14'); n0 = len(pos); pos = pos.drop_duplicates('key'); c['drop_same_key'] = n0 - len(pos)
    gsz = ok.groupby('formula').size()
    pos = pos[pos.formula.map(gsz).fillna(0).values - 1 >= MIN_DEC]; c['n_with_7_decoys'] = len(pos)
    if limit:
        pos = pos.sample(n=min(limit, len(pos)), random_state=SEED); c['limit'] = int(limit)
    pos = pos[['ik14', 'key', 'smiles', 'formula']].reset_index(drop=True)
    assert not (set(pos.ik14) | set(pos.key)) & ex and not set(pos.ik14) & hold
    cov = ok[ok.formula.isin(set(pos.formula))].sort_values(['formula', 'key']).reset_index(drop=True)
    cov[['key', 'ik14', 'smiles', 'formula', 'prov']].to_parquet(out / 'cov_a.parquet')
    c['n_covered_structs'] = len(cov); c['n_covered_by_prov'] = {int(k): int(v) for k, v in cov.prov.value_counts().items()}
    c['n_formula_groups'] = int(pos.formula.nunique())
    pos.to_parquet(p); (out / 'counts_a.json').write_text(json.dumps(c, indent=1))
    log('phase A', c)
    return pos, c


# ------------------------------------------------------------------------------------------------ phase C (spectra) -
def phase_c(out, pos):
    if (out / 'spec_mz.npy').exists():
        return json.loads((out / 'counts_c.json').read_text())
    ids = sorted(set(pos.ik14)); idx = {k: i for i, k in enumerate(pos.ik14)}
    recs = [[] for _ in range(len(pos))]; libs, adds, n_rows = set(), {}, 0
    cols = ['ingest_lib', 'inchikey14', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct',
            'ionization_mode', 'collision_energy_ev']
    flt = (pc.field('ingest_lib') == 'enveda-180') & pc.field('inchikey14').isin(ids)
    for b in pds.dataset(str(TRAIN)).to_batches(filter=flt, columns=cols, use_threads=False):
        d = b.to_pydict(); n_rows += b.num_rows; libs |= set(d['ingest_lib'])
        for a in d['adduct']:
            adds[a] = adds.get(a, 0) + 1
        for ik, mz, it, pr, ad, mo, ce in zip(d['inchikey14'], d['ms2_mzs'], d['ms2_normalized_intensities'],
                                              d['precursor_mz'], d['adduct'], d['ionization_mode'], d['collision_energy_ev']):
            r = recs[idx[ik]]
            if len(r) >= MAX_SPEC or mz is None or it is None:
                continue
            rec = spec_record(mz, it, pr if pr is not None else np.nan, ad, mo, ce)
            if rec is not None:
                r.append(rec)
    assert libs <= {'enveda-180'}, libs                                   # leak check 7
    assert TEST.exists(), f'visible test parquet missing ({TEST}): adduct coverage cannot be checked'
    test_adducts = set(pd.read_parquet(TEST, columns=['adduct']).adduct.dropna())
    share = {a: n / max(n_rows, 1) for a, n in sorted(adds.items(), key=lambda x: -x[1])}
    need = {a for a, s in share.items() if s >= ADDUCT_MIN_SHARE} | test_adducts
    missing = sorted(a for a in need if a not in FA.CARRIERS)
    assert not missing, f'adducts without an explicit carrier entry: {missing}'
    nsp = np.array([len(r) for r in recs]); off = np.zeros(len(recs) + 1, np.int64); off[1:] = np.cumsum(nsp)
    _save(out, 'spec_', spec_arrays([x for r in recs for x in r]))
    np.save(out / 'spec_q_off.npy', off)
    c = dict(n_spectrum_rows=n_rows, n_spectra_kept=int(nsp.sum()), n_pos_without_spectra=int((nsp == 0).sum()),
             spectra_per_pos=dict(mean=round(float(nsp.mean()), 2), n8=int((nsp == MAX_SPEC).sum())),
             adduct_share={a: round(s, 5) for a, s in share.items()}, test_adducts=sorted(test_adducts),
             adducts_needing_entry=sorted(need), unknown_adduct_spectra=int(sum(n for a, n in adds.items() if a not in FA.CARRIERS)))
    (out / 'counts_c.json').write_text(json.dumps(c, indent=1)); log('phase C', {k: c[k] for k in list(c)[:4]})
    return c


# ------------------------------------------------------------------------------------------------ dev split --------
def _scaffold(args):
    key, smi = args
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Scaffolds import MurckoScaffold
    RDLogger.DisableLog('rdApp.*')
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return 'bad:' + key
    s = MurckoScaffold.MurckoScaffoldSmiles(mol=m)
    return s if s else 'acyclic:' + key


def phase_split(out, pos, pool_map):
    p = out / 'manifest_a.parquet'
    if p.exists():
        return pd.read_parquet(p)
    nsp = np.diff(np.load(out / 'spec_q_off.npy'))
    pos = pos.assign(n_spec=nsp, qid=np.arange(len(pos)))
    pos['scaffold'] = list(pool_map(_scaffold, list(zip(pos.key, pos.smiles))))
    use = pos[pos.n_spec > 0]
    cnt = use.groupby('scaffold').size(); u = np.array(sorted(cnt.index)); u = u[np.random.default_rng(SEED).permutation(len(u))]
    dev, n, target = set(), 0, DEV_FRAC * len(use)
    for s in u:
        if n >= target:
            break
        dev.add(s); n += int(cnt[s])
    pos['split'] = np.where(pos.n_spec == 0, 'nospec', np.where(pos.scaffold.isin(dev), 'dev', 'train'))
    tr, dv = pos[pos.split == 'train'], pos[pos.split == 'dev']
    assert not set(tr.ik14) & set(dv.ik14) and not set(tr.scaffold) & set(dv.scaffold) and pos.ik14.is_unique  # check 3
    pos.to_parquet(p)
    log('split', pos.split.value_counts().to_dict())
    return pos


# ------------------------------------------------------------------------------------------------ phase B ----------
def _chunk(task):
    cid, path, S, Q, devpos = task
    if Path(path).exists():
        return cid
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    frs = featurize_many(S.smiles.tolist())
    fps = {}
    for sx, smi, f in zip(S.sidx, S.smiles, frs):
        if f is not None:
            fps[sx] = gen.GetFingerprint(Chem.MolFromSmiles(smi))
    valid = {sx for sx, f in zip(S.sidx, frs) if f is not None}
    qrec = []
    by_f = {f: g for f, g in S.groupby('formula', sort=False)}
    for qid, qs, f, split in zip(Q.qid, Q.sidx, Q.formula, Q.split):
        g = by_f[f]
        pt = np.array([s for s, pv in zip(g.sidx, g.prov) if pv == 1 and s in valid and s != qs
                       and (split == 'dev' or s not in devpos)], np.int32)
        pn = np.array([s for s, pv in zip(g.sidx, g.prov) if pv == 2 and s in valid and s != qs], np.int32)
        if qs not in valid or len(pt) + len(pn) < MIN_DEC:
            qrec.append((qid, False, None, None, pt, pn, None)); continue
        near = []
        for pl in (pt, pn):
            if len(pl):
                sim = np.asarray(DataStructs.BulkTanimotoSimilarity(fps[qs], [fps[s] for s in pl]))
                nr = pl[np.argsort(-sim, kind='stable')[:NEAR]]
            else:
                nr = np.zeros(0, np.int32)
            near.append(np.pad(nr, (0, NEAR - len(nr)), constant_values=-1).astype(np.int32))
        dl = None
        if split == 'dev':
            d = sample_decoys(np.random.default_rng([SEED, int(qid)]), near[0], near[1], pt, pn)
            dl = np.pad(np.concatenate([[qs], d]), (0, N_DEC + 1 - 1 - len(d)), constant_values=-1).astype(np.int32)
        qrec.append((qid, True, near[0], near[1], pt, pn, dl))
    pickle.dump(dict(sidx=S.sidx.values, frs=frs, q=qrec), open(str(path) + '.tmp', 'wb'))
    Path(str(path) + '.tmp').rename(path)
    return cid


def phase_b(out, man, cov, pool_map, budget_h):
    (out / 'chunks').mkdir(exist_ok=True)
    cov = cov.assign(sidx=np.arange(len(cov)))
    k2s = dict(zip(cov.key, cov.sidx))
    man = man.assign(sidx=man.key.map(k2s))
    assert man.sidx.notna().all()
    q = man[man.split.isin(['train', 'dev'])]
    devpos = set(man[man.split == 'dev'].sidx.astype(int))
    forms = sorted(set(q.formula)); tasks, cur, n = [], [], 0
    gsz = cov.groupby('formula').size()
    for f in forms:
        cur.append(f); n += int(gsz[f])
        if n >= CHUNK_STRUCTS or f == forms[-1]:
            fs = set(cur)
            tasks.append((len(tasks), out / 'chunks' / f'b{len(tasks):05d}.pkl', cov[cov.formula.isin(fs)],
                          q[q.formula.isin(fs)][['qid', 'sidx', 'formula', 'split']].astype({'sidx': int}),
                          devpos & set(cov[cov.formula.isin(fs)].sidx)))
            cur, n = [], 0
    todo = [t for t in tasks if not t[1].exists()]
    log(f'phase B: {len(tasks)} chunks, {len(todo)} to do, {len(cov)} structures')
    for i, cid in enumerate(pool_map(_chunk, todo)):
        if (i + 1) % 10 == 0 or i + 1 == len(todo):
            log(f'  chunk {i + 1}/{len(todo)}')
        if time.time() - T0 > budget_h * 3600:
            log('BUDGET reached in phase B; rerun with --resume-from this output'); sys.exit(3)
    return man, cov, [t[1] for t in tasks]


def merge_b(out, man, cov, paths):
    frs = [None] * len(cov); Qn = len(man)
    near_t = np.full((Qn, NEAR), -1, np.int32); near_n = near_t.copy(); keep = np.zeros(Qn, bool)
    pt, pn = [np.zeros(0, np.int32)] * Qn, [np.zeros(0, np.int32)] * Qn; dev = {}
    for p in paths:
        d = pickle.load(open(p, 'rb'))
        for sx, f in zip(d['sidx'], d['frs']):
            frs[sx] = f
        for qid, ok, a, b, x, y, dl in d['q']:
            keep[qid] = ok; pt[qid], pn[qid] = x, y
            if ok:
                near_t[qid], near_n[qid] = a, b
            if dl is not None:
                dev[qid] = dl
    st = store_arrays(frs); _save(out, 'store_', st)
    cov = cov.assign(valid=st['valid'], n_frag=[f['n_frag'] if f else 0 for f in frs]); cov.to_parquet(out / 'structs.parquet')
    off = lambda L: np.concatenate([[0], np.cumsum([len(x) for x in L])]).astype(np.int64)
    _save(out, 'dec_', dict(near_t=near_t, near_n=near_n, pt_off=off(pt), pt=np.concatenate(pt).astype(np.int32),
                            pn_off=off(pn), pn=np.concatenate(pn).astype(np.int32)))
    man = man.assign(keep=keep)
    dq = np.array(sorted(dev), np.int32)
    np.save(out / 'dev_qid.npy', dq); np.save(out / 'dev_list.npy', np.stack([dev[q] for q in dq]) if len(dq) else np.zeros((0, N_DEC + 1), np.int32))
    return man, cov, st


def _mfl_task(args):
    qid, sd, smiles = args
    return qid, [np.nan if v is None else v for v in FR.score_molecule(sd, smiles, cache=_MFL_CACHE)]


_MFL_CACHE = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=4); ap.add_argument('--resume-from', default='')
    ap.add_argument('--budget-h', type=float, default=11.0)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.resume_from and Path(a.resume_from).exists():
        for f in Path(a.resume_from).rglob('*'):
            dst = out / f.relative_to(a.resume_from)
            if f.is_file() and not dst.exists() and not f.name.endswith('.tmp'):
                dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, dst)
    if (out / 'S0_DONE').exists():
        log('S0 already complete'); return
    import multiprocessing as mp
    pool = mp.get_context('fork' if sys.platform != 'win32' else 'spawn').Pool(a.workers) if a.workers > 1 else None
    pool_map = (lambda f, xs: pool.imap(f, xs, chunksize=1)) if pool else map
    FA.fragments('CCOC(=O)c1ccccc1O'); FR.warmup()           # compile the numba kernels before forking
    pos, ca = phase_a(out, a.limit)
    cc = phase_c(out, pos)
    man = phase_split(out, pos, lambda f, xs: (pool.imap(f, xs, chunksize=256) if pool else map(f, xs)))
    cov = pd.read_parquet(out / 'cov_a.parquet')
    man, cov, paths = phase_b(out, man, cov, pool_map, a.budget_h)
    man, cov, st = merge_b(out, man, cov, paths)
    # ---- final asserts (leak checks 1-3) on what can actually be sampled
    BT = _load('build_train', 'EXP/EXP002/rrf/build_train.py')
    ex = BT.excluded_keys() | set(pd.read_csv(NPX_LAB).metric_key.dropna())
    hold = set(json.load(open(ROOT / 'splits/cv_v1.json'))['novel_holdout_inchikey14'])
    used = man[man.keep]
    assert not set(cov.key) & ex and not set(cov.ik14.dropna()) & ex, 'excluded structure in the decoy store'
    assert not set(used.ik14) & ex and not set(used.key) & ex and not set(used.ik14) & hold
    tr, dv = used[used.split == 'train'], used[used.split == 'dev']
    assert not set(tr.ik14) & set(dv.ik14) and not set(tr.scaffold) & set(dv.scaffold)
    o, D = np.load(out / 'dec_pt_off.npy'), np.load(out / 'dec_pt.npy')   # train pools never hold a dev truth
    isdev = np.zeros(len(cov), bool); isdev[dv.sidx.astype(int).values] = True
    trq = np.zeros(len(o) - 1, bool); trq[tr.qid.values] = True
    assert not isdev[D[trq[np.repeat(np.arange(len(o) - 1), np.diff(o))]]].any(), 'dev truth in a train decoy pool'
    man.to_parquet(out / 'manifest.parquet')
    # ---- dev MFL baseline (frag_v7c default, same packed spectra)
    sp = load_arrays(out, 'spec_'); qoff = np.load(out / 'spec_q_off.npy')
    dq = np.load(out / 'dev_qid.npy'); dl = np.load(out / 'dev_list.npy'); smi = cov.smiles.values
    tasks = [(int(q), spec_dicts_packed(sp, range(qoff[q], qoff[q + 1])), [smi[s] for s in row if s >= 0])
             for q, row in zip(dq, dl)]
    mfl = np.full(dl.shape, np.nan, np.float32)
    pos_of = {int(q): i for i, q in enumerate(dq)}
    for qid, sc in (pool.imap(_mfl_task, tasks, chunksize=16) if pool else map(_mfl_task, tasks)):
        mfl[pos_of[qid], :len(sc)] = sc
    np.save(out / 'dev_mfl.npy', mfl)
    if pool:
        pool.close()
    ldev = (dl >= 0).sum(1)
    t1 = np.array([top1_expected(mfl[i, :ldev[i]]) for i in range(len(dl))])
    nf = cov[cov.valid > 0].n_frag.values
    prov = cov.prov.values
    dec = np.where(dl[:, 1:] >= 0, prov[np.maximum(dl[:, 1:], 0)], 0)
    c = dict(rule='D-2026-10-28-05', phase_a=ca, phase_c=cc,
             n_queries=dict(train=int((used.split == 'train').sum()), dev=int((used.split == 'dev').sum()),
                            dropped_unparsable_or_few_decoys=int((~man.keep & man.split.isin(['train', 'dev'])).sum()),
                            no_spectra=int((man.split == 'nospec').sum())),
             n_scaffolds=dict(train=int(tr.scaffold.nunique()), dev=int(dv.scaffold.nunique())),
             structs=dict(n=len(cov), valid=int(cov.valid.sum()), frag_mean=round(float(nf.mean()), 1) if len(nf) else 0,
                          frag_capped_256=round(float((nf > FA.MAX_TOK).mean()), 4) if len(nf) else 0,
                          tokens=int(st['t_mass'].shape[0]), fragments=int(st['f_mass'].shape[0])),
             pools=dict(train_identity_mean=round(float(np.diff(np.load(out / 'dec_pt_off.npy'))[used.qid].mean()), 1),
                        nontrain_mean=round(float(np.diff(np.load(out / 'dec_pn_off.npy'))[used.qid].mean()), 1)),
             dev=dict(n=len(dl), list_size_mean=round(float(ldev.mean()), 2), decoy_train_identity_share=round(float((dec == 1).sum() / max((dec > 0).sum(), 1)), 4),
                      mfl_top1=round(float(t1.mean()), 4) if len(t1) else None,
                      random_top1=round(float((1 / ldev).mean()), 4) if len(ldev) else None),
             secs=round(time.time() - T0))
    (out / 's0_counts.json').write_text(json.dumps(c, indent=1))
    (out / 'S0_DONE').write_text('ok\n')
    log('S0 DONE', json.dumps({k: c[k] for k in ('n_queries', 'structs', 'dev')}))


if __name__ == '__main__':
    main()
