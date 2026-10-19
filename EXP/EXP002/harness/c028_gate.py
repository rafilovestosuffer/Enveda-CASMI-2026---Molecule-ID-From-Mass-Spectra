"""Gate for queueing child-028 (c027 + agree-locked E1 everywhere, expA72) after the nospece2 panel (expA73).

PRE-REGISTERED 16 Oct 2026, before any nospece2 number exists. child-028 passes iff ALL hold:
  (1) the nospece2 run is healthy: npx_summary/channel_health.json healthy == True and engine2_pool_complete == True
      (every held-out identity in the engine-2 pool), and its stage dump loads;
  (2) on nospece2, e1all_lock minus c027r (the c027 replay) >= -0.003 and its paired 95% CI is not entirely below 0;
  (3) the expA72 rule still holds over the six panels (NPX lib/dbdrop/nospece2 + fold0_np lib/nospec/dbdrop): no
      panel's paired CI for e1all_lock vs c027r entirely below 0, molecule-pooled delta > 0.
-3e-3 is the MEDAL_DECISION do-no-harm threshold for a full NPX mask. The gate never submits; it prints PASS/FAIL and
writes reports/val/c028_gate.json. Aggregates only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VAL = ROOT / "reports/val"
PANEL = "enveda-exp002-npx-nospece2-ccby"
BASE_PANELS = ["enveda-exp002-npx-lib-full", "enveda-exp002-npx-dbdrop-full", "enveda-exp002-val-fold0np-lib-e1",
               "enveda-exp002-val-fold0np-nospec-fs-e1", "enveda-exp002-val-fold0np-dbdrop-e1"]
VARIANT, REF = "e1all_lock", "c027r"
FLOOR = -0.003


def main():
    out = dict(rule=__doc__.split("PRE-REGISTERED")[1].strip(), panel=PANEL)
    health_p = VAL / PANEL / "npx_summary" / "channel_health.json"
    health = json.loads(health_p.read_text()) if health_p.is_file() else {}
    out["health"] = dict(healthy=health.get("healthy"), engine2_pool_complete=health.get("engine2_pool_complete"),
                         engine2_pool_add=health.get("engine2_pool_add"), short_final_lists=health.get("short_final_lists"))
    ok1 = bool(health.get("healthy") and health.get("engine2_pool_complete"))
    study_out = VAL / "c027_stack_study_6p.json"
    if ok1:
        env = dict(os.environ, STACK_PANELS=",".join(BASE_PANELS + [PANEL]), OUT=str(study_out))
        r = subprocess.run([sys.executable, str(HERE / "c027_stack_study.py")], env=env, capture_output=True, text=True)
        out["study_returncode"] = r.returncode
        ok1 = r.returncode == 0 and study_out.is_file()
    ok2 = ok3 = False
    if ok1:
        s = json.loads(study_out.read_text())
        pan = {p["panel"]: p for p in s["panels"]}
        v = pan[PANEL][f"{VARIANT}_vs_{REF}"]
        out["nospece2"] = dict(delta=v["delta"], ci=v["ci"], wins=v["wins"], losses=v["losses"],
                               c027r=pan[PANEL][REF]["mrr"], e1all_lock=pan[PANEL][VARIANT]["mrr"],
                               c009r=pan[PANEL]["c009r"]["mrr"], c026r=pan[PANEL]["c026r"]["mrr"])
        ok2 = v["delta"] >= FLOOR and v["ci"][1] >= 0
        pooled = s["pooled"][VARIANT]
        out["six_panel"] = dict(pooled_delta=pooled["pooled_delta"], panels_ci_below_0=pooled["panels_ci_below_0"],
                                n=pooled["n"])
        ok3 = bool(pooled["rule_pass"])
    out.update(healthy_ok=ok1, nospece2_ok=bool(ok2), six_panel_ok=bool(ok3), passed=bool(ok1 and ok2 and ok3))
    (VAL / "c028_gate.json").write_text(json.dumps(out, indent=1, default=float))
    print("C028 GATE", "PASS" if out["passed"] else "FAIL", json.dumps({k: out[k] for k in out if k != "rule"},
                                                                     default=float))
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
