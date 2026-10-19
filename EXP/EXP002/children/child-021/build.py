"""c021: preserve the E1 PubChem cross-formula order when E1 has coverage.

Parent: the existing c020 notebook, unchanged. The old within-formula PC pass
uses f.z/ICE/GL but no E1, so it can erase E1's isomer decisions. Skip that pass
only when at least two finite E1 candidate scores exist. Retain all main-list,
promotion, metric fusion and consensus behavior. No child-016 learned gate.
Build only: no push, queue or submission. See README for validation limitations.
"""
from pathlib import Path
import json
import hashlib

ROOT = Path(__file__).resolve().parents[4]
PARENT = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc"
OUT = ROOT / "EXP/EXP002/kernels/c021_e1_singlepass"
SLUG = "enveda-exp002-c021-e1-singlepass"
# Kaggle v1 resolved the human title to this slug; reuse it, never create a duplicate run.
KERNEL_ID = "rafiurrahman01/enveda-e1-single-pass-diagnostic"
OLD = "if p and p.get('pc_form') and ice:"
NEW = "if p and p.get('pc_form') and ice and not _c21_e1_covered(p, E1_SCORES.get(str(m), {})):"
HELPER = '''# child-021: retain E1 isomer evidence; no change when E1 is missing
def _c21_e1_covered(p, scores):
    values = [scores.get(s) for s in p.get('pc', [])] if isinstance(scores, dict) else []
    return sum(isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)
               for x in values) >= 2
print('child-021 E1 single-pass molecules', sum(_c21_e1_covered(p, E1_SCORES.get(str(m), {}))
                                              for m, p in PC.items()), flush=True)
'''


def patch(nb):
    hits = [c for c in nb["cells"] if c["cell_type"] == "code" and OLD in "".join(c["source"])]
    assert len(hits) == 1, "Parent notebook changed: inspect before rebuilding"
    source = "".join(hits[0]["source"])
    assert source.count(OLD) == source.count("for m in list(BASE):") == 1
    source = source.replace("for m in list(BASE):", HELPER + "for m in list(BASE):").replace(OLD, NEW)
    hits[0]["source"] = [source]
    nb["cells"].insert(0, dict(cell_type="markdown", metadata={}, source=[__doc__]))
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] == "code":
            cell.update(outputs=[], execution_count=None)
            compile("".join(cell["source"]), f"c021_cell_{i}", "exec")
    return nb


def build():
    meta = json.loads((PARENT / "kernel-metadata.json").read_text(encoding="utf-8"))
    parent_file = PARENT / meta["code_file"]
    nb = patch(json.loads(parent_file.read_text(encoding="utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)
    code_file = f"{SLUG}.ipynb"
    (OUT / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta.update(id=KERNEL_ID, title="Enveda E1 single pass diagnostic", code_file=code_file,
                is_private=True, enable_internet=False, enable_gpu=True)
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    provenance = dict(parent=str(parent_file.relative_to(ROOT)), parent_sha256=hashlib.sha256(parent_file.read_bytes()).hexdigest(),
                      status="BUILT_NOT_PUSHED_NOT_QUEUED", sole_change="skip second PC reorder only when E1 covers >=2 candidates")
    (OUT / "build_provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print("Built", OUT)


if __name__ == "__main__":
    build()
