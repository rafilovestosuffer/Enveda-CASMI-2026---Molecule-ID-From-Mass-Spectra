"""Build the fwd-hold GPU kernel (rafiurrahman01/enveda-exp002-fwd-hold) from fwd_hold_src.py.

    python EXP/EXP002/kernels/fwd_hold/build.py          # full run (N_MOL 1200)
    python EXP/EXP002/kernels/fwd_hold/build.py smoke    # SMOKE = True (12 molecules, short budgets)

The spectrum selection must be identical to the dump's, so the dump constants (shards, NSHARD, SEED, MAX_SPEC, ADDUCTS,
EXCLUDE_IK14, population) are read from the PUSHED dump kernels EXP/EXP002/pc_ranker/kernel_hold{0..3}/pc_dump_kernel.py,
not recomputed, and the selection lines the notebook re-implements are checked to be present in that pushed source
(not in the working-tree pc_dump.py, which has moved on: 'hold180' population). The exclusion list is written into the notebook and is never printed. Every code cell must compile().
"""

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
SRC = HERE / "fwd_hold_src.py"
DUMP_DIRS = [ROOT / "EXP" / "EXP002" / "pc_ranker" / f"kernel_hold{i}" for i in range(4)]
SLUG = "enveda-exp002-fwd-hold"
DATASETS = ["ahmedberatozer/casmi26-iceberg", "ahmedberatozer/casmi26-glacier", "rafiurrahman01/enveda-glacier-ft",
            "metric/rdkit-2026-3-3-wheel", "eveliaveldrine/rdkit-wheels", "dmitriigluzdov/casmi26-fold-safe-fpnet",
            "ahmedberatozer/casmi26-v3-models"]
KERNELS = [f"rafiurrahman01/enveda-exp002-pc-dump-hold{i}of40" for i in range(4)]


SELECTION_LINES = [   # pc_dump.main lines that the notebook's spectra cell reproduces (population 'hold' / 'hold180')
    "shard = pd.Series([zlib.crc32(str(k).encode()) % NSHARD == SHARD for k in h.inchikey14], index=h.index)",
    "m = pc_.and_(pc_.is_in(t['inchikey14'], value_set=want),\n"
    "                     pc_.is_in(t['adduct'], value_set=pa.array(CFG['ADDUCTS'])))",
    "q = pd.concat(parts, ignore_index=True)",
    "q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]",
    "q = q.sample(frac=1.0, random_state=CFG['SEED']).sort_values('inchikey14', kind='stable')",
    "q = q.groupby('inchikey14', group_keys=False).head(CFG['MAX_SPEC']).reset_index(drop=True)",
]
HOLD_LINES = {"hold": "h = split[(split.fold == 'hold') & (split.key.isin(nat) | (POPULATION == 'hold')) & "
                      "~split.inchikey14.isin(excl)]",
              "hold180": "q = q[~q.inchikey14.isin(non180)]"}


def dump_constants() -> dict:
    shards, out = [], None
    for d in DUMP_DIRS:
        launcher = ast.parse((d / "pc_dump_kernel.py").read_text(encoding="utf-8"))
        src = next(ast.literal_eval(n.value) for n in launcher.body
                   if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SRC")
        missing = [x for x in SELECTION_LINES if x not in src]
        if missing:   # the notebook re-implements exactly these lines; anything else -> not verifiable
            raise SystemExit(f"{d.name}: pushed dump source lacks selection line(s): {missing}")
        tree = ast.parse(src)
        c = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
             if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id in ("_SHARD", "_NSHARD", "EXCLUDE_IK14", "_POPULATION")}
        cfg = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CFG")
        kw = {k.arg: k.value for k in cfg.keywords}
        cur = dict(nshard=c["_NSHARD"], seed=ast.literal_eval(kw["SEED"]), max_spec=ast.literal_eval(kw["MAX_SPEC"]),
                   adducts=ast.literal_eval(kw["ADDUCTS"]), exclude=sorted(set(c["EXCLUDE_IK14"])))
        cur["population"] = c.get("_POPULATION", "np")
        if cur["population"] not in HOLD_LINES or HOLD_LINES[cur["population"]] not in src:
            raise SystemExit(f"{d.name}: population {cur['population']!r} not supported / its selection line missing")
        if out is not None and cur != out:
            raise SystemExit(f"{d.name}: constants differ between dump kernels")
        out = cur
        shards.append(c["_SHARD"])
    out["shards"] = sorted(shards)
    return out


def cells(text: str) -> list[dict]:
    out = []
    for chunk in text.split("# %%")[1:]:
        head, _, rest = chunk.partition("\n")
        if head.strip() == "[markdown]":
            md = "\n".join(line[2:] if line.startswith("# ") else line.lstrip("#") for line in rest.strip().splitlines())
            out.append({"cell_type": "markdown", "metadata": {}, "source": [md]})
        else:
            out.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                        "source": [rest.strip("\n") + "\n"]})
    return out


def main(smoke: bool) -> None:
    text = SRC.read_text(encoding="utf-8").replace("\r\n", "\n")
    d = dump_constants()
    marker = "DUMP = None  # <<DUMP>> replaced by build.py: exact constants of the pushed dump kernels"
    if text.count(marker) != 1 or text.count("SMOKE = False ") != 1:
        raise SystemExit("placeholder lines missing")
    text = text.replace(marker, f"DUMP = {d!r}   # from the pushed dump kernels (build.py)")
    if smoke:
        text = text.replace("SMOKE = False ", "SMOKE = True  ")
    nb = {"cells": cells(text), "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                             "name": "python3"},
                                              "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 4}
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"{SLUG}[cell {i}]", "exec")
    code_file = f"{SLUG}.ipynb"
    (HERE / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = dict(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=code_file, language="python",
                kernel_type="notebook", is_private=True, enable_gpu=True, enable_tpu=False, enable_internet=False,
                dataset_sources=DATASETS, kernel_sources=KERNELS,
                competition_sources=["enveda-CASMI26-molecule-id-mass-spectra"], model_sources=[],
                machine_shape="NvidiaTeslaT4")
    (HERE / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    n_code = sum(c["cell_type"] == "code" for c in nb["cells"])
    print(f"built {code_file} | smoke {smoke} | cells {len(nb['cells'])} ({n_code} code, all compile) | "
          f"shards {d['shards']} of {d['nshard']} | max_spec {d['max_spec']} | exclusion list {len(d['exclude'])} keys")


if __name__ == "__main__":
    main("smoke" in sys.argv[1:])
