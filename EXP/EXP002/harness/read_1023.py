"""Readings for the 23-25 Oct submissions, pre-registered in D-2026-10-22-01..05 (written 22 Oct before any score).

    .venv/Scripts/python.exe EXP/EXP002/harness/read_1023.py [out_name]     -> reports/val/<out_name>.json

Matches own submissions (official CLI) by description prefix and applies:
  pcdeep (D-2026-10-22-04): m = score x 127 vs pcsub 5.5: (a) max(m_pop, m_fp) >= 9.5 -> deepen / promote PubChem;
     (b) m_fp >= m_pop + 2 -> lower-POP_LAM child; (c) both <= 7 -> generation.
  child-060 (D-2026-10-22-01): best of a / b >= 0.462 -> new base (ties a = b -> b); else port the proxy step (child-061).
  child-062 / child-063 / child-064 (D-2026-10-22-02/03/05): vs their child-060a base: <= -0.008 drop; > -0.008 Pick B;
     >= +0.008 Pick A too.
"""
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = sys.argv[1] if len(sys.argv) > 1 else "read_1023"
KEYS = {"pcdeep_pop": "exp002 PROBE pcdeep-pop", "pcdeep_fp": "exp002 PROBE pcdeep-fp",
        "c060a": "exp002 child-060a", "c060b": "exp002 child-060b", "c062a": "exp002 child-062a",
        "c062b": "exp002 child-062b", "c063a_r3": "exp002 child-063a r3", "c064a_r3": "exp002 child-064a r3",
        "c059b": "exp002 child-059b", "c059s": "exp002 child-059 (s)",
        # 23 Oct: the b-lineage children of D-2026-10-22-10 (messages as in scripts/c063/c064/c065/c066 chains)
        "c063b_r3": "exp002 child-063b r3", "c064b_r3": "exp002 child-064b r3", "c066": "exp002 child-066 =",
        "c065": "exp002 child-065 =", "c067": "exp002 child-067 =",
        # 24 Oct: D-2026-10-23-06 / -08 / -09 / -12
        "c068": "exp002 child-068 =", "c069": "exp002 child-069 =", "lean_dswapr": "exp002 PROBE lean-DSWAPR:",
        "lean_net": "exp002 PROBE lean-NET:", "lean_netsw": "exp002 PROBE lean-NETSW:", "f1g": "exp002 PROBE F1G:", "g1g": "exp002 PROBE G1G:",
        "f1ud": "exp002 PROBE F1UD:", "g1ud": "exp002 PROBE G1UD:",
        "allr": "exp002 PROBE lean-ALLR:", "allrm": "exp002 PROBE lean-ALLRM:",
        "v0": "exp002 PROBE lean-V0:", "v2": "exp002 PROBE lean-V2:"}


def scores():
    r = subprocess.run(["kaggle", "competitions", "submissions", "-c", "enveda-CASMI26-molecule-id-mass-spectra", "--csv"],
                       capture_output=True, text=True, timeout=180)
    lines = r.stdout.splitlines()   # 24 Oct: the CLI prints an "outdated kaggle version" warning on stdout before the header
    head = next((i for i, l in enumerate(lines) if l.startswith("ref,")), 0)
    out = {}
    for row in csv.DictReader(io.StringIO("\n".join(lines[head:]))):
        d, s = row.get("description", ""), (row.get("publicScore") or "").strip()
        for k, pre in KEYS.items():
            if d.startswith(pre) and s not in ("", "None") and k not in out:
                out[k] = float(s)
    return out


def rel(x, base):
    if x is None or base is None:
        return None
    d = round(x - base, 3)
    return dict(delta=d, reading="drop" if d <= -0.008 else ("Pick A + B" if d >= 0.008 else "Pick B"))


def main():
    s = scores()
    res = dict(scores=s)
    if "pcdeep_pop" in s or "pcdeep_fp" in s:
        mp, mf = s.get("pcdeep_pop", 0) * 127, s.get("pcdeep_fp", 0) * 127
        r = []
        if max(mp, mf) >= 9.5: r.append("(a) reachable class-2 mass: deepen / promote the PubChem channel")
        if "pcdeep_fp" in s and "pcdeep_pop" in s and mf >= mp + 2: r.append("(b) popularity buries obscure truths: lower-POP_LAM child")
        if max(mp, mf) <= 7: r.append("(c) missing molecules mostly class 3: generation")
        res["pcdeep"] = dict(m_pop=round(mp, 2), m_fp=round(mf, 2), pcsub=5.5, readings=r or ["between thresholds: no change"])
    if "c060a" in s or "c060b" in s:
        a, b = s.get("c060a"), s.get("c060b")
        best = "b" if (b is not None and (a is None or b >= a)) else "a"
        top = s.get("c060" + best)
        res["c060"] = dict(a=a, b=b, best=best, v17_parents_effect=None if a is None or b is None else round(a - b, 3),
                           reading="new base = child-060" + best if top is not None and top >= 0.462
                           else "no switch: port the proxy step into c053-c027 (child-061)")
    base = s.get("c060a")
    for k in ("c062a", "c063a_r3", "c064a_r3"):
        if k in s:
            res[k] = rel(s[k], base)
    if "c062b" in s:
        res["c062b"] = rel(s["c062b"], s.get("c060b"))
    # D-2026-10-22-10: readings as D-2026-10-22-02/03/09 against child-060b; child-065 additionally vs the better of
    # c062b / c064b r3 (>= -0.008 keeps it as Pick B)
    for k in ("c063b_r3", "c064b_r3", "c066", "c065"):
        if k in s:
            res[k] = rel(s[k], s.get("c060b"))
    par = [s[k] for k in ("c062b", "c064b_r3") if k in s]
    if "c065" in s and par and res.get("c065") is not None:
        d = round(s["c065"] - max(par), 3)
        res["c065"]["vs_better_parent"] = dict(delta=d, reading="keep as Pick B" if d >= -0.008 else "not Pick B")
    # D-2026-10-23-05: child-067 = child-062b + child-066's SWAP cell, same two readings as child-065
    if "c067" in s:
        res["c067"] = rel(s["c067"], s.get("c060b"))
        par = [s[k] for k in ("c062b", "c066") if k in s]
        if par and res.get("c067") is not None:
            d = round(s["c067"] - max(par), 3)
            res["c067"]["vs_better_parent"] = dict(delta=d, reading="keep as Pick B" if d >= -0.008 else "not Pick B")
    # D-2026-10-23-08: child-068 vs child-060b, and vs child-066 (gating helps / loses class-3 answers)
    if "c068" in s:
        res["c068"] = rel(s["c068"], s.get("c060b"))
        if res["c068"] is not None and "c066" in s:
            d = round(s["c068"] - s["c066"], 3)
            res["c068"]["vs_c066"] = dict(delta=d, reading="gating stays (ungated SWAP costs classes 1/2)" if d >= 0.008
                                          else ("gating loses class-3 answers" if d <= -0.008 else "neutral"))
    # D-2026-10-23-09: child-069 read against child-066
    if "c069" in s:
        res["c069"] = rel(s["c069"], s.get("c066"))
    # D-2026-10-23-06: lean-DSWAPR vs lean-DSWAP (0.042, 22 Oct)
    if "lean_dswapr" in s:
        d = round(s["lean_dswapr"] - 0.042, 3)
        res["lean_dswapr"] = dict(delta_vs_dswap=d, reading="r2b ranks generated candidates better: r2b re-order child" if d >= 0.008
                                  else ("engine 1 ranks better: no r2b re-order" if d <= -0.008 else "no change"))
    # D-2026-10-23-12: lean-NET answer mass in public molecule-equivalents
    if "lean_net" in s:
        m = round(s["lean_net"] * 127, 2)
        res["lean_net"] = dict(m=m, reading="build child-070 (networking in engine 1)" if m >= 1.5
                               else ("relative-hidden lab decides" if m >= 0.5 else "Track A stops"))
    # D-2026-10-24-10: lean-NETSW (lean-NET + SWAP on the network parents); Track A stops only if both probes read < 0.5
    if "lean_netsw" in s:
        m2 = round(s["lean_netsw"] * 127, 2)
        m1 = round(s["lean_net"] * 127, 2) if "lean_net" in s else None
        d = None if m1 is None else round(m2 - m1, 2)
        res["lean_netsw"] = dict(m=m2, vs_lean_net=d, track_a="continues" if max(m2, m1 or 0) >= 0.5 else "stops",
                                 swap_on_network=("confirmed on the real test: child-071 is the networking base" if d is not None and d >= 1.0
                                                  else ("SWAP crowds truths out of the top 25: child-071 not queued" if d is not None and d <= -1.0
                                                        else "no change")))
    # D-2026-10-24-20: gated first-answer probes (counts of gated public molecules with an exactly right single answer)
    if "f1g" in s and "g1g" in s:
        f, g = round(s["f1g"] * 127, 2), round(s["g1g"] * 127, 2)
        res["gated_first"] = dict(f1g=f, g1g=g, reading=("gated lock child (generated top-1 at rank 1, fused #1 at 2)" if g >= f + 1
                                  else ("gated rank-2 insert of engine 1's generated top-1" if g >= 1 else "generated top-1 insert closed")))
    # D-2026-10-24-23: ungated first-answer probes (molecules where engine 1's confident top-1 is a generated structure that
    # the fused list does not lead with): net rank-1 effect of locking engine 1's generated top-1 there = g - f molecules
    if "f1ud" in s and "g1ud" in s:
        f, g = round(s["f1ud"] * 127, 2), round(s["g1ud"] * 127, 2)
        res["ungated_first"] = dict(f1ud=f, g1ud=g, reading=("ungated generated lock child (engine 1's generated top-1 at rank 1, fused #1 at 2)" if g >= f + 1
                                    else ("rank-2 placement of engine 1's generated top-1 on that subset" if g > f else "closed: the fusion's top-1 is right at least as often")))
    # D-2026-10-24-25: paired lean probes, every generated product in r2b order, without / with MS2DeepScore parents
    if "allr" in s and "allrm" in s:
        a_, m_ = round(s["allr"] * 127, 2), round(s["allrm"] * 127, 2)
        res["ms2_parents_real"] = dict(allr=a_, allrm=m_, delta=round(m_ - a_, 2),
                                       reading=("MS2DeepScore parents enter the next class-3 child's generator" if m_ - a_ >= 1.0
                                                else ("closed: MS2DeepScore parents add decoys" if m_ - a_ <= -1.0 else "no visible real-test effect; no child")))
    # D-2026-10-24-29: paired lean probes, lab v12's generator, r2b order (V0) vs lab v12's ranker (V2)
    if "v0" in s and "v2" in s:
        a_, b_ = round(s["v0"] * 127, 2), round(s["v2"] * 127, 2)
        res["v12_ranker_real"] = dict(v0=a_, v2=b_, delta=round(b_ - a_, 2),
                                      reading=("the ranker enters child-076's class-3 stash" if b_ - a_ >= 1.0
                                               else ("closed: the ranker loses on the real test" if b_ - a_ <= -1.0 else "no visible real-test effect; child-076 orders by r2b only")))
    p = ROOT / "reports/val" / f"{OUT}.json"
    json.dump(res, open(p, "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
