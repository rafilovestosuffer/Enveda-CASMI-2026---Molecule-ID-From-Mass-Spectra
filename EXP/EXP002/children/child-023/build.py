"""child-023 = child-020 + GLACIER-E1 in the final metric-fusion rerank, with the engine agree-lock (expA65/66).
Single change vs child-020: the overlay cell gets exactly the text replayed by e1_final_study.cells_for(
"e1all", 1.0, lock=True). Every other cell is byte-identical (asserted)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import e1_final_study as S
import production_replay as PR

SRC = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc/enveda-exp002-c020-c015-e1pc.ipynb"
DST_DIR = ROOT / "EXP/EXP002/kernels/c023_c020_e1final"
DST = DST_DIR / "enveda-exp002-c023-c020-e1final.ipynb"

nb = json.loads(SRC.read_text(encoding="utf-8"))
old = PR.source_cells()["overlay"]
new = S.cells_for("e1all", 1.0, lock=True)["overlay"]
hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and old in "".join(c["source"])]
assert len(hits) == 1, hits
i = hits[0]
text = "".join(nb["cells"][i]["source"])
assert text.count(old) == 1
text = text.replace(old, new)
nb["cells"][i]["source"] = text.splitlines(keepends=True)
before = json.loads(SRC.read_text(encoding="utf-8"))
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert changed == [i], changed
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
meta = json.loads((ROOT / "EXP/EXP002/kernels/c020_c015_e1pc/kernel-metadata.json").read_text())
meta.update(id="rafiurrahman01/enveda-exp002-c023-c020-e1final", title="enveda exp002 c023 c020 e1final",
            code_file=DST.name)
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("child-023 built; changed cell", i)
