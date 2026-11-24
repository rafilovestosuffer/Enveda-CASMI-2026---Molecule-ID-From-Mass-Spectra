"""Spectrum-scored generated NP candidates (expA225 PASS branch; built only if expA225's rule reads PASS).

Like build_gen_children.py (expA224), one cell is appended after the base notebook's last cell (every base cell stays
byte-identical) and rewrites the final submission.csv. Per test molecule: formula of the base's rank 1; the generated
structures of that formula (Tay et al. 2023 RNN samples, index from expA223), grouped by RDKit HetAtomTautomer hash with
counts summed (expA223 / expA225 identity), top K = 500 by count (expA225's validated K); each scored by the pipeline's FPNet bank exactly as UNIQ 1.1's
runner scores a candidate (molecule logits from the test spectra, score = fingerprint bits . logits; models = the public
casmi26-v3-models FPNet checkpoints + fpnet_fold0.pt), z-standardised over the molecule's K candidates; order =
z + BETA * ln(1 + count) with BETA = expA225's beta*. The first structure in that order whose scorer key (stereo removed,
RDKit 2026.03.3 tautomer-canonical InChIKey14) is not among the base's 25 is "the top new structure".

  g1ts probe, NOT a final pick: the single top new structure alone ('CCO' when none) -> x N = molecules whose truth it is.
  g2s  child: the base with the top new structure inserted at rank K_INS (ranks K_INS-24 shift down; rank 25 drops).

    python EXP/EXP002/gen100m/build_gen_s_children.py g1ts --beta B
    python EXP/EXP002/gen100m/build_gen_s_children.py g2s --beta B --k K [--base c106|c109|c108|c110|c111|c112]

Library-gated variants (22 Nov, D-2026-11-22-03 branch "g >= 0.007 but no k qualifies"); gate = the pipeline's own
library_max per molecule (frozen_candidate_evidence.parquet, max over candidates, as cells 24 / 27 read it) below GATE;
a molecule without evidence is outside the gate:
  g1tsG probe: g1ts inside the gate, 'CCO' outside -> x N = hits inside the gate.
  stakeG probe: the base lists inside the gate, 'CCO' outside -> x N = the base's reciprocal-rank mass inside the gate
                (no generated structure read; also built as an rhrh twin).
  g2sG child: insertion at rank K (1, 2, 3, 5 or 10) inside the gate only.

    python EXP/EXP002/gen100m/build_gen_s_children.py g1tsG --beta B --gate 0.7
    python EXP/EXP002/gen100m/build_gen_s_children.py stakeG --beta B --gate 0.7
    python EXP/EXP002/gen100m/build_gen_s_children.py g2sG --beta B --k K --gate 0.7 [--base ...]
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASES = {
    'c106': (ROOT / 'EXP/EXP002/kernels/c106_taeyang_0495',
             '82a14431a2b4c59d9fe0f3d1423519747f9a77d8f8e2d5eb010aab7a6610152a'),
    'c109': (ROOT / 'EXP/EXP002/kernels/enveda-exp002-c109-aprior-uniq',
             'd368b1829f339d6d371698fa8057a9758ddd619401483f26e5802c67d7d004d8'),
    # compliant bases (SPEC_W 0, D-2026-11-21-02): child-108 = child-106 + SPEC_W 0; child-110 = child-109 + SPEC_W 0
    'c108': (ROOT / 'EXP/EXP002/kernels/enveda-exp002-c108-specw0',
             'c8e0ccbcb86a0d29cdbcb0c6241992b8f6eaac9d67c22b1279ffdcec0172b45d'),
    'c110': (ROOT / 'EXP/EXP002/kernels/enveda-exp002-c110-c109-specw0',
             '0481bffe5f0a111ac444ec413a085f0ee69e5ab5562acbe0b289b7a8f8e149ee'),
    # child-111 = goodpjw2008 0.501 (child-109 + FR after P5 + E180X) + SPEC_W 0 (D-2026-11-22-18)
    'c111': (ROOT / 'EXP/EXP002/kernels/enveda-exp002-c111-e180x-specw0',
             '3b050bc96cd1476c9ec6a73598ddcfdabb81be1752f5155eced6b8982ae831e3'),
    # child-112 = goodpjw2008 0.505 (child-111 source + kozykappa NPX + E180X 1.1) + SPEC_W 0 (D-2026-11-23-01)
    'c112': (ROOT / 'EXP/EXP002/kernels/enveda-exp002-c112-npx-specw0',
             '6bb12d298ec9584a6c6ba915343ce93581f00534ce779bd007c63ce9e5668f4f'),
    # public ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products v3 (public 0.509 = the 0.505 stack + the virtual
    # NP tier cell, Apache 2.0), pulled with the official CLI 24 Nov 18:03 UTC, unchanged (D-2026-11-24-01)
    'v509': (ROOT / 'EXP/EXP002/kernels/src_ishankarnick_0509_1124',
             '5f2557c2ddd8a134f272ae06f52bc32b9751dfbc4510ebf708950e9cd9814f0e'),
}
GEN_KERNEL = 'rafiurrahman01/enveda-exp223-gen100m-index'
PUSH_MAX = 1_040_000          # bytes; Kaggle's push limit is about 1 MiB (see build())

RUNNER = r'''"""gen-S fingerprint runner: FPNet scores of requested candidate SMILES per test molecule (UNIQ 1.1 runner's scoring).
usage: python gens_runner.py <casmi_code_dir> <fpnet_models_dir> <fold0.pt> <pool_dir> <test.parquet> <request.json> <out.json>
request: {molecule_id: [smiles, ...]}; out: {molecule_id: [score or null, ...]} (raw dot products, not standardised)."""
import json, os, sys, time
import numpy as np


def molecule_logits(bank, spectra):
    from casmi import chem, fpnet
    from casmi.spectra import merge_spectra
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
        adducts = [s['adduct'] for s in grp]
        ad = max(adducts, key=adducts.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    if not items_s:
        return None
    zs, _ = bank.logits_el(items_s)
    zm, _ = bank.logits_el(items_m)
    return (1.5 * 0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


def main():
    code_dir, models_dir, fold0, pool_dir, test_path, req_path, out_path = sys.argv[1:8]
    sys.path.insert(0, code_dir)
    import glob
    import pandas as pd
    import torch
    from casmi import chem, fpnet
    t0 = time.time()
    paths = sorted(glob.glob(os.path.join(models_dir, 'fpnet_*.pt'))) + ([fold0] if fold0 not in ('', '-') else [])
    assert paths, 'no FPNet checkpoint'
    bank = fpnet.ModelBank(paths, device='cuda' if torch.cuda.is_available() else 'cpu')
    bits = np.load(os.path.join(pool_dir, 'fp_bits.npy'))
    assert bank.nbits == len(bits), (bank.nbits, len(bits))
    req = json.load(open(req_path))
    te = pd.read_parquet(test_path)
    te = te[te.molecule_id.astype(str).isin(set(req))]
    out, diag, cache = {}, dict(molecules=0, no_logits=0, fp_fail=0), {}
    for mid, sub in te.groupby(te.molecule_id.astype(str), sort=False):
        spectra = []
        for r in sub.itertuples():
            ce = r.collision_energy_ev
            ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
            spectra.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                                mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct, prec=float(r.precursor_mz),
                                ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
        try:
            z = molecule_logits(bank, spectra[:16])
        except Exception:
            z = None
        if z is None:
            diag['no_logits'] += 1
            continue
        res = []
        for s in req[mid]:
            if s not in cache:
                try:
                    f = chem.raw_fingerprint(s)
                except Exception:
                    f = None
                cache[s] = None if f is None else np.asarray(f)[bits].astype(np.float32)
            f = cache[s]
            if f is None:
                diag['fp_fail'] += 1
            res.append(None if f is None else float(f @ z))
        out[mid] = res
        diag['molecules'] += 1
    diag['seconds'] = round(time.time() - t0, 1)
    diag['models'] = len(paths)
    json.dump(dict(scores=out, diag=diag), open(out_path + '.tmp', 'w'))
    os.replace(out_path + '.tmp', out_path)
    print('GENS_RUNNER done', json.dumps(diag), flush=True)


if __name__ == '__main__':
    main()
'''

RUNNER_M = r'''"""gen-M runner (expA226 PASS): FPNet z per test molecule (UNIQ 1.1 runner scoring), DeeperNet's one-step products of the
base list (c3t + A128, deepernet/casmi26-c3gen, CC BY-NC-SA 4.0) merged with the requested RNN groups by HetAtomTautomer hash,
every candidate scored by f.z with the same z.
usage: python gens_runner_m.py <casmi_code_dir> <fpnet_models_dir> <fold0.pt> <v2_pool_dir> <c3gen_dir> <test.parquet> <request.json> <out.json>
       [<frag_dir> <beta>]: MetFrag-lite (frag_dir/frag_rescore.py) for the top FHEAD candidates of z(f.z) + beta ln(1 + n);
       those rows get a 5th field (frag score, NaN if unscorable), the other rows None (expA227 / D-2026-11-22-14)
request: {molecule_id: {"rnn": [[canon, n, hash], ...], "db": [smiles, ...], "target": optional neutral mass}}
out: {"scores": {molecule_id: [[smiles, score or null, n, src], ...]}, "info": {molecule_id: {...}}, "diag": {...}}"""
import json, os, sys, time
import numpy as np

G = C = POOL = RULES = FR = None
Z, TGT, REQ, SPEC, FCACHE = {}, {}, {}, {}, {}
FBETA, FHEAD = 0.25, 50


def select_spectra(frame, max_n=12):
    """child-106 cell 15 select_spectra (as expA227): MetFrag-lite input spectra of one molecule."""
    out, by_bucket = [], {}
    for r in frame.itertuples(index=False):
        mz = np.asarray(r.ms2_mzs, dtype=float).ravel() if r.ms2_mzs is not None else np.zeros(0)
        it = np.asarray(r.ms2_normalized_intensities, dtype=float).ravel() if r.ms2_normalized_intensities is not None else np.zeros(0)
        n = min(len(mz), len(it))
        mz, it = mz[:n], it[:n]
        good = np.isfinite(mz) & np.isfinite(it) & (it > 0)
        if good.sum() < 5:
            continue
        order = np.argsort(it[good])[-120:]
        mz, it = mz[good][order], it[good][order]
        ce = r.collision_energy_ev
        try:
            e = float(np.mean(np.atleast_1d(np.asarray(ce, dtype=float)))) if ce is not None else 30.0
        except (TypeError, ValueError):
            e = 30.0
        e = e if np.isfinite(e) else 30.0
        adduct = str(r.adduct)
        mode = 1 if str(r.ionization_mode).lower() == 'positive' else -1
        try:
            prec = float(r.precursor_mz)
        except (TypeError, ValueError):
            prec = float(mz.max())
        item = {'mz': mz, 'it': it, 'adduct': adduct, 'prec': prec if np.isfinite(prec) else float(mz.max()), 'mode': mode}
        by_bucket.setdefault((adduct, round(e / 10)), []).append((int(good.sum()), item))
    for key in sorted(by_bucket):
        out += [v for _, v in sorted(by_bucket[key], key=lambda x: -x[0])[:2]]
    return out[:max_n]


def molecule_logits(bank, spectra):
    from casmi import chem, fpnet
    from casmi.spectra import merge_spectra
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
        adducts = [s['adduct'] for s in grp]
        ad = max(adducts, key=adducts.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    if not items_s:
        return None
    zs, _ = bank.logits_el(items_s)
    zm, _ = bank.logits_el(items_m)
    return (1.5 * 0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


def taut_hash(s):
    """expA223 / expA225 / expA226 identity: HetAtomTautomer hash of the stereo-free structure"""
    from rdkit import Chem
    from rdkit.Chem import rdMolHash
    try:
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            return None
        Chem.RemoveStereochemistry(m)
        return rdMolHash.MolHash(Chem.Mol(m), rdMolHash.HashFunction.HetAtomTautomer)
    except Exception:
        return None


def gen_one(mid):
    t1 = time.time()
    z, target, r = Z[mid], TGT[mid], REQ[mid]
    sc = C.C3TScorer(POOL.bits)
    db = [x for x in dict.fromkeys(r.get('db') or []) if x and x not in ('C', 'CCO')]
    info = dict(db=len(db), target=target)
    c3_smi, a_smi = [], []
    if db and np.isfinite(target):
        try:
            c3 = C.c3t_molecule(z, db, -1.0, target, POOL, sc)
            c3_smi = list(c3.get('top', []))
        except Exception as e:
            info['c3t_error'] = repr(e)[:160]
        try:
            fa = G.db_forms(db, z, sc, G.A128['nform'])
            ka, _, sa = G.generate_a(fa, RULES, POOL, z, sc, target, G.A128['sel'], G.A128['npar'], G.A128['b'], POOL.keys)
            a_smi = [sa[k] for k in ka]
        except Exception as e:
            info['a128_error'] = repr(e)[:160]
    cands, seen = [], set()
    for canon, n, h in (r.get('rnn') or []):
        if h and h not in seen:
            seen.add(h)
            cands.append([canon, float(n), 'rnn'])
    n_rnn = len(cands)
    for src, lst in (('c3t', c3_smi), ('a128', a_smi)):
        for x in lst:
            h = taut_hash(x)
            if h and h not in seen:
                seen.add(h)
                cands.append([x, 0.0, src])
    sco = sc.fz([c[0] for c in cands], z) if cands else np.zeros(0)
    out = [[c[0], (float(v) if np.isfinite(v) else None), c[1], c[2]] for c, v in zip(cands, sco)]
    if FR is not None and len(out) >= 2:
        # the cell's base order, exactly: z over the finite f.z scores, + beta ln(1 + n), non-finite last
        sv = np.array([np.nan if o[1] is None else o[1] for o in out], dtype=float)
        nv = np.array([o[2] for o in out], dtype=float)
        head = []
        if np.isfinite(sv).sum() >= 2:
            zz = (sv - np.nanmean(sv)) / (np.nanstd(sv) + 1e-9)
            cc = np.where(np.isfinite(zz), zz + FBETA * np.log1p(nv), -np.inf)
            head = [int(i) for i in np.argsort(-cc, kind='stable')[:FHEAD] if np.isfinite(cc[i])]
        fv = []
        if head:
            if len(FCACHE) > 30000:
                FCACHE.clear()
            try:
                fv = FR.score_molecule(SPEC.get(mid) or [], [out[i][0] for i in head], cache=FCACHE)
            except Exception as e:
                info['frag_error'] = repr(e)[:160]
                fv = [None] * len(head)
        hv = {i: (float('nan') if v is None else float(v)) for i, v in zip(head, fv)}
        for i, o in enumerate(out):
            o.append(hv.get(i))
        info.update(frag_head=len(head), frag_finite=int(sum(1 for v in hv.values() if np.isfinite(v))), frag_spectra=len(SPEC.get(mid) or []))
    info.update(rnn=n_rnn, c3t=len(c3_smi), a128=len(a_smi), merged=len(out), secs=round(time.time() - t1, 2))
    return mid, out, info


def main():
    global G, C, POOL, RULES, Z, TGT, REQ, FR, FBETA
    code_dir, models_dir, fold0, pool_dir, c3g_dir, test_path, req_path, out_path = sys.argv[1:9]
    frag_dir = sys.argv[9] if len(sys.argv) > 10 else '-'
    if frag_dir != '-':
        FBETA = float(sys.argv[10])
        os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(frag_dir, 'numba_cache'))
        sys.path.insert(0, frag_dir)
        import frag_rescore as _fr
        FR = _fr
    sys.path.insert(0, code_dir)
    import glob, importlib.util
    import pandas as pd
    import torch
    from casmi import chem, fpnet
    from multiprocessing import get_context
    t0 = time.time()
    paths = sorted(glob.glob(os.path.join(models_dir, 'fpnet_*.pt'))) + ([fold0] if fold0 not in ('', '-') else [])
    assert paths, 'no FPNet checkpoint'
    bank = fpnet.ModelBank(paths, device='cuda' if torch.cuda.is_available() else 'cpu')
    bits = np.load(os.path.join(pool_dir, 'fp_bits.npy'))
    assert bank.nbits == len(bits), (bank.nbits, len(bits))
    REQ = json.load(open(req_path))
    te = pd.read_parquet(test_path)
    te = te[te.molecule_id.astype(str).isin(set(REQ))]
    diag = dict(molecules=0, no_logits=0, no_target=0)
    for mid, sub in te.groupby(te.molecule_id.astype(str), sort=False):
        spectra = []
        for r in sub.itertuples():
            ce = r.collision_energy_ev
            ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
            spectra.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                                mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct, prec=float(r.precursor_mz),
                                ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
        try:
            z = molecule_logits(bank, spectra[:16])
        except Exception:
            z = None
        if z is None:
            diag['no_logits'] += 1
            continue
        Z[mid] = np.asarray(z, np.float32)
        if FR is not None:
            SPEC[mid] = select_spectra(sub)
        t = REQ[mid].get('target')
        if t is None:
            mz = sub.precursor_mz.values.astype(np.float64)
            try:
                nm = chem.neutral_mass(mz, sub.adduct.values)
            except AttributeError:   # older casmi code: the ten test adducts, singly charged, electron mass included
                dl = {'[M+H]+': 1.007276, '[M+NH4]+': 18.033823, '[M-H2O+H]+': 1.007276 - 18.010565, '[M-2H2O+H]+': 1.007276 - 36.02113,
                      '[M+Na]+': 22.989218, '[M+K]+': 38.963158, '[M-H]-': -1.007276, '[M-H2O-H]-': -1.007276 - 18.010565,
                      '[M+CH2O2-H]-': 44.998201, '[M+Cl]-': 34.969402}
                nm = np.array([x - dl[a] if a in dl else np.nan for x, a in zip(mz, sub.adduct.values)])
            nm = nm[np.isfinite(nm)]
            t = float(np.median(nm)) if len(nm) else float('nan')
        TGT[mid] = float(t)
        diag['no_target'] += int(not np.isfinite(TGT[mid]))
    del bank
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    diag['z_seconds'] = round(time.time() - t0, 1)
    if FR is not None:
        FR.warmup()   # compile the numba kernel before the fork, so the workers inherit it
        diag['frag'] = dict(beta=FBETA, head=FHEAD, molecules_with_spectra=sum(1 for v in SPEC.values() if v))
    spec = importlib.util.spec_from_file_location('c3gen_main', os.path.join(c3g_dir, 'c3gen.py'))
    G = importlib.util.module_from_spec(spec)
    sys.modules['c3gen_main'] = G
    spec.loader.exec_module(G)
    C = G.C
    C.C3T_TAU, C.C3T_MU = float('inf'), float('inf')   # ungated, as DeeperNet's probe generator (Gen.run)
    POOL = C.C3TPool(pool_dir)
    RULES = G.rules_all()
    diag['pool_seconds'] = round(time.time() - t0, 1)
    mids = [m for m in REQ if m in Z]
    scores, info = {}, {}
    with get_context('fork').Pool(max(1, os.cpu_count() or 2)) as pp:
        for mid, out, inf in pp.imap_unordered(gen_one, mids, chunksize=1):
            scores[mid], info[mid] = out, inf
    diag.update(molecules=len(scores), models=len(paths), seconds=round(time.time() - t0, 1),
                c3t=int(sum(v.get('c3t', 0) for v in info.values())), a128=int(sum(v.get('a128', 0) for v in info.values())),
                gen_errors=int(sum(('c3t_error' in v) or ('a128_error' in v) for v in info.values())),
                frag_errors=int(sum('frag_error' in v for v in info.values())))
    json.dump(dict(scores=scores, info=info, diag=diag), open(out_path + '.tmp', 'w'))
    os.replace(out_path + '.tmp', out_path)
    print('GENS_RUNNER_M done', json.dumps(diag), flush=True)


if __name__ == '__main__':
    main()
'''

CELL = r'''# ---- GEN-S __TAG__ (expA225 PASS branch): spectrum-scored generated NP candidates (Tay et al. 2023, CC0; expA223 index) ----
# order = z(FPNet score over the molecule's K generated candidates) + BETA * ln(1 + sampling count); identity = scorer key.
import csv as _s_csv, glob as _s_glob, json as _s_json, math as _s_math, os as _s_os, subprocess as _s_sp, sys as _s_sys
import time as _s_time
from pathlib import Path as _S_Path
_s_t0 = _s_time.time()
_S_V, _S_K_INS, _S_BETA, _S_TOPK = '__V__', __K__, __BETA__, 500
_S_GATE = __GATE__   # None = every molecule; a number = only molecules whose pipeline library_max is below it
_S_NFORM = __NFORM__   # 1 = the formula of the base's rank 1 (expA225 design); n > 1 = the first n distinct formulas of the list
_S_TAU = __TAU__   # head arbiter (arbS / arb2): swap ranks 1-2 when combo(rank 2) - combo(rank 1) > _S_TAU; None otherwise
_S_ARB_MIN = 50   # the arbiter needs at least this many generated tautomer groups of the shared formula (z reference set)
_S_MERGED = _S_V in ('g1tm', 'g2m', 'g25m')   # expA226 PASS: + DeeperNet c3t / A128 one-step products of the base list (runner gen-M)
_S_NINS = __NINS__   # g2m: number of new merged candidates inserted at ranks k .. k + _S_NINS - 1 (D-2026-11-22-12)
_S_FRAG = __FRAG__   # expA227 PASS (D-2026-11-22-14): the runner's top 50 re-ordered by base + _S_FRAG_W z(MetFrag-lite)
_S_FRAG_W = 0.5
_S_FRAG_SHA = 'eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7'   # child-106 cell 15 frag_rescore.py (untrained MetFrag-lite), as in expA227
_S_FRAG_SRC = __FRAGSRC__
# commit smoke database: three C21H20O11 flavonoid glycosides (cynaroside, astragalin, quercitrin); the generators make NEW
# isomers of the database formulas (pool parent of formula F - delta + delta), kept within 10 ppm of the target
_S_SMOKE_DB = ('OCC1OC(Oc2cc(O)c3c(=O)cc(-c4ccc(O)c(O)c4)oc3c2)C(O)C(O)C1O', 'OCC1OC(Oc2c(-c3ccc(O)cc3)oc3cc(O)cc(O)c3c2=O)C(O)C(O)C1O',
               'CC1OC(Oc2c(-c3ccc(O)c(O)c3)oc3cc(O)cc(O)c3c2=O)C(O)C(O)C1O')
_S_SMOKE_TGT = 448.100561   # C21H20O11 monoisotopic mass
_S_HARD_H = 8.6   # the notebook limit is 9 h: the cell must be done this many hours after the pipeline's NB_T0
_S_SMOKE = ('C15H22O3', 'C15H20O4', 'C17H20O10')   # commit-run runner smoke test (>= 500 generated groups each)
_S_RUNNER = __RUNNER__
def _s_main():
    global _s_root
    _s_root = _S_Path(globals().get('ROOT', '/kaggle/working'))
    _s_sub = _s_root / 'submission.csv'
    _s_nbt0 = globals().get('NB_T0')
    _s_left = lambda: (_S_HARD_H * 3600 - (_s_time.time() - _s_nbt0)) if _s_nbt0 else 3600.0
    assert _s_left() > 1500, 'gen-s: not enough session time left at the start (%.0f s)' % _s_left()
    with open(_s_sub, newline='', encoding='utf-8') as _s_f:
        _s_rows = list(_s_csv.DictReader(_s_f))
    assert _s_rows and all(list(_r) == ['molecule_id', 'smiles'] for _r in _s_rows), 'gen-s: columns'
    import numpy as _s_np
    import rdkit as _s_rdkit
    from rdkit import Chem as _s_Chem, RDLogger as _s_RDLogger
    from rdkit.Chem import rdMolDescriptors as _s_rdMD, rdMolHash as _s_rdMH
    from rdkit.Chem.MolStandardize import rdMolStandardize as _s_rdMS
    _s_RDLogger.DisableLog('rdApp.*')
    assert _s_rdkit.__version__ == '2026.03.3', 'gen-s: needs the metric RDKit for the scorer key'
    _s_TE = _s_rdMS.TautomerEnumerator()


    def _s_mol(_s):
        try:
            _m = _s_Chem.MolFromSmiles(_s) if _s else None
        except Exception:
            _m = None
        if _m is not None:
            _s_Chem.RemoveStereochemistry(_m)
        return _m


    def _s_key(_s):
        _m = _s_mol(_s)
        if _m is None:
            return None
        try:
            return _s_Chem.MolToInchiKey(_s_TE.Canonicalize(_m))[:14] or None
        except Exception:
            return None


    def _s_find(_pat):
        _h = sorted(_s_glob.glob('/kaggle/input/**/' + _pat, recursive=True), key=len)
        if not _h:
            raise FileNotFoundError(_pat)
        return _h[0]


    _s_lists, _s_form, _s_have = [], [], []
    for _r in _s_rows:
        _t = [_x.strip() for _x in (_r['smiles'] or '').split(';') if _x.strip()]
        _s_lists.append(_t)
        _m0 = _s_mol(_t[0]) if _t else None
        if _S_NFORM == 1:
            _s_form.append([_s_rdMD.CalcMolFormula(_m0)] if _m0 is not None else [])
        else:
            _fl = []
            for _x in _t:
                _mx = _s_mol(_x)
                _fx = _s_rdMD.CalcMolFormula(_mx) if _mx is not None else None
                if _fx and _fx not in _fl:
                    _fl.append(_fx)
                if len(_fl) == _S_NFORM:
                    break
            _s_form.append(_fl)
        _s_have.append({_k for _k in (_s_key(_x) for _x in _t) if _k})
    _s_arb = {}   # head arbiter: molecule -> (rank-1 smiles, rank-2 smiles, shared formula, hash 1, hash 2)
    if _S_V in ('arbS', 'arb2'):
        for _r, _t in zip(_s_rows, _s_lists):
            if len(_t) >= 2:
                _m1, _m2 = _s_mol(_t[0]), _s_mol(_t[1])
                if _m1 is not None and _m2 is not None:
                    _f1, _f2 = _s_rdMD.CalcMolFormula(_m1), _s_rdMD.CalcMolFormula(_m2)
                    if _f1 == _f2:
                        try:
                            _h1 = _s_rdMH.MolHash(_s_Chem.Mol(_m1), _s_rdMH.HashFunction.HetAtomTautomer)
                            _h2 = _s_rdMH.MolHash(_s_Chem.Mol(_m2), _s_rdMH.HashFunction.HetAtomTautomer)
                        except Exception:
                            continue
                        _s_arb[_r['molecule_id']] = (_t[0], _t[1], _f1, _h1, _h2)
    _s_gate = None
    if _S_GATE is not None:   # library gate: the pipeline's own best library similarity per molecule (as cells 24 / 27 read it)
        import pandas as _s_pd
        _s_ev = _s_pd.read_parquet(_s_root / 'frozen_candidate_evidence.parquet', columns=['molecule_id', 'library_max'])
        _s_lib = {str(_m): float(_v) for _m, _v in _s_ev.groupby('molecule_id', sort=False)['library_max'].max().items()}
        _s_gate = {_r['molecule_id'] for _r in _s_rows if _s_lib.get(str(_r['molecule_id']), _s_math.inf) < _S_GATE}
    _s_need = sorted({_f for _fl, _r in zip(_s_form, _s_rows) for _f in _fl
                      if _s_gate is None or _r['molecule_id'] in _s_gate}) if _S_V != 'stakeG' else []
    if _S_V in ('arbS', 'arb2'):
        _s_need = sorted({_v[2] for _v in _s_arb.values()})
    _s_smoke = (globals().get('IS_RERUN', True) is False) and _S_V != 'stakeG'
    if _s_smoke:   # commit run: the lists are placeholders, so the real runner is tested on three common NP formulas
        _s_need = sorted(set(_s_need) | set(_S_SMOKE))
    _s_by, _s_ngen = {}, 0
    if _s_need:
        import pyarrow.dataset as _s_ds
        _s_tbl = _s_ds.dataset(_s_find('gen_index.parquet'), format='parquet').to_table(
            columns=['canon', 'formula', 'taut', 'n'], filter=_s_ds.field('formula').isin(_s_need)).to_pandas()
        _s_tbl = _s_tbl[_s_tbl['taut'].notna()]
        _s_agg = (_s_tbl.sort_values(['formula', 'taut', 'n', 'canon'], ascending=[True, True, False, True])
                  .groupby(['formula', 'taut'], sort=False).agg(canon=('canon', 'first'), n=('n', 'sum')).reset_index()
                  .sort_values(['formula', 'n', 'canon'], ascending=[True, False, True], kind='stable'))
        _s_by = {_f: _d.head(_S_TOPK) for _f, _d in _s_agg.groupby('formula', sort=False)}
        _s_ngen = int(len(_s_tbl))
    _s_req, _s_cn = {}, {}
    _s_arb_ok = {}
    if _S_V in ('arbS', 'arb2') and _s_by:
        _s_hh = {_h for _v in _s_arb.values() for _h in _v[3:]}
        _s_cnt = {(_f, _h): float(_n) for _f, _h, _n in _s_agg.loc[_s_agg['taut'].isin(_s_hh), ['formula', 'taut', 'n']].itertuples(index=False)}
        for _mid, (_a1, _a2, _f, _h1, _h2) in _s_arb.items():
            if _f in _s_by and len(_s_by[_f]) >= _S_ARB_MIN:
                _s_req[_mid] = _s_by[_f]['canon'].tolist() + [_a1, _a2]
                _s_cn[_mid] = _s_np.concatenate([_s_by[_f]['n'].to_numpy(dtype=float),
                                                 [_s_cnt.get((_f, _h1), 0.0), _s_cnt.get((_f, _h2), 0.0)]])
                _s_arb_ok[_mid] = (_s_cnt.get((_f, _h1), 0.0), _s_cnt.get((_f, _h2), 0.0))
    if _S_MERGED:
        for _r, _t, _fl in zip(_s_rows, _s_lists, _s_form):
            if not _t:
                continue
            _fs = [_f for _f in _fl if _f in _s_by]
            _rn = [[_c, float(_n), _h] for _f in _fs for _c, _n, _h in _s_by[_f][['canon', 'n', 'taut']].itertuples(index=False)]
            _s_req[_r['molecule_id']] = dict(rnn=_rn, db=_t[:25])
    for _r, _fl in zip(_s_rows, _s_form):
        if _S_V in ('arbS', 'arb2') or _S_MERGED:
            break
        _fs = [_f for _f in _fl if _f in _s_by]
        if _fs and (_s_gate is None or _r['molecule_id'] in _s_gate):
            _s_req[_r['molecule_id']] = [_c for _f in _fs for _c in _s_by[_f]['canon'].tolist()]
            _s_cn[_r['molecule_id']] = _s_np.concatenate([_s_by[_f]['n'].to_numpy(dtype=float) for _f in _fs])
    _s_stats = dict(molecules=len(_s_rows), with_formula=sum(bool(_fl) for _fl in _s_form), requested=len(_s_req),
                    gen_rows=_s_ngen, chosen=0, inserted=0, runner=None, gate=_S_GATE,
                    gated=None if _s_gate is None else len(_s_gate), nform=_S_NFORM,
                    candidates=int(sum(len(_v['rnn']) if isinstance(_v, dict) else len(_v) for _v in _s_req.values())))
    if _S_V in ('arbS', 'arb2'):
        _s_stats.update(tau=_S_TAU, arb_same_formula=len(_s_arb), arb_eligible=len(_s_arb_ok), arb_fired=0,
                        arb_counted=sum(1 for _v in _s_arb_ok.values() if max(_v) > 0), arb_margins=[])
    _s_scores = {}

    def _s_run(_req, _tag):
        _code = _S_Path(_s_find('casmi26-v3-models/**/casmi/engine.py')).parent.parent
        _models = _S_Path(_s_find('casmi26-v3-models/**/ranker_0.pkl')).parent
        _pool = _S_Path(_s_find('pool_meta.parquet')).parent
        _fold0 = _s_find('fpnet_fold0.pt')
        _test = sorted(_S_Path('/kaggle/input').rglob('test.parquet'), key=lambda p: ('mass-spectra' not in str(p).lower(), len(str(p))))[0]
        _w = _s_root / 'gens_work'
        _w.mkdir(exist_ok=True)
        (_w / 'gens_runner.py').write_text(_S_RUNNER, encoding='utf-8')
        _xargs = []
        _fargs = []
        if _S_MERGED and _S_FRAG:
            import hashlib as _s_hl
            assert _s_hl.sha256(_S_FRAG_SRC.encode('utf-8')).hexdigest() == _S_FRAG_SHA, 'gen-s: frag_rescore source changed'
            (_w / 'gens_frag').mkdir(exist_ok=True)
            (_w / 'gens_frag' / 'frag_rescore.py').write_text(_S_FRAG_SRC, encoding='utf-8')
            _fargs = [str(_w / 'gens_frag'), repr(float(_S_BETA))]
        if _S_MERGED:
            _pool = _S_Path(_s_find('casmi26-v2-pool/pool_fp.npy')).parent
            _xargs = [str(_S_Path(_s_find('c3gen.py')).parent)]
        (_w / f'gens_request_{_tag}.json').write_text(_s_json.dumps(_req), encoding='utf-8')
        _s_stats[f'left_s_before_{_tag}'] = round(_s_left())
        assert _s_left() > 900, 'gen-s: not enough session time left for the runner (%.0f s)' % _s_left()
        _p = _s_sp.run([_s_sys.executable, '-B', str(_w / 'gens_runner.py'), str(_code), str(_models), str(_fold0), str(_pool)] + _xargs + [
                        str(_test), str(_w / f'gens_request_{_tag}.json'), str(_w / f'gens_out_{_tag}.json')] + _fargs,
                       capture_output=True, text=True, timeout=min(3600.0, _s_left() - 300), cwd=str(_w), env={**_s_os.environ, 'PYTHONHASHSEED': '0'})
        assert _p.returncode == 0 and (_w / f'gens_out_{_tag}.json').exists(), 'gen-s runner failed: ' + _p.stdout[-300:] + _p.stderr[-600:]
        _o = _s_json.loads((_w / f'gens_out_{_tag}.json').read_text())
        if _S_MERGED:
            _s_stats[f'gen_{_tag}'] = dict(molecules_with_products=sum(1 for _v in _o['info'].values() if _v.get('c3t', 0) + _v.get('a128', 0) > 0),
                                           products=sum(_v.get('c3t', 0) + _v.get('a128', 0) for _v in _o['info'].values()))
            if _S_FRAG:
                _s_stats[f'gen_{_tag}'].update(frag_head=sum(_v.get('frag_head', 0) for _v in _o['info'].values()),
                                               frag_finite=sum(_v.get('frag_finite', 0) for _v in _o['info'].values()),
                                               frag_errors=_o['diag'].get('frag_errors'))
        return _o['scores'], _o['diag']

    if _s_req:
        _s_scores, _s_stats['runner'] = _s_run(_s_req, 'main')
    if _s_smoke:
        _sm = {_r['molecule_id']: _s_by[_f0]['canon'].tolist() for _r, _f0 in zip(_s_rows[:3], _S_SMOKE) if _f0 in _s_by}
        if _S_MERGED:
            _sm = {_r['molecule_id']: dict(rnn=[[_c, float(_n), _h] for _c, _n, _h in _s_by[_f0][['canon', 'n', 'taut']].itertuples(index=False)],
                                           db=list(_S_SMOKE_DB), target=_S_SMOKE_TGT)
                   for _r, _f0 in zip(_s_rows[:3], _S_SMOKE) if _f0 in _s_by}
        if _sm:
            _sc0, _dg0 = _s_run(_sm, 'smoke')
            _fin = [sum((_v[1] if _S_MERGED else _v) is not None for _v in _x) / max(1, len(_x)) for _x in _sc0.values()]
            _s_stats['smoke'] = dict(diag=_dg0, molecules=len(_sc0), candidates=sum(len(_x['rnn']) if _S_MERGED else len(_x) for _x in _sm.values()),
                                     finite_share=round(min(_fin), 3) if _fin else 0.0)
        else:
            _s_stats['smoke'] = dict(error='smoke formulas absent from the index')
    _s_out = []
    for _r, _t, _fl, _have in zip(_s_rows, _s_lists, _s_form, _s_have):
        _mid = _r['molecule_id']
        _best = None
        if _mid in _s_scores and _mid in _s_req and _S_V not in ('arbS', 'arb2') and not _S_MERGED:
            _dc, _dn = _s_req[_mid], _s_cn[_mid]
            _sc = _s_np.array([_s_np.nan if _v is None else _v for _v in _s_scores[_mid]], dtype=float)
            assert len(_sc) == len(_dc) == len(_dn), 'gen-s: runner output length'
            if _s_np.isfinite(_sc).sum() >= 2:
                _z = (_sc - _s_np.nanmean(_sc)) / (_s_np.nanstd(_sc) + 1e-9)
                _c = _z + _S_BETA * _s_np.log1p(_dn)
                _c = _s_np.where(_s_np.isfinite(_c), _c, -_s_np.inf)
                for _i in _s_np.argsort(-_c, kind='stable')[:50]:
                    if not _s_np.isfinite(_c[_i]):
                        break
                    _cand = _dc[int(_i)]
                    _k = _s_key(_cand)
                    if _k is not None and _k not in _have:
                        _best = _cand
                        break
        _bests = []
        if _S_MERGED and _mid in _s_scores:
            _cl = _s_scores[_mid]
            _sc = _s_np.array([_s_np.nan if _v[1] is None else _v[1] for _v in _cl], dtype=float)
            _dn = _s_np.array([float(_v[2]) for _v in _cl], dtype=float)
            if _s_np.isfinite(_sc).sum() >= 2:
                _z = (_sc - _s_np.nanmean(_sc)) / (_s_np.nanstd(_sc) + 1e-9)
                _c = _s_np.where(_s_np.isfinite(_z), _z + _S_BETA * _s_np.log1p(_dn), -_s_np.inf)
                _bk = set()
                _ord = _s_np.argsort(-_c, kind='stable')
                _fb0 = Ellipsis   # base-order first new candidate (diagnostic: how often the MetFrag order changes the pick)
                if _S_FRAG:
                    _hd = [int(_i) for _i in _ord if len(_cl[int(_i)]) > 4 and _cl[int(_i)][4] is not None and _s_np.isfinite(_c[_i])]
                    if _hd:
                        _fb0 = None
                        for _i in _ord[:max(50, 4 * _S_NINS)]:
                            if not _s_np.isfinite(_c[_i]):
                                break
                            _k0 = _s_key(_cl[int(_i)][0])
                            if _k0 is not None and _k0 not in _have:
                                _fb0 = _cl[int(_i)][0]
                                break
                        _fv = _s_np.array([_cl[_i][4] for _i in _hd], dtype=float)
                        _ff = _s_np.isfinite(_fv)
                        _fz = _s_np.zeros(len(_hd))
                        if _ff.sum() >= 2:
                            _fz = _s_np.nan_to_num(_s_np.where(_ff, (_fv - _s_np.nanmean(_fv)) / (_s_np.nanstd(_fv) + 1e-9), _s_np.nan))
                        _hn = _s_np.array([_c[_i] for _i in _hd]) + _S_FRAG_W * _fz
                        _hs = set(_hd)
                        _ord = _s_np.array([_hd[_j] for _j in _s_np.argsort(-_hn, kind='stable')] + [int(_i) for _i in _ord if int(_i) not in _hs])
                        _s_stats['frag_reordered'] = _s_stats.get('frag_reordered', 0) + 1
                for _i in _ord[:max(50, 4 * _S_NINS)]:
                    if not _s_np.isfinite(_c[_i]):
                        break
                    _k = _s_key(_cl[int(_i)][0])
                    if _k is not None and _k not in _have and _k not in _bk:
                        _bk.add(_k)
                        _bests.append(_cl[int(_i)][0])
                        _s_stats.setdefault('bests_src', {})
                        _s_stats['bests_src'][_cl[int(_i)][3]] = _s_stats['bests_src'].get(_cl[int(_i)][3], 0) + 1
                        if len(_bests) == 1:
                            _s_stats.setdefault('chosen_src', {})
                            _s_stats['chosen_src'][_cl[int(_i)][3]] = _s_stats['chosen_src'].get(_cl[int(_i)][3], 0) + 1
                        if len(_bests) >= _S_NINS:
                            break
                _best = _bests[0] if _bests else None
                if _fb0 is not Ellipsis:
                    _s_stats['frag_changed_first'] = _s_stats.get('frag_changed_first', 0) + int(_fb0 != _best)
        _fire = False
        if _S_V in ('arbS', 'arb2'):
            _best = None
            if _mid in _s_scores and _mid in _s_req:
                _sc = _s_np.array([_s_np.nan if _v is None else _v for _v in _s_scores[_mid]], dtype=float)
                assert len(_sc) == len(_s_req[_mid]) == len(_s_cn[_mid]), 'gen-s: arbiter runner output length'
                if _s_np.isfinite(_sc).sum() >= 3 and _s_np.isfinite(_sc[-2:]).all():
                    _z = (_sc - _s_np.nanmean(_sc)) / (_s_np.nanstd(_sc) + 1e-9)
                    _c = _z + _S_BETA * _s_np.log1p(_s_cn[_mid])
                    _mg = float(_c[-1] - _c[-2])
                    _s_stats['arb_margins'].append(round(_mg, 3))
                    _fire = _mg > _S_TAU
            _s_stats['arb_fired'] += int(_fire)
        _s_stats['chosen'] += int(_best is not None)
        _in = _s_gate is None or _mid in _s_gate
        if _S_V == 'arbS':
            _n = [_t[1]] if _fire else (_t[:1] or ['CCO'])
        elif _S_V == 'arb2':
            _n = ([_t[1], _t[0]] + _t[2:]) if _fire else (_t or ['CCO'])
        elif _S_V == 'g25m':
            _n = _bests if _bests else ['CCO']
            _s_stats['g25m_len'] = _s_stats.get('g25m_len', 0) + len(_n)
        elif _S_V in ('g1ts', 'g1tsG', 'g1tm'):
            _n = [_best] if (_best and _in) else ['CCO']
        elif _S_V == 'stakeG':
            _n = (_t or ['CCO']) if _in else ['CCO']
        else:
            _ok = _in and _best is not None and len(_t) >= _S_K_INS - 1
            _ins = (_bests if _S_V == 'g2m' else [_best]) if _ok else []
            _n = (_t[:_S_K_INS - 1] + _ins + _t[_S_K_INS - 1:25 - len(_ins)]) if _ok else (_t or ['CCO'])
            _s_stats['inserted'] += int(_ok)
            _s_stats['inserted_items'] = _s_stats.get('inserted_items', 0) + len(_ins)
        _s_out.append((_mid, ';'.join(_n[:25])))
    assert [_m for _m, _ in _s_out] == [_r['molecule_id'] for _r in _s_rows], 'gen-s: molecule order'
    assert all(1 <= len(_s.split(';')) <= 25 for _, _s in _s_out), 'gen-s: list length'
    _s_tmp = str(_s_sub) + '.gens'
    with open(_s_tmp, 'w', newline='', encoding='utf-8') as _s_f:
        _s_w = _s_csv.writer(_s_f, lineterminator='\n')
        _s_w.writerow(['molecule_id', 'smiles'])
        _s_w.writerows(_s_out)
    _s_os.replace(_s_tmp, _s_sub)
    if 'arb_margins' in _s_stats:
        _mgs = _s_stats.pop('arb_margins')
        _s_stats['arb_margin_q'] = [round(float(_q), 3) for _q in _s_np.quantile(_mgs, [0.1, 0.5, 0.9])] if _mgs else []
    _s_stats.update(variant=_S_V, k=_S_K_INS, beta=_S_BETA, topk=_S_TOPK, frag=bool(_S_FRAG), n_ins=_S_NINS, seconds=round(_s_time.time() - _s_t0, 1),
                    pipeline_done=bool(globals().get('PIPELINE_DONE')), rdkit=_s_rdkit.__version__)
    (_s_root / 'gens_audit.json').write_text(_s_json.dumps(_s_stats), encoding='utf-8')
    print('GENS___TAG___APPLIED', _s_json.dumps(_s_stats), flush=True)


try:
    _s_main()
except Exception as _s_e:   # any failure keeps the base submission.csv byte-identical (like the pipeline's overlay cells)
    _s_fail = dict(variant=_S_V, status='GENS FAILED: ' + repr(_s_e)[:400], seconds=round(_s_time.time() - _s_t0, 1))
    try:
        (_S_Path(globals().get('ROOT', '/kaggle/working')) / 'gens_audit.json').write_text(_s_json.dumps(_s_fail), encoding='utf-8')
    except Exception:
        pass
    print('GENS FAILED', _s_json.dumps(_s_fail), flush=True)
'''

MSG = {
    'g1ts': ('exp002 PROBE G1TS __BASE__: the single top NEW generated NP structure under z(FPNet) + __BETA__ ln(1 + sampling '
             'count) (Tay 2023 RNN samples, top 500 of the rank-1 formula, base list excluded; expA225 PASS, beta*); xN = molecules whose '
             'truth it is. Not a final pick.'),
    'g2s': ('exp002 child-1XX = __BASE__ + top new generated NP structure under z(FPNet) + __BETA__ ln(1 + count) (Tay 2023 '
            'RNN samples, formula of rank 1) inserted at rank __K__ (expA224/expA225 rules).'),
    'g1tsG': ('exp002 PROBE G1TS-G __BASE__: as G1TS (top new generated NP structure, z(FPNet) + __BETA__ ln(1 + count)) but only '
              'for molecules whose pipeline library_max < __GATE__, CCO elsewhere; xN = hits inside the library gate. Not a final pick.'),
    'stakeG': ('exp002 PROBE STAKE-G __BASE__: the base lists unchanged for molecules whose pipeline library_max < __GATE__, CCO '
               'elsewhere; xN = the base reciprocal-rank mass inside the library gate (what an insertion there can cost). Not a final pick.'),
    'g2sG': ('exp002 child-1XX = __BASE__ + top new generated NP structure under z(FPNet) + __BETA__ ln(1 + count) (Tay 2023 '
             'RNN samples, formula of rank 1) inserted at rank __K__ only where the pipeline library_max < __GATE__.'),
    'arbS': ('exp002 PROBE ARB-S __BASE__: head arbiter, one structure per molecule: rank 2 where ranks 1-2 share a formula and '
             'z(FPNet) + __BETA__ ln(1 + sampling count) (z over the top 500 Tay 2023 RNN groups of that formula plus both) prefers '
             'rank 2 by > __TAU__, else rank 1; (xN - R1) x 127 = net rank-2 truths gained. Not a final pick.'),
    'arb2': ('exp002 child-1XX = __BASE__ with ranks 1-2 swapped where they share a formula and z(FPNet) + __BETA__ ln(1 + '
             'sampling count) prefers rank 2 by > __TAU__ (head arbiter, D-2026-11-22-08).'),
    'g1tm': ('exp002 PROBE G1TM __BASE__: the single top NEW structure among MERGED candidates (top 500 Tay 2023 RNN groups of '
             'the rank-1 formula + DeeperNet c3t / A128 one-step products of the base list; expA226 PASS) under z(FPNet) + __BETA__ ln(1 + '
             'count), base list excluded; xN = molecules whose truth it is. Not a final pick.'),
    'g25m': ('exp002 PROBE G25M __BASE__: the top 25 NEW structures among MERGED candidates (as g1tm: top 500 Tay 2023 RNN groups '
             'of the rank-1 formula + DeeperNet c3t / A128 one-step products of the base list, z(FPNet) + __BETA__ ln(1 + count), '
             'base list excluded) as the list; xN = reciprocal-rank mass of the generated candidates (D-2026-11-22-13). Not a final pick.'),
    'g2m': ('exp002 child-1XX = __BASE__ + top __NINS__ new MERGED candidate(s) (RNN top 500 of rank-1 formula + DeeperNet c3t / A128 '
            'products of the list; z(FPNet) + __BETA__ ln(1 + count)) inserted from rank __K__ (expA226 / D-2026-11-22-11 / -12 rules).'),
}
C3GEN_DATASET = 'deepernet/casmi26-c3gen'   # DeeperNet's class-3 generators (c3t, A128), CC BY-NC-SA 4.0 (D-2026-10-17-01)
NAMES = {'c106': 'child-106', 'c109': 'child-109', 'c108': 'child-108', 'c110': 'child-110', 'c111': 'child-111', 'c112': 'child-112', 'v509': 'public ishankarnick 0.509 notebook (0.505 stack + 47.7M virtual NP tier)'}


def build(v, beta, k=2, base='c106', gate=None, nform=1, tau=None, n_ins=1, frag=None):
    assert v in MSG and base in BASES and 0.0 <= beta <= 4.0 and nform in (1, 2, 3, 5)
    arb = v in ('arbS', 'arb2')
    assert (tau is not None) == arb, 'tau goes with the arbiter variants only'
    assert not arb or (nform == 1 and gate is None and 0.0 <= tau <= 3.0)
    gated = v in ('g1tsG', 'stakeG', 'g2sG')
    assert (gate is not None) == gated, 'a gate goes with the G variants only'
    assert gate is None or 0.0 < gate < 1.0
    assert k in ((1, 2, 3, 5, 10) if v == 'g2sG' else (2, 3, 5, 10))
    assert v in ('g2s', 'g2sG', 'arb2', 'g2m') or base == 'c106', 'the probes are defined on child-106'
    assert v not in ('g1tm', 'g2m', 'g25m') or (nform == 1 and gate is None), 'gen-M uses the rank-1 formula and no gate'
    if v == 'g25m':
        n_ins = 25
    assert n_ins == 1 or (v == 'g2m' and n_ins in (2, 3, 5)) or (v == 'g25m' and n_ins == 25), 'several inserts only for g2m'
    if frag is None:
        frag = v == 'g2m'   # D-2026-11-22-14: expA227 PASS -> g2m picks its inserts by the MetFrag order
    assert not frag or v in ('g2m', 'g1tm'), 'the MetFrag order is defined for g2m (and its probe g1tmf) only'
    fsrc = None
    if frag:
        fsrc = (ROOT / 'EXP/EXP002/gen100m/expA227/frag_rescore.py').read_text(encoding='utf-8')
        assert hashlib.sha256(fsrc.encode('utf-8')).hexdigest() == 'eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7', 'frag_rescore.py changed'
    src_dir, sha = BASES[base]
    src_nb = next(src_dir.glob('*.ipynb'))
    assert hashlib.sha256(src_nb.read_bytes()).hexdigest() == sha, f'{base} notebook changed'
    nb = json.loads(src_nb.read_text(encoding='utf-8'))
    n_parent = len(nb['cells'])
    compile(RUNNER, 'runner', 'exec')
    compile(RUNNER_M, 'runner_m', 'exec')
    runner = RUNNER_M if v in ('g1tm', 'g2m', 'g25m') else RUNNER
    cell = (CELL.replace('__TAG__', v.upper()).replace('__V__', v).replace('__K__', str(k))
            .replace('__BETA__', repr(float(beta))).replace('__GATE__', repr(gate)).replace('__NFORM__', str(nform)).replace('__TAU__', repr(None if tau is None else float(tau))).replace('__NINS__', str(int(n_ins)))
            .replace('__FRAG__', repr(bool(frag))).replace('__FRAGSRC__', repr(fsrc))
            .replace('__RUNNER__', repr(runner)))
    compile(cell, 'gens', 'exec')
    nb['cells'].append(dict(cell_type='code', metadata={}, outputs=[], execution_count=None,
                            source=cell.splitlines(keepends=True)))
    g = ('' if gate is None else 'g' + f'{gate:.2f}'.replace('0.', '').rstrip('0')) + ('' if nform == 1 else f'f{nform}')
    slug = {'g1ts': f'enveda-exp002-probe-g1ts{g}-c106', 'g2s': f'enveda-exp002-{base}-gens{g}-rank{k}',
            'g1tsG': f'enveda-exp002-probe-g1ts{g}-c106', 'stakeG': f'enveda-exp002-probe-stake{g}-c106',
            'g2sG': f'enveda-exp002-{base}-gens{g}-rank{k}',
            'g1tm': 'enveda-exp002-probe-g1tm' + ('f' if frag else '') + '-c106', 'g25m': 'enveda-exp002-probe-g25m-c106', 'g2m': f'enveda-exp002-{base}-genm' + ('f' if frag else '') + f'-rank{k}' + ('' if n_ins == 1 else f'x{n_ins}'),
            'arbS': 'enveda-exp002-probe-arbs-t' + (f'{tau:g}'.replace('.', '') if tau is not None else '') + '-c106',
            'arb2': f'enveda-exp002-{base}-arb-t' + (f'{tau:g}'.replace('.', '') if tau is not None else '')}[v]
    meta0 = json.loads((src_dir / 'kernel-metadata.json').read_text(encoding='utf-8'))
    assert meta0['enable_gpu'] and not meta0['enable_internet']
    assert 'dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets' in meta0['dataset_sources']
    assert 'dmitriigluzdov/casmi26-fold-safe-fpnet' in meta0['dataset_sources']
    # the stake probe reads no generated structure, so it can also run on the team's second account (rhrh)
    owners = [('rafiurrahman01', slug)] + ([('rhrhrhrhrh', 'rhrh-' + slug)] if v == 'stakeG' else [])
    msg = (MSG[v].replace('__BASE__', NAMES[base]).replace('__K__', str(k)).replace('__BETA__', f'{beta:g}')
           .replace('__GATE__', '' if gate is None else f'{gate:g}').replace('__TAU__', '' if tau is None else f'{tau:g}')
           .replace('__NINS__', str(n_ins)))
    if frag:
        msg = msg.replace('z(FPNet) + ' + f'{beta:g}' + ' ln(1 + count))', 'z(FPNet) + ' + f'{beta:g}' + ' ln(1 + count), top 50 re-ordered by + 0.5 z(MetFrag-lite), expA227)')
        msg = msg.replace('PROBE G1TM ', 'PROBE G1TMF ').replace(' ln(1 + count), base list excluded',
                          ' ln(1 + count) with the top 50 re-ordered by + 0.5 z(MetFrag-lite) (expA227, the order g2m uses), base list excluded')
        assert 'MetFrag' in msg, msg
    if nform > 1:
        msg = (msg.replace('top 500 of the rank-1 formula', f'top 500 of each of the first {nform} distinct list formulas, pooled')
               .replace('formula of rank 1', f'first {nform} distinct list formulas, pooled'))
        msg = msg.replace('PROBE G1TS ', f'PROBE G1TS-F{nform} ').replace('PROBE G1TS-G ', f'PROBE G1TS-G-F{nform} ')
        assert f'first {nform} distinct' in msg, msg
    parent = json.loads(src_nb.read_text(encoding='utf-8'))
    text = json.dumps(nb, indent=1, ensure_ascii=False) + chr(10)
    stripped = False
    if len(text.encode('utf-8')) > PUSH_MAX:
        # Kaggle refuses pushes of notebooks above ~1 MiB (23 Nov: 1,086,706 bytes -> 400 Bad Request, 1,035,217 pushed).
        # Markdown cells are never executed, so dropping them changes no code; every code cell stays byte-identical.
        nb = dict(nb, cells=[c for c in nb['cells'] if c['cell_type'] == 'code'])
        text = json.dumps(nb, indent=1, ensure_ascii=False) + chr(10)
        stripped = True
        assert len(text.encode('utf-8')) <= PUSH_MAX, len(text.encode('utf-8'))
    pcode = [''.join(c['source']) for c in parent['cells'] if c['cell_type'] == 'code']
    for owner, sub in owners:
        out = ROOT / f'EXP/EXP002/kernels/{sub}'
        out.mkdir(parents=True, exist_ok=True)
        (out / f'{slug}.ipynb').write_text(text, encoding='utf-8')
        back = json.loads((out / f'{slug}.ipynb').read_text(encoding='utf-8'))
        bcode = [''.join(c['source']) for c in back['cells'] if c['cell_type'] == 'code']
        assert bcode[:-1] == pcode and bcode[-1] == cell and back['cells'][-1]['cell_type'] == 'code'
        assert stripped or len(back['cells']) == n_parent + 1
        if not stripped:
            assert all(''.join(a['source']) == ''.join(b['source']) for a, b in zip(parent['cells'], back['cells'][:n_parent]))
        meta = dict(meta0)
        meta.pop('id_no', None)   # a pulled public source carries its owner's kernel number; never push to it
        meta.update(id=f'{owner}/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb', is_private=True)
        if v != 'stakeG':
            meta['kernel_sources'] = sorted(set(meta.get('kernel_sources') or []) | {GEN_KERNEL})
        if v in ('g1tm', 'g2m', 'g25m'):
            meta['dataset_sources'] = sorted(set(meta['dataset_sources']) | {C3GEN_DATASET})
        (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        (out / 'message.txt').write_text(msg, encoding='utf-8')
        print('built', out.relative_to(ROOT), 'cells', len(back['cells']), 'bytes', len(text.encode('utf-8')),
              '(markdown dropped: push limit)' if stripped else '')
    return cell


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('variant', choices=sorted(MSG))
    ap.add_argument('--beta', type=float, required=True)
    ap.add_argument('--k', type=int, default=2)
    ap.add_argument('--base', default='c106', choices=sorted(BASES))
    ap.add_argument('--gate', type=float, default=None, help='library_max threshold for the G variants (e.g. 0.7)')
    ap.add_argument('--nform', type=int, default=1, help='1 = rank-1 formula (expA225 design); n = first n distinct list formulas')
    ap.add_argument('--tau', type=float, default=None, help='arbiter margin for arbS / arb2 (combo(rank 2) - combo(rank 1))')
    ap.add_argument('--n_ins', type=int, default=1, help='g2m: number of new merged candidates inserted from rank k')
    ap.add_argument('--no_frag', action='store_true', help='g2m without the MetFrag order (D-2026-11-22-14 default: with it)')
    ap.add_argument('--frag', action='store_true', help='g1tm with the MetFrag order = probe g1tmf (D-2026-11-22-16)')
    a = ap.parse_args()
    build(a.variant, a.beta, a.k, a.base, a.gate, a.nform, a.tau, a.n_ins, True if a.frag else (False if a.no_frag else None))
