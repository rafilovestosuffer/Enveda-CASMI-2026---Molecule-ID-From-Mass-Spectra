"""Gate for queueing child-029 (c028 + generated top-1 at rank 2) and child-030 (c028 + generated top-1 locked at rank 1).

PRE-REGISTERED 16 Oct 2026, before any nospece2 number exists. Requires the c028 gate (c028_gate.json passed) first.
Runs harness/gen_study.py with the nospece2 panel added (class 2 in pool: the truth is in both engines' pools, so a
generated top-1 is always wrong there and the panel measures the cost side), then:
  child-029 passes iff  e1all_lock+genr2 - e1all_lock  >= -0.003 on nospece2 (and expA76's candidate reading held);
  child-030 passes iff  e1all_lock+genlock - e1all_lock >= -0.010 on nospece2. child-030 is a labelled calibration probe
  of the hidden class-3 / PubChem-only share (expA76 did NOT make it a candidate: fold0_np lib -0.013), so its looser
  bound only limits damage; its public result is read against child-028, never tuned on.
Never submits. Writes reports/val/c029_gate.json and prints one line per child.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAL = HERE.parents[2] / "reports/val"
PANEL = "enveda-exp002-npx-nospece2-ccby"


def main():
    out = dict(rule=__doc__.split("PRE-REGISTERED")[1].strip())
    g028 = json.loads((VAL / "c028_gate.json").read_text()) if (VAL / "c028_gate.json").is_file() else {}
    out["c028_gate_passed"] = bool(g028.get("passed"))
    res_p = VAL / "gen_study_6p.json"
    ok = out["c028_gate_passed"]
    if ok:
        env = dict(os.environ, GEN_EXTRA_PANELS=f"nospece2={PANEL}", OUT=str(res_p))
        r = subprocess.run([sys.executable, str(HERE / "gen_study.py")], env=env, capture_output=True, text=True)
        out["gen_study_returncode"] = r.returncode
        ok = r.returncode == 0 and res_p.is_file()
    c029 = c030 = False
    if ok:
        s = json.loads(res_p.read_text())
        pan = {p["panel"]: p for p in s["panels"]}
        n2 = pan["nospece2"]
        d29 = n2["e1all_lock+genr2_vs_e1all_lock"]
        d30 = n2["e1all_lock+genlock_vs_e1all_lock"]
        out["nospece2"] = dict(gen_top1=n2["gen_top1"], gen_top1_correct=n2["gen_top1_correct"],
                               genr2=dict(delta=d29["delta"], ci=d29["ci"]), genlock=dict(delta=d30["delta"], ci=d30["ci"]))
        out["five_panel_verdict"] = s["verdict"]
        c029 = d29["delta"] >= -0.003 and bool(s["verdict"]["e1all_lock+genr2"]["candidate"])
        c030 = d30["delta"] >= -0.010
    out.update(c029_passed=bool(c029), c030_passed=bool(c030))
    (VAL / "c029_gate.json").write_text(json.dumps(out, indent=1, default=float))
    print("C029 GATE", "PASS" if c029 else "FAIL", "| C030 GATE", "PASS" if c030 else "FAIL",
          json.dumps(out.get("nospece2"), default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
