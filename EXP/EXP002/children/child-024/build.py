"""child-024 = child-020 + public-frontier PubChem promotion threshold rel > 250 -> rel > 150 (expA67).

Single change vs child-020: one literal in the gated PubChem merge cell, the exact text replayed by
frontier_study.cells_for(rel=150). Every other cell is byte-identical to child-020 (asserted).
Public evidence (other authors, official board): rel150 +0.006 on the D5 base and +0.004 on E006 + rank-2 hedge.
Our replay (expA67): see reports/val/frontier_study*.json. The engine-2 rank-2 hedge is NOT included: it lost
-0.017 on NPX dbdrop in the same replay.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import frontier_study as S  # noqa: E402
import production_replay as PR  # noqa: E402

SRC_DIR = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc"
SRC = SRC_DIR / "enveda-exp002-c020-c015-e1pc.ipynb"
DST_DIR = ROOT / "EXP/EXP002/kernels/c024_c020_rel150"
DST = DST_DIR / "enveda-exp002-c024-c020-rel150.ipynb"

nb = json.loads(SRC.read_text(encoding="utf-8"))
old = PR.source_cells()["merge"]
new = S.cells_for(rel=150)["merge"]
assert old != new and old.count(S.REL_OLD) == 1
hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and old in "".join(c["source"])]
assert len(hits) == 1, hits
i = hits[0]
text = "".join(nb["cells"][i]["source"])
assert text.count(old) == 1
text = text.replace(old, new)
nb["cells"][i]["source"] = text.splitlines(keepends=True)
nb["cells"][0]["source"] = ("child-024: child-020 + PubChem promotion clause rel > 250 -> rel > 150 "
                            "(public-frontier threshold; expA67). Every other cell is child-020.\n\n"
                            + "".join(nb["cells"][0]["source"])).splitlines(keepends=True)
before = json.loads(SRC.read_text(encoding="utf-8"))
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert changed == [0, i], changed
assert nb["cells"][0]["cell_type"] == "markdown"
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
meta.update(id="rafiurrahman01/enveda-exp002-c024-c020-rel150", title="enveda exp002 c024 c020 rel150",
            code_file=DST.name)
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("child-024 built; changed cells", changed)
