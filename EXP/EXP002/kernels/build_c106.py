"""Build child-106: taeyangg4/casmi26-lb-0-495-network-fr-p5-tail (public 0.495) unchanged, attributed fork.

Only kernel-metadata id/title/privacy change. The notebook bytes are copied as pulled on 20 Nov 2026
(`kaggle kernels pull taeyangg4/casmi26-lb-0-495-network-fr-p5-tail -m`). D-2026-11-20-01.
usage: python EXP/EXP002/kernels/build_c106.py <pulled_dir>
"""
import hashlib, json, shutil, sys
from pathlib import Path

src = Path(sys.argv[1])
out = Path(__file__).parent / "c106_taeyang_0495"
out.mkdir(exist_ok=True)
nb_src = src / "casmi26-lb-0-495-network-fr-p5-tail.ipynb"
meta = json.loads((src / "kernel-metadata.json").read_text(encoding="utf-8"))
code_file = "enveda-exp002-c106-taeyang-0495.ipynb"
shutil.copyfile(nb_src, out / code_file)
a = hashlib.sha256(nb_src.read_bytes()).hexdigest()
b = hashlib.sha256((out / code_file).read_bytes()).hexdigest()
assert a == b, "copy differs"
src_cells = json.loads(nb_src.read_text(encoding="utf-8"))["cells"]
mode = [l for c in src_cells if c["cell_type"] == "code" for l in "".join(c["source"]).splitlines() if l.startswith("COMMIT_MODE =")]
assert mode and "'fast'" in mode[0], mode
meta.pop("id_no", None)
meta.pop("keywords", None)
meta.update(id="rafiurrahman01/enveda-exp002-c106-taeyang-0495", title="enveda exp002 c106 taeyang 0495",
            code_file=code_file, is_private=True)
assert meta["enable_gpu"] and not meta["enable_internet"]
(out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("notebook sha256", a)
print("datasets", meta["dataset_sources"])
