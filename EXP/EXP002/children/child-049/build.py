"""Verbatim forks of public notebooks as public calibrations (18 Oct 2026, D-2026-10-18-09). Code cells, datasets and the
pinned Docker image are kept byte-identical; only the kernel id / title and one attribution line in the first markdown
cell change. Sources were pulled with the official CLI (`kaggle kernels pull -m`) into tmp/public_nb_1018/ and scanned:
no hard-coded molecule ids, no network calls, no secrets, internet off.

    .venv/Scripts/python.exe EXP/EXP002/children/child-049/build.py

  child-049 = mayankraaz/0-458-sota-spectraforge-apex-synthesis (title claims public 0.458+; its version table: v52 0.451)
  child-050 = seyitkaangunes/casmi26-e006-n1a-cc-by-chebi-lb-0-452 (title and step table claim public 0.452)
Outputs: EXP/EXP002/kernels/c0NN_<name>/ (Rafi id) and tmp/c0NN_<name>_rhrh/ (rhrh id).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "tmp/public_nb_1018"
FORKS = [
    ("049", "spectraforge", "mayankraaz__0-458-sota-spectraforge-apex-synthesis",
     "https://www.kaggle.com/code/mayankraaz/0-458-sota-spectraforge-apex-synthesis", "Mayank Raj (mayankraaz)"),
    ("050", "seyit-n1a", "seyitkaangunes__casmi26-e006-n1a-cc-by-chebi-lb-0-452",
     "https://www.kaggle.com/code/seyitkaangunes/casmi26-e006-n1a-cc-by-chebi-lb-0-452", "Seyit Kaan Gunes (seyitkaangunes)"),
]


def build():
    outs = []
    for num, name, folder, url, author in FORKS:
        d = SRC / folder
        nb_path = next(d.glob("*.ipynb"))
        before = json.loads(nb_path.read_text(encoding="utf-8"))
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"]
        note = (f"> **Verbatim fork for a public calibration (CUET_AL_Masaar, child-{num}).** Source: [{url}]({url}) by {author}; "
                "all code cells, datasets and the pinned image are unchanged; all credit to the author and the upstream "
                "authors credited below.\n\n")
        nb["cells"][md[0]]["source"] = (note + "".join(nb["cells"][md[0]]["source"])).splitlines(keepends=True)
        same_code = all(a["source"] == b["source"] for a, b in zip(before["cells"], nb["cells"]) if a["cell_type"] == "code")
        assert same_code and len(before["cells"]) == len(nb["cells"])
        meta = json.loads((d / "kernel-metadata.json").read_text(encoding="utf-8"))
        slug = f"enveda-exp002-c{num}-{name}"
        for owner, dst in (("rafiurrahman01", ROOT / f"EXP/EXP002/kernels/c{num}_{name.replace('-', '_')}"),
                           ("rhrhrhrhrh", ROOT / f"tmp/c{num}_{name.replace('-', '_')}_rhrh")):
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
