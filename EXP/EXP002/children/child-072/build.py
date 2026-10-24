"""child-072 = child-060b + network-consistency re-rank (NAP) of the final top 25 for class-3-gated molecules
(D-2026-10-24-12; lab v4 expA160 / D-2026-10-24-09).

Cells added to child-060b (every existing cell byte-identical except child-059's RAW_TOP1 edit of the base-list cell):
  (1) right after the base-list cell: NAP_PREP = lean-NET's merged query spectra per molecule (NET_CORE's _NM block,
      verbatim) + the spectral network over all test molecules (hybrid_sim >= 0.3 on merged spectra, best ionisation
      mode, |dm| <= 200 Da, ordered pairs as in the lab);
  (2) right after the v18 receipt cell: for each molecule the class-3 gate flags (RAW_TOP1 < 1.5 AND library match < 0.8)
      that has neighbours, its final top 25 are re-ordered by 1 / (3 + rank) + MU * C(c), C(c) = sim-weighted mean
      Tanimoto (pool fingerprint bits) of candidate c to each neighbour's final top-1 (the lab's form R, variant P1).
MU = the smaller of the lab's two cross-validation choices for P1_R (reports/val/naplab/dfp_out/naplab.json); the build
refuses unless the lab adopted NAP. `--mu X --test` builds a local test copy only (never pushed).
    .venv/Scripts/python.exe EXP/EXP002/children/child-072/build.py
Output: EXP/EXP002/kernels/c072_c060b_nap_r1/.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c060b_gluzdov_v18"
_s = importlib.util.spec_from_file_location("bln72", ROOT / "EXP/EXP002/children/probes/build_leannet.py")
BLN = importlib.util.module_from_spec(_s); _s.loader.exec_module(BLN)
L59 = BLN.L59
RECEIPT_MARK = "V43_DATASET_SOURCES = "
NM_A, NM_B = "_NM = {}\n", "_NP = {}"
assert BLN.NET_CORE.count(NM_A) == 1 and BLN.NET_CORE.count(NM_B) == 1
NM_BLOCK = BLN.NET_CORE[BLN.NET_CORE.index(NM_A):BLN.NET_CORE.index(NM_B)]
PREP = ('''# ---- child-072 NAP_PREP (D-2026-10-24-12): merged query spectra (lean-NET's _NM block) + the test-set spectral network
from casmi import spectra as _NSP
''' + NM_BLOCK.rstrip() + '''
NAP_MIN_SIM, NAP_MAX_DM = 0.3, 200.0
_nap_ids = list(_NM); _nap_T = np.array([_NM[m]['target'] for m in _nap_ids])
NAP_NB = {m: [] for m in _nap_ids}
_nap_t0 = time.time()
for _a, _ma in enumerate(_nap_ids):                           # ordered pairs, as the lab (genlab_net2 network block)
    _qa = _NM[_ma]['q']
    for _b, _mb in enumerate(_nap_ids):
        if _a == _b or abs(_nap_T[_a] - _nap_T[_b]) > NAP_MAX_DM + 1.0:
            continue
        _qb = _NM[_mb]['q']; _s = 0.0
        for _md in (1, -1):
            if _md in _qa and _md in _qb:
                _s = max(_s, float(_NSP.hybrid_sim(_qa[_md][0], _qa[_md][1], _qb[_md][0], _qb[_md][1], 0.01, 20.0,
                                                   _qa[_md][2] - _qb[_md][2])))
        if _s >= NAP_MIN_SIM:
            NAP_NB[_ma].append((_mb, round(_s, 3)))
print('NAP_PREP', json.dumps(dict(molecules=len(_nap_ids), edges=sum(len(v) for v in NAP_NB.values()),
                                  with_nb=sum(1 for v in NAP_NB.values() if v), seconds=round(time.time() - _nap_t0, 1))), flush=True)
''')
FINAL = '''# ---- child-072 (D-2026-10-24-12): network-consistency re-rank (NAP, lab v4 form R / P1) for class-3-gated molecules
NAP_MU, NAP_TOP_TH, NAP_LIB_TH = __MU__, 1.5, 0.8
_nap_strict = not bool(globals().get('IS_RERUN', True))
_napb = None
try:
    _napb = open('submission.csv', 'rb').read()
    _naps = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _nap_top1 = {str(m): v.split(';')[0] for m, v in zip(_naps.molecule_id, _naps.smiles)}
    _nap_fpc = {}
    def _nap_fp(s):
        if s not in _nap_fpc:
            f = chem.raw_fingerprint(s)
            _nap_fpc[s] = f[E.pool.bits].astype(np.float32) if f is not None else None
        return _nap_fpc[s]
    _naprows, _napg, _napc, _nap1 = [], 0, 0, 0
    for _m, _v in zip(_naps.molecule_id, _naps.smiles):
        _m = str(_m); _ct = _v.split(';')
        _raw = RAW_TOP1.get(_m)
        _bv = BASE.get(_m) or BASE.get(str(_m))
        _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
        _nb = [(y, s) for y, s in NAP_NB.get(_m, []) if y in _nap_top1 and y != _m]
        if _raw is not None and _lm is not None and _raw < NAP_TOP_TH and _lm < NAP_LIB_TH and _nb and len(_ct) > 1:
            _napg += 1
            _C = np.zeros(len(_ct)); _w = float(sum(s for _, s in _nb))
            _fcs = [_nap_fp(c) for c in _ct]
            for _y, _s in _nb:
                _fy = _nap_fp(_nap_top1[_y])
                if _fy is None:
                    continue
                for _k, _fc in enumerate(_fcs):
                    if _fc is None:
                        continue
                    _in = float(_fc @ _fy)
                    _C[_k] += _s * _in / (float(_fc.sum()) + float(_fy.sum()) - _in + 1e-9)
            _C /= max(_w, 1e-9)
            _sc = 1.0 / (3.0 + np.arange(1, len(_ct) + 1)) + NAP_MU * _C
            _o = sorted(range(len(_ct)), key=lambda k: (-_sc[k], k))
            _new = [_ct[k] for k in _o]
            _napc += int(_new != _ct); _nap1 += int(_new[0] != _ct[0]); _ct = _new
        _naprows.append((_m, ';'.join(_ct)))
    _napr = pd.DataFrame(_naprows, columns=['molecule_id', 'smiles'])
    assert list(_napr.molecule_id) == [str(m) for m in _naps.molecule_id] and _napr.molecule_id.is_unique
    assert _napr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _napr.to_csv('submission.csv', index=False)
    print('NAP_APPLIED', json.dumps(dict(gated_with_nb=_napg, reordered=_napc, top1_changed=_nap1, mu=NAP_MU,
                                         molecules=len(_napr))), flush=True)
except Exception as _napx:
    if _nap_strict:
        raise
    if _napb is not None:
        open('submission.csv', 'wb').write(_napb)
    print('NAP_FAILED -> list kept:', repr(_napx), flush=True)
'''
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def lab_mu():
    p = ROOT / "reports/val/naplab/dfp_out/naplab.json"
    s = json.loads(p.read_text())["summary"]
    assert s.get("nap_adopted") is True, "lab v4 did not adopt NAP: child-072 is not built (D-2026-10-24-09)"
    return float(min(s["P1_R"]["chosen"]))


def build(mu, test=False):
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(RECEIPT_MARK)]
    assert len(base) == 1 and len(rec) == 1 and base[0] < rec[0], (base, rec)
    bs = src(nb["cells"][base[0]])
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n" + L59["POOLPOP"])
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(rec[0] + 1, mk(FINAL.replace("__MU__", repr(float(mu)))))   # from the back so indices stay valid
    nb["cells"].insert(base[0] + 1, mk(PREP))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-072:** child-060b + network-consistency re-rank (NAP) of the final top 25 for "
                                 f"class-3-gated molecules, MU = {mu}; D-2026-10-24-12.\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    old = [src(c) for c in before["cells"]]
    assert len(nb["cells"]) == len(before["cells"]) + 2
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 2   # markdown + base-list cell changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c072-c060b-nap-r1"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code"])),
             kernel_sources=[k for k in (meta.get("kernel_sources") or []) if not k.startswith("rhrhrhrhrh/")])
    out = ROOT / ("tmp/c072_test" if test else "EXP/EXP002/kernels/c072_c060b_nap_r1")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]), "| MU", mu, "| kernel_sources", m["kernel_sources"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--mu", type=float); ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.mu is not None:
        assert a.test, "--mu is for local test builds only"
        build(a.mu, test=True)
    else:
        build(lab_mu())
