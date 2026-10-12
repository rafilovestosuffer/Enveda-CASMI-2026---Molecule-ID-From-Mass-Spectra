"""Team-account (rhrhrhrhrh) copies of the three fold0_np validation kernels that also dump GLACIER-E1 scores.

    python EXP/EXP002/patches/build_val_kernel_e1.py          # all three
    python EXP/EXP002/patches/build_val_kernel_e1.py lib      # one of lib | nospec_fs | dbdrop

Source: the committed notebooks in EXP/EXP002/kernels/val_fold0np_{mode}/ (the ones whose stage dumps are in
reports/val/), copied as they are (no EMBED re-sync, no CFG change). One addition in the forward-model cell, after
GLACIER / FRAG / GL_MH and before the stage dumps: E1 (GLACIER fine-tuned on enveda-180 timsTOF, dataset
rhrhrhrhrh/enveda-glacier-ft) on the same candidate set ICE/GLACIER score (`cands`), every adduct
(build_ice_input(..., covered_only=False)), run like child-017's E1_BLOCK. Output stage_cache/e1.json in the gl.json
format {mid: {smiles: score | None}}. Any E1 failure -> {} and the rest of the run is unchanged.

Output: EXP/EXP002/kernels/team_rhrh/val_fold0np_{mode}_e1/, id rhrhrhrhrh/enveda-exp002-val-fold0np-{mode}-e1.
Pushed by rhrhrhrhrh with their own Kaggle CLI (kaggle kernels push -p <folder>); the agent never pushes these.
Not a submission kernel.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
KDIR = ROOT / "EXP" / "EXP002" / "kernels"
OWNER = "rhrhrhrhrh"
E1_DATASET = "rhrhrhrhrh/enveda-glacier-ft"
MODES = ("lib", "nospec_fs", "dbdrop")
ANCHOR = "log('ICE molecules', len(ICE_SCORES), '| GL molecules', len(GL_SCORES), '| FRAG molecules', len(FRAG))\n"
OLD_GLFT = "rafiurrahman01/enveda-glacier-ft"

E1_BLOCK = r'''# ---- EXP002 val-e1: GLACIER-E1 (timsTOF fine-tune) on the ICE/GLACIER candidate set, every adduct -> e1.json
E1_SCORES = {}
if CFG['VALIDATION'] and not IS_RERUN:
    try:
        E1_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))
        _e1_items = ice_fuse.build_ice_input(te, cands, covered_only=False)   # all adducts, negative mode included
        log('E1 input molecules', len(_e1_items), 'candidates', sum(len(it['cands']) for it in _e1_items))
        gc.collect(); torch.cuda.empty_cache()
        E1_SCORES = gl_fuse.run_gl(E1_PKG, _e1_items, workdir=os.path.join(WORK, 'e1_work'), device='cuda',
                                   budget_s=3600, site=os.path.join(WORK, 'ice_site'),
                                   wheels=os.path.join(ICE_PKG, 'wheels'), extra_args=['--any-rdkit'])
        _f = os.path.join(WORK, 'e1_work', 'gl_out.json.meta.json')
        print('E1 meta', open(_f).read()[:1500] if os.path.exists(_f) else 'missing')
    except Exception as _e:
        E1_SCORES = {}
        print('E1 FAILED -> e1.json empty:', repr(_e))
    log('E1 molecules scored', sum(1 for v in E1_SCORES.values()
                                   if isinstance(v, dict) and any(x is not None for x in v.values())))
    dump('e1', E1_SCORES)
# ---- end val-e1
'''

NOTE = ("\n\n**val-e1 (team account):** same notebook as `rafiurrahman01/enveda-exp002-val-fold0np-{mode}` plus one "
        "GLACIER-E1 run (timsTOF fine-tune, every adduct) on the ICE/GLACIER candidate set, dumped to "
        "`stage_cache/e1.json` for CPU replay. Validation only, not a submission kernel.")


def build(mode: str) -> Path:
    slug_src = f"enveda-exp002-val-fold0np-{mode.replace('_', '-')}"
    src = KDIR / f"val_fold0np_{mode}"
    meta = json.loads((src / "kernel-metadata.json").read_text(encoding="utf-8"))
    assert meta["code_file"] == f"{slug_src}.ipynb", meta["code_file"]
    nb = json.loads((src / meta["code_file"]).read_text(encoding="utf-8"))
    hits = [c for c in nb["cells"] if c["cell_type"] == "code" and ANCHOR in "".join(c["source"])]
    assert len(hits) == 1, len(hits)
    s = "".join(hits[0]["source"])
    assert s.count(ANCHOR) == 1
    head = s.split(ANCHOR)[0]
    for name in ("cands = ", "ICE_PKG = ", "import gl_fuse", "import fuse as ice_fuse", "GL_MH = {}"):
        assert name in head, name                     # names the E1 block relies on, defined earlier in the cell
    hits[0]["source"] = [s.replace(ANCHOR, E1_BLOCK + ANCHOR)]
    md = nb["cells"][0]
    assert md["cell_type"] == "markdown"
    md["source"] = ["".join(md["source"]) + NOTE.format(mode=mode.replace('_', '-'))]
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), slug_src, "exec")
    slug = f"{slug_src}-e1"
    out = KDIR / "team_rhrh" / f"val_fold0np_{mode}_e1"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    ds = [d for d in meta.get("dataset_sources", []) if d != OLD_GLFT]
    bad = [d for d in ds if d.split("/")[0] == "rafiurrahman01"]
    assert not bad, f"rafiurrahman01 datasets rhrhrhrhrh cannot read: {bad}"
    assert not meta.get("kernel_sources") and not meta.get("model_sources")
    meta.update(id=f"{OWNER}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                enable_internet=False, is_private=True, dataset_sources=ds + [E1_DATASET])
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    modes = sys.argv[1:] or list(MODES)
    for m in modes:
        if m not in MODES:
            raise SystemExit(f"usage: build_val_kernel_e1.py [{'|'.join(MODES)}]")
        print("built", build(m))
