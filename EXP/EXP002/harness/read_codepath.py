"""Reader of the networking code-path tests (D-2026-10-24-07 / -08). Never queues, never submits.

For each test kernel that is COMPLETE: downloads submission.csv, the log and the diagnostic json into reports/val/<slug>/,
applies the pre-registered PASS conditions and writes reports/val/<slug>/codepath.json. Informational dummy-truth numbers
(tmp/dummy_truth.parquet, expA159) are added where they apply.
    .venv/Scripts/python.exe EXP/EXP002/harness/read_codepath.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TESTS = {   # slug: (owner, diag file, kind)
    "enveda-exp002-t-leannet-full": ("rafiurrahman01", "net_diag.json", "leannet"),
    "enveda-exp002-t-c070-d2-full-k4": ("shahedtheboss", "net_c070.json", "c070"),
    "enveda-exp002-t-c071-d2-full-k4": ("shahedtheboss", "net_c070.json", "c071"),
    "enveda-exp002-t-leannetsw-full": ("rafiurrahman01", "net_diag.json", "leannetsw"),   # D-2026-10-24-10
    "enveda-exp002-t-c073-d2-full-k4": ("shahedtheboss", "net_c070.json", "c070"),   # D-2026-10-24-14
    "enveda-exp002-t-c074-d2-full-k4": ("shahedtheboss", "net_c070.json", "c071"),
    "enveda-exp002-t-c075-d2-full-k4": ("shahedtheboss", "none.json", "c075"),   # D-2026-10-24-16
}
GITBASH = r"C:\Users\Rafi\Desktop\Git\usr\bin\bash.exe"
BASE_DUMMY = "reports/val/k4-timing/enveda-exp002-t-c063b-r3-full-k4/submission.csv"   # c060b-equivalent, expA159


def cli(owner):
    if owner == "shahedtheboss":   # 24 Oct: full Git-Bash path; a bare "bash" resolves to System32's WSL launcher
        return [GITBASH, "scripts/kg_k4.sh"]
    if owner == "rhrhrhrhrh":
        return [GITBASH, "scripts/kg_rhrh.sh"]
    return ["kaggle"]


def run(cmd, timeout=600):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout, env=env)
    return r.stdout + r.stderr


def log_lines(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    try:
        ev = json.loads(t)
    except Exception:
        ev = []
        for ln in t.splitlines():
            ln = ln.strip().lstrip("[").lstrip(",").rstrip("]").strip()
            if ln.startswith("{"):
                try:
                    ev.append(json.loads(ln))
                except Exception:
                    pass
    return [(float(e.get("time", 0)), str(e.get("data", ""))) for e in ev]


def marker(lines, name):
    for t, d in lines:
        if d.startswith(name):
            m = re.search(r"\{.*\}", d)
            return t, (json.loads(m.group(0)) if m else {}), d
    return None, None, None


def dummy_scores(csv):
    import pandas as pd
    sys.path.insert(0, os.path.join(ROOT, "external/v4b_pkg/code"))
    from casmi import chem
    truth = pd.read_parquet(os.path.join(ROOT, "tmp/dummy_truth.parquet")).truth_key.to_dict()
    cache = {}

    def ranks(p):
        s = pd.read_csv(p, dtype=str, keep_default_na=False)
        out = {}
        for mid, sm in zip(s.molecule_id, s.smiles):
            keys = []
            for x in sm.split(";")[:25]:
                if x not in cache:
                    k = chem.score_key(x); cache[x] = k[:14] if k else None
                keys.append(cache[x])
            out[mid] = keys.index(truth[mid]) + 1 if truth.get(mid) in keys else 0
        return out
    a, b = ranks(os.path.join(ROOT, BASE_DUMMY)), ranks(csv)
    rr = lambda r: 1.0 / r if r else 0.0
    n = len(b)
    return dict(mrr=round(sum(rr(v) for v in b.values()) / n, 4), mrr_base=round(sum(rr(a[m]) for m in b) / n, 4),
                top1_lost=sum(1 for m in b if a[m] == 1 and b[m] != 1), top1_gained=sum(1 for m in b if a[m] != 1 and b[m] == 1))


def read(slug, owner, diag, kind):
    st = run(cli(owner) + ["kernels", "status", f"{owner}/{slug}"], 300).strip().splitlines()
    st = st[-1] if st else ""
    d = os.path.join(ROOT, "reports/val", slug); os.makedirs(d, exist_ok=True)
    if "ERROR" in st or "CANCEL" in st:   # 24 Oct: an empty log = Kaggle infra failure (re-push, keep waiting); else a FAIL
        run(cli(owner) + ["kernels", "output", f"{owner}/{slug}", "-p", d, "--file-pattern", r"[.]log$", "-o"], 900)
        logs = [f for f in os.listdir(d) if f.endswith(".log")]
        if logs and log_lines(os.path.join(d, logs[0])):
            c = dict(status=st, done=True, passed=False, note="kernel error with log output")
            json.dump(c, open(os.path.join(d, "codepath.json"), "w"), indent=1)
            return c
        return dict(status=st, done=False, passed=None, note="error with an empty log: infra failure, re-push and wait")
    if "COMPLETE" not in st:
        return dict(status=st, done=False, passed=None)
    pat = r"(^submission[.]csv$|[.]log$|^" + re.escape(diag) + r"$)"
    for _ in range(3):
        run(cli(owner) + ["kernels", "output", f"{owner}/{slug}", "-p", d, "--file-pattern", pat, "-o"], 900)
        if os.path.exists(os.path.join(d, "submission.csv")) and any(f.endswith(".log") for f in os.listdir(d)):
            break
    logs = [f for f in os.listdir(d) if f.endswith(".log")]
    if not logs:
        return dict(status=st, done=False, passed=None, note="download failed")
    L = log_lines(os.path.join(d, logs[0]))
    wall_h = round(max(t for t, _ in L) / 3600, 2) if L else None
    tb = any("Traceback" in x for _, x in L)
    _, net, _ = marker(L, "NET_APPLIED")
    c = dict(complete=True, no_traceback=not tb, wall_h=wall_h, net=net)
    if kind == "leannet":
        c["logits_failed_lines"] = sum(1 for _, x in L if x.startswith("lean-NET logits failed"))
        _, dg, _ = marker(L, "T_LEANNET_DIAG"); c["diag"] = dg
        ok = bool(net) and net.get("edges", 0) > 0 and net.get("with_cands", 0) > 0 and \
            net.get("ranked_r2b") == net.get("with_cands") and c["logits_failed_lines"] == 0 and not tb
        c["inconclusive"] = bool(net) and net.get("edges", 0) == 0
        p = os.path.join(d, diag)
        if os.path.exists(p):
            import pandas as pd
            truth = pd.read_parquet(os.path.join(ROOT, "tmp/dummy_truth.parquet")).truth_key.to_dict()
            g = json.load(open(p))
            c["dummy"] = dict(molecules=len(g), with_edge=sum(bool(v["edges"]) for v in g.values()),
                              truth_derivable=sum(1 for m, v in g.items() if truth.get(m) in {(k or "")[:14] for k in v["derived_all"]}),
                              parents=sum(bool(v["parent"]) for v in g.values()))
    elif kind == "c075":
        _, rt, _ = marker(L, "C075_ROUTE "); c["route"] = rt
        c["route_failed"] = any(x.startswith("C075_ROUTE_FAILED") for _, x in L)
        ok = (not tb and wall_h is not None and wall_h <= 8.0 and bool(rt) and rt.get("routed", 0) > 0 and not c["route_failed"])
        if os.path.exists(os.path.join(d, "submission.csv")):
            c["dummy"] = dummy_scores(os.path.join(d, "submission.csv"))
    elif kind == "leannetsw":
        _, ns, _ = marker(L, "NETSW_APPLIED"); c["netsw"] = ns
        c["logits_failed_lines"] = sum(1 for _, x in L if x.startswith(("lean-NET logits failed", "child-071 logits failed")))
        ok = (not tb and bool(net) and net.get("with_cands", 0) > 0 and bool(ns) and ns.get("added", 0) > 0
              and ns.get("logits_failed", 1) == 0 and c["logits_failed_lines"] == 0)
    else:
        _, ins, _ = marker(L, "C070_INSERT ")
        c["insert"] = ins; c["insert_failed"] = any(x.startswith("C070_INSERT_FAILED") for _, x in L)
        ok = (not tb and wall_h is not None and wall_h <= 8.0 and bool(net) and net.get("with_cands", 0) > 0
              and bool(ins) and ins.get("inserted", 0) > 0 and not c["insert_failed"])
        if kind == "c071":
            _, ns, _ = marker(L, "NETSW_APPLIED"); c["netsw"] = ns
            ok = ok and bool(ns) and ns.get("gated_with_edges", 0) > 0 and ns.get("added", 0) > 0 and ns.get("logits_failed", 1) == 0
        if os.path.exists(os.path.join(d, "submission.csv")):
            c["dummy"] = dummy_scores(os.path.join(d, "submission.csv"))
    c["passed"] = bool(ok); c["status"] = st; c["done"] = True
    json.dump(c, open(os.path.join(d, "codepath.json"), "w"), indent=1)
    return c


if __name__ == "__main__":
    out = {}
    for slug, (owner, diag, kind) in TESTS.items():
        if os.path.exists(os.path.join(ROOT, "reports/val", slug, "codepath.json")):
            out[slug] = json.load(open(os.path.join(ROOT, "reports/val", slug, "codepath.json")))
            continue
        try:
            out[slug] = read(slug, owner, diag, kind)
        except Exception as e:
            out[slug] = dict(error=repr(e), done=False, passed=None)
    print(json.dumps({k: {kk: v.get(kk) for kk in ("passed", "done", "wall_h", "status")} for k, v in out.items()}))
