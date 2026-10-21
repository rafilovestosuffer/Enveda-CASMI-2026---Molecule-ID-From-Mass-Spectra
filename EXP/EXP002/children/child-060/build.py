"""child-060 = fork of dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures (latest = his v18) as the new
public base and a public calibration (22 Oct 2026, D-2026-10-22-01). Pulled with the official CLI (`kaggle kernels pull
-m`) into tmp/public_nb_1022/gluzdov_data/ and scanned: internet off, no network calls, no molecule-id literals, the
usual commit switch (12 visible molecules on a commit, everything on the scoring rerun).

    .venv/Scripts/python.exe EXP/EXP002/children/child-060/build.py

Variants (code cells byte-identical to the source except the one literal named here):
  a  verbatim v18 (author's own changes after his public 0.464 v16: five fold-safe FPNets in the PubChem channel
     [v18] and 20 spectral parents for engine 1's generator [v17]; both unscored by him on 21 Oct)
  b  v18 with GEN_N_ANALOG = 6 (engine 1's default, as in v16) -> isolates the v17 parents change on the same base.
v16 itself cannot be rebuilt by literal edits: the v18 PubChem worker asserts five folds.
Outputs: EXP/EXP002/kernels/c060<v>_gluzdov_v18/ (Rafi id) and tmp/c060<v>_gluzdov_v18_rhrh/ (rhrh id).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "tmp/public_nb_1022/gluzdov_data"
URL = "https://www.kaggle.com/code/dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures"
NUM = "060"
VARIANTS = {"a": None, "b": ("GEN_N_ANALOG = 20\n", "GEN_N_ANALOG = 6\n")}


def build(v):
    nb_path = next(SRC.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"]
    changed = []
    if VARIANTS[v]:
        old, new = VARIANTS[v]
        for i, c in enumerate(nb["cells"]):
            s = "".join(c["source"])
            if c["cell_type"] == "code" and old in s:
                assert s.count(old) == 1
                c["source"] = s.replace(old, new).splitlines(keepends=True)
                changed.append(i)
        assert len(changed) == 1, changed
    note = (f"> **Fork for a public calibration (CUET_AL_Masaar, child-{NUM}{v}).** Source: [{URL}]({URL}) by Dmitrii "
            "Gluzdov (dmitriigluzdov), latest version (v18); all credit to the author and every upstream author credited "
            "below. " + ("Code cells, datasets and the pinned image unchanged." if v == "a" else
                         "One literal changed: GEN_N_ANALOG 20 -> 6 (engine default, as in the author's v16).") + "\n\n")
    nb["cells"][md[0]]["source"] = (note + "".join(nb["cells"][md[0]]["source"])).splitlines(keepends=True)
    diff = [i for i, (a, b) in enumerate(zip(before["cells"], nb["cells"]))
            if a["cell_type"] == "code" and "".join(a["source"]) != "".join(b["source"])]
    assert diff == changed and len(before["cells"]) == len(nb["cells"]), (diff, changed)
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    assert meta.get("enable_internet") is False and meta.get("docker_image") and meta.get("enable_gpu") is True
    slug = f"enveda-exp002-c{NUM}{v}-gluzdov-v18"
    outs = []
    for owner, dst in (("rafiurrahman01", ROOT / f"EXP/EXP002/kernels/c{NUM}{v}_gluzdov_v18"),
                       ("rhrhrhrhrh", ROOT / f"tmp/c{NUM}{v}_gluzdov_v18_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", is_private=True)
        m.pop("id_no", None)               # never push against someone else's kernel
        m.pop("keywords", None)
        dst.mkdir(parents=True, exist_ok=True)
        (dst / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (dst / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append((dst, slug, len(m.get("dataset_sources", []))))
    return outs


if __name__ == "__main__":
    for v in (sys.argv[1:] or ["a", "b"]):
        for dst, slug, nds in build(v):
            print("built", v, dst.relative_to(ROOT), slug, "| datasets", nds)
