"""Download a finished validation kernel's stage dump and replay the fusion ladder.

Skips the wheel site and other large files. Exits 0 while the kernel is still
running. Does not submit.

Default kernel is the forward-model rerun, pushed and running. The finished
no-forward dump is `rafiurrahman01/enveda-exp002-val-fold0np-join50`, already
scored at 0.538. The default ladder's first row is that kernel config, then
fusion off, then ICE weight 0, so the deltas are against the forward-model run.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = "rafiurrahman01/enveda-exp002-val-fold0np-fwd"
PATTERN = r"(val_labels\.csv|base\.json|pc\.json|pc_deep\.json|pc_pop\.json|eng\.json|ice\.json|gl\.json|frag\.json|meta\.json|pool_pop\.npy|fuse\.py|gl_fuse\.py|\.log)$"


def status(kernel: str) -> str:
    proc = subprocess.run(["kaggle", "kernels", "status", kernel], capture_output=True, text=True)
    text = (proc.stdout or "") + (proc.stderr or "")
    print(text.strip(), flush=True)
    if "COMPLETE" in text and "RUNNING" not in text and "QUEUED" not in text:
        return "COMPLETE"
    if "ERROR" in text or "CANCEL" in text or proc.returncode != 0:
        return "ERROR"
    return "PENDING"


def find_stage(out: Path) -> Path | None:
    for name in ("val_labels.csv",):
        hits = list(out.rglob(name))
        if hits:
            return hits[0].parent
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", default=KERNEL)
    ap.add_argument("--out", type=Path, default=None,
                    help="default reports/val/<kernel-slug>/ so runs never overwrite or mix")
    ap.add_argument("--variants", type=Path, default=ROOT / "EXP" / "EXP002" / "variants" / "fwd_decision.json")
    ap.add_argument("--wait-min", type=float, default=0,
                    help="poll until the kernel finishes, then score. 0 = check once")
    args = ap.parse_args()
    if args.out is None:
        args.out = ROOT / "reports" / "val" / args.kernel.split("/")[-1]
    deadline = time.time() + args.wait_min * 60
    while True:
        state = status(args.kernel)
        if state == "COMPLETE":
            break
        if state == "ERROR" or time.time() >= deadline:
            print("not complete; no download", flush=True)
            return 0 if state != "ERROR" else 1
        time.sleep(180)
    args.out.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["kaggle", "kernels", "output", args.kernel, "-p", str(args.out), "--file-pattern", PATTERN, "-o"],
        text=True,
    )
    if proc.returncode != 0:
        return proc.returncode
    stage = find_stage(args.out)
    if stage is None:
        print("download finished but val_labels.csv was not in the output")
        return 1
    score_out = args.out / "ladder.json"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "npx_harness.py"), "stages",
         "--variants", str(args.variants), "--stage-dir", str(stage), "--out", str(score_out)],
        cwd=str(ROOT),
    )
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
