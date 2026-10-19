"""CPU replay of children 015-018 against the parent v18 fusion_core config on the three fold0_np stage dumps.

    python EXP/EXP002/harness/replay_children.py
    python EXP/EXP002/harness/replay_children.py --lib DIR --nospec DIR --dbdrop DIR [--out JSON]

Each DIR is a stage_cache folder (base/pc/eng/ice/gl/frag/meta.json + val_labels.csv; fwd/ and pool_pop.npy next to
it). stage_cache/e1.json (GLACIER-E1 scores, from the team val-e1 kernels) is used when present; without it the E1
terms are no-ops, so child-017 = child-016 and child-018 = child-017.
dbdrop replays with the truth removed from the base and engine-2 lists (npx_harness --drop-truth), as gate_study.

Variants (fusion_core.build_submission; the gate is a final step on the submission lists):
  parent  v18 config (POP_MU 0.15, FRAG_LAM 0, FUSE_ALPHA 0.6, POST_ICE_LAM 0)
  c015    + PC_XREORDER {ice 1, gl 1}                          (cross-formula PubChem reorder before stage A)
  c016    c015 + child-016 PubChem-lead gate (gate_params.json, threshold and k_lead from the file)
  c017    + PC_XREORDER {ice 1, gl 1, e1 1} + gate
  c018    c017 + E1_FALLBACK_LIB 0.9 + gate
  c020    c015 + PC_XREORDER {ice 1, gl 1, e1 1}, no gate (the public gate in c016/c017/c018 scored 0.415)
Gate features as child-016 (lib_max; max ICE / GL over base top-3 and PubChem top-3; differences; missing -> median).
The PubChem list the gate reads is the cross-formula reordered one (fusion_core.pc_xreorder), as in the gate_study
rows the gate was fitted on; production reads it after the within-formula pass as well.
Reports per class: MRR@25, delta vs parent with a paired bootstrap 95% CI (2000 resamples over molecules, seed 0),
molecules changed. Aggregate lines only; no structures are printed.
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
sys.path.insert(0, str(ROOT / "vendor/fork_src"))
import fusion_core  # noqa: E402
import npx_harness as H  # noqa: E402

R = ROOT / "reports/val"
DEFAULT = {"lib": R / "enveda-exp002-val-fold0np-lib/stage_cache",
           "nospec": R / "enveda-exp002-val-fold0np-nospec-fs/stage_cache",
           "dbdrop": R / "enveda-exp002-val-fold0np-dbdrop/stage_cache"}
DROP = {"lib": False, "nospec": False, "dbdrop": True}
GATE = json.loads((ROOT / "EXP/EXP002/children/child-016/gate_params.json").read_text(encoding="utf-8"))
V18 = dict(POP_MU=0.15, FRAG_LAM=0.0, FUSE_ALPHA=0.6, POST_ICE_LAM=0.0)
X15 = dict(ice=1.0, gl=1.0)
X17 = dict(ice=1.0, gl=1.0, e1=1.0)
VARIANTS = {
    "parent": (V18, False),
    "c015": (dict(V18, PC_XREORDER=X15), False),
    "c016": (dict(V18, PC_XREORDER=X15), True),
    "c017": (dict(V18, PC_XREORDER=X17), True),
    "c018": (dict(V18, PC_XREORDER=X17, E1_FALLBACK_LIB=0.9), True),
    "c020": (dict(V18, PC_XREORDER=X17), False),
}


def _mx(d, lst):
    v = [d.get(x) for x in lst] if isinstance(d, dict) else []
    v = [float(x) for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return max(v) if v else np.nan


def gate(lists, base, pc, ice, gl, key, stats):
    """child-016 final cell on {mid: [smiles]}: PubChem top k_lead leads when P > threshold (dedup by metric key)."""
    out = {}
    for mid, vs in lists.items():
        vs = [x for x in vs if x and x != "CCO"]
        b = base.get(mid, base.get(str(mid)))
        p = pc.get(mid, pc.get(str(mid)))
        if b is not None and p and p.get("pc") and vs:
            ic = ice.get(str(mid), {}) if isinstance(ice, dict) else {}
            g = gl.get(str(mid), {}) if isinstance(gl, dict) else {}
            bt, pt = list(b[0])[:3], list(p["pc"])[:3]
            f = dict(lib_max=float(b[2] or 0.0), ice_b=_mx(ic, bt), ice_p=_mx(ic, pt), gl_b=_mx(g, bt), gl_p=_mx(g, pt))
            f["ice_d"] = f["ice_p"] - f["ice_b"]; f["gl_d"] = f["gl_p"] - f["gl_b"]
            x = np.array([f[k] if np.isfinite(f[k]) else GATE["median"][i] for i, k in enumerate(GATE["features"])])
            zz = (x - np.array(GATE["mu"])) / np.array(GATE["sd"])
            pr = 1.0 / (1.0 + np.exp(-(float(np.dot(zz, GATE["coef"])) + GATE["intercept"])))
            stats["scored"] += 1
            if pr > GATE["threshold"]:
                new, seen = [], set()
                for s in list(p["pc"])[:GATE["k_lead"]] + vs:
                    k = key(s) or s
                    if k in seen:
                        continue
                    seen.add(k); new.append(s)
                stats["lead"] += 1; stats["top1_changed"] += int(new[:1] != vs[:1])
                vs = new
        out[mid] = vs[:25]
    return out


def replay(stage: Path, drop: bool) -> tuple[dict, dict, bool]:
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    load = lambda n: json.loads((stage / f"{n}.json").read_text()) if (stage / f"{n}.json").exists() else {}
    base, pc, eng, ice, gl, frag, meta, e1 = (load(n) for n in ("base", "pc", "eng", "ice", "gl", "frag", "meta", "e1"))
    has_e1 = (stage / "e1.json").exists()
    lab = pd.read_csv(stage / "val_labels.csv").set_index("molecule_id")
    cache = H.key_cache(stage, H._dump_smiles(base, pc, eng, lab))
    key = lambda s: cache.get(s) if s in cache else cache.setdefault(s, H._taut_key(s))
    if drop:
        base, eng = H._drop_truth(base, eng, lab, key)
    mods = {}
    for name in ("fuse", "gl_fuse"):
        p = stage.parent / "fwd" / f"{name}.py"
        if p.exists():
            sys.path.insert(0, str(p.parent)); mods[name] = __import__(name)
    pp = stage.parent / "pool_pop.npy"
    pool_pop = np.load(pp) if pp.exists() else None

    def formula(s):
        try:
            return CalcMolFormula(Chem.MolFromSmiles(s))
        except Exception:
            return s
    order = meta.get("mol_order") or list(lab.index)
    sample = meta.get("sample_ids") or list(lab.index)
    rr, info = {}, {}
    for name, (cfg, use_gate) in VARIANTS.items():
        sub, st = fusion_core.build_submission(base, pc, eng, ice, gl, cfg, order, sample, ice_fuse=mods.get("fuse"),
                                               gl_fuse=mods.get("gl_fuse"), score_key=key, formula=formula,
                                               log=lambda *a: None, pool_pop=pool_pop, frag_scores=frag, e1_scores=e1)
        lists = {m: s.split(";") for m, s in zip(sub.molecule_id, sub.smiles)}
        gs = dict(scored=0, lead=0, top1_changed=0)
        if use_gate:
            pcx = (fusion_core.pc_xreorder(pc, ice, gl, e1, cfg["PC_XREORDER"])[0] if cfg.get("PC_XREORDER") else pc)
            lists = gate(lists, base, pcx, ice, gl, key, gs)
        r = []
        for m in sub.molecule_id:
            t = key(lab.smiles[m])
            r.append(next((1.0 / i for i, s in enumerate(lists[m][:25], 1) if key(s) == t), 0.0))
        rr[name] = np.array(r)
        info[name] = dict(xreorder=st.get("pc_xreorder"), e1_fallback=st["fuse"].get("e1_fallback", 0),
                          e1_top1_changed=st["fuse"].get("e1_top1_changed", 0), gate=gs if use_gate else None)
    return rr, info, has_e1


def boot_ci(d: np.ndarray, n: int = 2000, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for c in DEFAULT:
        ap.add_argument(f"--{c}", type=Path, default=DEFAULT[c])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    res = {}
    for c in DEFAULT:
        rr, info, has_e1 = replay(getattr(a, c), DROP[c])
        b = rr["parent"]
        res[c] = dict(n=len(b), e1_json=has_e1, parent=round(float(b.mean()), 4), variants={})
        print(f"{c}: n {len(b)} | e1.json {'yes' if has_e1 else 'no (E1 terms no-op)'} | parent MRR@25 {b.mean():.4f}")
        for name in list(VARIANTS)[1:]:
            d = rr[name] - b
            lo, hi = boot_ci(d)
            res[c]["variants"][name] = dict(mrr=round(float(rr[name].mean()), 4), delta=round(float(d.mean()), 4),
                                            ci=[round(lo, 4), round(hi, 4)], changed=int((d != 0).sum()),
                                            **info[name])
            g = info[name]["gate"]
            print(f"  {name}: MRR {rr[name].mean():.4f}  delta {d.mean():+.4f} [{lo:+.4f}, {hi:+.4f}]  "
                  f"changed {(d != 0).sum()}"
                  + (f"  | gate lead {g['lead']}/{g['scored']}" if g else "")
                  + (f"  | e1 fallback {info[name]['e1_fallback']}" if info[name]["e1_fallback"] else ""))
        sys.stdout.flush()
    print("mean of the three classes:")
    for name in VARIANTS:
        v = [res[c]["parent"] if name == "parent" else res[c]["variants"][name]["mrr"] for c in DEFAULT]
        print(f"  {name}: {np.mean(v):.4f}")
    if a.out:
        a.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
        print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
