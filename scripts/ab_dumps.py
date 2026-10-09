"""Paired A/B of two validation dumps of the SAME molecules (e.g. pretrained vs fine-tuned GLACIER).

    python scripts/ab_dumps.py --a STAGE_DIR_A --b STAGE_DIR_B --variants VARIANTS.json [--drop-truth] [--out JSON]

Each variant config is replayed on both dumps with npx_harness.score_stages. Per-molecule reciprocal ranks are paired
by molecule_id (only molecules present in both), and the report gives B - A with a paired-bootstrap 95% CI.
Also reports, per dump, the variant ladder with deltas against the dump's first variant.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.npx_harness import bootstrap_delta, score_stages  # noqa: E402


def mol_ids(stage: Path) -> list[str]:
    meta = json.loads((stage / "meta.json").read_text()) if (stage / "meta.json").exists() else {}
    return [str(m) for m in (meta.get("sample_ids") or list(pd.read_csv(stage / "val_labels.csv").molecule_id))]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", type=Path, required=True)
    ap.add_argument("--b", type=Path, required=True)
    ap.add_argument("--variants", type=Path, required=True)
    ap.add_argument("--drop-truth", action="store_true")
    ap.add_argument("--fork-src", type=Path, default=ROOT / "vendor" / "fork_src")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    variants = json.loads(a.variants.read_text(encoding="utf-8"))
    cfgs = [v.get("cfg", {}) for v in variants]
    mask = "dbdrop" if a.drop_truth else "all"
    sa = score_stages(a.a, cfgs, a.fork_src, drop_truth=a.drop_truth, mask=mask)
    sb = score_stages(a.b, cfgs, a.fork_src, drop_truth=a.drop_truth, mask=mask)
    ida, idb = mol_ids(a.a), mol_ids(a.b)
    shared = sorted(set(ida) & set(idb))
    ia = {m: i for i, m in enumerate(ida)}
    ib = {m: i for i, m in enumerate(idb)}
    rows = []
    for v, ra, rb in zip(variants, sa, sb):
        xa = np.array([ra[mask][ia[m]] for m in shared])
        xb = np.array([rb[mask][ib[m]] for m in shared])
        d, lo, hi = bootstrap_delta(xb, xa)
        rows.append(dict(variant=v["name"], n=len(shared), a=round(float(xa.mean()), 4), b=round(float(xb.mean()), 4),
                         b_minus_a=round(d, 4), ci=[round(lo, 4), round(hi, 4)],
                         top1_a=round(float((xa == 1).mean()), 4), top1_b=round(float((xb == 1).mean()), 4)))
    for r in rows:
        print(f"{r['variant']:<30} A {r['a']:.4f}  B {r['b']:.4f}  B-A {r['b_minus_a']:+.4f} "
              f"[{r['ci'][0]:+.4f},{r['ci'][1]:+.4f}]  n={r['n']}")
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(dict(a=str(a.a), b=str(a.b), mask=mask, rows=rows), indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
