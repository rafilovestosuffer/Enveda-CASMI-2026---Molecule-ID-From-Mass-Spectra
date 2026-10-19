"""child-026 = child-025 (c012 + CC BY ChEBI/LMSD) + metric-keyed engine-2 rank-2 insert (E2R2), appended as one final
cell after the production final pass. No other cell changes (asserted).

E2R2 cell: verbatim last code cell of omerfarukmerey/casmi26-v7c-cc-by-chebi-engine-2-rank-2 v1 (Apache-2.0; idea
antriksharya), pulled with the official CLI. Public evidence (that author): v7c + CC BY swap 0.444 -> + E2R2 0.445.
Our panels reject the hedge (expA67, -0.0098 pooled) but cannot see engine-2 wins (blind spot), and the public board
has rewarded it on every base it was tried on, so this is a calibration submit of a known public variant.
Commit run fails loudly if the overlay breaks; the scoring rerun falls back to the unmodified file.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c025_c012_ccbybio"
SRC = SRC_DIR / "enveda-exp002-c025-c012-ccbybio.ipynb"
E2R2_SRC = Path(__file__).with_name("e2r2_cell.py")
DST_DIR = ROOT / "EXP/EXP002/kernels/c026_c025_e2r2"
SLUG = "enveda-exp002-c026-c025-e2r2"
DST = DST_DIR / f"{SLUG}.ipynb"
HEADER = ("# Credits: engine-2 rank-2 insert idea antriksharya (casmi26-lb-0-443-v7c-engine-2-rank-2-insert, Apache-2.0);\n"
          "# metric-keyed implementation omerfarukmerey (casmi26-v7c-cc-by-chebi-engine-2-rank-2 v1, Apache-2.0), verbatim.\n")

nb = json.loads(SRC.read_text(encoding="utf-8"))
before = json.loads(SRC.read_text(encoding="utf-8"))
cell = E2R2_SRC.read_text(encoding="utf-8")
assert "def e2r2_row(" in cell and "_e2r2_apply(globals()" in cell
src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
for name in ("def metric_identity", "IS_RERUN =", "ENG = {}", "COMP ="):
    assert name in src, name
last = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"][-1]
assert "_result.to_csv('submission.csv', index=False)" in "".join(nb["cells"][last]["source"])
nb["cells"][0]["source"] = ("child-026: child-025 + metric-keyed engine-2 rank-2 insert (final cell). "
                            "Everything else is child-025.\n\n" + "".join(nb["cells"][0]["source"])).splitlines(keepends=True)
nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                        source=(HEADER + cell).splitlines(keepends=True)))
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert changed == [0] and len(nb["cells"]) == len(before["cells"]) + 1, changed
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=DST.name)
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("child-026 built; changed", changed, "+ appended E2R2 cell")
