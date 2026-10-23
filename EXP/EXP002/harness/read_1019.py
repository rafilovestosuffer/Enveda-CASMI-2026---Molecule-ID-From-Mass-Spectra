"""Read the 19 Oct public scores with the readings fixed before they existed: D-2026-10-17-05 (d) probe-arbiter,
D-2026-10-17-09 pcdemote, D-2026-10-18-03 child-047, D-2026-10-18-07 disagreement probes (pcdis / pcdisF; e2 / final2 on
20 Oct are read too if present). Report only; never submits, never queues.

    .venv/Scripts/python.exe EXP/EXP002/harness/read_1019.py

N_public = 127 (one molecule = 0.0079).
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
N = 127
C027, PROBE_C027, PROBE_C028 = 0.450, 0.417, 0.393
C050_PUBLIC = 0.452          # seyitkaangunes' own public score for child-050's code and image (D-2026-10-18-14)
OUT = "read_1019"            # output name; `read_1019.py read_1020` writes reports/val/read_1020.json
KEYS = {"c049": "exp002 child-049 = verbatim fork of mayankraaz SpectraForge",
        "c050": "exp002 child-050 = verbatim fork of seyitkaangunes",
        "c051": "exp002 child-051 (all3) = child-027 + SpectraForge parts",
        "probe_arb": "exp002 PROBE arbiter:", "pcdemote": "exp002 PROBE pcdemote-c027", "c047": "exp002 child-047 = child-027",
        "pcdis": "exp002 PROBE pcdis-c027:", "pcdisF": "exp002 PROBE pcdisF-c027:", "e2dis": "exp002 PROBE e2dis-c027:",
        "e2disF": "exp002 PROBE e2disF-c027:", "final2": "exp002 PROBE final2-c027:",
        "c052": "exp002 child-052 = verbatim fork of ahmedberatozer", "c053_c027": "exp002 child-053 = child-027 + PubChemLite",
        "c053_c047": "exp002 child-053 = child-047", "c053_full": "exp002 child-053 = child-028 e1gap_lock + v51 e2deep",
        "c053_c050": "exp002 child-053 = child-050", "c053_c028": "exp002 child-053 = child-028 e1gap_lock + PubChemLite",
        # 21 Oct (D-2026-10-19-04 / -06 / -07; D-2026-10-18-08 source sublists)
        "c056": "exp002 child-056 = c053-c027 + Ertl NP-likeness", "c054_fed": "exp002 child-054-fed20k = c053-c027",
        "c054_d2": "exp002 child-054-d2 = c053-c027", "c057": "exp002 child-057 = c053-c027 + DreamsFP D2 gap",
        "lean_swapsub": "exp002 PROBE lean-gensub-swapsub:", "lean_dswap": "exp002 PROBE lean-gensub-dswap:", "lean_df12": "exp002 PROBE lean-gensub-df12:",
        "lean_isosub": "exp002 PROBE lean-gensub-isosub:",
        "c059": "exp002 child-059 (",   # 22 Oct: class-3 insert, variant si / s / i (D-2026-10-20-15)
        "gensub_c027": "exp002 PROBE gensub-c027:", "gensub_c036": "exp002 PROBE gensub-c036:",
        "pcsub": "exp002 PROBE pcsub-c027:", "poolsub": "exp002 PROBE poolsub-c027:", "e2sub": "exp002 PROBE e2sub-c027:"}
C053_C027 = 0.454            # the base's public score (19 Oct)


def scores():
    out = subprocess.run(["kaggle", "competitions", "submissions", "-c", "enveda-CASMI26-molecule-id-mass-spectra", "--csv"],
                         capture_output=True, text=True, timeout=180).stdout
    lines = out.splitlines()   # 24 Oct: the CLI prints an "outdated kaggle version" warning on stdout before the header
    head = next((i for i, l in enumerate(lines) if l.startswith("ref,")), 0)
    rows = list(csv.DictReader(io.StringIO("\n".join(lines[head:]))))
    got = {}
    for k, prefix in KEYS.items():
        hit = [r for r in rows if (r.get("description") or "").startswith(prefix) and (r.get("publicScore") or "").strip()]
        if hit:
            got[k] = float(hit[0]["publicScore"])
    return got


def main():
    s = scores()
    rep = dict(scores=s, molecules={k: round(v * N) for k, v in s.items()})
    fork = lambda v: ("score base: port / adopt its changes" if v >= 0.455 else
                      "port only parts with replicated public evidence" if v >= 0.451 else "claim not reproduced")
    for k in ("c049", "c050"):          # D-2026-10-18-09
        if k in s:
            rep[f"{k}_fork"] = dict(score=s[k], reading=fork(s[k]))
    if "c049" in s or "c051" in s:      # D-2026-10-18-10 (amended before any score)
        top = max(s.get("c049", 0.0), s.get("c051", 0.0))
        rep["child051_subsets"] = ("submit c051-runnerup_shield and c051-dualgate on 20 Oct" if top >= 0.455
                                   else "do not submit the c051 subsets")
    if "c051" in s:
        d = s["c051"] - C027
        rep["child051_all3"] = dict(delta=round(d, 3), reading=("new score base" if d >= 0.008 else "drop it" if d <= -0.008
                                                                 else "keep only if child-049 confirmed its parent"))
    if "probe_arb" in s:
        p = s["probe_arb"]
        rep["probe_arbiter"] = ("confirms the PubChem-lead kill" if p < 0.401 else
                                "reopen a probability-gated PubChem switch for study only" if p >= 0.409 else "inconclusive")
    if "pcdemote" in s:
        d = s["pcdemote"] - PROBE_C027
        rep["pcdemote"] = dict(delta=round(d, 3), reading=("PubChem-only top-1s are often wrong: build a demotion step as a public calibration"
                                                            if d >= 0.016 else "PubChem-only top-1s are right: keep them" if d <= -0.016
                                                            else "inconclusive: nothing changes"))
    if "c047" in s:
        d = s["c047"] - C027
        rep["child047"] = dict(delta=round(d, 3), reading=("drop the engine-2 recipe" if d <= -0.008 else "keep the recipe in the base"))
    if "pcdis" in s:
        a = round(s["pcdis"] * N)
        b = round(s["pcdisF"] * N) if "pcdisF" in s else None
        rep["pubchem_disagreement"] = dict(pubchem_right_F_wrong=a, F_right_pubchem_wrong=b,
                                           reading=("build a PubChem-lead rank-2 hedge child (public calibration)" if a >= 4
                                                    else "no PubChem hedge"))
    if "e2dis" in s:
        a = round(s["e2dis"] * N)
        b = round(s["e2disF"] * N) if "e2disF" in s else None
        rep["engine2_disagreement"] = dict(e2_right_F_wrong=a, F_right_e2_wrong=b,
                                           reading=("open a study of a gated engine-2 rank-1 switch" if b is not None and a >= 2 * b
                                                    else "nothing changes (E2R2 already holds engine 2's top-1 at rank 2)"))
    if "final2" in s:
        rep["final_rank2_truths"] = round(s["final2"] * N)
    # D-2026-10-18-12 (pre-registered 18 Oct ~14:40 UTC): PubChemLite (PCL) x e2deep on our lineage + the v14 calibration
    mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None
    pcl = [d for d in (s["c053_c027"] - C027 if "c053_c027" in s else None,
                       s["c053_c050"] - C050_PUBLIC if "c053_c050" in s else None,          # D-2026-10-18-14
                       s["c053_c047"] - s["c047"] if "c053_c047" in s and "c047" in s else None) if d is not None]
    e2d = [d for d in (s["c047"] - C027 if "c047" in s else None,
                       s["c053_c047"] - s["c053_c027"] if "c053_c047" in s and "c053_c027" in s else None) if d is not None]
    if pcl:
        rep["pcl_effect"] = dict(readings=[round(d, 3) for d in pcl], mean=mean(pcl),
                                 reading="drop PCL on our lineage" if mean(pcl) <= -0.004 else "PCL enters the base")
    if e2d:
        rep["e2deep_effect"] = dict(readings=[round(d, 3) for d in e2d], mean=mean(e2d),
                                    reading="drop the e2deep recipe" if mean(e2d) <= -0.004 else "keep the e2deep recipe")
    allowed = {}
    if "c053_c027" in s and (not pcl or mean(pcl) > -0.004):
        allowed["c053_c027"] = s["c053_c027"]
    if "c053_c047" in s and (not pcl or mean(pcl) > -0.004) and (not e2d or mean(e2d) > -0.004):
        allowed["c053_c047"] = s["c053_c047"]
    if allowed:
        best = max(allowed, key=allowed.get)
        ext = {k: s[k] for k in ("c052", "c053_c050") if k in s}     # outside lineages (D-2026-10-18-14 (c))
        top = max(ext, key=ext.get) if ext else None
        base = top if top and ext[top] >= allowed[best] + 0.008 else best
        rep["base_for_20oct"] = dict(allowed=allowed, outside=ext, base=base)
        rep["e1gap_20oct"] = {"c053_c027": "smoke + queue c053-c028 in c028's slot; hold the c027-based c028",   # (e)
                              "c053_c047": "smoke + queue c053-c047c028 in c028's slot; hold the c027-based c028"}.get(
                                  base, "c027-based c028 keeps the first 20 Oct slot (D-2026-10-18-11)")
    elif pcl or e2d:
        rep["base_for_20oct"] = dict(allowed={}, base="no c053 variant allowed: c027, or c047-c027 per D-2026-10-18-03 (see child047)")
        rep["e1gap_20oct"] = "c027-based c028 keeps the first 20 Oct slot (D-2026-10-18-11)"
    if "c052" in s:
        rep["c052_v14"] = dict(score=s["c052"], reproduced=0.453 <= s["c052"] <= 0.457)
    if "c053_full" in s and "c053_c047" in s:   # D-2026-10-18-13: E1-gap on the PCL + e2deep base
        d = s["c053_full"] - s["c053_c047"]
        rd = "E1-gap enters the base" if d >= 0.008 else "E1-gap off for good" if d <= -0.008 else "no change"
        rep["e1gap_on_c053_c047"] = dict(delta=round(d, 3), reading=rd)
        b = rep.get("base_for_20oct", {}).get("base")
        if rd == "E1-gap off for good":
            rep["e1gap_20oct"] = "E1-gap off for good: hold the c027-based c028; do not smoke c053-c028"
        elif b == "c053_c047":
            rep["e1gap_20oct"] = ("base = c053-c047c028 (E1-gap adopted); hold the c027-based c028" if rd == "E1-gap enters the base"
                                  else "done on 19 Oct (no change): hold the c027-based c028")
        elif b == "c053_c027":
            rep["e1gap_20oct"] = ("smoke + queue c053-c028 as the base candidate (E1-gap adopted); hold the c027-based c028"
                                  if rd == "E1-gap enters the base" else
                                  "smoke + queue c053-c028 in c028's slot as a second reading; hold the c027-based c028")
    if "c053_c028" in s and "c053_c027" in s:   # D-2026-10-19-02: second E1-gap reading, on the base itself
        d = s["c053_c028"] - s["c053_c027"]
        rep["e1gap_on_c053_c027"] = dict(delta=round(d, 3), reading=("E1-gap enters the base" if d >= 0.008 else
                                         "E1-gap off for good" if d <= -0.008 else "E1-gap stays out (both readings within noise)"))
    if "c056" in s:            # D-2026-10-19-06: NP-likeness 0.25 in the PubChem-only list order
        d = s["c056"] - C053_C027
        rep["c056_npl"] = dict(delta=round(d, 3), reading=("NPL enters the base" if d >= 0.008 else "NPL off for good"
                                                           if d <= -0.008 else "neutral: NPL kept out"))
    if "c054_fed" in s:        # D-2026-10-19-04: PubChem list ordered by A + B + fe_D, gates unchanged
        d = s["c054_fed"] - C053_C027
        rep["c054_fed20k"] = dict(delta=round(d, 3), reading=(
            "ordering mechanism enters the base (fe_D until DreamsFP-v2 passes and replaces it after its own reading)"
            if d >= 0.008 else "mechanism suspect: DreamsFP-v2 needs its own public reading before any adoption"
            if d <= -0.008 else "neutral: kept out; DreamsFP-v2 still gets one reading"))
    if "c054_d2" in s:         # D-2026-10-19-10 -> D-2026-10-19-04 reading: PubChem list ordered by A + B + D2, gates unchanged
        d = s["c054_d2"] - C053_C027
        rep["c054_d2"] = dict(delta=round(d, 3), reading=(
            "ordering mechanism enters the base (with D2)" if d >= 0.008 else
            "mechanism suspect: no DreamsFP ordering without new evidence" if d <= -0.008 else
            "neutral: kept out of the robust pick; eligible for the bold pick's stack"))
    if "c057" in s:            # D-2026-10-20-04: D2 f.z as the forward-model gap re-rank
        d = s["c057"] - C053_C027
        rep["c057_d2gap"] = dict(delta=round(d, 3), reading=(
            "D2-gap enters the base" if d >= 0.008 else "D2-gap off for good" if d <= -0.008 else
            "neutral: kept out of the robust pick; eligible for the bold pick's stack"))
    if "lean_swapsub" in s:    # D-2026-10-20-10: SWAP products only
        g = s["lean_swapsub"] * N
        rep["lean_swapsub"] = dict(molecule_equivalents=round(g, 2), reading=(
            "SWAP adds real-test answer mass" if g >= 1 else "SWAP adds no real-test answer mass: panel-only"))
    if "lean_dswap" in s and "gensub_c036" in s:   # D-2026-10-20-08: SWAP inside engine 1's ranker vs D alone
        d = s["lean_dswap"] - s["gensub_c036"]
        rep["lean_dswap_vs_D"] = dict(delta=round(d, 3), reading=("ranker integration works" if d >= 0.008 else
                                      "ranker integration harmful: SWAP only in its own tier" if d <= -0.008 else "neutral"))
    if "lean_df12" in s and "gensub_c036" in s:    # D-2026-10-20-06: D + 12 D2 fingerprint parents vs D alone
        d = s["lean_df12"] - s["gensub_c036"]
        rep["lean_df12_vs_D"] = dict(delta=round(d, 3), reading=("D2 fingerprint parents add real-test recall over D" if d >= 0.008
                                     else "no fingerprint-parent child"))
    if "c059" in s:            # D-2026-10-20-15: best new-generator candidate (D2) at rank 2 for gated class-3 molecules
        d = s["c059"] - C053_C027
        rep["c059_c3insert"] = dict(delta=round(d, 3), reading=(
            "class-3 insert enters the base (and the bold pick)" if d >= 0.008 else
            "class-3 insert off" if d <= -0.008 else "neutral: bold-pick candidate"))
    if "lean_isosub" in s:     # D-2026-10-20-12: isomer moves on engine 1's top pool candidates only
        g = s["lean_isosub"] * N
        rep["lean_isosub"] = dict(molecule_equivalents=round(g, 2), reading=(
            "ISO adds real-test answer mass" if g >= 1 else "ISO adds no real-test answer mass: panel-only"))
    if "gensub_c027" in s:     # D-2026-10-18-08 (a) / (b)
        g = s["gensub_c027"] * N
        rep["gensub_c027"] = dict(molecule_equivalents=round(g, 2), reading=(
            "the generator adds ~nothing on the real test: no more generator work unless (b) says otherwise" if g < 1
            else "the generator holds answer mass on the real test"))
        if "gensub_c036" in s:
            d = s["gensub_c036"] - s["gensub_c027"]
            rep["gensub_D_vs_A"] = dict(delta=round(d, 3), reading=("build c027 + D + genr2 (no arbiter) as a public calibration"
                                                                    if d >= 0.016 else "D stays out"))
    for k in ("pcsub", "poolsub", "e2sub"):   # D-2026-10-18-08 (c): descriptive
        if k in s:
            rep[f"{k}_molecule_equivalents"] = round(s[k] * N, 2)
    try:                       # the moving gold line (official CLI full leaderboard download, this competition only)
        import glob
        import zipfile
        d = ROOT / f"reports/lb_{OUT}"
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["kaggle", "competitions", "leaderboard", "-c", "enveda-CASMI26-molecule-id-mass-spectra", "-d", "-p",
                        str(d)], capture_output=True, text=True, timeout=300)
        z = sorted(glob.glob(str(d / "*.zip")))[-1]
        with zipfile.ZipFile(z) as zf:
            name = [n for n in zf.namelist() if n.endswith(".csv")][0]
            rows = list(csv.DictReader(io.TextIOWrapper(zf.open(name), encoding="utf-8-sig")))
        g = next((r for r in rows if r.get("Rank") == "16"), None)
        gr = 10 + int(0.002 * len(rows))              # Kaggle gold line for 1,000+ teams: top 10 + 0.2%
        g17 = next((r for r in rows if r.get("Rank") == str(gr)), None)
        rep["leaderboard"] = dict(teams=len(rows), rank16_score=(g or {}).get("Score"), gold_rank=gr,
                                  gold_score=(g17 or {}).get("Score"),
                                  ours=[{k: r.get(k) for k in ("Rank", "Score")} for r in rows if r.get("TeamName") == "CUET_AL_Masaar"])
    except Exception as e:
        rep["leaderboard"] = dict(error=repr(e)[:200])
    print(json.dumps(rep, indent=1))
    (ROOT / f"reports/val/{OUT}.json").write_text(json.dumps(rep, indent=1))


if __name__ == "__main__":
    import sys
    OUT = sys.argv[1] if len(sys.argv) > 1 else "read_1019"   # 20 Oct: read_1020, 21 Oct: read_1021 (same rules)
    main()
