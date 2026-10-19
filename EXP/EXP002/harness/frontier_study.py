"""expA67: public-frontier ranking rules replayed on our validation dumps (CPU, aggregates only).

The public frontier on 15 Oct 2026 (official CLI kernel pulls) is E006 + PubChem promotion rel>150 + engine-2
rank-2 hedge, author-reported public 0.446. Each rule is one or two lines; this study runs them through the actual
c020 notebook ranking cells (production_replay.replay), so every other stage is byte-identical to production.

Variants (fixed before any number was seen, 15 Oct 2026):
  c009          our public 0.439 reference (consensus backfill, fusion window 80, ICE fallback)
  c020          our public 0.439 (c009 + E1 in the PubChem reorder)
  e006          c009 with fusion window 80 -> 40, no legacy-fusion ICE fallback, no consensus backfill
                (canqiang E006 / antriksharya base, public 0.440-0.442)
  e006_rel150   e006 + promotion clause rel > 250 -> rel > 150 (seyitkaangunes, public +0.004 on E006)
  e006_e2r2     e006 + engine-2 rank-2 hedge (antriksharya, public 0.442-0.443)
  e006_rel150_e2r2   the public 0.446 recipe
  c020_rel150_e2r2   our c020 + both public rules
  e006e1_rel150_e2r2 public 0.446 recipe + our E1 PubChem reorder (c020's only change)

Pre-registered reading (do-no-harm, because the gain evidence is the public board):
  a rule is ADOPTABLE iff, against its parent, no panel has a paired 95% CI entirely below 0, and the
  molecule-pooled delta over all panels is >= 0. Panels: NPX lib (250), NPX dbdrop (250), fold0_np lib (241),
  nospec (244), dbdrop (244). NPX nospec is a 10-molecule smoke and is reported, never used for the rule.
  NPX channels are exposed (engine models saw these structures); fold0_np caches have older upstream settings.
  This is a ranking replay on cached scores, not an end-to-end run.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import npx_validation as NV  # noqa: E402

FUSE_OLD = "FUSE_N = 80   # child-009 (samanyu1808 v13): was 40"
ICE_FB_OLD = "(ice if (CELL19_ICE or not gl_of(mid)) else {})"
REL_OLD = "or (rel > 250.0):"


def cells_for(e006=False, rel=None):
    c = dict(PR.source_cells())
    if e006:
        assert c["fuse"].count(FUSE_OLD) == 1 and c["fuse"].count(ICE_FB_OLD) == 1
        c["fuse"] = c["fuse"].replace(FUSE_OLD, "FUSE_N = 40").replace(ICE_FB_OLD, "(ice if CELL19_ICE else {})")
        c["consensus"] = "pass\n"
    if rel is not None:
        assert c["merge"].count(REL_OLD) == 1
        c["merge"] = c["merge"].replace(REL_OLD, f"or (rel > {float(rel)}):")
    return c


def e2rank2(lists, eng, score_key):
    """antriksharya's E006 + engine-2 cell, MODE='rank2', reproduced exactly on the final lists."""
    from rdkit import Chem

    def keyp(s):
        if not isinstance(s, str) or not s or s == "CCO":
            return None
        try:
            return (score_key(s) or None) if Chem.MolFromSmiles(s) is not None else None
        except Exception:
            return None

    st = dict(rows=0, x1_missing=0, x1_invalid=0, same_as_r1=0, guess=0)
    out = {}
    for m, toks in lists.items():
        st["rows"] += 1
        toks = [t for t in toks if t]
        r1 = toks[0] if toks else "CCO"
        e = eng.get(str(m)) if isinstance(eng, dict) else None
        l = [x for x in (e.get("smiles") or []) if x and x != "CCO"] if e else []
        out[m] = toks
        if not l:
            st["x1_missing"] += 1
            continue
        kx = keyp(l[0])
        if kx is None:
            st["x1_invalid"] += 1
        elif kx == keyp(r1):
            st["same_as_r1"] += 1
        else:
            st["guess"] += 1
            seen, new = set(), []
            for t in toks[:1] + [l[0]] + toks[1:]:
                k = keyp(t) or t
                if k not in seen:
                    seen.add(k)
                    new.append(t)
            out[m] = new[:25]
    return out, st


VARIANTS = {  # name: (replay variant, e006, rel, e2r2)
    "c009": ("c009", False, None, False),
    "c020": ("c020", False, None, False),
    "e006": ("c009", True, None, False),
    "e006_rel150": ("c009", True, 150, False),
    "e006_e2r2": ("c009", True, None, True),
    "e006_rel150_e2r2": ("c009", True, 150, True),
    "c020_rel150_e2r2": ("c020", False, 150, True),
    "e006e1_rel150_e2r2": ("c020", True, 150, True),
}
CONTRASTS = [  # (variant, parent)
    ("e006", "c009"), ("e006_rel150", "e006"), ("e006_e2r2", "e006"), ("e006_rel150_e2r2", "e006"),
    ("e006_rel150_e2r2", "c009"), ("e006_rel150_e2r2", "c020"), ("c020_rel150_e2r2", "c020"),
    ("e006e1_rel150_e2r2", "e006_rel150_e2r2"), ("e006e1_rel150_e2r2", "c020"),
]
# Second pass (added 15 Oct before its numbers were seen): c009 + rel150 is the already-committed kernel
# rafiurrahman01/enveda-exp002-c012-c009-relpromo150p0 v1; c020 + rel150 isolates the promotion knob on our pipeline.
if os.environ.get("FRONTIER_SET") == "rel150":
    VARIANTS = {k: VARIANTS[k] for k in ("c009", "c020")}
    VARIANTS.update({"c009_rel150": ("c009", False, 150, False), "c020_rel150": ("c020", False, 150, False),
                     "c020_e2r2": ("c020", False, None, True)})
    CONTRASTS = [("c009_rel150", "c009"), ("c020_rel150", "c020"), ("c020_e2r2", "c020")]


def run(d):
    d = Path(d)
    data = (PR.load_npx_stage(d / "npx" / "stage_cache") if (d / "npx").exists()
            else PR.load_stage(d / "stage_cache", "dbdrop" in d.name))
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    skey = data.get("score_key", data["key"])
    out = dict(dir=d.name, mask=data["meta"].get("mask", d.name), e1_molecules=sum(1 for v in data["e1"].values() if v))
    rr, lists_by = {}, {}
    for name, (variant, e006, rel, e2r2) in VARIANTS.items():
        sub, _, st = PR.replay(data, variant, cells_for(e006, rel))
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        hedge = None
        if e2r2:
            lists, hedge = e2rank2(lists, data["eng"], skey)
        out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
        out[name].update(merge=st["merge"], short_lists=st["short_lists"], hedge=hedge)
        lists_by[name] = lists
        print(f"{d.name} {name} mrr={out[name]['mrr']:.4f}", flush=True)
    out["contrasts"] = {}
    for a, b in CONTRASTS:
        dl, lo, hi = PR.H.bootstrap_delta(rr[a], rr[b])
        out["contrasts"][f"{a}_vs_{b}"] = dict(delta=dl, ci=[lo, hi], wins=int((rr[a] > rr[b]).sum()),
                                               losses=int((rr[a] < rr[b]).sum()),
                                               top1_changes=sum(lists_by[a][m][:1] != lists_by[b][m][:1] for m in lists_by[a]))
    return out, {k: v.tolist() for k, v in rr.items()}


if __name__ == "__main__":
    res, rrs = [], {}
    for d in sys.argv[1:]:
        o, r = run(d)
        res.append(o)
        rrs[o["dir"]] = r
    pooled = {}
    rule_panels = [o["dir"] for o in res if o.get("mask") != "nospec" or "fold0np" in o["dir"]]
    for a, b in CONTRASTS:
        da = np.concatenate([np.asarray(rrs[p][a]) - np.asarray(rrs[p][b]) for p in rule_panels])
        harm = [p for o in res for p in [o["dir"]] if p in rule_panels and o["contrasts"][f"{a}_vs_{b}"]["ci"][1] < 0]
        pooled[f"{a}_vs_{b}"] = dict(pooled_delta=float(da.mean()), n=int(len(da)), panels_ci_below_0=harm,
                                     adoptable=bool(da.mean() >= 0 and not harm))
    report = dict(panels=res, rule_panels=rule_panels, pooled=pooled)
    print(json.dumps(pooled, indent=1))
    Path(os.environ.get("OUT", "reports/val/frontier_study.json")).write_text(json.dumps(report, indent=1, default=float))
