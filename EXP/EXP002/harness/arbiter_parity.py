"""child-032 parity: the notebook's ARB cell, executed inside the production replay of child-028 on the four NPX panels,
must produce exactly the lists that the study-side policy produces with the same refit model. Counts only.

    .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_parity.py

Study side: tmp/arbiter/fit_rows.parquet + fit_lists.json (arbiter_fit.py) scored with arbiter_model.json, policy as in
arbiter_study.policy_rr. Notebook side: children/child-032/build.py ARB_CELL appended to the replay's consensus cell,
with ARB_BASE / ARB_PC / ARB_ENG taken from the panel's stage dump (what the snapshot block captures in the kernel) and
IS_RERUN = False (strict). PASS iff every molecule's 25-list is identical on every panel.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import arbiter_study as A  # noqa: E402
import gen_study as GS  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402

spec = importlib.util.spec_from_file_location("c032_build", ROOT / "EXP/EXP002/children/child-032/build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
R2 = bool(os.environ.get("ARB_R2"))          # child-035: the ARB cell with the expA100 rank-2 hedge
if R2:
    _s35 = importlib.util.spec_from_file_location("c035_build", ROOT / "EXP/EXP002/children/child-035/build.py")
    B35 = importlib.util.module_from_spec(_s35)
    _s35.loader.exec_module(B35)
NOC = bool(os.environ.get("ARB_NOC"))        # child-038: the ARB cell with the expA105 switch filter (rk_pc > 25)
if NOC:
    _s38 = importlib.util.spec_from_file_location("c038_build", ROOT / "EXP/EXP002/children/child-038/build.py")
    B38 = importlib.util.module_from_spec(_s38)
    _s38.loader.exec_module(B38)
CELL = B35.r2_cell() if R2 else (B38.noc_cell() if NOC else B.ARB_CELL)
GENR2 = bool(os.environ.get("ARB_GENR2"))    # child-040: the GEN (r2) cell after the ARB(noc) cell (expA107)
if GENR2:
    assert NOC, "ARB_GENR2 needs ARB_NOC=1 (child-040 = child-038 + genr2)"
    _s40 = importlib.util.spec_from_file_location("c040_build", ROOT / "EXP/EXP002/children/child-040/build.py")
    B40 = importlib.util.module_from_spec(_s40)
    _s40.loader.exec_module(B40)
GEN3 = bool(os.environ.get("ARB_GEN3"))      # child-048: the expA117 H3 cell after the GEN (r2) cell
if GEN3:
    assert GENR2, "ARB_GEN3 needs ARB_GENR2=1 (child-048 = child-040/042 + H3)"
    _s48 = importlib.util.spec_from_file_location("c048_build", ROOT / "EXP/EXP002/children/child-048/build.py")
    B48 = importlib.util.module_from_spec(_s48)
    _s48.loader.exec_module(B48)
    import gen_hedge_study as GH  # noqa: E402
PRE = {}
TAG = os.environ.get("ARB_TAG")              # child-042: parity on the config-D dumps (rows from ARB_TAG=genD arbiter_fit)
PANELS = A.PANELS_TAGGED[TAG] if TAG else A.PANELS


def study_lists(model, rows, lists, key):
    X = (rows[model["feats"]].to_numpy(dtype=float) - np.asarray(model["mean"])) / np.asarray(model["scale"])
    rows = rows.assign(prob=1.0 / (1.0 + np.exp(-(X @ np.asarray(model["coef"]) + model["intercept"]))))
    out = {}
    for m, v in lists.items():
        sub = rows[rows.mid == m]
        new = v["final"]
        if len(sub) and v["fkey"] is not None:
            el = sub[(sub.ckey != v["fkey"]) & (sub.rk_pc > B38.PC_MAX_RANK)] if NOC else sub
            b = el.loc[el.prob.idxmax()] if len(el) else None
            pf = float(sub[sub.is_F == 1].prob.iloc[0]) if (sub.is_F == 1).any() else 0.0
            if b is not None and b["ckey"] != v["fkey"] and b["prob"] - pf > model["delta"]:
                new = ([v["cand"][b["ckey"]]] + [s for s in v["final"] if key(s) != b["ckey"]])[:25]
            if R2 and new:
                k1 = key(new[0])
                rest = sub[sub.ckey != k1].sort_values("prob", ascending=False)
                if len(rest):
                    h2 = rest.iloc[0]
                    if h2["prob"] >= B35.P2 and (len(new) < 2 or key(new[1]) != h2["ckey"]):
                        new = ([new[0], v["cand"][h2["ckey"]]] + [s for s in new[1:] if key(s) != h2["ckey"]])[:25]
        out[m] = list(new)[:25]
    return out


def gen_lists(data):
    """{mid: engine 1's '|gen' base candidates in base order}, as child-048's GEN3_LINE records them."""
    return {str(m): [s for s, t in zip(v[0], v[4]) if str(t).endswith("|gen")] for m, v in data["base"].items()
            if v[0] and len(v) > 4 and v[4] and any(str(t).endswith("|gen") for t in v[4])}


def notebook_lists(data, fp, name, model):
    cells = S.cells_for(S.VARIANTS[A.BASE_VARIANT])
    cov, tags = S.CACHE / f"cov_par_{name}.json", S.CACHE / f"e2r2_par_{name}.json"
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{fp}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    snap = S.CACHE / f"arbsnap_{name}.json"
    snap.write_text(json.dumps(dict(base={str(k): [list(v[0]), list(v[1]), v[2], list(v[3]), list(v[4])]
                                          for k, v in data["base"].items()},
                                    pc={str(k): v for k, v in data["pc"].items()},
                                    eng={str(k): v for k, v in data["eng"].items()})))
    cells["consensus"] += (f"\nIS_RERUN = False\n_snap = json.load(open(r'{snap}'))\nARB_BASE, ARB_PC, ARB_ENG = "
                           "_snap['base'], _snap['pc'], _snap['eng']\n" + CELL.replace("__MODEL__", json.dumps(model)))
    if GENR2:
        gpath = S.CACHE / f"gentop_par_{name}.json"
        gpath.write_text(json.dumps(GS.gen_top(data)))
        cells["consensus"] += f"\nGEN_TOP = json.load(open(r'{gpath}'))\n" + B40.GEN_CELL_R2
    if GEN3:
        g3 = S.CACHE / f"gengen_par_{name}.json"
        g3.write_text(json.dumps(gen_lists(data)))
        cells["consensus"] += f"\nGEN_GEN = json.load(open(r'{g3}'))\n" + B48.GEN3_CELL

    def obs(stage, ns):
        if stage == "consensus" and "PREFUSION_LISTS" in ns:
            PRE[name] = {str(k): list(v) for k, v in ns["PREFUSION_LISTS"].items()}
    sub, _, _ = PR.replay(data, "c009", cells, observer=obs)
    return {str(m): s.split(";")[:25] for m, s in zip(sub.molecule_id.astype(str), sub.smiles)}


def main():
    sfx = "" if A.BASE_VARIANT == "e1all_lock" else f"_{A.BASE_VARIANT}"
    sfx += f"_{TAG}" if TAG else ""
    model = json.loads(Path(os.environ.get("ARB_MODEL_OUT", B.MODEL)).read_text(encoding="utf-8"))
    rows = pd.read_parquet(ROOT / f"tmp/arbiter/fit_rows{sfx}.parquet")
    lists = json.loads((ROOT / f"tmp/arbiter/fit_lists{sfx}.json").read_text(encoding="utf-8"))
    res = {}
    for name, panel, c3 in PANELS:
        data, fp = GS.load(panel, c3)
        a = study_lists(model, rows[rows.panel == name], lists[name], data["key"])
        b = notebook_lists(data, fp, name, model)
        if GENR2:                                 # study side of expA107: genr2 on the noc lists
            key, gen, pre = data["key"], GS.gen_top(data), PRE.get(name, {})
            for m, lst in a.items():
                g = gen.get(str(m))
                if g and (pre.get(str(m)) or [None])[0] == g and lst and key(lst[0]) != key(g):
                    rest = [t for t in lst if key(t) != key(g)]
                    a[m] = (rest[:1] + [g] + rest[1:])[:25]
        if GEN3:                                  # study side of expA117 H3 on the genr2 lists
            key, gg = data["key"], gen_lists(data)
            for m, lst in a.items():
                gens = gg.get(str(m)) or []
                a[m] = GH.hedge("H3", lst, {key(s) for s in gens}, (gens[0] if gens else None), {}, key)
        same = sum(a[m] == b.get(m) for m in a)
        changed = sum(a[m][:1] != lists[name][m]["final"][:1] for m in a)
        res[name] = dict(molecules=len(a), identical=same, arbiter_changed_top1=changed)
    ok = all(v["identical"] == v["molecules"] for v in res.values())
    out = dict(parity="PASS" if ok else "FAIL", panels=res)
    (S.VAL / f"arbiter_parity{sfx}{'_r2' if R2 else ''}{'_noc' if NOC else ''}{'_genr2' if GENR2 else ''}{'_gen3' if GEN3 else ''}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
