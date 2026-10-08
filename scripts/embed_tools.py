"""Read, edit and check the EMBED dict of an EXP002 notebook (the fork stores its modules as repr'd strings).

    python scripts/embed_tools.py diff NOTEBOOK.ipynb [--vendor vendor/fork_src]
    python scripts/embed_tools.py sync NOTEBOOK.ipynb FILE [FILE ...]   # copy vendor/fork_src/FILE into EMBED

`diff` lists embedded modules that differ from vendor/ (vendor/ is the source of truth, see vendor/README.md).
Library use: read_embed / write_embed / replace_once, so patch builders edit plain Python text, not escaped strings.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = "# embedded sources"
PREFIX = "EMBED = "


def _embed_cell(nb: dict) -> int:
    hits = [i for i, c in enumerate(nb["cells"])
            if c["cell_type"] == "code" and "".join(c["source"]).startswith(HEADER)]
    if len(hits) != 1:
        raise ValueError(f"expected one EMBED cell, found {len(hits)}")
    return hits[0]


def read_embed(nb: dict) -> dict[str, str]:
    src = "".join(nb["cells"][_embed_cell(nb)]["source"])
    header, body = src.split("\n", 1)
    if not body.startswith(PREFIX) or "\n" in body.rstrip("\n"):
        raise ValueError("EMBED cell layout changed: expected a header line and one EMBED = {...} line")
    return ast.literal_eval(body[len(PREFIX):].rstrip("\n"))


def write_embed(nb: dict, embed: dict[str, str]) -> None:
    i = _embed_cell(nb)
    header = "".join(nb["cells"][i]["source"]).split("\n", 1)[0]
    nb["cells"][i]["source"] = [header + "\n" + PREFIX + repr(dict(embed))]


def replace_once(text: str, old: str, new: str, where: str = "") -> str:
    n = text.count(old)
    if n != 1:
        raise ValueError(f"{where}: patch target must occur exactly once, found {n}: {old[:80]!r}")
    return text.replace(old, new)


def patch_cell(nb: dict, old: str, new: str) -> None:
    """Replace `old` exactly once across all code cells except the EMBED cell."""
    skip = _embed_cell(nb)
    hits = [i for i, c in enumerate(nb["cells"])
            if c["cell_type"] == "code" and i != skip and old in "".join(c["source"])]
    total = sum("".join(nb["cells"][i]["source"]).count(old) for i in hits)
    if total != 1:
        raise ValueError(f"cell patch target must occur exactly once, found {total}: {old[:80]!r}")
    i = hits[0]
    nb["cells"][i]["source"] = ["".join(nb["cells"][i]["source"]).replace(old, new)]


def _norm(s: str) -> str:
    return s.replace("\r\n", "\n")


def diff_vendor(nb: dict, vendor: Path) -> list[str]:
    out = []
    for name, text in sorted(read_embed(nb).items()):
        p = vendor / name
        if not p.exists():
            out.append(f"{name}: not in vendor")
        elif _norm(p.read_text(encoding="utf-8")) != _norm(text):
            out.append(f"{name}: differs from vendor")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("diff")
    d.add_argument("notebook", type=Path)
    d.add_argument("--vendor", type=Path, default=ROOT / "vendor" / "fork_src")
    s = sub.add_parser("sync")
    s.add_argument("notebook", type=Path)
    s.add_argument("files", nargs="+")
    s.add_argument("--vendor", type=Path, default=ROOT / "vendor" / "fork_src")
    args = ap.parse_args(argv)
    nb = json.loads(args.notebook.read_text(encoding="utf-8"))
    if args.cmd == "diff":
        rows = diff_vendor(nb, args.vendor)
        print("\n".join(rows) if rows else "EMBED matches vendor")
        return 0
    emb = read_embed(nb)
    for f in args.files:
        if f not in emb:
            raise SystemExit(f"{f} is not an embedded module")
        emb[f] = _norm((args.vendor / f).read_text(encoding="utf-8"))
    write_embed(nb, emb)
    args.notebook.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    print("synced", ", ".join(args.files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
