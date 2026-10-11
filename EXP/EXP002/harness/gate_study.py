"""Pool-presence gate study: when should the PubChem-only list lead the final list?

    python EXP/EXP002/harness/gate_study.py [--k 3]

Uses the three fold0_np stage dumps (same 244 molecules): lib and nospec (truth in the pool) and dbdrop (truth
removed from the pool and the engine lists; only PubChem can return it). Per (class, molecule):
  rr_pipe   reciprocal rank of the v18-exact fusion_core replay
  rr_pc     reciprocal rank when the top-k PubChem-only structures lead and the pipeline list follows (dedup by key)
  features  lib_max, base top score / gap (ranker), PubChem rel = fz_top - best_pool_fz, pc top f.z, list sizes
Reports: pipeline MRR per class, PC-lead MRR per class, oracle gate MRR, and a logistic gate fitted with
GroupKFold by molecule (each structure appears in all three classes), evaluated per class and for mixes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import npx_harness as H  # noqa: E402

R = ROOT / "reports/val"
CLASSES = {"lib": (R / "enveda-exp002-val-fold0np-lib/stage_cache", False),
           "nospec": (R / "enveda-exp002-val-fold0np-nospec-fs/stage_cache", False),
           "dbdrop": (R / "enveda-exp002-val-fold0np-dbdrop/stage_cache", True)}
V18 = dict(POP_MU=0.15, FRAG_LAM=0.0, FUSE_ALPHA=0.6, POST_ICE_LAM=0.0)


def per_molecule(stage: Path, drop: bool, k: int) -> pd.DataFrame:
    sys.path.insert(0, str(ROOT / "vendor/fork_src"))
    import fusion_core
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from rdkit import Chem
    load = lambda n: json.loads((stage / f"{n}.json").read_text()) if (stage / f"{n}.json").exists() else {}
    base, pc, eng, ice, gl, frag, meta = (load(n) for n in ("base", "pc", "eng", "ice", "gl", "frag", "meta"))
    lab = pd.read_csv(stage / "val_labels.csv").set_index("molecule_id")
    cache = H.key_cache(stage, H._dump_smiles(base, pc, eng, lab))
    key = lambda s: cache.get(s) if s in cache else cache.setdefault(s, H._taut_key(s))
    if drop:
        base, eng = H._drop_truth(base, eng, lab, key)
    fuse_mods = {}
    for name in ("fuse", "gl_fuse"):
        p = stage.parent / "fwd" / f"{name}.py"
        if p.exists():
            sys.path.insert(0, str(p.parent)); fuse_mods[name] = __import__(name)
    pp = stage.parent / "pool_pop.npy"
    pool_pop = np.load(pp) if pp.exists() else None

    def formula(s):
        try:
            return CalcMolFormula(Chem.MolFromSmiles(s))
        except Exception:
            return s
    order = meta.get("mol_order") or list(lab.index)
    sample = meta.get("sample_ids") or list(lab.index)
    sub, _ = fusion_core.build_submission(base, pc, eng, ice, gl, V18, order, sample, ice_fuse=fuse_mods.get("fuse"),
                                          gl_fuse=fuse_mods.get("gl_fuse"), score_key=key, formula=formula,
                                          log=lambda *a: None, pool_pop=pool_pop, frag_scores=frag)
    rows = []
    for mid, smiles in zip(sub.molecule_id, sub.smiles):
        t = key(lab.smiles[mid])
        pipe = smiles.split(";")
        p = pc.get(str(mid)) or pc.get(mid) or {}
        pcl = list(p.get("pc", []))[:k]
        lead, seen = [], set()
        for s in pcl + pipe:
            kk = key(s)
            if kk in seen:
                continue
            seen.add(kk); lead.append(s)
        rr = lambda lst: next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
        b = base.get(str(mid)) or base.get(mid) or [[], [], 0.0, [], [], []]
        scs = list(b[3]) if len(b) > 3 else []
        fzt = p.get("fz_top") if p.get("fz_top") is not None else (p.get("pc_fz") or [np.nan])[0]
        bp = p.get("best_pool_fz")
        ic, g_ = ice.get(str(mid), {}) or {}, gl.get(str(mid), {}) or {}
        mx = lambda d, lst: max([v for v in (d.get(x) for x in lst) if v is not None], default=np.nan)
        bt, pt = list(b[0])[:3], list(p.get("pc", []))[:3]
        pids = list(b[5]) if len(b) > 5 else []
        bpop = float(pool_pop[pids[0]]) if (pool_pop is not None and pids and pids[0] >= 0) else np.nan
        pform = (p.get("pc_form") or [None])[0]
        bform = (list(b[4]) or [None])[0] if len(b) > 4 else None
        extra = dict(ice_b=mx(ic, bt), ice_p=mx(ic, pt), gl_b=mx(g_, bt), gl_p=mx(g_, pt), base_pop=bpop,
                     same_form=float(pform is not None and pform == bform))
        extra.update(ice_d=extra['ice_p'] - extra['ice_b'], gl_d=extra['gl_p'] - extra['gl_b'])
        rows.append(dict(mid=str(mid), rr_pipe=rr(pipe), rr_pc=rr(lead), lib_max=float(b[2] or 0.0), **extra,
                         base_top=scs[0] if scs else np.nan, base_gap=(scs[0] - scs[1]) if len(scs) > 1 else np.nan,
                         n_base=len(b[0]), pc_top=(p.get("pc_fz") or [np.nan])[0],
                         rel=(float(fzt) - float(bp)) if (fzt is not None and bp is not None and np.isfinite(float(bp)))
                         else np.nan, n_pc=len(p.get("pc", []))))
    return pd.DataFrame(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--model", default="lr", choices=["lr", "gbm"])
    a = ap.parse_args(argv)
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    D = pd.concat([per_molecule(s, d, a.k).assign(cls=c) for c, (s, d) in CLASSES.items()], ignore_index=True)
    F = ["lib_max", "pc_top", "rel", "ice_b", "ice_p", "gl_b", "gl_p",
         "ice_d", "gl_d", "base_pop", "same_form"]
    if a.model == "gbm":
        from sklearn.ensemble import HistGradientBoostingClassifier
    X = D[F].fillna(D[F].median()).to_numpy()
    y = (D.rr_pc > D.rr_pipe).astype(int).to_numpy()
    w = (D.rr_pc - D.rr_pipe).abs().to_numpy() + 1e-3
    p = np.zeros(len(D))
    for tr, te in GroupKFold(5).split(X, groups=D.mid):
        m = (HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, l2_regularization=1.0)
             if a.model == "gbm" else LogisticRegression(max_iter=2000, C=1.0))
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
        m.fit((X[tr] - mu) / sd, y[tr], sample_weight=w[tr])
        p[te] = m.predict_proba((X[te] - mu) / sd)[:, 1]
    D["p"] = p
    out = {}
    for c in CLASSES:
        d = D[D.cls == c]
        out[c] = dict(n=len(d), pipe=round(d.rr_pipe.mean(), 4), pc_lead=round(d.rr_pc.mean(), 4),
                      oracle=round(np.maximum(d.rr_pipe, d.rr_pc).mean(), 4),
                      **{f"gate{t}": round(np.where(d.p > t, d.rr_pc, d.rr_pipe).mean(), 4) for t in (0.3, 0.5, 0.7)},
                      lead_rate05=round(float((d.p > 0.5).mean()), 3))
    for c, v in out.items():
        print(c, v)
    for wl, wn, wd in [(1, 1, 1), (1, 1, 2), (0.5, 0.5, 1)]:
        tot = wl + wn + wd
        for col in ("pipe", "gate0.5", "oracle"):
            print(f"mix lib{wl}/nospec{wn}/dbdrop{wd} {col}:",
                  round((wl * out['lib'][col] + wn * out['nospec'][col] + wd * out['dbdrop'][col]) / tot, 4))
    D.to_csv(ROOT / "EXP/EXP002/harness/gate_study_rows.csv", index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
