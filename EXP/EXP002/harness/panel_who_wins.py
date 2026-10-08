"""On the published promote rule, count what sits at rank 1 when the truth does not.

Counts only. The 250-molecule panel is a development proxy, not the public board.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from scripts.npx_harness import PANEL_DEFAULTS, Panel

OUT = Path(__file__).with_suffix(".json")
CFG = {**PANEL_DEFAULTS, "PROMOTE_S": 6.0, "PROMOTE_POP": 5.0, "EARLY_S": 5.0}


def main_order(panel: Panel, molecule: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    g = panel.main["dbdrop"].get(molecule)
    if g is None or g.empty:
        return np.array([]), np.array([]), np.array([], dtype=bool)
    g = g.drop_duplicates("candidate_key").head(CFG["TOPN"])
    s = g.ranker_score.to_numpy(np.float64)
    z = (s - s.mean()) / (s.std() + 1e-9)
    isg = g.pool_row.to_numpy() < 0
    f = z + CFG["POP_MU"] * np.where(isg, 0.0, g.popularity.to_numpy(np.float64))
    order = np.empty(len(g), np.int64)
    pi = np.where(~isg)[0]
    order[isg] = np.where(isg)[0]
    order[~isg] = pi[np.argsort(-f[pi], kind="stable")]
    truth = g.is_truth.to_numpy()[order]
    score = s[order]
    pop = g.popularity.to_numpy(np.float64)[order]
    return truth, score, pop


def main() -> None:
    panel = Panel()
    counts = {
        "n": 0,
        "rank1": 0,
        "outside_top25": 0,
        "wrong_pubchem_promoted": 0,
        "main_list_ahead": 0,
        "main_winner_higher_ranker_score": 0,
        "main_winner_higher_popularity": 0,
        "main_winner_higher_both": 0,
        "truth_not_in_main_list": 0,
    }
    for molecule in panel.mols:
        counts["n"] += 1
        lst, s, p = panel.pc_list(molecule, CFG, truth_in_pool=False)
        promoted = bool(lst) and s is not None and s > CFG["PROMOTE_S"] and p >= CFG["PROMOTE_POP"]
        final = panel.final("dbdrop", molecule, CFG)
        if "TRUTH" not in final:
            counts["outside_top25"] += 1
            continue
        rank = final.index("TRUTH") + 1
        if rank == 1:
            counts["rank1"] += 1
            continue
        if promoted:
            counts["wrong_pubchem_promoted"] += 1
            continue
        counts["main_list_ahead"] += 1
        truth, score, pop = main_order(panel, molecule)
        if truth.size == 0 or not truth.any():
            counts["truth_not_in_main_list"] += 1
            continue
        t = int(np.flatnonzero(truth)[0])
        higher_score = bool(score[0] > score[t])
        higher_pop = bool(pop[0] > pop[t])
        counts["main_winner_higher_ranker_score"] += int(higher_score)
        counts["main_winner_higher_popularity"] += int(higher_pop)
        counts["main_winner_higher_both"] += int(higher_score and higher_pop)
    report = {"rule": "published S>6 pop>=5", "mask": "dbdrop", "counts": counts,
              "note": "counts only; panel proxy, not a public leaderboard score"}
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
