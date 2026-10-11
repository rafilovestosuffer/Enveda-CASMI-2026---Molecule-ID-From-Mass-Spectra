"""child-009: nursrijan/casmi26-metric-fusion-consensus-backfill (Apache-2.0; measured 0.435 verbatim per the
alexchilton lineage map; base obstacledeveloper V1.1 = bobthebot369 V18 + metric-safe tail, 0.433) plus the two
steps of samanyu1808/casmi26-iceberg-where-glacier-is-blind (claimed 0.438 on V1.1):
  * fusion window 40 -> 80 (fuse2 and both overlay fusions), so GLACIER can lift deep same-formula isomers
  * ICEBERG-only re-rank of the fused list where GLACIER has no score (no [M+H]+ spectrum), in fuse2's re-rank and in
    both overlays
Only these exact-once (or exact-twice for the overlays) text patches; outputs cleared; RDKit 2026.03.3 asserted.

    python EXP/EXP002/children/child-009/build.py
"""

import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = glob.glob(str(ROOT / "external/public_nb/nursrijan__casmi26-metric-fusion-consensus-backfill/*.ipynb"))[0]
SLUG = "enveda-exp002-c009-mfcb-fuse80-iceonly"

OVR_OLD = """        if _ice and _gl:
            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores,
                [_form2(s) for s in _candidates], [{}, _gl], [ICE_LAM, GL_LAM], top_n=len(_candidates))
            _candidates = [_candidates[i] for i in _order]
"""
OVR_NEW = OVR_OLD + """        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score
            _order = ice_fuse.rerank(_candidates, _keys, _scores, [_form2(s) for s in _candidates], _ice,
                                     lam=ICE_LAM, top_n=len(_candidates))
            _candidates = [_candidates[i] for i in _order]
"""
PATCHES = [  # (old, new, expected count)
    ("def fuse2(v_smis, e_smis, e_keys, n=40):",
     "FUSE_N = 80   # child-009 (samanyu1808 v13): was 40\ndef fuse2(v_smis, e_smis, e_keys, n=FUSE_N):", 1),
    ("(ice if CELL19_ICE else {}), lam=ICE_LAM, top_n=len(fsm))",
     "(ice if (CELL19_ICE or not gl_of(mid)) else {}), lam=ICE_LAM, top_n=len(fsm))   # child-009: ICE where no GL", 1),
    ("limit=40)", "limit=FUSE_N)", 2),
    (OVR_OLD, OVR_NEW, 2),
]


def main():
    nb = json.loads(Path(SRC).read_text(encoding="utf-8"))
    for old, new, n in PATCHES:
        hits = sum("".join(c["source"]).count(old) for c in nb["cells"] if c["cell_type"] == "code")
        assert hits == n, (old[:70], hits, n)
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                c["source"] = ["".join(c["source"]).replace(old, new)]
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            c.update(outputs=[], execution_count=None)
            compile("".join(c["source"]), SLUG, "exec")
    code = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert "rdkit.__version__ == '2026.03.3'" in code
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": [__doc__]})
    out = ROOT / "EXP/EXP002/kernels/c009_mfcb_fuse80_iceonly"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((ROOT / "EXP/EXP002/kernels/c001_v18_fork/kernel-metadata.json").read_text(encoding="utf-8"))
    src_meta = json.loads(Path(SRC).with_name("kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb",
                is_private=True, enable_internet=False,
                dataset_sources=sorted(set(meta["dataset_sources"]) | set(src_meta["dataset_sources"])))
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    main()
