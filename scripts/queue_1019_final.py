"""Final 19 Oct queue (D-2026-10-18-13 / -14). Run by hand after the two smoke checks
(scripts/c053_full_smoke_chain.sh, scripts/smoke_check.sh for c053-c050). Adds a line only if its smoke passed
(reports/val/<slug>/queue_line.txt exists). Order: c052, c053-c027, c053-c047, c053-c047c028, c053-c050 (19 Oct), then
c047-c027, pcdemote, c028, c050 and the probes in their existing order. Backs up the old queue. Never submits.
    .venv/Scripts/python.exe scripts/queue_1019_final.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / "reports/submit_queue.txt"
NEW = ["enveda-exp002-c053-c047c028-pcl", "enveda-exp002-c053-c050-pcl"]
ORDER = ["enveda-exp002-c052-v14-pcl", "enveda-exp002-c053-c027-pcl", "enveda-exp002-c053-c047-pcl"] + NEW + [
    "enveda-exp002-c047-c027-e2deep", "enveda-exp002-probe-pcdemote-c027-top1",
    "enveda-exp002-c028-c027-e1gaplock", "enveda-exp002-c050-seyit-n1a"]


def slug(line):
    return line.split("|")[0].split("/")[-1]


def main():
    shutil.copy(Q, Q.with_name("submit_queue.txt.bak_2026-10-19_final"))
    lines = [l for l in Q.read_text(encoding="utf-8").splitlines() if l.strip()]
    have = {slug(l) for l in lines}
    for s in NEW:
        ql = ROOT / f"reports/val/{s}/queue_line.txt"
        if ql.exists() and s not in have:
            lines.append(ql.read_text(encoding="utf-8").strip())
        elif not ql.exists():
            print("not queued (no passing smoke):", s)
    rank = lambda l: ORDER.index(slug(l)) if slug(l) in ORDER else len(ORDER)
    lines = sorted(lines, key=rank)
    Q.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for i, l in enumerate(lines):
        print(f"{i // 5 + 19} Oct  {l.split('|')[0]}")


if __name__ == "__main__":
    main()
