"""Build a fwd-hold GPU kernel from fwd_hold_src.py.

    python EXP/EXP002/kernels/fwd_hold/build.py [smoke]
        default: rafiurrahman01/enveda-exp002-fwd-hold in this folder, dumps pc_ranker/kernel_hold{0..3} (population
        'hold'), E1 = rafiurrahman01/enveda-glacier-ft
    python EXP/EXP002/kernels/fwd_hold/build.py --owner rhrhrhrhrh \\
        --dump-dirs EXP/EXP002/pc_ranker/team/rhrhrhrhrh/kernel_h180_{4,5,6,7} \\
        --out EXP/EXP002/kernels/fwd_hold_rhrh --e1 rhrhrhrhrh/enveda-glacier-ft [smoke]
        -> rhrhrhrhrh/enveda-exp002-fwd-hold-h180 (slug gets '-h180' when the dumps are population 'hold180')
    ... --depth 100 --ice-depth 50 --n-mol 1000 --wall-h 4.9 --slug enveda-exp002-fwd-hold-d100 --out ...
        candidates = top-100 by f.z U top-25 production order; ICEBERG on top-50 by f.z U top-25 production order
        (defaults: depth 25, ice-depth = depth, n-mol 1200, wall-h 5.75 = the original kernel)

The spectrum selection must be identical to the dump's, so the dump constants (shards, NSHARD, SEED, MAX_SPEC, ADDUCTS,
EXCLUDE_IK14, population) are read from the PUSHED dump kernel files in --dump-dirs, not recomputed, and the selection
lines the notebook re-implements (incl. the population's own block, in the right place) must be present in that pushed
source, else the build fails. kernel_sources = the ids in those folders' kernel-metadata.json (owner must be --owner).
The exclusion list is written into the notebook and is never printed. Every code cell must compile().
"""

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
SRC = HERE / "fwd_hold_src.py"
DEFAULT_DUMPS = [ROOT / "EXP" / "EXP002" / "pc_ranker" / f"kernel_hold{i}" for i in range(4)]
SLUG = "enveda-exp002-fwd-hold"
E1_DEFAULT = "rafiurrahman01/enveda-glacier-ft"
DATASETS = ["ahmedberatozer/casmi26-iceberg", "ahmedberatozer/casmi26-glacier", E1_DEFAULT,
            "metric/rdkit-2026-3-3-wheel", "eveliaveldrine/rdkit-wheels", "dmitriigluzdov/casmi26-fold-safe-fpnet",
            "ahmedberatozer/casmi26-v3-models"]

SELECTION_LINES = [   # pc_dump.main lines that the notebook's spectra cell reproduces (every population)
    "shard = pd.Series([zlib.crc32(str(k).encode()) % NSHARD == SHARD for k in h.inchikey14], index=h.index)",
    "m = pc_.and_(pc_.is_in(t['inchikey14'], value_set=want),\n"
    "                     pc_.is_in(t['adduct'], value_set=pa.array(CFG['ADDUCTS'])))",
    "q = pd.concat(parts, ignore_index=True)",
    "q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]",
    "q = q.sample(frac=1.0, random_state=CFG['SEED']).sort_values('inchikey14', kind='stable')",
    "q = q.groupby('inchikey14', group_keys=False).head(CFG['MAX_SPEC']).reset_index(drop=True)",
]
H_OLD = ("h = split[(split.fold == 'hold') & (split.key.isin(nat) | (POPULATION == 'hold')) & "
         "~split.inchikey14.isin(excl)]")
H_NEW = ("h = split[(split.fold == 'hold') & (split.key.isin(nat) | (POPULATION in ('hold', 'hold180'))) & "
         "~split.inchikey14.isin(excl)]")
HOLD180_BLOCK = """    q = pd.concat(parts, ignore_index=True)
    if POPULATION == 'hold180':   # HOLD-180: structures whose every train spectrum is enveda-180 (no public library,
        non180 = set()            # so never in MassSpecGym and never seen by the forward models)
        for rg in range(pf.num_row_groups):
            t = pf.read_row_group(rg, columns=['inchikey14', 'ingest_lib'])
            t = t.filter(pc_.and_(pc_.is_in(t['inchikey14'], value_set=want),
                                  pc_.not_equal(t['ingest_lib'], 'enveda-180')))
            non180.update(t['inchikey14'].to_pylist())
        q = q[~q.inchikey14.isin(non180)]
        log('hold180: dropped structures with public-library spectra', len(non180))
    q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]
"""   # block position (after concat, before the base-peak filter and sample/head) is part of the match
POP_RULES = {"hold": lambda s: H_OLD in s or H_NEW in s,
             "hold180": lambda s: H_NEW in s and HOLD180_BLOCK in s}


def dump_constants(dirs: list[Path], owner: str) -> tuple[dict, list[str], int]:
    shards, ids, out, kfz = [], [], None, []
    for d in dirs:
        launcher = ast.parse((d / "pc_dump_kernel.py").read_text(encoding="utf-8"))
        srcs = [ast.literal_eval(n.value) for n in launcher.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SRC"]
        if len(srcs) != 1:
            raise SystemExit(f"{d}: no single SRC assignment in pc_dump_kernel.py")
        src = srcs[0]
        missing = [x for x in SELECTION_LINES if x not in src]
        if missing:   # the notebook re-implements exactly these lines; anything else -> not verifiable
            raise SystemExit(f"{d.name}: pushed dump source lacks selection line(s): {missing}")
        tree = ast.parse(src)
        c = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
             if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id in ("_SHARD", "_NSHARD", "EXCLUDE_IK14", "_POPULATION")}
        for k in ("_SHARD", "_NSHARD", "EXCLUDE_IK14", "_POPULATION"):
            if k not in c:
                raise SystemExit(f"{d.name}: constant {k} missing from the pushed source")
        cfgs = [n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CFG"]
        kw = {k.arg: k.value for k in cfgs[0].keywords} if len(cfgs) == 1 else {}
        if not all(k in kw for k in ("SEED", "MAX_SPEC", "ADDUCTS", "K_FZ")):
            raise SystemExit(f"{d.name}: CFG SEED / MAX_SPEC / ADDUCTS / K_FZ missing from the pushed source")
        kfz.append(int(ast.literal_eval(kw["K_FZ"])))   # the dump keeps the top K_FZ keys by f.z per molecule
        cur = dict(nshard=c["_NSHARD"], seed=ast.literal_eval(kw["SEED"]), max_spec=ast.literal_eval(kw["MAX_SPEC"]),
                   adducts=ast.literal_eval(kw["ADDUCTS"]), exclude=sorted(set(c["EXCLUDE_IK14"])),
                   population=c["_POPULATION"])
        if cur["population"] not in POP_RULES or not POP_RULES[cur["population"]](src):
            raise SystemExit(f"{d.name}: population {cur['population']!r} not supported or its selection block missing")
        if out is not None and cur != out:
            raise SystemExit(f"{d.name}: constants differ between dump kernels")
        out = cur
        kid = json.loads((d / "kernel-metadata.json").read_text(encoding="utf-8"))["id"]
        if kid.split("/")[0] != owner:
            raise SystemExit(f"{d.name}: dump kernel {kid} is not owned by {owner}")
        shards.append(c["_SHARD"]); ids.append(kid)
    if len(set(shards)) != len(shards) or len(set(ids)) != len(ids):
        raise SystemExit("duplicate shard or kernel id among the dump dirs")
    out["shards"] = sorted(shards)
    return out, ids, min(kfz)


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("smoke", nargs="?", choices=["smoke"], help="SMOKE = True (12 molecules, short budgets)")
    ap.add_argument("--owner", default="rafiurrahman01")
    ap.add_argument("--dump-dirs", nargs="+", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--e1", default=E1_DEFAULT, help="E1 dataset <owner>/enveda-glacier-ft")
    ap.add_argument("--slug", default=None)
    ap.add_argument("--depth", type=int, default=25, help="candidates = top-N by dump f.z U top-25 production order")
    ap.add_argument("--ice-depth", type=int, default=None, help="ICEBERG on top-N by f.z U top-25 prod (default = depth)")
    ap.add_argument("--n-mol", type=int, default=1200, help="molecule cap of the full (non-smoke) run")
    ap.add_argument("--wall-h", type=float, default=5.75, help="whole-notebook deadline in hours")
    a = ap.parse_args()
    smoke = a.smoke == "smoke"
    dirs = [Path(p) if Path(p).is_absolute() else ROOT / p for p in a.dump_dirs] if a.dump_dirs else DEFAULT_DUMPS
    out_dir = (Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out) if a.out else HERE
    if a.e1.split("/")[-1] != "enveda-glacier-ft":   # the notebook finds it by 'enveda-glacier-ft/**/gl_runner.py'
        raise SystemExit("--e1 must be a <owner>/enveda-glacier-ft dataset")
    d, kernels, k_fz = dump_constants(dirs, a.owner)
    ice_depth = a.depth if a.ice_depth is None else a.ice_depth
    if not 25 <= ice_depth <= a.depth <= k_fz:
        raise SystemExit(f"need 25 <= ice-depth ({ice_depth}) <= depth ({a.depth}) <= dump K_FZ ({k_fz})")
    slug = a.slug or (SLUG + ("-h180" if d["population"] == "hold180" else ""))
    text = SRC.read_text(encoding="utf-8").replace("\r\n", "\n")
    marker = "DUMP = None  # <<DUMP>> replaced by build.py: exact constants of the pushed dump kernels"
    if text.count(marker) != 1 or text.count("SMOKE = False ") != 1:
        raise SystemExit("placeholder lines missing")
    text = text.replace(marker, f"DUMP = {d!r}   # from the pushed dump kernels (build.py)")
    if smoke:
        text = text.replace("SMOKE = False ", "SMOKE = True  ")
    for old, new in (("\nDEPTH = 25 ", f"\nDEPTH = {a.depth} "), ("\nICE_DEPTH = 25 ", f"\nICE_DEPTH = {ice_depth} "),
                     ("N_MOL = 12 if SMOKE else 1200 ", f"N_MOL = 12 if SMOKE else {a.n_mol} "),
                     ("\nWALL_H = 5.75 ", f"\nWALL_H = {a.wall_h!r} ")):
        if text.count(old) != 1:
            raise SystemExit(f"config line not found exactly once: {old.strip()!r}")
        text = text.replace(old, new)
    nb = {"cells": cells(text), "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                                             "name": "python3"},
                                              "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 4}
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"{slug}[cell {i}]", "exec")
    out_dir.mkdir(parents=True, exist_ok=True)
    code_file = f"{slug}.ipynb"
    (out_dir / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    datasets = [a.e1 if x == E1_DEFAULT else x for x in DATASETS]
    meta = dict(id=f"{a.owner}/{slug}", title=slug.replace("-", " "), code_file=code_file, language="python",
                kernel_type="notebook", is_private=True, enable_gpu=True, enable_tpu=False, enable_internet=False,
                dataset_sources=datasets, kernel_sources=kernels,
                competition_sources=["enveda-CASMI26-molecule-id-mass-spectra"], model_sources=[],
                machine_shape="NvidiaTeslaT4")
    (out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    n_code = sum(c["cell_type"] == "code" for c in nb["cells"])
    print(f"built {meta['id']} -> {out_dir.relative_to(ROOT) if out_dir.is_relative_to(ROOT) else out_dir} | smoke {smoke} | cells {len(nb['cells'])} ({n_code} code, "
          f"all compile) | population {d['population']} | shards {d['shards']} of {d['nshard']} | "
          f"max_spec {d['max_spec']} | exclusion list {len(d['exclude'])} keys | E1 {a.e1} | depth {a.depth} | "
          f"ice depth {ice_depth} | n_mol {12 if smoke else a.n_mol} | wall {a.wall_h} h")


if __name__ == "__main__":
    main()
