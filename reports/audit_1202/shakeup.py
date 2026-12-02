"""Enveda CASMI 2026 private shake-up model (read-only analysis, 2 Dec 2026 board).

Model (all scores are RELATIVE to the true private score of the 0.514 block file B514, which is 0 by definition;
common shifts that move every pipeline together do not change ranks and are not modelled):

* Public N = 127, private N = 273, display truncated to 3 decimals (memory enveda-harness-leak.md: N_public = 127
  under truncation; 267 under rounding is the alternative). True public = shown + U(0, 0.001).
* Two lists A, B that differ per molecule with per-molecule RR-difference SD s give
  public(A-B) = delta + N(0, s^2/127) and private(A-B) = delta + N(0, s^2/273), independent (disjoint molecules).
* Public blocks (score levels holding many byte-identical copies of one public notebook) are one file each:
  every copy gets the same private score; ties break by submission time (earlier wins; memory enveda-block-tie.md).
  Block files sit in a lineage tree; each edge has its own s and an EB-shrunk true delta
  (prior N(0, tau_b^2); kappa = tau_b^2 / (tau_b^2 + s^2/127)).
* Teams at public >= 0.518 are 'independent' pipelines: private = Z_parent + mu_i + eta_i. mu_i's prior G is
  fitted by NPMLE (empirical Bayes) on all teams with >= 50 submissions and public >= 0.505 (grid >= -0.012), after removing a
  selection inflation that grows
  with SubmissionCount (best of K_eff variants, sigma_v = 0.003 public SD of near-identical variants,
  D-2026-11-29-06); only rho_v = tau_v^2/sigma_v^2 of the selection gain is real.
  Per-molecule disagreement grows with the TRUE gap mu: q = q0 + k_q*|mu| of molecules change rank 1, s^2 = 0.8 q
  (heteroscedastic in mu, not in the observed gap, so a large observed gap cannot be 'explained' by its own noise).
* Non-copy teams at 0.495-0.517 are variants of the nearest block at or below their score (s_near).
* A fraction p2 of copy teams also selected their parent block's file: final = max of the two.
* Our candidates:
    P153B = B516 (exp375) byte-equal, submitted after every current copy -> behind all B516 ties.
    c153  = B516 + g2m inserted before shortlist + ICE/GL (G_pre on exp375 base)
    c146  = B514 + g2m before ICE/GL (G_pre on B514 base; public reading c146 - block in (-0.003, -0.001))
    c144  = B514 + g2m after fusion at rank 3 (G_post)
    c113  = own 0.507 line without tier datasets (parent B514, own lineage s, prior tau_c113)
  The g2m effects come from a per-molecule simulation (truth-rank mix from wf1/decomp.out: R1 0.465, R2 0.07,
  ranks 3-25 0.062 ~ 1/r, absent 0.403; g2m pick alone hit 1 public molecule = G1TMF 0.007), with an ABC step
  that keeps only parameter draws reproducing c146's public reading.
* Medal ranks (Kaggle, community-documented, UNVERIFIED for this competition): gold = 10 + floor(N/500),
  silver = floor(0.05 N), bronze = floor(0.10 N).

Run: python shakeup.py  -> prints tables, writes shakeup_results.json next to this file.
"""
from __future__ import annotations

import glob
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LB = sorted(glob.glob(str(HERE / "lb" / "*publicleaderboard*.csv")))[-1]
NPUB, NPRIV = 127, 273

BASE = dict(
    copy_frac=0.7,          # share of a block level's teams holding the byte-identical block file
    tau_b=0.002,            # prior SD of a block-edge true delta (public lineage steps)
    s_scale=1.0,            # multiplier on block-edge s
    q0=0.003,               # share of rank-1 changes of a list whose true gap is 0 (near-identical: s ~ 0.05)
    k_q=2.0,                # extra rank-1 changes per unit of public gap (wins:losses 3:1)
    serious_subs=50,        # EB fit population: teams with at least this many submissions
    fit_min=0.505,          # ... and public >= this (the modern public stack)
    grid_min=-0.012,        # lowest true gap over B514 of a team in the fit population
    sigma_v=0.003,          # public SD of near-identical variants (D-2026-11-29-06)
    rho_v=0.11,             # share of selection gain that is real (tau_v 0.001 / sigma_v 0.003)
    s_near=0.05, tau_v=0.0015,
    p2=0.5,                 # copy teams whose second final pick is the parent block file
    top_parent="B514",
    tau_c113=0.006, s_c113=0.10,
    hit_shape=1.5,          # Gamma(shape, rate 127) posterior of the g2m hit rate (1 public hit; 1.0 = MLE mean)
    n_total=6560, drift=False,
    nsim=20000, seed=7,
)
# block tree: name -> (shown public, parent, s of the edge)
BLOCKS = {
    "B514": (0.514, None, 0.0),
    "B515": (0.515, "B514", 0.06),
    "B516": (0.516, "B515", 0.08),
    "B517": (0.517, "B516", 0.07),
    "B512": (0.512, "B514", 0.08),
    "B511": (0.511, "B514", 0.07),
    "B509": (0.509, "B511", 0.08),
}
ORDER = ["B514", "B515", "B516", "B517", "B511", "B512", "B509"]  # parents before children


def medal_ranks(n):
    return {"gold": 10 + n // 500, "silver": int(0.05 * n), "bronze": int(0.10 * n)}


def emax(k):
    """E[max of k iid N(0,1)] (Blom approximation)."""
    k = np.maximum(np.asarray(k, float), 1.0)
    from statistics import NormalDist
    nd = NormalDist()
    return np.array([0.0 if kk <= 1 else nd.inv_cdf((kk - 0.375) / (kk + 0.25)) for kk in np.atleast_1d(k)])


# ---------------------------------------------------------------- g2m per-molecule model
RANKS = np.arange(1, 26)
P_TAIL = 0.062 * (1 / RANKS[2:]) / (1 / RANKS[2:]).sum()
P_RANK = np.concatenate([[0.465, 0.07], P_TAIL])           # ranks 1..25
P_ABSENT = 1 - P_RANK.sum()


def draw_base(rng, n, m):
    """truth rank per molecule (0 = absent), shape (n, m)."""
    probs = np.concatenate([[P_ABSENT], P_RANK])
    return rng.choice(26, size=(n, m), p=probs)


def apply_insert(base, hit, pos):
    """RR after inserting the g2m candidate at position pos (1-based) per molecule."""
    rr_old = np.where(base > 0, 1.0 / np.maximum(base, 1), 0.0)
    new_rank = np.where(base >= pos, base + 1, base)
    new_rank = np.where((base > 0) & (new_rank > 25), 0, new_rank)
    rr_new = np.where(new_rank > 0, 1.0 / np.maximum(new_rank, 1), 0.0)
    rr_new = np.where(hit, 1.0 / pos, rr_new)
    return rr_new - rr_old


def pre_positions(rng, shape, p_prom, p_two, hit, lift=3.0, p_down=0.33):
    pp = np.where(hit, np.minimum(1.0, lift * p_prom[:, None]), p_prom[:, None])
    u = rng.random(shape)
    pos = np.full(shape, 3)
    pos = np.where(u < pp, 1, pos)
    pos = np.where((u >= pp) & (u < pp + p_two[:, None]), 2, pos)
    low = (u >= pp + p_two[:, None]) & (u < pp + p_two[:, None] + p_down)
    pos = np.where(low, rng.integers(4, 11, size=shape), pos)
    return pos


def g2m_draws(rng, n_want, hit_shape=1.5):
    """ABC on c146's public reading; returns private G (score units) for c144/c146/c153 + public deltas."""
    out = {k: [] for k in ["G144", "G146", "G153", "pub144", "pub153"]}
    got = 0
    while got < n_want:
        n = 20000
        p_prom = rng.beta(0.5, 24.5, n)        # 0 rank-1 changes in 24 smoke molecules (c146 + c153 commits)
        p_two = rng.beta(0.5, 24.5, n)
        p_hit = rng.gamma(hit_shape, 1 / NPUB, n)    # g2m pick alone hit 1 of 127 public molecules (G1TMF 0.007)
        # public: exactly one hit among absent-truth molecules
        base = draw_base(rng, n, NPUB)
        hit = np.zeros_like(base, bool)
        for i in range(n):
            ab = np.flatnonzero(base[i] == 0)
            if ab.size:
                hit[i, rng.choice(ab)] = True
        pos146 = pre_positions(rng, base.shape, p_prom, p_two, hit)
        pos153 = pre_positions(rng, base.shape, p_prom, p_two, hit)
        d146 = apply_insert(base, hit, pos146).sum(1) / NPUB
        d153 = apply_insert(base, hit, pos153).sum(1) / NPUB
        d144 = apply_insert(base, hit, np.full(base.shape, 3)).sum(1) / NPUB
        ok = (d146 > -0.003) & (d146 < -0.001)
        if not ok.any():
            continue
        idx = np.flatnonzero(ok)
        k = idx.size
        # private stage
        pb = draw_base(rng, k, NPRIV)
        ph = (pb == 0) & (rng.random((k, NPRIV)) < (p_hit[idx] / P_ABSENT)[:, None])
        q146 = pre_positions(rng, pb.shape, p_prom[idx], p_two[idx], ph)
        q153 = pre_positions(rng, pb.shape, p_prom[idx], p_two[idx], ph)
        out["G146"].append(apply_insert(pb, ph, q146).sum(1) / NPRIV)
        out["G153"].append(apply_insert(pb, ph, q153).sum(1) / NPRIV)
        out["G144"].append(apply_insert(pb, ph, np.full(pb.shape, 3)).sum(1) / NPRIV)
        out["pub144"].append(d144[idx])
        out["pub153"].append(d153[idx])
        got += k
    return {kk: np.concatenate(v)[:n_want] for kk, v in out.items()}


# ---------------------------------------------------------------- field
def load_field():
    d = pd.read_csv(LB)
    d["Score"] = d["Score"].astype(float)
    ours = d["TeamMemberUserNames"].fillna("").str.contains("rafiurrahman01")
    return d[~ours].reset_index(drop=True), d[ours]


def se_of(mu, P, n):
    """public (n=127) or private (n=273) SD of a list's gap over its parent, as a function of the TRUE gap mu."""
    return np.sqrt(0.8 * (P["q0"] + P["k_q"] * np.abs(mu)) / n)


def npmle(x, se_grid, grid, iters=400):
    """NPMLE of the prior on `grid`; noise SD depends on the true value (se_grid[j] for grid[j])."""
    w = np.full(grid.size, 1 / grid.size)
    L = np.exp(-0.5 * ((x[:, None] - grid[None]) / se_grid[None]) ** 2) / se_grid[None]
    for _ in range(iters):
        p = L * w
        p /= p.sum(1, keepdims=True)
        w = p.mean(0)
    return w, L


def build(P, rng):
    field, ours = load_field()
    sc = field["Score"].to_numpy()
    subs = field["SubmissionCount"].to_numpy()
    keep = sc >= 0.495
    n_below = int((~keep).sum())
    f = field[keep].reset_index(drop=True)
    sc, subs = sc[keep], subs[keep]
    n = sc.size
    kind = np.array(["var"] * n, dtype=object)
    parent = np.array(["B509"] * n, dtype=object)
    level = {round(v[0], 3): k for k, v in BLOCKS.items()}
    for b, (lv, _, _) in BLOCKS.items():
        idx = np.flatnonzero(np.isclose(sc, lv))
        order = idx[np.argsort(subs[idx], kind="stable")]      # copiers submit least
        ncopy = int(round(P["copy_frac"] * idx.size))
        kind[order[:ncopy]] = "copy"
        parent[idx] = b
    top = sc >= 0.518
    kind[top] = "top"
    parent[top] = P["top_parent"]
    # variants: parent = nearest block at or below
    lv_sorted = sorted(level)
    for i in np.flatnonzero(kind == "var"):
        below = [l for l in lv_sorted if l <= sc[i] + 1e-9]
        parent[i] = level[below[-1]] if below else "B509"
    # selection inflation relative to a block author (K_eff 4)
    k_eff = np.clip(subs / 4.0, 1, 60)
    infl = P["sigma_v"] * (emax(k_eff) - emax(np.array([4.0]))[0])
    # EB prior (NPMLE) for the gap over B514, fitted on all 'serious' teams (SubmissionCount >= 50, public >= 0.45):
    # 1,170 teams of which only ~104 are >= 0.518, so the fit knows how rare large true gaps are. A truncated fit on
    # the >= 0.518 group alone is not identified at this noise level (it puts all mass on the grid floor).
    from statistics import NormalDist
    nd = NormalDist()
    allf, _ = load_field()
    a_sc = allf["Score"].to_numpy(); a_sub = allf["SubmissionCount"].to_numpy()
    m = (a_sub >= P["serious_subs"]) & (a_sc >= P["fit_min"])
    a_inf = P["sigma_v"] * (emax(np.clip(a_sub[m] / 4.0, 1, 60)) - emax(np.array([4.0]))[0])
    a_gap = a_sc[m] + 0.0005 - 0.5145 - (1 - P["rho_v"]) * a_inf
    grid = np.arange(P["grid_min"], 0.09, 0.0005)
    se_g = np.sqrt(se_of(grid, P, NPUB) ** 2 + 2 * (0.001 ** 2) / 12)   # + display truncation of both scores
    w, _ = npmle(a_gap, se_g, grid, iters=1500)
    ti = np.flatnonzero(kind == "top")
    adj = (1 - P["rho_v"]) * infl[ti]
    gap_t = sc[ti] + 0.0005 - 0.5145 - adj
    z = (gap_t[:, None] - grid[None]) / se_g[None]
    post = np.exp(-0.5 * z ** 2) / se_g[None] * w[None]
    post /= post.sum(1, keepdims=True)
    cdf = np.cumsum(post, 1)
    s_priv_t = se_of(grid, P, NPRIV)          # indexed by sampled grid point
    sel_real_t = P["rho_v"] * infl[ti]
    return dict(f=f, sc=sc, subs=subs, kind=kind, parent=parent, n_below=n_below, ti=ti, grid=grid,
                cdf=cdf, s_priv_t=s_priv_t, sel_real_t=sel_real_t, gap_t=gap_t, prior_w=w,
                post_mean_t=(post * grid[None]).sum(1) + sel_real_t, infl=infl)


def simulate(P, verbose=False):
    rng = np.random.default_rng(P["seed"])
    F = build(P, rng)
    S = P["nsim"]
    sc, kind, parent, ti = F["sc"], F["kind"], F["parent"], F["ti"]
    n = sc.size
    # block private scores
    Z = {}
    for b in ORDER:
        lv, par, s = BLOCKS[b]
        if par is None:
            Z[b] = np.zeros(S)
            continue
        s = s * P["s_scale"]
        r = (lv + rng.uniform(0, 0.001, S)) - (BLOCKS[par][0] + rng.uniform(0, 0.001, S))
        sp2 = s * s / NPUB
        kap = P["tau_b"] ** 2 / (P["tau_b"] ** 2 + sp2)
        mu = kap * r + rng.normal(0, np.sqrt(kap * sp2), S)
        Z[b] = Z[par] + mu + rng.normal(0, s / math.sqrt(NPRIV), S)
    if P["drift"]:
        r = 0.003 + rng.uniform(0, 0.001, S) - rng.uniform(0, 0.001, S)
        s = 0.07 * P["s_scale"]; sp2 = s * s / NPUB
        kap = P["tau_b"] ** 2 / (P["tau_b"] ** 2 + sp2)
        Z["BNEW"] = Z["B517"] + kap * r + rng.normal(0, math.sqrt(kap * sp2), S) + rng.normal(0, s / math.sqrt(NPRIV), S)
    # field matrix (S, n) built in chunks
    g = g2m_draws(rng, S, P["hit_shape"])
    # c113
    r113 = (0.507 + rng.uniform(0, 0.001, S)) - (0.514 + rng.uniform(0, 0.001, S))
    sp2 = P["s_c113"] ** 2 / NPUB
    kap = P["tau_c113"] ** 2 / (P["tau_c113"] ** 2 + sp2)
    Z113 = kap * r113 + rng.normal(0, math.sqrt(kap * sp2), S) + rng.normal(0, P["s_c113"] / math.sqrt(NPRIV), S)
    cand = {
        "c153": Z["B516"] + g["G153"],
        "P153B": Z["B516"].copy(),
        "c146": Z["B514"] + g["G146"],
        "c144": Z["B514"] + g["G144"],
        "c113": Z113,
    }
    second = rng.random(n) < P["p2"]
    mig = np.zeros(n, bool)
    n_total = P["n_total"]
    if P["drift"]:
        mig = (kind == "copy") & np.isin(parent, ["B514", "B515", "B516", "B517"]) & (rng.random(n) < 0.35)
    ranks = medal_ranks(n_total)
    names = list(cand)
    pairs = list(itertools.combinations(names, 2))
    res_rank = {k: np.zeros(S, int) for k in names + [f"{a}+{b}" for a, b in pairs]}
    lines = {m: np.zeros(S) for m in ranks}
    line_is_block = {m: np.zeros(S, bool) for m in ranks}
    gold_keep = np.zeros(S)
    pub_gold = np.argsort(-sc, kind="stable")[: ranks["gold"]]
    chunk = 1000
    for c0 in range(0, S, chunk):
        sl = slice(c0, min(S, c0 + chunk))
        m_ = sl.stop - sl.start
        Zf = np.empty((m_, n))
        for b in BLOCKS:
            idx = np.flatnonzero((parent == b) & (kind == "copy"))
            zb = Z[b][sl][:, None]
            par = BLOCKS[b][1]
            if par is not None:
                zp = Z[par][sl][:, None]
                Zf[:, idx] = np.where(second[idx][None], np.maximum(zb, zp), zb)
            else:
                Zf[:, idx] = zb
            vidx = np.flatnonzero((parent == b) & (kind == "var"))
            if vidx.size:
                r = (sc[vidx] + rng.uniform(0, 0.001, (m_, vidx.size))) - (BLOCKS[b][0] + rng.uniform(0, 0.001, (m_, 1)))
                sp2 = P["s_near"] ** 2 / NPUB
                kap = P["tau_v"] ** 2 / (P["tau_v"] ** 2 + sp2)
                Zf[:, vidx] = zb + kap * r + rng.normal(0, math.sqrt(kap * sp2), (m_, vidx.size)) \
                    + rng.normal(0, P["s_near"] / math.sqrt(NPRIV), (m_, vidx.size))
        # top teams: sample mu from posterior grid
        u = rng.random((m_, ti.size))
        gi = np.array([np.searchsorted(F["cdf"][j], u[:, jj]) for jj, j in enumerate(range(ti.size))]).T
        gi = np.clip(gi, 0, F["grid"].size - 1)
        mu = F["grid"][gi] + F["sel_real_t"][None]
        Zf[:, ti] = Z[P["top_parent"]][sl][:, None] + mu + rng.normal(0, 1, (m_, ti.size)) * F["s_priv_t"][gi]
        if P["drift"] and mig.any():
            mi = np.flatnonzero(mig)
            zn = Z["BNEW"][sl][:, None]
            Zf[:, mi] = np.where(second[mi][None], np.maximum(Zf[:, mi], zn), zn)
        srt = -np.sort(-Zf, 1)
        for mname, rk in ranks.items():
            lines[mname][sl] = srt[:, rk - 1] if rk - 1 < n else -1
            line_is_block[mname][sl] = (srt[:, rk - 1] == srt[:, rk - 2]) & (srt[:, rk - 1] == srt[:, min(n - 1, rk)])
        # how many of today's public gold teams stay in private gold
        thr = srt[:, ranks["gold"] - 1][:, None]
        gold_keep[sl] = (Zf[:, pub_gold] >= thr).sum(1)
        # candidate ranks (we join the board as one extra team)
        for k in names:
            v = cand[k][sl][:, None]
            if k == "P153B":
                res_rank[k][sl] = (Zf >= v).sum(1) + 1   # ties with B516 copies lose (later submission)
            else:
                res_rank[k][sl] = (Zf > v).sum(1) + 1
        for a, b in pairs:
            va, vb = cand[a][sl], cand[b][sl]
            ra, rb = res_rank[a][sl], res_rank[b][sl]
            res_rank[f"{a}+{b}"][sl] = np.minimum(ra, rb)
    out = {"medal_ranks": ranks, "n_field_sim": int(n), "n_below_0495": F["n_below"]}
    pm = {}
    for k, r in res_rank.items():
        pm[k] = {m: float((r <= rk).mean()) for m, rk in ranks.items()}
        pm[k]["median_rank"] = float(np.median(r))
    out["P"] = pm
    out["lines_rel_B514"] = {m: [float(np.quantile(v, q)) for q in (0.1, 0.5, 0.9)] for m, v in lines.items()}
    out["line_in_tie_block"] = {m: float(v.mean()) for m, v in line_is_block.items()}
    out["blocks_rel"] = {b: [float(np.quantile(Z[b], q)) for q in (0.1, 0.5, 0.9)] for b in Z}
    out["g2m"] = {k: {"mean": float(g[k].mean()), "sd": float(g[k].std()), "P>0": float((g[k] > 0).mean())}
                  for k in ["G144", "G146", "G153"]}
    out["g2m_pub153_quant"] = [float(np.quantile(g["pub153"], q)) for q in (0.1, 0.5, 0.9)]
    out["c113_rel"] = [float(np.quantile(Z113, q)) for q in (0.1, 0.5, 0.9)]
    out["gold_keep_mean"] = float(gold_keep.mean())
    # regression of top teams: posterior private relative minus public relative
    pubrel = sc[ti] + 0.0005 - 0.5145
    reg = F["post_mean_t"] - pubrel
    order = np.argsort(-sc[ti], kind="stable")
    out["regression"] = {
        "public_rank_1_23": float(reg[order[:23]].mean()),
        "public_rank_24_100": float(reg[order[23:100]].mean()),
        "public_rank_101_plus_top": float(reg[order[100:]].mean()),
        "leader_post_mean_rel": float(F["post_mean_t"][order[0]]),
        "leader_pub_rel": float(pubrel[order[0]]),
        "infl_rank_1_23_public": float(F["infl"][ti][order[:23]].mean()),
    }
    # conditional on tomorrow's c153 - P153B public reading
    cond = {}
    for lo, hi, lab in [(-1, -0.008, "<=-0.008"), (-0.008, 0.0, "(-0.008,0)"), (0.0, 0.008, "[0,0.008)"), (0.008, 1, ">=0.008")]:
        mk = (g["pub153"] > lo) & (g["pub153"] <= hi) if lab != "[0,0.008)" else (g["pub153"] >= lo) & (g["pub153"] < hi)
        if mk.sum() > 200:
            cond[lab] = {"share": float(mk.mean()),
                         "P_bronze_c153": float((res_rank["c153"][mk] <= ranks["bronze"]).mean()),
                         "P_bronze_c153+c146": float((res_rank["c153+c146"][mk] <= ranks["bronze"]).mean())}
    out["cond_on_c153_reading"] = cond
    return out


SCEN = {
    "base": {},
    "copy0.4": {"copy_frac": 0.4},
    "copy0.9": {"copy_frac": 0.9},
    "tau_b0.001": {"tau_b": 0.001},
    "tau_b0.004": {"tau_b": 0.004},
    "s_x0.6": {"s_scale": 0.6},
    "s_x1.5": {"s_scale": 1.5},
    "q0_0.01": {"q0": 0.01},
    "q0_0.001": {"q0": 0.001},
    "serious30": {"serious_subs": 30},
    "serious100": {"serious_subs": 100},
    "fit0.50_grid-0.02": {"fit_min": 0.50, "grid_min": -0.02},
    "k_q1": {"k_q": 1.0},
    "k_q4": {"k_q": 4.0},
    "p2_0": {"p2": 0.0},
    "p2_0.9": {"p2": 0.9},
    "hit_shape1.0": {"hit_shape": 1.0},
    "c113_tau0.003": {"tau_c113": 0.003},
    "c113_tau0.010": {"tau_c113": 0.010},
    "top_parent_B516": {"top_parent": "B516"},
    "gold22": {"n_total": 6000},   # 10 + 6000//500 = 22 (medal counts all shrink: sensitivity only)
    "drift_14dec": {"drift": True, "n_total": 7000},
}

if __name__ == "__main__":
    import sys
    nsim = int(sys.argv[1]) if len(sys.argv) > 1 else BASE["nsim"]
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else list(SCEN)
    allres = {"lb_file": LB}
    for name in only:
        over = SCEN[name]
        P = dict(BASE, **over, nsim=nsim)
        r = simulate(P)
        allres[name] = r
        print(f"\n=== {name} {over}  ranks {r['medal_ranks']}")
        print("lines rel B514 (q10/50/90):", {k: [round(x, 4) for x in v] for k, v in r["lines_rel_B514"].items()},
              "line in tie:", {k: round(v, 2) for k, v in r["line_in_tie_block"].items()})
        for k, v in sorted(r["P"].items(), key=lambda kv: -kv[1]["bronze"]):
            print(f"  {k:14s} gold {v['gold']:.3f} silver {v['silver']:.3f} bronze+ {v['bronze']:.3f} median rank {v['median_rank']:.0f}")
        if name == "base":
            print("blocks:", {k: [round(x, 4) for x in v] for k, v in r["blocks_rel"].items()})
            print("g2m:", r["g2m"], "c113:", r["c113_rel"])
            print("regression:", r["regression"], "public-gold teams staying gold:", r["gold_keep_mean"])
            print("cond on c153 reading:", r["cond_on_c153_reading"])
    (HERE / f"shakeup_results_{nsim}.json").write_text(json.dumps(allres, indent=1))
    keyp = ["c153+c113", "c146+c113", "c144+c113", "P153B+c144", "P153B+c113", "c153+c144", "c153+c146"]
    print("\nSUMMARY P(bronze or better) / P(silver or better)")
    print("scenario".ljust(20) + "".join(k.ljust(14) for k in keyp) + "best pair (bronze+)")
    for name in only:
        Pm = allres[name]["P"]
        pairs = {k: v for k, v in Pm.items() if "+" in k}
        best = max(pairs, key=lambda k: pairs[k]["bronze"])
        print(name.ljust(20) + "".join(f"{Pm[k]['bronze']:.2f}/{Pm[k]['silver']:.2f}".ljust(14) for k in keyp)
              + f"{best} {pairs[best]['bronze']:.3f}")
