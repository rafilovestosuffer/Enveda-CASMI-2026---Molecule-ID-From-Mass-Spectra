"""Molecule-split model for whether the top PubChem candidate should lead.

Features are scores already on the panel. The threshold is chosen on the train
half only, and it may not lower lib or nospec by more than 0.005 versus the
published promote rule. Three seeds. Not a public leaderboard score.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from scripts.npx_harness import PANEL_DEFAULTS, SLOTS, Panel, rr

OUT = Path(__file__).with_suffix(".json")
SEEDS = (0, 1, 2)
TOL = 0.005
PUBLISHED = {**PANEL_DEFAULTS, "PROMOTE_S": 6.0, "PROMOTE_POP": 5.0, "EARLY_S": 5.0}
GENTLE = {**PANEL_DEFAULTS}


def top_pc(panel: Panel, molecule: str, truth_in_pool: bool):
    g = panel.pc.get(molecule)
    if g is None or g.empty:
        return None
    n = len(g)
    c = PANEL_DEFAULTS
    part = g.partial_score.to_numpy(np.float64)
    pop = (g.log_substances + g.log_pubmed).to_numpy(np.float64)
    short = np.arange(n) if n <= c["PC_N1"] else np.argpartition(-part, c["PC_N1"] - 1)[: c["PC_N1"]]
    k = min(c["PC_POP_UNION"], n)
    if k > 0:
        short = np.union1d(short, np.argpartition(-pop, k - 1)[:k])
    f = g.fpnet_score.to_numpy(np.float64)[short]
    z = (f - f.mean()) / (f.std() + 1e-9)
    patents = g.log_patents.to_numpy(np.float64)[short]
    flags = g.np_flags.to_numpy(np.float64)[short]
    sc = z + c["PC_POP_LAM"] * pop[short]
    excl = g.in_pool.to_numpy()[short]
    truth = g.is_truth.to_numpy()[short]
    if not truth_in_pool:
        excl = excl & ~truth
    ident = g.ident.to_numpy()[short]
    seen = set()
    for i in np.argsort(-sc, kind="stable"):
        if ident[i] in seen or excl[i]:
            seen.add(ident[i])
            continue
        return {
            "is_truth": bool(truth[i]),
            "s": float(sc[i]),
            "pop": float(pop[short][i]),
            "patents": float(patents[i]),
            "np_flag": float(flags[i]),
            "z": float(z[i]),
        }
    return None


def main_head(panel: Panel, molecule: str, mask: str) -> tuple[float, float]:
    g = panel.main[mask].get(molecule)
    if g is None or len(g) == 0:
        return 0.0, 0.0
    lib = float(g.lib_max.iloc[0])
    g = g.drop_duplicates("candidate_key").head(PANEL_DEFAULTS["TOPN"])
    s = g.ranker_score.to_numpy(np.float64)
    z = (s - s.mean()) / (s.std() + 1e-9)
    isg = g.pool_row.to_numpy() < 0
    pop = g.popularity.to_numpy(np.float64)
    f = z + PANEL_DEFAULTS["POP_MU"] * np.where(isg, 0.0, pop)
    pi = np.where(~isg)[0]
    if len(pi) == 0:
        return lib, float(f.max()) if len(f) else 0.0
    return lib, float(f[pi].max())


def promote(base: list, lst: list) -> list:
    if not lst:
        return base
    usual = Panel.merge(base, lst, SLOTS["gentle"])
    return ([lst[0]] + [x for x in usual if x != lst[0]])[:25]


def fit(X: np.ndarray, y: np.ndarray, steps: int = 500, lr: float = 0.3):
    mu = X.mean(0)
    sd = X.std(0) + 1e-9
    Z = (X - mu) / sd
    pos = max(float(y.sum()), 1.0)
    neg = max(float(len(y) - y.sum()), 1.0)
    w = np.where(y > 0, 0.5 * len(y) / pos, 0.5 * len(y) / neg)
    coef = np.zeros(Z.shape[1])
    bias = 0.0
    for _ in range(steps):
        p = 1.0 / (1.0 + np.exp(-np.clip(Z @ coef + bias, -30, 30)))
        grad = (p - y) * w
        coef -= lr * (Z.T @ grad) / len(y)
        bias -= lr * float(grad.mean())
    return mu, sd, coef, bias


def prob(model, X: np.ndarray) -> np.ndarray:
    mu, sd, coef, bias = model
    Z = (X - mu) / sd
    return 1.0 / (1.0 + np.exp(-np.clip(Z @ coef + bias, -30, 30)))


def mrr_of(rows, mols, mask: str, decide) -> float:
    vals = []
    for molecule in mols:
        row = rows[(molecule, mask)]
        lst = decide(row)
        vals.append(rr(lst, "TRUTH"))
    return float(np.mean(vals))


def main() -> None:
    panel = Panel()
    rows = {}
    for molecule in panel.mols:
        for mask, in_pool in (("lib", True), ("nospec", True), ("dbdrop", False)):
            pc = top_pc(panel, molecule, in_pool)
            lib, head = main_head(panel, molecule, mask)
            base = panel.final(mask, molecule, GENTLE)
            published = panel.final(mask, molecule, PUBLISHED)
            feat = None
            if pc is not None:
                feat = np.array([pc["s"], pc["pop"], pc["patents"], pc["np_flag"], lib, head], np.float64)
            rows[(molecule, mask)] = {"feat": feat, "truth": pc["is_truth"] if pc else False,
                                      "base": base, "published": published, "pc_top_truth": pc["is_truth"] if pc else False,
                                      "has_pc": pc is not None}

def decide_published(row):
    return row["published"]

# The model decides whether to put the top PubChem candidate first.
    # only when it fires. When it does not fire, keep the gentle list.
    # Promotion itself still uses the PubChem top, which panel.final(published) already
    # applies only if S and pop pass. That is the wrong action: the model must be able
    # to promote when the published rule does not. Build that list explicitly.
    cache_promote = {}
    for molecule in panel.mols:
        for mask, in_pool in (("lib", True), ("nospec", True), ("dbdrop", False)):
            base = panel.main_list(panel.main[mask].get(molecule), GENTLE) if panel.main[mask].get(molecule) is not None else []
            lst, _, _ = panel.pc_list(molecule, GENTLE, truth_in_pool=in_pool)
            cache_promote[(molecule, mask)] = promote(base, lst) if lst else base

    report_rows = []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        order = rng.permutation(len(panel.mols))
        cut = len(panel.mols) // 2
        train = [panel.mols[i] for i in order[:cut]]
        test = [panel.mols[i] for i in order[cut:]]
        X, y = [], []
        for molecule in train:
            for mask in ("lib", "nospec", "dbdrop"):
                row = rows[(molecule, mask)]
                if row["feat"] is None:
                    continue
                X.append(row["feat"])
                y.append(1.0 if row["truth"] else 0.0)
        X = np.vstack(X)
        y = np.array(y)
        model = fit(X, y)

        def score(mols, t):
            out = {}
            for mask in ("lib", "nospec", "dbdrop"):
                vals = []
                for molecule in mols:
                    row = rows[(molecule, mask)]
                    use = row["feat"] is not None and float(prob(model, row["feat"][None, :])[0]) >= t
                    lst = cache_promote[(molecule, mask)] if use else row["base"]
                    vals.append(rr(lst, "TRUTH"))
                out[mask] = float(np.mean(vals))
            return out

        floor = {mask: mrr_of(rows, train, mask, decide_published) - TOL for mask in ("lib", "nospec")}
        best_t, best = None, None
        for t in np.linspace(0.2, 0.9, 15):
            tr = score(train, float(t))
            if tr["lib"] < floor["lib"] or tr["nospec"] < floor["nospec"]:
                continue
            if best is None or tr["dbdrop"] > best["dbdrop"]:
                best_t, best = float(t), tr
        if best_t is None:
            best_t = 1.1
        test_m = score(test, best_t)
        pub = {mask: mrr_of(rows, test, mask, decide_published) for mask in ("lib", "nospec", "dbdrop")}
        report_rows.append({
            "seed": seed,
            "n_train_rows": int(len(y)),
            "n_pos": int(y.sum()),
            "threshold": None if best_t > 1 else round(best_t, 3),
            "test_model": {k: round(v, 4) for k, v in test_m.items()},
            "test_published": {k: round(v, 4) for k, v in pub.items()},
        })

    def col(name, mask):
        return [r[name][mask] for r in report_rows]

    summary = {}
    for name in ("test_model", "test_published"):
        summary[name] = {
            mask: {"mean": round(float(np.mean(col(name, mask))), 4),
                   "std": round(float(np.std(col(name, mask), ddof=1)), 4)}
            for mask in ("lib", "nospec", "dbdrop")
        }
    report = {
        "split_unit": "molecule",
        "features": ["pc_s", "pc_pop", "pc_patents", "np_flag", "lib_max", "main_head"],
        "note": "Train-half threshold. Guard is lib and nospec within 0.005 of the published rule on the train half. Not a public leaderboard score.",
        "rows": report_rows,
        "summary": summary,
    }
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({"rows": report_rows, "summary": summary}, indent=1))


if __name__ == "__main__":
    main()
