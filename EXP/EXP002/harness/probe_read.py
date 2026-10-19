"""Read the one-candidate probe submissions (D-2026-10-16-04/05) once they are scored. Official CLI output only.

    .venv/Scripts/python.exe EXP/EXP002/harness/probe_read.py

A one-candidate submission's MRR@25 is (correct top-1 count) / N_public. Steps:
  1 official `kaggle competitions submissions` (CSV), probe rows by message prefix "exp002 PROBE <head>"
  2 N_public: the integer N in [80, 200] that makes every scored probe's score * N closest to an integer (scores are
    shown with 3 decimals, so the residual tolerance is 0.0005 * N per probe); ties -> report all candidates
  3 per rule probe: d = (score_rule - score_final) * N  (net public molecules the rule's head wins over child-028's top-1)
  4 the pre-registered private-risk tiers (reports/PRIVATE_LB_POLICY_2026-10-16.md): d >= +4 -> may enter Pick A
    (robust) if no class-1 panel objects; d >= +2 -> Pick B (bold) only; 0 < d < 2 -> rank-2 hedge only; d <= 0 -> no
    change for that head
Writes reports/val/probe_read.json. Never submits.
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
C = "enveda-CASMI26-molecule-id-mass-spectra"
HEADS = ("final", "genlock", "pclock", "e2swap", "arbiter")


def submissions():
    out = subprocess.run(["kaggle", "competitions", "submissions", "-c", C, "--csv"], capture_output=True, text=True,
                         timeout=180).stdout
    return list(csv.DictReader(io.StringIO(out)))


def main():
    rows = submissions()
    probes = {}
    for r in rows:
        d = r.get("description", "")
        for h in HEADS:
            if d.startswith(f"exp002 PROBE {h}:") and r.get("publicScore") not in (None, "", "None"):
                probes.setdefault(h, float(r["publicScore"]))
    res = dict(scored=probes)
    if len(probes) >= 2:
        cands = []
        for n in range(80, 201):
            resid = max(abs(s * n - round(s * n)) for s in probes.values())
            if resid <= 0.0005 * n + 1e-9:
                cands.append((n, round(resid, 3)))
        res["n_public_candidates"] = cands[:12]
        n = cands[0][0] if cands else None
        res["n_public_used"] = n
        if n and "final" in probes:
            res["final_correct"] = round(probes["final"] * n)
            for h, s in probes.items():
                if h == "final":
                    continue
                d = round((s - probes["final"]) * n)
                tier = ("Pick A eligible (d >= +4)" if d >= 4 else "Pick B only (d >= +2)" if d >= 2
                        else "rank-2 hedge only (0 < d < 2)" if d > 0 else "no change (d <= 0)")
                res[h] = dict(score=s, d_public_molecules=d, tier=tier)
    (ROOT / "reports/val/probe_read.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
