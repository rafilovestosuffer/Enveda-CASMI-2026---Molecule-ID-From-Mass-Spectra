"""CPU replay of an npx kernel dump and list-by-list equality with the kernel's own final lists (review step 4).

    .venv/Scripts/python.exe EXP/EXP002/harness/npx_equality.py --dir reports/val/enveda-exp002-npx-lib [--dir ...]

For each downloaded kernel output directory (layout npx/stage_cache, npx/fwd, npx_summary):
  1. the ranking cells read locally from the c020 notebook must hash to the cells the kernel ran (meta cells_sha256);
  2. production_replay.replay on the dump, for c009 / c015 / c020 / c021_singlepass, must equal the kernel's
     stage_cache/final_lists/<variant>.csv list by list;
  3. the c020 replay must equal the kernel's production submission (final_lists/production_c020.csv);
  4. aggregate MRR@25 per variant with paired bootstrap deltas vs c020 and c009.
Only aggregates are printed or written. Exit status 1 on any inequality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import npx_validation as NV  # noqa: E402
import production_replay as PR  # noqa: E402


def check_dir(d, cells=None):
    stage = Path(d) / "npx" / "stage_cache"
    cells = cells or PR.source_cells()
    sha = hashlib.sha256(json.dumps(cells, sort_keys=True).encode()).hexdigest()
    data = PR.load_npx_stage(stage)
    out = dict(dir=Path(d).name, mask=data["meta"].get("mask"), smoke=data["meta"].get("smoke"),
               cells_match_kernel=data["meta"].get("cells_sha256") == sha, equality={}, scores={}, paired={})
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    rr, ok, locals_ = {}, out["cells_match_kernel"], {}
    prod = NV.read_lists(stage / "final_lists" / "production_c020.csv")
    for v in NV.VARIANTS:
        sub, _, _ = PR.replay(data, v, cells)
        local = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        locals_[v] = local
        kpath = stage / "final_lists" / f"{v}.csv"
        eq = NV.compare_lists(local, NV.read_lists(kpath)) if kpath.exists() else dict(identical=False, missing=True)
        out["equality"][v] = eq
        ok &= eq["identical"]
        out["scores"][v], rr[v] = NV.score_lists(local, truth, data["key"])
    out["equality"]["c020_vs_production"] = NV.compare_lists(locals_["c020"], prod)
    ok &= out["equality"]["c020_vs_production"]["identical"]
    for v in rr:
        for ref in ("c020", "c009"):
            if v != ref and PR.H is not None:
                delta, lo, hi = PR.H.bootstrap_delta(rr[v], rr[ref])
                out["paired"][f"{v}_vs_{ref}"] = dict(delta=delta, ci=[lo, hi], wins=int((rr[v] > rr[ref]).sum()),
                                                      losses=int((rr[v] < rr[ref]).sum()))
    out["all_equal"] = bool(ok)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", type=Path, action="append", required=True)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    cells = PR.source_cells()
    res = [check_dir(d, cells) for d in args.dir]
    text = json.dumps(res, indent=2, default=float)
    print(text)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    return 0 if all(r["all_equal"] for r in res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
