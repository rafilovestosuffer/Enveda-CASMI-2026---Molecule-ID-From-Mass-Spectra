"""Build an EXP002 child kernel folder from a pulled public notebook (Apache 2.0) or one of ours.

Copies the notebook, prepends an attribution cell, applies optional source patches, and writes
kernel-metadata.json with our kernel id, internet off, the source's datasets plus any extras.
Push with: kaggle kernels push -p <out>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER = "rafiurrahman01"
COMP = "enveda-CASMI26-molecule-id-mass-spectra"


def load_notebook(src_dir: Path) -> tuple[dict, dict]:
    meta = json.loads((src_dir / "kernel-metadata.json").read_text(encoding="utf-8"))
    nb = json.loads((src_dir / meta["code_file"]).read_text(encoding="utf-8"))
    return meta, nb


def attribution_cell(source_id: str, note: str) -> dict:
    text = (
        f"**Fork of [{source_id}](https://www.kaggle.com/code/{source_id})** (Apache 2.0). "
        "Upstream notebooks, datasets and models are credited there and in our NOTICE. "
        f"{note}".strip()
    )
    return {"cell_type": "markdown", "metadata": {}, "source": [text]}


def apply_patches(nb: dict, patches: list[tuple[str, str]]) -> None:
    for old, new in patches:
        hits = 0
        for cell in nb["cells"]:
            if cell["cell_type"] != "code":
                continue
            src = "".join(cell["source"])
            if old in src:
                hits += src.count(old)
                cell["source"] = [src.replace(old, new)]
        if hits != 1:
            raise SystemExit(f"patch target must occur exactly once, found {hits}: {old[:80]!r}")


def build(src_dir: Path, out_dir: Path, slug: str, title: str, note: str,
          patches: list[tuple[str, str]], extra_datasets: list[str], gpu: bool, private: bool) -> Path:
    meta, nb = load_notebook(src_dir)
    for cell in nb["cells"]:
        cell.pop("outputs", None) if cell["cell_type"] != "code" else cell.update(outputs=[], execution_count=None)
    nb["cells"].insert(0, attribution_cell(meta["id"], note))
    apply_patches(nb, patches)
    out_dir.mkdir(parents=True, exist_ok=True)
    code_file = f"{slug}.ipynb"
    (out_dir / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    datasets = list(dict.fromkeys(list(meta.get("dataset_sources", [])) + extra_datasets))
    new_meta = {
        "id": f"{OWNER}/{slug}",
        "title": title,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": private,
        "enable_gpu": gpu,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": datasets,
        "kernel_sources": list(meta.get("kernel_sources", [])),
        "competition_sources": [COMP],
        "model_sources": list(meta.get("model_sources", [])),
    }
    if gpu:
        new_meta["machine_shape"] = meta.get("machine_shape") or "NvidiaTeslaT4"
    (out_dir / "kernel-metadata.json").write_text(json.dumps(new_meta, indent=2), encoding="utf-8")
    return out_dir


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, required=True, help="folder with kernel-metadata.json + notebook")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--patch-json", type=Path, help="JSON list of [old, new] source replacements")
    ap.add_argument("--extra-dataset", action="append", default=[])
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--public", action="store_true")
    args = ap.parse_args(argv)
    patches = [tuple(p) for p in json.loads(args.patch_json.read_text(encoding="utf-8"))] if args.patch_json else []
    out = build(args.src, args.out, args.slug, args.title, args.note, patches, args.extra_dataset,
                gpu=not args.cpu, private=not args.public)
    print(f"built {out} -> kaggle kernels push -p {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
