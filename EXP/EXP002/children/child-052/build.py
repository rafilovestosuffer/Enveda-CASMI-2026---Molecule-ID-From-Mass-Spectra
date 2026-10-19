"""child-052 = verbatim fork of ahmedberatozer/casmi26-v14-pubchemlite as a public calibration (18 Oct 2026). Code cells,
datasets and the pinned Docker image are kept byte-identical; only the kernel id / title and one attribution line in the
first markdown cell change. Source pulled with the official CLI (`kaggle kernels pull -m`) into tmp/public_nb_1018b/ and
scanned: no network calls, no molecule-id literals, no secrets, internet off.

    .venv/Scripts/python.exe EXP/EXP002/children/child-052/build.py

Why: v14 = the author's v13 (public 0.451, its own markdown) + PubChemLite CC0 structures in engine 2's candidate pool
(guhongbin's edit, franciscoangulo dataset, CC0-1.0). The author's team moved to 0.455 twenty minutes after v14's run
(official leaderboard, 18 Oct 08:30 UTC) and v14 is first in the CLI's scoreDescending kernel list. The same edit has
public support on two more lineages (guhongbin own 0.436 -> 0.442; E006 rel150 0.446 -> v459 0.454).
Outputs: EXP/EXP002/kernels/c052_v14_pcl/ (Rafi id) and tmp/c052_v14_pcl_rhrh/ (rhrh id).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "tmp/public_nb_1018b/ahmedberatozer_casmi26-v14-pubchemlite"
URL = "https://www.kaggle.com/code/ahmedberatozer/casmi26-v14-pubchemlite"
NUM, NAME = "052", "v14-pcl"


def build():
    nb_path = next(SRC.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"]
    note = (f"> **Verbatim fork for a public calibration (CUET_AL_Masaar, child-{NUM}).** Source: [{URL}]({URL}) by Ahmed "
            "Berat Ozer (ahmedberatozer); all code cells, datasets and the pinned image are unchanged; all credit to the "
            "author and the upstream authors credited below (PubChemLite edit: Hongbin Gu; dataset: franciscoangulo).\n\n")
    nb["cells"][md[0]]["source"] = (note + "".join(nb["cells"][md[0]]["source"])).splitlines(keepends=True)
    same_code = all(a["source"] == b["source"] for a, b in zip(before["cells"], nb["cells"]) if a["cell_type"] == "code")
    assert same_code and len(before["cells"]) == len(nb["cells"])
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    assert "franciscoangulo/casmi26-pubchemlite-cc0-candidate-fingerprints" in meta["dataset_sources"]
    assert meta.get("enable_internet") is False and meta.get("docker_image")
    slug = f"enveda-exp002-c{NUM}-{NAME}"
    outs = []
    for owner, dst in (("rafiurrahman01", ROOT / f"EXP/EXP002/kernels/c{NUM}_{NAME.replace('-', '_')}"),
                       ("rhrhrhrhrh", ROOT / f"tmp/c{NUM}_{NAME.replace('-', '_')}_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", is_private=True)
        m.pop("id_no", None)               # the source kernel's numeric id: never push against someone else's kernel
        dst.mkdir(parents=True, exist_ok=True)
        (dst / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (dst / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append((dst, m.get("docker_image"), len(m.get("dataset_sources", []))))
    return outs


if __name__ == "__main__":
    for dst, img, nds in build():
        print("built", dst.relative_to(ROOT), "| image", (img or "")[-20:], "| datasets", nds)
