"""child-071 = child-070 + SWAP products of the network parents (D-2026-10-24-08; lab v3 expA157 adopted SWAP-on-network).

Built from the built child-070 notebook (EXP/EXP002/kernels/c070_c060b_net_r2): every cell byte-identical except the
markdown note and the NET cell, to which one block is appended after NET_CORE's NET_APPLIED line:
  for each molecule child-070's insert can use (class-3 gate RAW_TOP1 < 1.5 AND library match < 0.8) that has network
  edges: SWAP products of its edge parents' structures (single cuts + swaplib substituents within engine 1's generation
  tolerance; lab v3's swap_from_smiles without the lab-only leak guard), top 200 by r2b f.z screened, up to 100 new keys
  kept (not in engine 1's base list, not already in GEN_NET, mass within tolerance); GEN_NET = top 25 of (GEN_NET u
  SWAP) by r2b f.z. One-hour budget; NETSW_APPLIED logs the counts. child-070's final rank-2 insert is unchanged.
Rafi account (r2b is a Rafi kernel output; swaplib is a Rafi dataset).
    .venv/Scripts/python.exe EXP/EXP002/children/child-071/build.py
Output: EXP/EXP002/kernels/c071_c070_netswap_r2/.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c070_c060b_net_r2"
NET_MARK = "# ---- lean-NET core (D-2026-10-23-12)"
END_MARK = "print('NET_APPLIED', json.dumps(NET_STATS), flush=True)\n"
NETSW = r'''# ---- child-071 (D-2026-10-24-08): SWAP products of the network parents (lab v3 RSW, expA157), r2b order
from rdkit import Chem as _NSC, RDLogger as _NSRL
from rdkit.Chem import rdMMPA as _NSMMPA
from rdkit.Chem.Descriptors import ExactMolWt as _NSEMW
_NSRL.DisableLog('rdApp.*')
NETSW_TOP_TH, NETSW_LIB_TH, NETSW_BUDGET_S, NETSW_MAX = 1.5, 0.8, 3600, 100   # gate = child-070's insert gate
_NSL = pd.read_parquet(find('swaplib.parquet'))
_NSS = _NSL['sub'].values; _NSM = _NSL['mass'].values.astype(np.float64)
assert np.all(np.diff(_NSM) >= 0)
_NS_MH, _NS_CM = 1.00782503207, {}
NETSW_STATS = dict(gated_with_edges=0, products=0, added=0, now_top1=0, budget_hit=0, logits_failed=0)
def _ns_heavy(smi):
    s = smi.replace('Cl', 'X').replace('Br', 'Y')
    return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')
def _ns_cm(frag):
    v = _NS_CM.get(frag)
    if v is None:
        m = _NSC.MolFromSmiles(frag.replace('[*:1]', '[H]'))
        v = _NSEMW(m) if m is not None else float('nan')
        _NS_CM[frag] = v
    return v
def _ns_products(parent_smiles, target, tol):   # = lab v3 swap_from_smiles product generation (no leak guard: no truth here)
    prods = {}
    for psmi in parent_smiles:
        pm = _NSC.MolFromSmiles(psmi)
        if pm is None:
            continue
        try:
            frs = _NSMMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        n_p = 0
        for _core, chains in frs:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            a_, b_ = parts
            big, small = (a_, b_) if _ns_heavy(a_) >= _ns_heavy(b_) else (b_, a_)
            if _ns_heavy(small) > 30:
                continue
            mb = _ns_cm(big)
            if not np.isfinite(mb):
                continue
            need = target - mb + 2 * _NS_MH
            lo = np.searchsorted(_NSM, need - tol, 'left'); hi = np.searchsorted(_NSM, need + tol, 'right')
            used, bm = 0, None
            for j in range(lo, hi):
                s2 = _NSS[j]
                if s2 == small:
                    continue
                if bm is None:
                    bm = _NSC.MolFromSmiles(big)
                    if bm is None:
                        break
                sm = _NSC.MolFromSmiles(s2)
                if sm is None:
                    continue
                try:
                    pz = _NSC.molzip(bm, sm); _NSC.SanitizeMol(pz); ps = _NSC.MolToSmiles(pz)
                except Exception:
                    continue
                if ps in prods:
                    continue
                prods[ps] = psmi; used += 1; n_p += 1
                if used >= 40 or n_p >= 200:
                    break
            if n_p >= 200:
                break
        if len(prods) >= 1500:
            break
    return list(prods)
_ns_t0 = time.time()
for _i, _edges in NET_EDGES.items():
    if not _edges:
        continue
    _raw = RAW_TOP1.get(str(_i)); _bv = BASE.get(_i) or BASE.get(str(_i))
    _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
    if _raw is None or _lm is None or not (_raw < NETSW_TOP_TH and _lm < NETSW_LIB_TH):
        continue
    if time.time() - _ns_t0 > NETSW_BUDGET_S:
        NETSW_STATS['budget_hit'] = 1
        break
    NETSW_STATS['gated_with_edges'] += 1
    _di = _NM[_i]; _ti = _di['target']
    _tol = max(E.cfg.gen_tol_da, _ti * E.cfg.ppm_win * 1e-6)
    _par = list(dict.fromkeys(_NP[_j][0] for _j, _s in sorted(_edges, key=lambda e: -e[1])))
    _z = None
    try:
        its, itm = _net_items(_di['spectra'][:E.cfg.max_query_spectra])
        zs, _ = _rb.logits_el(its); zm, _ = _rb.logits_el(itm)
        _z = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32) if (its and itm) else None
    except Exception as _e:
        print('child-071 logits failed', _i, repr(_e), flush=True)
    if _z is None:
        NETSW_STATS['logits_failed'] += 1
        continue
    _ps = _ns_products(_par, _ti, _tol)
    NETSW_STATS['products'] += len(_ps)
    _fp_ok = []
    for _s in _ps:
        _f = chem.raw_fingerprint(_s)
        if _f is not None:
            _fp_ok.append((_s, float(_f[E.pool.bits].astype(np.float32) @ _z)))
    _excl = set(_bv[1]) if len(_bv) > 1 else set()
    _old = list(GEN_NET.get(_i, []))
    _seen = set(_excl) | {chem.score_key(_s) for _s in _old}
    _new = []
    for _s, _sc in sorted(_fp_ok, key=lambda t: -t[1])[:200]:
        _std = chem.standardize_smiles(_s)
        if _std is None:
            continue
        _k = chem.score_key(_std)
        if _k is None or _k in _seen:
            continue
        _p2 = chem.mol_props(_std)
        if _p2 is None or abs(_p2[1] - _ti) > _tol:
            continue
        _f2 = chem.raw_fingerprint(_std)
        if _f2 is None:
            continue
        _seen.add(_k); _new.append((_std, float(_f2[E.pool.bits].astype(np.float32) @ _z)))
        if len(_new) >= NETSW_MAX:
            break
    if not _new:
        continue
    _un = []
    for _s in _old:
        _f = chem.raw_fingerprint(_s)
        _un.append((_s, float(_f[E.pool.bits].astype(np.float32) @ _z) if _f is not None else -np.inf))
    _un += _new
    _ord = sorted(range(len(_un)), key=lambda o: -_un[o][1])
    GEN_NET[_i] = [_un[o][0] for o in _ord][:25]
    NETSW_STATS['added'] += len(_new); NETSW_STATS['now_top1'] += int(_ord[0] >= len(_old))
print('NETSW_APPLIED', json.dumps(NETSW_STATS), round(time.time() - _ns_t0, 1), flush=True)
'''
src = lambda c: "".join(c["source"])


def build():
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    before = [src(c) for c in nb["cells"]]
    ni = [i for i, c in enumerate(nb["cells"]) if NET_MARK in src(c)]
    assert len(ni) == 1
    s = src(nb["cells"][ni[0]])
    assert s.count(END_MARK) == 1 and s.endswith(END_MARK)
    nb["cells"][ni[0]]["source"] = (s + NETSW).splitlines(keepends=True)
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-071:** child-070 + SWAP products of the network parents (lab v3, expA157), r2b "
                                 "order, for class-3-gated molecules; D-2026-10-24-08.\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    assert sum(1 for c in nb["cells"] if src(c) in before) == len(before) - 2   # markdown + NET cell changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c071-c070-netswap-r2"
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["rafiurrahman01/enveda-swaplib"])))
    out = ROOT / "EXP/EXP002/kernels/c071_c070_netswap_r2"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]), "| datasets", meta["dataset_sources"][-2:])


if __name__ == "__main__":
    build()
