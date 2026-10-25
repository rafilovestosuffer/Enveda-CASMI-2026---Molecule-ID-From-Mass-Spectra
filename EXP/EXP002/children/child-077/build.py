"""child-077 (D-2026-10-25-01; prepared 25 Oct before F1G / G1G read): engine 1's highest-ranked GENERATED candidate for the
molecules the class-3 gate flags (RAW_TOP1 < 1.5 AND library match < 0.8), placed in child-060b's final list.

D-2026-10-24-20 fixed the reading: g >= f + 1 -> lock (generated top-1 at rank 1, the fused #1 at rank 2) -> variant L;
1 <= g < f + 1 -> rank-2 insert -> variant I; g < 1 -> neither is queued. Both are built now so the chosen one is already
committed when the probes read (26 Oct). The candidate is G1G's answer exactly (GEN_FIRST: pid < 0, engine-1 ranker order before
the popularity re-rank, engine 1's own order, not r2b: lean-DSWAPR 0.022 vs lean-DSWAP 0.042, D-2026-10-23-06). Everything else
is child-060b byte-for-byte (rhrh copy, team account, rhrh GPU). A gated molecule whose generated top-1 is already in its list
is moved to the target rank (metric identity), never duplicated.
    .venv/Scripts/python.exe EXP/EXP002/children/child-077/build.py
Output: EXP/EXP002/kernels/c077_c060b_gen1_lock/, EXP/EXP002/kernels/c077_c060b_gen1_r2/.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c060b_gluzdov_v18"
_s = importlib.util.spec_from_file_location("bgt", ROOT / "EXP/EXP002/children/probes/build_gated_top1.py")
BGT = importlib.util.module_from_spec(_s); _s.loader.exec_module(BGT)
L59, RECEIPT_MARK = BGT.L59, BGT.RECEIPT_MARK
CELL = '''# ---- child-077 (D-2026-10-25-01): engine 1's generated top-1 at rank __RANK__ for class-3-gated molecules. After the v18 receipt.
C77_RANK, C77_TOP_TH, C77_LIB_TH = __RANK__, 1.5, 0.8
_c77_strict = not bool(globals().get('IS_RERUN', True))
_c77b = None


def _c77_place(toks, gen, rank):
    """Put gen at 1-based rank in toks (moved, not duplicated, if its metric identity is already listed); 25 at most."""
    gk = metric_identity(gen)
    if gk is None:
        return toks, False
    rest = [t for t in toks if metric_identity(t) != gk]
    return (rest[:rank - 1] + [gen] + rest[rank - 1:])[:25], True


try:
    _c77b = open('submission.csv', 'rb').read()
    _c77s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _c77rows, _c77g, _c77p, _c77mv = [], 0, 0, 0
    for _cm, _cv in zip(_c77s.molecule_id, _c77s.smiles):
        _ct = _cv.split(';')
        _raw = RAW_TOP1.get(str(_cm)); _bv = BASE.get(_cm) or BASE.get(str(_cm))
        _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
        if _raw is not None and _lm is not None and _raw < C77_TOP_TH and _lm < C77_LIB_TH:
            _c77g += 1
            _gen = GEN_FIRST.get(str(_cm))
            if _gen:
                _had = metric_identity(_gen) in {metric_identity(x) for x in _ct}
                _ct, _ok = _c77_place(_ct, _gen, C77_RANK)
                _c77p += int(_ok); _c77mv += int(_ok and _had)
        _c77rows.append((_cm, ';'.join(_ct)))
    _c77r = pd.DataFrame(_c77rows, columns=['molecule_id', 'smiles'])
    assert list(_c77r.molecule_id) == list(_c77s.molecule_id) and _c77r.molecule_id.is_unique
    assert _c77r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _c77r.to_csv('submission.csv', index=False)
    print('C77_GEN1_APPLIED', json.dumps(dict(rank=C77_RANK, gated=_c77g, placed=_c77p, moved=_c77mv, molecules=len(_c77r))), flush=True)
except Exception as _c77x:
    if _c77_strict:
        raise
    if _c77b is not None:
        open('submission.csv', 'wb').write(_c77b)
    print('C77_GEN1_FAILED -> child-060b file kept:', repr(_c77x), flush=True)
'''
VARIANTS = {"lock": 1, "r2": 2}
MSG = {"lock": "exp002 child-077L = child-060b + engine 1's generated top-1 locked at rank 1 for class-3-gated molecules (fused #1 at rank 2); D-2026-10-25-01 / D-2026-10-24-20 (G1G >= F1G + 1)",
       "r2": "exp002 child-077I = child-060b + engine 1's generated top-1 inserted at rank 2 for class-3-gated molecules; D-2026-10-25-01 / D-2026-10-24-20 (1 <= G1G < F1G + 1)"}
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build(var):
    nb = json.loads(next(SRC_DIR.glob("*.ipynb")).read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(RECEIPT_MARK)]
    assert len(base) == 1 and len(rec) == 1 and base[0] < rec[0]
    bs = src(nb["cells"][base[0]])
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1 and "pids_.append(int(C.pid[i]))" in bs
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n"
                    "GEN_FIRST = {}   # child-077 (= probe G1G): engine 1's highest-ranked generated candidate (pid < 0)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n"
                    "    GEN_FIRST[str(mid)] = next((smis[_gi] for _gi in range(len(pids_)) if pids_[_gi] < 0), None)   # child-077\n"
                    + L59["POOLPOP"])
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(rec[0] + 1, mk(CELL.replace("__RANK__", str(VARIANTS[var]))))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = (f"> **child-077 {var}** (D-2026-10-25-01): {MSG[var]}\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c077-c060b-gen1-{var}"
    m = dict(meta, id=f"rhrhrhrhrh/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             kernel_sources=[k for k in (meta.get("kernel_sources") or []) if not k.startswith("rafiurrahman01/")])
    out = ROOT / f"EXP/EXP002/kernels/c077_c060b_gen1_{var}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    (out / "message.txt").write_text(MSG[var], encoding="utf-8")
    print("built", out.relative_to(ROOT), m["id"], "| kernel_sources", m["kernel_sources"], "| datasets", len(m["dataset_sources"]))


SRC_S = ROOT / "EXP/EXP002/kernels/c064b_r3"
MSG_S = {"lock": "exp002 child-077sL = child-064b r3 (public 0.465) + engine 1's generated top-1 locked at rank 1 for class-3-gated molecules; stack of D-2026-10-25-08",
         "r2": "exp002 child-077sI = child-064b r3 (public 0.465) + engine 1's generated top-1 inserted at rank 2 for class-3-gated molecules; stack of D-2026-10-25-08"}


def build_s(var):
    """child-077s: the same cell on child-064b r3 (Rafi account: its swaplib / r2b sources are Rafi's). child-064b already
    records RAW_TOP1; only GEN_FIRST is added. The cell runs after child-064b's rank-3 insert."""
    nb = json.loads(next(SRC_S.glob("*.ipynb")).read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    c3 = [i for i in code if src(nb["cells"][i]).startswith("# ---- child-063")]
    assert len(base) == 1 and len(c3) == 1 and base[0] < c3[0]
    bs = src(nb["cells"][base[0]])
    raw = "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-063\n"
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(raw) == 1 and "pids_.append(int(C.pid[i]))" in bs and "GEN_FIRST" not in bs
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "GEN_FIRST = {}   # child-077s (= probe G1G): engine 1's highest-ranked generated candidate (pid < 0)\n")
    bs = bs.replace(raw, raw + "    GEN_FIRST[str(mid)] = next((smis[_gi] for _gi in range(len(pids_)) if pids_[_gi] < 0), None)   # child-077s\n")
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(c3[0] + 1, mk(CELL.replace("__RANK__", str(VARIANTS[var])).replace("child-060b file kept", "child-064b file kept")))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_S / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c077s-c064b-gen1-{var}"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    out = ROOT / f"EXP/EXP002/kernels/c077s_c064b_gen1_{var}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    (out / "message.txt").write_text(MSG_S[var], encoding="utf-8")
    print("built", out.relative_to(ROOT), m["id"])


if __name__ == "__main__":
    import sys
    for v in VARIANTS:
        (build_s if sys.argv[1:] == ["s"] else build)(v)
