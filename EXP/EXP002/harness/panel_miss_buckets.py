"""Count where the 250-molecule panel loses, without printing structures.

Buckets are counts only. This panel is a development proxy: library-visible
MRR sits near 0.98 while the public leaderboard sits near 0.42, so these
counts are not a public-score prediction.
"""

from __future__ import annotations

import json
from pathlib import Path

from scripts.npx_harness import PANEL_DEFAULTS, Panel

OUT = Path(__file__).with_suffix(".json")
VARIANTS = {
    "v19 gentle": {},
    "promote S>6 pop>=5": {"PROMOTE_S": 6.0, "PROMOTE_POP": 5.0, "EARLY_S": 5.0},
}


def truth_in_main(frame) -> bool:
    return frame is not None and bool(frame.is_truth.any())


def truth_in_pc(panel: Panel, molecule: str) -> bool:
    frame = panel.pc.get(molecule)
    return frame is not None and bool(frame.is_truth.any())


def rank_of(lst: list) -> int | None:
    if "TRUTH" not in lst:
        return None
    return lst.index("TRUTH") + 1


def buckets(panel: Panel, cfg: dict) -> dict:
    out = {}
    for mask in panel.main:
        counts = {
            "n": 0,
            "rank1": 0,
            "in_top25": 0,
            "buried_but_in_main": 0,
            "buried_pc_only": 0,
            "absent_both": 0,
        }
        for molecule in panel.mols:
            counts["n"] += 1
            main = panel.main[mask].get(molecule)
            listed = rank_of(panel.final(mask, molecule, cfg))
            in_main = truth_in_main(main)
            in_pc = truth_in_pc(panel, molecule)
            if listed == 1:
                counts["rank1"] += 1
            if listed is not None:
                counts["in_top25"] += 1
            elif in_main:
                counts["buried_but_in_main"] += 1
            elif in_pc:
                counts["buried_pc_only"] += 1
            else:
                counts["absent_both"] += 1
        out[mask] = counts
    return out


def main() -> None:
    panel = Panel()
    report = {
        "n_molecules": len(panel.mols),
        "note": "counts only; panel proxy, not a public leaderboard score",
        "variants": {name: buckets(panel, {**PANEL_DEFAULTS, **cfg}) for name, cfg in VARIANTS.items()},
    }
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
