"""Read the 18 Oct public scores with the readings fixed in DECISION_LOG D-2026-10-17-05 / -06 (written 17 Oct, before
any of these scores existed). Report only; never submits, never queues.

    .venv/Scripts/python.exe EXP/EXP002/harness/read_1018.py            # official CLI submission list (own team)

One public molecule = 1/127 = 0.0079 (likelier N_public) or 1/267 = 0.0037.
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
C027 = 0.450          # child-027 public (ref 57298381)
PROBE_FINAL = 0.393   # child-028 final top-1 probe (ref 57298200)
KEYS = {"c040": "exp002 child-040 =", "c042": "exp002 child-042 =", "c038": "exp002 child-038 =",
        "genr2": "exp002 child-029 on c027 =", "probe_c027": "exp002 PROBE final-c027:", "probe_arb": "exp002 PROBE arbiter:"}


def scores():
    out = subprocess.run(["kaggle", "competitions", "submissions", "-c", "enveda-CASMI26-molecule-id-mass-spectra", "--csv"],
                         capture_output=True, text=True, timeout=180).stdout
    rows = list(csv.DictReader(io.StringIO(out)))
    got = {}
    for k, prefix in KEYS.items():
        hit = [r for r in rows if r.get("description", "").startswith(prefix) and r.get("publicScore")]
        if hit:
            got[k] = float(hit[0]["publicScore"])
    return got


def band(d):
    if d >= 0.016:
        return "Pick-A candidate (>= +2 molecules at N=127)"
    if d >= 0.008:
        return "Pick-B candidate, keep building on it"
    if d > -0.008:
        return "inconclusive (within +-1 molecule)"
    return "stop this line (<= -1 molecule)"


def main():
    s = scores()
    rep = dict(scores=s)
    for k in ("c040", "c038"):
        if k in s:
            rep[f"{k}_vs_c027"] = dict(delta=round(s[k] - C027, 3), reading=band(s[k] - C027))
    g = [x for x in ((s["genr2"] - C027) if "genr2" in s else None, (s["c040"] - s["c038"]) if {"c040", "c038"} <= set(s) else None)
         if x is not None]
    if g:
        rep["genr2"] = dict(readings=[round(x, 3) for x in g], keep=bool(sum(g) / len(g) >= 0))
    if "probe_c027" in s:
        p = s["probe_c027"]
        rep["e1_rerank"] = dict(c027_top1=p, c028_top1=PROBE_FINAL,
                                reading=("E1 final-list rerank helps at rank 1: reopen an E1/E1-big final-list child as a public calibration"
                                         if p <= 0.385 else "E1 rerank hurts at rank 1" if p >= 0.401 else "inconclusive"))
    if "probe_arb" in s:
        p = s["probe_arb"]
        rep["full_arbiter"] = dict(top1=p, reading=("confirms the PubChem-lead kill" if p < 0.401 else
                                                    "reopen a probability-gated PubChem switch for study only" if p >= 0.409 else "inconclusive"))
    if {"c042", "c040"} <= set(s):
        d = s["c042"] - s["c040"]
        rep["config_D"] = dict(delta_vs_c040=round(d, 3), reading=("may enter Pick B (D-2026-10-17-06)" if d >= 0.016 else
                                                                    "stays a measurement; re-test the class-3 route on Codex's HOLD-244"))
    try:                       # context: the moving gold line (official CLI full leaderboard download, this competition only)
        import glob
        import zipfile
        d = ROOT / "reports/lb_read_1018"
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["kaggle", "competitions", "leaderboard", "-c", "enveda-CASMI26-molecule-id-mass-spectra", "-d", "-p",
                        str(d)], capture_output=True, text=True, timeout=300)
        z = sorted(glob.glob(str(d / "*.zip")))[-1]
        with zipfile.ZipFile(z) as zf:
            name = [n for n in zf.namelist() if n.endswith(".csv")][0]
            rows = list(csv.DictReader(io.TextIOWrapper(zf.open(name), encoding="utf-8-sig")))
        g = next((r for r in rows if r.get("Rank") == "16"), None)
        rep["leaderboard"] = dict(teams=len(rows), rank16_score=(g or {}).get("Score"),
                                  ours=[{k: r.get(k) for k in ("Rank", "Score")} for r in rows if r.get("TeamName") == "CUET_AL_Masaar"])
    except Exception as e:
        rep["leaderboard"] = dict(error=repr(e)[:200])
    print(json.dumps(rep, indent=1))
    (ROOT / "reports/val/read_1018.json").write_text(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
