"""Rebuild reports/submit_queue.txt for 19 Oct (D-2026-10-18-12). Run by hand after scripts/c052_c053_smoke_chain.sh.

- Adds the child-052 / child-053 lines whose smoke passed (reports/val/<slug>/queue_line.txt exists).
- Moves child-049 (SpectraForge verbatim) and child-051-all3 (c027 + SpectraForge parts) to
  reports/submit_queue_hold_spectraforge.txt: the author's own single submission of SpectraForge scored 0.448.
- Order: c052, c053-c027, c053-c047, c047-c027, pcdemote (19 Oct), then c028, c050 and the remaining probes as before.
Never submits.   .venv/Scripts/python.exe scripts/queue_c052_c053_1019.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / "reports/submit_queue.txt"
HOLD = ROOT / "reports/submit_queue_hold_spectraforge.txt"
NEW = ["enveda-exp002-c052-v14-pcl", "enveda-exp002-c053-c027-pcl", "enveda-exp002-c053-c047-pcl"]
TO_HOLD = ["enveda-exp002-c049-spectraforge", "enveda-exp002-c051-all3"]
ORDER = NEW + ["enveda-exp002-c047-c027-e2deep", "enveda-exp002-probe-pcdemote-c027-top1",
               "enveda-exp002-c028-c027-e1gaplock", "enveda-exp002-c050-seyit-n1a"]


def slug(line):
    return line.split("|")[0].split("/")[-1]


def main():
    lines = [l for l in Q.read_text(encoding="utf-8").splitlines() if l.strip()]
    hold = [l for l in lines if slug(l) in TO_HOLD]
    lines = [l for l in lines if slug(l) not in TO_HOLD]
    have = {slug(l) for l in lines}
    for s in NEW:
        ql = ROOT / f"reports/val/{s}/queue_line.txt"
        if ql.exists() and s not in have:
            lines.append(ql.read_text(encoding="utf-8").strip())
        elif not ql.exists():
            print("not queued (no passing smoke):", s)
    rank = lambda l: ORDER.index(slug(l)) if slug(l) in ORDER else len(ORDER)
    lines = sorted(lines, key=rank)          # stable: the probes keep their relative order
    if hold:
        old = HOLD.read_text(encoding="utf-8") if HOLD.exists() else ""
        HOLD.write_text(old + "\n".join(hold) + "\n", encoding="utf-8")
    Q.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for i, l in enumerate(lines):
        print(f"{i // 5 + 19} Oct  {l.split('|')[0]}")
    print("held:", [slug(l) for l in hold])


if __name__ == "__main__":
    main()
