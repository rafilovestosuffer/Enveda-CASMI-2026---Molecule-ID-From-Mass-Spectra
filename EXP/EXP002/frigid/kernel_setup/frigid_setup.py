"""expA97 step 1: FRIGID de novo generator — install, checkpoints, reproduction smoke, offline bundle (internet ON, GPU).

Rafi 17 Oct 2026: "Everything is allowed" (CC BY-NC checkpoint licence accepted, D-2026-10-17-01). Code: Apache-2.0
(github.com/coleygroup/FRIGID); checkpoints: zenodo.org/records/19685145 (CC BY-NC 4.0). Nothing here touches the
competition data. Steps (each logged with a FRIGID-STEP marker; a failure is logged and the next independent step still
runs so one push gives the whole picture):
  1 clone the repo (with the ms-pred submodule) at a fixed commit, record the commit
  2 isolated venv (/kaggle/tmp/fenv) + env/requirements.txt + rdkit; pip freeze
  3 download + extract the pretrained checkpoints, list them with sizes and md5 of the archive
  4 download the public CANOPUS (NPLIB1) export used by the paper; print one labels row, one .ms file, one
    subformula JSON and the split file head (the formats our own spectra must follow)
  5 benchmark_spec2mol.py on 24 CANOPUS test spectra (known formula, base model, no ICEBERG scaling): accuracy and
    seconds per spectrum on a T4 (paper: 19.8% top-1 on the full NPLIB1 test, 6.6 s/spectrum on an RTX 6000 Ada)
  6 offline bundle in /kaggle/working/frigid_bundle: repo snapshot, checkpoints, wheels for --no-index installs
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

T0 = time.time()
W = Path("/kaggle/working")
TMP = Path("/kaggle/tmp")
TMP.mkdir(parents=True, exist_ok=True)
REPO = TMP / "FRIGID"
VENV = TMP / "fenv"
PY = VENV / "bin" / "python"
BUNDLE = W / "frigid_bundle"
BUNDLE.mkdir(parents=True, exist_ok=True)
STATUS = {}


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def sh(cmd, cwd=None, timeout=5400, tail=60):
    log("$", cmd if isinstance(cmd, str) else " ".join(map(str, cmd)))
    p = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    lines = out.strip().splitlines()
    for l in lines[-tail:]:
        print("   ", l[:300], flush=True)
    return p.returncode, out


def step(name, fn):
    log(f"FRIGID-STEP {name} START")
    try:
        r = fn()
        STATUS[name] = dict(ok=True, info=r)
        log(f"FRIGID-STEP {name} OK", json.dumps(r)[:500] if r is not None else "")
    except Exception as e:  # keep going: later independent steps still tell us something
        STATUS[name] = dict(ok=False, error=repr(e)[:500])
        log(f"FRIGID-STEP {name} FAILED", repr(e)[:500])
    json.dump(STATUS, open(W / "frigid_setup_status.json", "w"), indent=1)


def clone():
    rc, _ = sh(f"git clone --recurse-submodules https://github.com/coleygroup/FRIGID {REPO}")
    assert rc == 0 and (REPO / "README.md").exists()
    _, commit = sh("git rev-parse HEAD", cwd=REPO)
    _, sub = sh("git submodule status", cwd=REPO)
    return dict(commit=commit.strip()[:40], submodules=sub.strip()[:200])


def venv():
    rc, _ = sh(f"{sys.executable} -m venv {VENV}")
    assert rc == 0
    sh(f"{PY} -m pip install -q --upgrade pip wheel setuptools")
    rc, out = sh(f"{PY} -m pip install -q -r {REPO}/env/requirements.txt", timeout=7200)
    assert rc == 0, "requirements.txt install failed"
    sh(f"{PY} -m pip install -q rdkit")
    rc, _ = sh(f"bash env/patch_ms_pred.sh", cwd=REPO)
    sh(f"{PY} -m pip install -q --no-deps -e ./ms-pred", cwd=REPO)
    rc, _ = sh(f"{PY} -m pip install -q --no-deps -e .", cwd=REPO)
    assert rc == 0, "pip install -e . failed"
    sh(f"bash env/fix_safe_imports.sh", cwd=REPO)
    _, fr = sh(f"{PY} -m pip freeze", tail=5)
    (W / "frigid_pip_freeze.txt").write_text(fr)
    _, v = sh(f"{PY} -c \"import torch, sys; print(sys.version.split()[0], torch.__version__, torch.cuda.is_available())\"")
    return dict(python_torch_cuda=v.strip()[-80:])


def checkpoints():
    arc = TMP / "frigid_ckpt.tar.gz"
    url = "https://zenodo.org/api/records/19685145/files/frigid_pretrained_checkpoints.tar.gz/content"
    rc, _ = sh(f"wget -q -O {arc} '{url}'", timeout=7200)
    assert rc == 0 and arc.exists()
    md5 = hashlib.md5()
    with open(arc, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 24), b""):
            md5.update(b)
    assert md5.hexdigest() == "1059c193b5f3dd7034079076e943389b", md5.hexdigest()
    ck = REPO / "checkpoints"
    ck.mkdir(exist_ok=True)
    rc, _ = sh(f"tar -xzf {arc} -C {ck}", timeout=3600)
    assert rc == 0
    arc.unlink()
    files = sorted((str(p.relative_to(ck)), p.stat().st_size) for p in ck.rglob("*") if p.is_file())
    for f, s in files:
        print("    ckpt", f, s, flush=True)
    return dict(n_files=len(files), md5="ok", total_gb=round(sum(s for _, s in files) / 1e9, 2))


def canopus():
    d = REPO / "data"
    d.mkdir(exist_ok=True)
    rc, _ = sh("bash data_processing/01_download_canopus_data.sh", cwd=REPO, timeout=7200)
    c = d / "canopus"
    assert c.exists(), "canopus folder missing"
    lab = (c / "labels.tsv").read_text().splitlines()
    print("    labels.tsv header + row:", lab[0][:300], "|", lab[1][:300], flush=True)
    specs = sorted((c / "spec_files").glob("*"))[:1]
    if specs:
        print("    one spec file:", specs[0].name, flush=True)
        print("\n".join("      " + l for l in specs[0].read_text().splitlines()[:25]), flush=True)
    subs = sorted((c / "subformulae").rglob("*.json"))[:1]
    if subs:
        print("    one subformula json:", subs[0], flush=True)
        print("      " + subs[0].read_text()[:1500].replace("\n", " "), flush=True)
    splits = sorted((c / "splits").glob("*"))
    for s in splits[:3]:
        print("    split", s.name, "|", " / ".join(s.read_text().splitlines()[:3]), flush=True)
    tools = sorted(str(p.relative_to(REPO)) for p in (REPO / "ms-pred").rglob("*subform*"))
    print("    ms-pred subformula tools:", tools[:20], flush=True)
    return dict(n_labels=len(lab) - 1, n_specs=len(list((c / "spec_files").glob("*"))), subformula_tools=tools[:6])


def bench():
    ck = REPO / "checkpoints"
    mist = next(iter(sorted(ck.rglob("mist_canopus*"))), None)
    dlm = next(iter(sorted(ck.rglob("frigid_base*"))), None)
    assert mist and dlm, ("checkpoints not found", [str(p) for p in ck.rglob("*")][:20])
    out = W / "bench_canopus24"
    t = time.time()
    rc, txt = sh(f"{PY} scripts/benchmark_spec2mol.py --config configs/spec2mol_benchmark_canopus.yaml "
                 f"--mist-checkpoint {mist} --dlm-checkpoint {dlm} --data-dir {REPO / 'data' / 'canopus'} "
                 f"--split test --max-spectra 24 --output-dir {out}", cwd=REPO, timeout=7200, tail=80)
    secs = time.time() - t
    agg = json.loads((out / "aggregate_statistics.json").read_text()) if (out / "aggregate_statistics.json").exists() else None
    return dict(rc=rc, seconds=round(secs), per_spectrum=round(secs / 24, 1), aggregate=agg)


def bundle():
    if (REPO / "checkpoints").exists():
        shutil.copytree(REPO / "checkpoints", BUNDLE / "checkpoints", dirs_exist_ok=True)
    rc, _ = sh(f"tar --exclude=checkpoints --exclude=data --exclude=.git -czf {BUNDLE / 'frigid_repo.tar.gz'} -C {TMP} FRIGID")
    wh = BUNDLE / "wheels"
    wh.mkdir(exist_ok=True)
    req = [l for l in (W / "frigid_pip_freeze.txt").read_text().splitlines()
           if l.strip() and not l.startswith("-e") and "@ file:" not in l and not l.startswith("#")]
    (BUNDLE / "wheels_requirements.txt").write_text("\n".join(req) + "\n")
    rc2, _ = sh(f"{PY} -m pip download -q -d {wh} -r {BUNDLE / 'wheels_requirements.txt'}", timeout=7200)
    n = len(list(wh.glob("*")))
    return dict(repo_tar=rc == 0, wheels=n, wheels_rc=rc2)


step("1_clone", clone)
step("2_venv", venv)
step("3_checkpoints", checkpoints)
step("4_canopus", canopus)
if STATUS.get("2_venv", {}).get("ok") and STATUS.get("3_checkpoints", {}).get("ok") and STATUS.get("4_canopus", {}).get("ok"):
    step("5_bench", bench)
step("6_bundle", bundle)
log("FRIGID-SETUP DONE", json.dumps({k: v.get("ok") for k, v in STATUS.items()}))
