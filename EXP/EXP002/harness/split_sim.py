"""How much does a public-board delta tell about the private board, for changes like ours? (aggregates only)

Uses the per-instance reciprocal ranks of c027_stack_study (STACK_RR_OUT) on the five panels. A synthetic hidden test of
N molecules is drawn by class (class mix w: class 1 = NPX lib + fold0_np lib instances, class 2 in pool = fold0_np nospec,
class 2 PubChem-only = NPX dbdrop + fold0_np dbdrop), split into a public share p and the private rest, and the paired
delta of a variant pair is computed on each part. Reported per pair and mix: the full-test delta, SD of the public delta,
P(public delta <= 0) when the full-test delta is > 0, P(public and private deltas have the same sign), and the expected
private shortfall when the best of K near-identical variants is picked by public score (winner's curse).
The panels are proxies (exposed models, documented NPs), so these are orders of magnitude, not forecasts.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

CLASS_OF = {"enveda-exp002-npx-lib-full": "c1", "enveda-exp002-val-fold0np-lib-e1": "c1",
            "enveda-exp002-val-fold0np-nospec-fs-e1": "c2pool",
            "enveda-exp002-npx-dbdrop-full": "c2abs", "enveda-exp002-val-fold0np-dbdrop-e1": "c2abs"}
PAIRS = [("c026r", "c012r"), ("c027r", "c026r"), ("e1all_lock", "c027r"), ("e1gap", "c027r")]
MIXES = {"lib-heavy 0.5/0.3/0.2": (0.5, 0.3, 0.2), "even 1/3": (1 / 3, 1 / 3, 1 / 3), "absent-heavy 0.25/0.35/0.4": (0.25, 0.35, 0.4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rr", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--public", type=float, default=1 / 3)
    ap.add_argument("--sims", type=int, default=20000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    d = json.loads(Path(a.rr).read_text())
    idx, start = {}, 0
    for panel, n in d["panels"]:
        idx.setdefault(CLASS_OF[panel], []).extend(range(start, start + n))
        start += n
    rr = {k: np.asarray(v) for k, v in d["rr"].items()}
    rng = np.random.default_rng(0)
    out = dict(n=a.n, public=a.public, sims=a.sims, pairs={})
    npub = int(round(a.n * a.public))
    for x, y in PAIRS:
        if x not in rr or y not in rr:
            continue
        diff = rr[x] - rr[y]
        res = {}
        for mname, w in MIXES.items():
            cls = rng.choice(3, size=(a.sims, a.n), p=np.asarray(w) / sum(w))
            pools = [np.asarray(idx["c1"]), np.asarray(idx["c2pool"]), np.asarray(idx["c2abs"])]
            pick = np.empty((a.sims, a.n), np.int64)
            for c, pool in enumerate(pools):
                m = cls == c
                pick[m] = pool[rng.integers(0, len(pool), m.sum())]
            dd = diff[pick]
            pub, prv = dd[:, :npub].mean(1), dd[:, npub:].mean(1)
            full = dd.mean(1)
            res[mname] = dict(full_delta=round(float(full.mean()), 4), public_sd=round(float(pub.std()), 4),
                              private_sd=round(float(prv.std()), 4),
                              p_public_le0=round(float((pub <= 0).mean()), 3),
                              p_same_sign=round(float((np.sign(pub) == np.sign(prv)).mean()), 3),
                              changed_molecules_mean=round(float((dd != 0).sum(1).mean()), 1))
        out["pairs"][f"{x} vs {y}"] = res
    # winner's curse: K variants with zero true effect (changed-molecule deltas of e1all_lock-vs-c027 size, random sign);
    # pick the best public one and read its private delta
    base = rr["e1all_lock"] - rr["c027r"] if "e1all_lock" in rr else None
    if base is not None:
        noise = base[base != 0]
        k_res = {}
        for K in (2, 5, 10, 20):
            sims = 5000
            changed = max(1, int(round(len(noise) / len(base) * a.n)))
            draws = rng.choice(noise, size=(sims, K, changed)) * rng.choice([-1.0, 1.0], size=(sims, K, changed))
            pubmask = rng.random((sims, K, changed)) < a.public
            pub = (draws * pubmask).sum(2) / npub
            prv = (draws * ~pubmask).sum(2) / (a.n - npub)
            best = pub.argmax(1)
            k_res[K] = dict(best_public_gain=round(float(pub[np.arange(sims), best].mean()), 4),
                            its_private_gain=round(float(prv[np.arange(sims), best].mean()), 4))
        out["winners_curse_null_changes_like_e1all_lock"] = k_res
    dest = Path(a.out) if a.out else Path(a.rr).with_name("split_sim.json")
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
