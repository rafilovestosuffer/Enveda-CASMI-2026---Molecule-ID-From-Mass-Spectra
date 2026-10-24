"""Resubmit today's (UTC) submissions that Kaggle marked ERROR with a "system error" description (D-2026-10-24-11).

Kaggle's own text for that error asks for a resubmission, and the errored run does not use a daily slot (24 Oct:
child-066 failed with it after ~1.7 h; its resubmission was accepted as the 5th slot). Kernel, version and file come from the
queue_line.txt that produced the original submission (matched on the message); submit_gate.py gates it again; the new
message is the old one + SUFFIX, so the day readers still match it by prefix. At most one resubmission per original; any
other error (notebook exception, timeout, out of memory) is left alone. Run by scripts/daily_submit.sh after its queue loop
with the Python that has the kaggle package:
    /c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe scripts/resubmit_system_errors.py
"""
import datetime
import glob
import os
import subprocess

from kaggle.api.kaggle_api_extended import KaggleApi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
C = "enveda-CASMI26-molecule-id-mass-spectra"
SUFFIX = " (resubmit after a Kaggle system error)"
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
GITBASH = r"C:\Users\Rafi\Desktop\Git\usr\bin\bash.exe"


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    api = KaggleApi(); api.authenticate()
    rows = [s.to_dict() for s in api.competition_submissions(C)]
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    todays = [r for r in rows if str(r.get("date") or "").startswith(today)]
    used = sum(1 for r in todays if "ERROR" not in str(r.get("status") or ""))
    lines = {}
    for p in glob.glob(os.path.join(ROOT, "reports", "val", "*", "queue_line.txt")):
        t = open(p, encoding="utf-8").read().strip()
        if t.count("|") >= 3:
            k, v, f, m = t.split("|", 3)
            lines[m] = (k, v, f)
    descs = {str(r.get("description") or "") for r in rows}
    for r in todays:
        if "ERROR" not in str(r.get("status") or "") or "system error" not in str(r.get("errorDescription") or "").lower():
            continue
        msg = str(r.get("description") or "")
        if msg.endswith(SUFFIX) or (msg + SUFFIX) in descs:
            continue
        if msg not in lines:
            print(f"{now()} SYSTEM ERROR not resubmitted (no queue line for its message): {msg[:80]}")
            continue
        if used >= 5:
            print(f"{now()} SYSTEM ERROR resubmit waits (5 slots used today): {msg[:80]}")
            continue
        k, v, f = lines[msg]
        g = subprocess.run([PY, "scripts/submit_gate.py", "--file", f, "--message", msg + SUFFIX, "--submissions-today", str(used)],
                           cwd=ROOT, capture_output=True, text=True)
        if "GATE PASS" not in g.stdout + g.stderr:
            print(f"{now()} SYSTEM ERROR resubmit GATE FAIL {k}")
            continue
        kid = k if "/" in k else f"rafiurrahman01/{k}"
        cli = [GITBASH, "scripts/kg_rhrh.sh"] if kid.startswith("rhrhrhrhrh/") else ["kaggle"]   # full path: bare "bash" = WSL
        o = subprocess.run(cli + ["competitions", "submit", "-c", C, "-k", kid, "-v", v, "-f", "submission.csv", "-m", msg + SUFFIX],
                           cwd=ROOT, capture_output=True, text=True, timeout=300)
        last = [x for x in (o.stdout + o.stderr).splitlines() if x.strip() and not x.startswith("Warning: Looks like")][-1:]
        ok = any("submissions remaining" in x or "uccessfully" in x for x in last)
        print(f"{now()} {'RESUBMITTED' if ok else 'RESUBMIT ERROR'} {kid} v{v} after a Kaggle system error | {' '.join(last)}")
        used += int(ok)


if __name__ == "__main__":
    main()
