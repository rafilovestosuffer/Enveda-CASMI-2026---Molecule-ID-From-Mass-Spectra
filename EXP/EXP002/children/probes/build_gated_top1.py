"""Probes F1G / G1G (D-2026-10-24-20; NOT submission candidates): which first answer is right more often for the molecules
the class-3 gate flags (RAW_TOP1 < 1.5 AND library match < 0.8)?

  F1G: the final (fused) top-1 of child-060b for gated molecules, 'CCO' for every other molecule;
  G1G: engine 1's highest-ranked GENERATED candidate (pid < 0, engine-1 ranker order before the popularity re-rank) for gated
       molecules, 'CCO' for every other molecule (and for gated molecules without a generated candidate).
One candidate per molecule, so public score x 127 = the number of gated public molecules whose answer is exactly right.
Built from child-060b (rhrh copy, no r2b needed): child-059's RAW_TOP1 edit + a GEN_FIRST record in the base-list cell, and
one cell after the v18 receipt that rewrites submission.csv. Team account (rhrh GPU).
    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_gated_top1.py
Output: EXP/EXP002/kernels/probe_f1g_c060b/, EXP/EXP002/kernels/probe_g1g_c060b/.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c060b_gluzdov_v18"
_s = importlib.util.spec_from_file_location("blng", ROOT / "EXP/EXP002/children/probes/build_leannet.py")
BLN = importlib.util.module_from_spec(_s); _s.loader.exec_module(BLN)
L59 = BLN.L59
RECEIPT_MARK = "V43_DATASET_SOURCES = "
PROBE = '''# ---- PROBE __TAG__ (D-2026-10-24-20): one answer per gated molecule, 'CCO' elsewhere. NOT a submission candidate.
_pg = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
_pgrows, _pgg, _pgn = [], 0, 0
for _m, _v in zip(_pg.molecule_id, _pg.smiles):
    _raw = RAW_TOP1.get(str(_m)); _bv = BASE.get(_m) or BASE.get(str(_m))
    _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
    _out = 'CCO'
    if _raw is not None and _lm is not None and _raw < 1.5 and _lm < 0.8:
        _pgg += 1
        _ans = __ANSWER__
        if _ans:
            _out = _ans; _pgn += 1
    _pgrows.append((_m, _out))
_pgr = pd.DataFrame(_pgrows, columns=['molecule_id', 'smiles'])
assert list(_pgr.molecule_id) == list(_pg.molecule_id) and _pgr.molecule_id.is_unique
_pgr.to_csv('submission.csv', index=False)
print('PROBE___TAG___APPLIED', json.dumps(dict(gated=_pgg, answered=_pgn, molecules=len(_pgr))), flush=True)
'''
ANSWER = {"F1G": "(_v.split(';')[0] if _v else None)",
          "G1G": "GEN_FIRST.get(str(_m))"}
MSG = {"F1G": "exp002 PROBE F1G: child-060b's final top-1 only for class-3-gated molecules, CCO elsewhere; x127 = gated molecules with a right fused top-1 (D-2026-10-24-20). Not a final pick.",
       "G1G": "exp002 PROBE G1G: engine 1's highest-ranked generated candidate only for class-3-gated molecules, CCO elsewhere; x127 = gated molecules with a right generated top-1 (D-2026-10-24-20). Not a final pick."}
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build(tag):
    nb = json.loads(next(SRC_DIR.glob("*.ipynb")).read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(RECEIPT_MARK)]
    assert len(base) == 1 and len(rec) == 1 and base[0] < rec[0]
    bs = src(nb["cells"][base[0]])
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1 and "pids_.append(int(C.pid[i]))" in bs
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n"
                    "GEN_FIRST = {}   # probe G1G: engine 1's highest-ranked generated candidate (pid < 0)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n"
                    "    GEN_FIRST[str(mid)] = next((smis[_gi] for _gi in range(len(pids_)) if pids_[_gi] < 0), None)   # probe G1G\n"
                    + L59["POOLPOP"])
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(rec[0] + 1, mk(PROBE.replace("__TAG__", tag).replace("__ANSWER__", ANSWER[tag])))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = (f"> **PROBE {tag}** (D-2026-10-24-20): {MSG[tag]}\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-probe-{tag.lower()}-c060b"
    m = dict(meta, id=f"rhrhrhrhrh/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             kernel_sources=[k for k in (meta.get("kernel_sources") or []) if not k.startswith("rafiurrahman01/")])
    out = ROOT / f"EXP/EXP002/kernels/probe_{tag.lower()}_c060b"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    (out / "message.txt").write_text(MSG[tag], encoding="utf-8")
    print("built", out.relative_to(ROOT), m["id"], "| kernel_sources", m["kernel_sources"], "| datasets", len(m["dataset_sources"]))


if __name__ == "__main__":
    for t in ("F1G", "G1G"):
        build(t)
