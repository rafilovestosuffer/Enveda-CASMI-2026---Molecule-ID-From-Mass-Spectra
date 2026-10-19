"""child-025 = child-012 relpromo150 (public 0.443, ref 57229194) + engine-2 ChEBI/LIPID MAPS set swapped to
sergiomalv/casmi-chebi-lmsd-structures (CC BY 4.0) in place of prvsiyan/chebi-lipidmaps-casmi26 (CC BY-NC-SA 4.0).

Single change: one dataset source. The notebook code is byte-identical except the markdown header (asserted); the
engine finds bio_fp.npy / bio_mass.npy / bio_meta.pkl by file name, so exactly one of the two sets is attached.
The new set has 98,433 structures (old 62,744) and was not filtered against competition train structures.
Public evidence (other author, omerfarukmerey v7c notebook): v7c 0.441 -> 0.444 with only this swap; reported
neutral-to-positive (+0.001..+0.003) on every public pipeline tried. Our NPX / fold0_np panels cannot judge an
engine-2 lever (expA67 blind spot), so this is a calibration submit of a known public variant on our best base.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c012_c009_relpromo150p0"
SRC = SRC_DIR / "enveda-exp002-c012-c009-relpromo150p0.ipynb"
DST_DIR = ROOT / "EXP/EXP002/kernels/c025_c012_ccbybio"
SLUG = "enveda-exp002-c025-c012-ccbybio"
DST = DST_DIR / f"{SLUG}.ipynb"
OLD_DS, NEW_DS = "prvsiyan/chebi-lipidmaps-casmi26", "sergiomalv/casmi-chebi-lmsd-structures"

nb = json.loads(SRC.read_text(encoding="utf-8"))
assert nb["cells"][0]["cell_type"] == "markdown"
nb["cells"][0]["source"] = ("child-025: child-012 relpromo150 (public 0.443) + engine-2 ChEBI/LIPID MAPS structures "
                            f"from {NEW_DS} (CC BY 4.0) instead of {OLD_DS}. Code unchanged.\n\n"
                            + "".join(nb["cells"][0]["source"])).splitlines(keepends=True)
before = json.loads(SRC.read_text(encoding="utf-8"))
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert changed == [0] and len(before["cells"]) == len(nb["cells"]), changed
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
ds = meta["dataset_sources"]
assert ds.count(OLD_DS) == 1 and NEW_DS not in ds
meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=DST.name,
            dataset_sources=sorted(d for d in ds if d != OLD_DS) + [NEW_DS])
assert meta["enable_gpu"] and not meta["enable_internet"]
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("child-025 built; changed cells", changed, "datasets", len(meta["dataset_sources"]))
