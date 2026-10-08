"""Kaggle CLI helpers. Never submits. Leaderboard only for THIS contest."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMP = "enveda-CASMI26-molecule-id-mass-spectra"
LB_TOKENS = ("leaderboard", "leaderboards")


def _die(msg: str, code: int = 2) -> None:
    print(msg, file=sys.stderr)
    raise SystemExit(code)


def _blob(argv: list[str]) -> str:
    return " ".join(argv).lower()


def _competition_from_argv(argv: list[str]) -> str | None:
    for i, a in enumerate(argv):
        if a in {"-c", "--competition"} and i + 1 < len(argv):
            return argv[i + 1]
    return None


def refuse_foreign_leaderboard(argv: list[str]) -> None:
    """Rafi 2026-09-17: Enveda CASMI LB allowed. Other contests / DATATHON still forbidden."""
    blob = _blob(argv)
    if not any(token in blob for token in LB_TOKENS):
        return
    positional = [a for a in argv if not a.startswith("-")]
    if positional and positional[0] == "leaderboard":
        other = _competition_from_argv(argv)
        if other is not None and other != COMP:
            _die(
                "REFUSED: leaderboard is authorized only for "
                f"{COMP}. Got -c {other}."
            )
        return
    other = _competition_from_argv(argv)
    if other is not None and other != COMP:
        _die(
            "REFUSED: leaderboard is authorized only for "
            f"{COMP}. DATATHON and other contests are forbidden."
        )
    if COMP in argv or COMP.lower() in blob:
        return
    _die(
        "REFUSED: leaderboard without this contest slug. "
        f"Authorized only for {COMP}. "
        "Use: python scripts/kaggle_ops.py leaderboard"
    )


def refuse_leaderboard(argv: list[str]) -> None:
    """Name kept for tests. Now refuses *foreign* LBs only (Enveda allowed)."""
    refuse_foreign_leaderboard(argv)


def kaggle_bin() -> str:
    found = shutil.which("kaggle")
    if not found:
        _die("kaggle CLI not found on PATH")
    return found


def run_kaggle(args: list[str], check: bool = True) -> int:
    refuse_foreign_leaderboard(args)
    cmd = [kaggle_bin(), *args]
    print(">", " ".join(cmd))
    # Capture + UTF-8 replace: Windows cp1252 consoles choke on LB team names.
    completed = subprocess.run(cmd, check=False, capture_output=True)
    for blob in (completed.stdout, completed.stderr):
        if not blob:
            continue
        text = blob.decode("utf-8", errors="replace")
        try:
            sys.stdout.write(text)
            if not text.endswith("\n"):
                sys.stdout.write("\n")
        except UnicodeEncodeError:
            sys.stdout.buffer.write(text.encode("utf-8", errors="replace"))
            sys.stdout.buffer.write(b"\n")
    if check and completed.returncode != 0:
        raise SystemExit(completed.returncode)
    return completed.returncode


def cmd_download(raw_dir: Path) -> int:
    raw_dir.mkdir(parents=True, exist_ok=True)
    # Kaggle CLI 2.2.2 has no --unzip flag. Download then unzip locally.
    code = run_kaggle(
        ["competitions", "download", "-c", COMP, "-p", str(raw_dir)],
        check=False,
    )
    if code != 0:
        print(
            "Download failed. If this was HTTP 403, Rafi must accept the rules "
            "in the browser (see JOIN.md). This script will not accept rules.",
            file=sys.stderr,
        )
        return code
    for zpath in raw_dir.glob("*.zip"):
        print(f"> unzip {zpath}")
        with zipfile.ZipFile(zpath) as zf:
            zf.extractall(raw_dir)
        zpath.unlink()
        print(f"> removed {zpath}")
    return 0


def cmd_files() -> int:
    return run_kaggle(["competitions", "files", COMP])


def cmd_kernel_push(folder: Path) -> int:
    meta = folder / "kernel-metadata.json"
    if not meta.exists():
        _die(
            f"missing {meta}. Copy legacy/kaggle_kernels/kernel-metadata.json.example "
            "and fill USERNAME before pushing."
        )
    return run_kaggle(["kernels", "push", "-p", str(folder)])


def cmd_kernel_status(kernel_id: str) -> int:
    if not kernel_id or "USERNAME" in kernel_id:
        _die("pass a real kernel id: --kernel owner/slug")
    return run_kaggle(["kernels", "status", kernel_id])


def prepare_submit_command(path: Path, message: str) -> str:
    return (
        "kaggle competitions submit "
        f'-c {COMP} '
        f'-f "{path}" '
        f'-m "{message}"'
    )


def cmd_prepare_submit(path: Path, message: str) -> int:
    if not path.exists():
        _die(f"file not found: {path}")
    cmd = prepare_submit_command(path, message)
    print("# PREPARE ONLY. This repo will not run submit.")
    print("# Rafi runs the following in a terminal after submit_gate.py passes:")
    print(cmd)
    return 0


def cmd_own_submissions() -> int:
    return run_kaggle(["competitions", "submissions", "-c", COMP])


def leaderboard_cli(csv: bool = False, download: bool = False) -> list[str]:
    """Official CLI argv for THIS slug only. Does not run it."""
    args = ["competitions", "leaderboard", "-c", COMP]
    if download:
        args += ["-d", "-p", str(ROOT / "reports")]
    elif csv:
        args += ["-s", "-v"]
    else:
        args.append("-s")
    return args


def cmd_leaderboard(csv: bool = False, download: bool = False) -> int:
    print(
        "# Enveda CASMI LB only (Rafi 2026-09-17). "
        "Use for CV<->public calibration and gold-cutoff field size, "
        "not ranking-chasing. Official CLI; no HTML scrape."
    )
    (ROOT / "reports").mkdir(parents=True, exist_ok=True)
    return run_kaggle(leaderboard_cli(csv=csv, download=download))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Kaggle ops for Enveda CASMI. No submit. "
            "Leaderboard allowed for this slug only (Rafi 2026-09-17)."
        )
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("download", help="Download competition files into data/raw and unzip")
    sub.add_parser("files", help="List competition files")
    kp = sub.add_parser("kernel-push", help="kaggle kernels push")
    kp.add_argument("--path", type=Path, default=ROOT / "legacy" / "kaggle_kernels")
    ks = sub.add_parser("kernel-status", help="Poll a kernel")
    ks.add_argument("--kernel", required=True, help="owner/slug")
    ps = sub.add_parser(
        "prepare-submit",
        help="Print the exact submit CLI for Rafi. Does not submit.",
    )
    ps.add_argument("--file", required=True, type=Path)
    ps.add_argument("--message", required=True)
    sub.add_parser(
        "own-submissions",
        help="List OUR submissions / own public scores only",
    )
    lb = sub.add_parser(
        "leaderboard",
        help=(
            "Official CLI leaderboard for enveda-CASMI26-molecule-id-mass-spectra "
            "only. Calibration / gold-cutoff math, not ranking-chase."
        ),
    )
    lb.add_argument(
        "--csv",
        action="store_true",
        help="Print CSV (-v). Ignored if --download is set.",
    )
    lb.add_argument(
        "--download",
        action="store_true",
        help="Download the LB file into reports/ (-d -p reports).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    refuse_foreign_leaderboard(argv)
    if argv and argv[0] in {"submit", "competitions-submit"}:
        _die("REFUSED: this repo never runs kaggle competitions submit.")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "download":
        return cmd_download(ROOT / "data" / "raw")
    if args.cmd == "files":
        return cmd_files()
    if args.cmd == "kernel-push":
        return cmd_kernel_push(args.path)
    if args.cmd == "kernel-status":
        return cmd_kernel_status(args.kernel)
    if args.cmd == "prepare-submit":
        return cmd_prepare_submit(args.file, args.message)
    if args.cmd == "own-submissions":
        return cmd_own_submissions()
    if args.cmd == "leaderboard":
        return cmd_leaderboard(csv=args.csv, download=args.download)
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
