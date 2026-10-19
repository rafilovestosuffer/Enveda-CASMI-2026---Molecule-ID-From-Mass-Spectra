"""expA86 analysis: where in engine 1's analog list are the parents that can build the truth? Counts only.

Inputs: tmp/gen_parents_npx.json (expA81 with GEN_PARENTS_OUT: per NPX molecule, the train structures from which
casmi.derive builds the truth, with the truth's index among that parent's products; label-derived, tmp only) and
reports/val/enveda-exp002-genparents-dbdrop/genparents_analogs.json (the 100 analogs per molecule exactly as
Engine.run sees them in the dbdrop mask: key14, spectral sim, mass gap, NP flag, transform match; no labels).

For each molecule with >= 1 truth-producing parent, take its best-ranked producing parent in the analog list and put it in
one bucket: A (rank < 6 and sim >= 0.30: the production generator uses it), B (rank < 12, sim >= 0.25), D (rank < 30,
sim >= 0.15), deep (rank < 100), absent (not among the 100 analogs: needs a different parent search). Also counts
producing parents whose truth index is >= 60 (A's per-parent product cap). Sanity: molecules the production run
recovered should sit almost entirely in bucket A, otherwise the key matching is broken and nothing is read.

expA88 (optional, when reports/val/enveda-exp002-genfp-dbdrop/genparents_fp.json exists): the same molecules against the
structural parent lists (top 200 library structures by predicted fingerprint, 'fz' and 'ptan'), bucketed by rank
(< 6, < 12, < 30, < 100, < 200, absent), and the coverage of the union "spectral top-12 (sim >= 0.25) OR fp top-K".
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAR = ROOT / "tmp/gen_parents_npx.json"
ANA = ROOT / "reports/val/enveda-exp002-genparents-dbdrop/genparents_analogs.json"
FPD = ROOT / "reports/val/enveda-exp002-genfp-dbdrop/genparents_fp.json"
OUT = ROOT / "reports/val/gen_parent_rank.json"


def bucket(rank, sim):
    if rank is None:
        return "absent"
    if rank < 6 and sim >= 0.30:
        return "A"
    if rank < 12 and sim >= 0.25:
        return "B"
    if rank < 30 and sim >= 0.15:
        return "D"
    return "deep"


def fp_rank_buckets(par, ana):
    """expA88: ranks of the first truth-producing parent in the fp lists; union coverage with spectral top-12."""
    fpd = json.loads(FPD.read_text(encoding="utf-8"))
    edges = (6, 12, 30, 100, 200)
    out = {}
    for name in ("fz", "ptan"):
        res = {"recovered": Counter(), "missed": Counter()}
        union = {k: Counter() for k in (6, 12, 30, 100)}
        for m, p in par.items():
            if not p["parents"] or not fpd.get(m):
                continue
            prod = {k for k, _, _ in p["parents"]}
            r = next((i for i, row in enumerate(fpd[m][name]) if row[0] in prod), None)
            grp = "recovered" if p["rec"] else "missed"
            res[grp][next((f"<{e}" for e in edges if r is not None and r < e), "absent")] += 1
            a = (ana or {}).get(m)
            spec12 = bool(a) and any(row[0] in prod for row in a["analogs"][:12] if row[1] >= 0.25)
            for k in union:
                union[k][grp] += int(spec12 or (r is not None and r < k))
        out[name] = dict(recovered=dict(res["recovered"]), missed=dict(res["missed"]),
                         union_spectral12_or_fp_topk={k: dict(v) for k, v in union.items()})
    return out


def main():
    par = json.loads(PAR.read_text(encoding="utf-8"))
    ana = json.loads(ANA.read_text(encoding="utf-8")) if ANA.exists() else {}
    res = {"recovered": Counter(), "missed": Counter()}
    cap = {"recovered": Counter(), "missed": Counter()}
    no_dump = 0
    for m, p in par.items():
        if not p["parents"]:
            continue
        a = ana.get(m)
        if not a:
            no_dump += 1
            continue
        prod = {k: idx for k, _, idx in p["parents"]}
        best = None
        for r, row in enumerate(a["analogs"]):
            if row[0] in prod:
                best = (r, row[1], prod[row[0]])
                break
        grp = "recovered" if p["rec"] else "missed"
        b = bucket(*(best[:2] if best else (None, 0.0)))
        res[grp][b] += 1
        if best is not None:
            cap[grp]["truth_index_ge_60" if best[2] >= 60 else "truth_index_lt_60"] += 1
    rec_n = sum(res["recovered"].values())
    sanity = res["recovered"]["A"] / rec_n if rec_n else 0.0
    out = dict(rule="expA86 analysis (docstring); counts only", molecules_with_parent=sum(sum(c.values()) for c in res.values()),
               no_analog_dump=no_dump, recovered=dict(res["recovered"]), missed=dict(res["missed"]),
               product_cap=dict(recovered=dict(cap["recovered"]), missed=dict(cap["missed"])),
               sanity_recovered_in_A=round(sanity, 3), sanity_ok=bool(sanity >= 0.9))
    if FPD.exists():
        out["fp_parents"] = fp_rank_buckets(par, ana)
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
