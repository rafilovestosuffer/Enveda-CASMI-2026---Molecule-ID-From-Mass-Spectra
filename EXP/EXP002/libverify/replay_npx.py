"""expA221 secondary reading: apply LVR to the archived NPX final lists (reports/val/fiora/lists.pkl, child-020 lineage).

N_lib = library visible (class-1-like): measures harm (true answers rejected). N_dbdrop = structure removed from the main
pools, truth still a public-spectra structure: measures whether rejecting mismatching public decoys lifts the truth.
S(T, c) comes from calibrate.py's rows (np-example queries vs same-formula train references, own spectra excluded).
Candidates whose formula differs from the truth's have no S here and are never rejected (conservative).
usage: python replay_npx.py <calib_rows.parquet> <lists.pkl> <out.json>
"""
import sys, json, pickle
import numpy as np, pandas as pd
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')

rows = pd.read_parquet(sys.argv[1])
lists = pickle.loads(open(sys.argv[2], 'rb').read())
S = {(t, c): s for t, c, s in zip(rows['T'], rows.cand, rows.S)}
_k = {}
def std_ik14(smi):
    if smi not in _k:
        m = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
        _k[smi] = Chem.MolToInchiKey(m)[:14] if m is not None else None
    return _k[smi]
def rr(order, truth):
    t = np.asarray(truth)[order]
    h = np.nonzero(t)[0]
    return 1.0 / (h[0] + 1) if len(h) else 0.0
B, SEED = 10000, 221
def ci95(d):
    rng = np.random.default_rng(SEED); n = len(d)
    m = d[rng.integers(0, n, (B, n))].mean(1)
    return [round(float(np.quantile(m, .025)), 4), round(float(np.quantile(m, .975)), 4)]
out = {}
for panel in ('N_lib', 'N_dbdrop'):
    xs = [x for x in lists[panel] if x]
    res = {}
    for T in (0.1, 0.15, 0.2, 0.25, 0.3):
        b, a, rej_truth, n_rej, n_cand_s, r1_moved = [], [], 0, 0, 0, 0
        for x in xs:
            truth = np.asarray(x['truth']).astype(bool)
            n = len(x['keys'])
            if not truth.any():
                b.append(0.0); a.append(0.0); continue
            tstd = std_ik14(x['smiles'][int(np.nonzero(truth)[0][0])])
            rej = []
            for i, smi in enumerate(x['smiles']):
                s = S.get((tstd, std_ik14(smi)), -1.0)
                if s >= 0: n_cand_s += 1
                rej.append(0 <= s < T)
            rej = np.asarray(rej)
            order = np.r_[np.nonzero(~rej)[0], np.nonzero(rej)[0]]
            rej_truth += int((rej & truth).any()); n_rej += int(rej.sum())
            r1_moved += int(order[0] != 0)
            b.append(rr(np.arange(n), truth)); a.append(rr(order, truth))
        b, a = np.asarray(b), np.asarray(a); d = a - b
        res[str(T)] = dict(n=len(d), base=round(float(b.mean()), 4), lvr=round(float(a.mean()), 4), d=round(float(d.mean()), 4),
                           ci95=ci95(d), wins=int((d > 0).sum()), losses=int((d < 0).sum()),
                           top1_gained=int(((a == 1) & (b < 1)).sum()), top1_lost=int(((b == 1) & (a < 1)).sum()),
                           truth_rejected_lists=rej_truth, candidates_rejected=n_rej, candidates_with_S=n_cand_s,
                           rank1_changed=r1_moved)
    out[panel] = res
json.dump(out, open(sys.argv[3], 'w'), indent=1)
for p, r in out.items():
    for T, v in r.items():
        print(p, T, {k: v[k] for k in ('base', 'lvr', 'd', 'ci95', 'top1_gained', 'top1_lost', 'truth_rejected_lists', 'candidates_rejected', 'rank1_changed')})
