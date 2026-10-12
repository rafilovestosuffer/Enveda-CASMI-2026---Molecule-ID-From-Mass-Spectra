"""child-018: child-017 + GLACIER-E1 fallback re-rank of the final fused list where neither GLACIER nor ICEBERG has
scores (in practice: negative-mode-only molecules), lib_max < 0.9 only.

c009's final fusion cells re-rank with GLACIER when it has scores, else with ICEBERG ("ICE fallback", public +0.005),
else not at all. ICEBERG and production GLACIER only cover positive [M+H]+/[M+Na]+, so negative-only molecules get no
forward evidence. This adds the third branch with E1 (scores from child-017's all-adduct E1 run), same within-formula
re-rank (gl_fuse.rerank_multi, lam 1.0), in both fusion cells. Library hits (lib_max >= 0.9) are left alone.

Leak-free evidence (fwd_hold, HOLD-180, PubChem candidates): negative-mode molecules, within-formula E1 lam 1:
+0.117 MRR (n 59) vs no forward term; production ICE/GL give 0 there. Clean E1 decoy eval [M-H]- 0.756 -> 0.958,
formate 0.595 -> 0.913 (2 seeds agree).

    python EXP/EXP002/children/child-018/build.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


c17 = _load("c17_build", ROOT / "EXP/EXP002/children/child-017/build.py")
SLUG = "enveda-exp002-c018-c017-e1neg"
OUT = ROOT / "EXP/EXP002/kernels/c018_c017_e1neg"
E1_LIB_MAX = 0.9

OLD = '''        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score
            _order = ice_fuse.rerank(_candidates, _keys, _scores, [_form2(s) for s in _candidates], _ice,
                                     lam=ICE_LAM, top_n=len(_candidates))
            _candidates = [_candidates[i] for i in _order]
'''
NEW = OLD + '''        elif (isinstance(E1_SCORES, dict) and E1_SCORES.get(_mid)
              and float((BASE.get(_mid) or BASE.get(str(_mid)) or ([], [], 1.0))[2] or 0.0) < %(lib)r):
            # child-018: GLACIER-E1 where neither GLACIER nor ICEBERG has scores (negative-mode-only molecules)
            _e1 = {k: v for k, v in E1_SCORES.get(_mid, {}).items() if v is not None}
            if _e1:
                try:
                    _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],
                                                  [_e1], [1.0], top_n=len(_candidates))
                    C18_STATS['reranked'] += 1; C18_STATS['top1_changed'] += int(_order[:1] != [0])
                    _candidates = [_candidates[i] for i in _order]
                except Exception as _e18:
                    C18_STATS['errors'] += 1
''' % dict(lib=E1_LIB_MAX)


def build():
    c17.build()
    nb = json.loads((c17.OUT / f"{c17.SLUG}.ipynb").read_text(encoding="utf-8"))
    sites = [c for c in nb["cells"] if c["cell_type"] == "code" and OLD in "".join(c["source"])]
    assert len(sites) == 2, len(sites)                       # metric fusion + consensus backfill cells
    first = True
    for c in sites:
        s = "".join(c["source"])
        assert s.count(OLD) == 1
        s = s.replace(OLD, NEW)
        if first:                                            # stats dict defined once, before the first site runs
            s = "C18_STATS = dict(reranked=0, top1_changed=0, errors=0)\n" + s
            first = False
        s = s + "\nprint('child-018 E1 fallback', C18_STATS, flush=True)\n"
        c["source"] = [s]
    nb["cells"][0] = {"cell_type": "markdown", "metadata": {}, "source": [__doc__]}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((c17.OUT / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb")
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", OUT)


if __name__ == "__main__":
    build()
