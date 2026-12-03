"""Stream A: analog channel on the 400 visible (dummy) test molecules from the child-155 / P154B commit runs.

Truth = tmp/dummy_truth.parquet (truth_key = InChIKey14). Analog keys = plain RDKit InChIKey14 (analog_core.ik14).
Pipeline list = the commit's submission.csv (commit runs: only the 12 smoke molecules get the full pipeline).
"""
import json
import sys

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")
TE = rdMolStandardize.TautomerEnumerator()
MAIN = r"C:/Users/Rafi/Desktop/ENVEDA-CASMI"
WT = MAIN + "/.claude/worktrees/deep-research-scoring-analysis-cffa37"
OUT = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
tag = sys.argv[1] if len(sys.argv) > 1 else "c155"
truth = pd.read_parquet(MAIN + "/tmp/dummy_truth.parquet").truth_key.to_dict()
A = json.load(open(f"{WT}/reports/val/{tag}/analog_cands.json", encoding="utf-8"))
sub = pd.read_csv(f"{WT}/reports/val/{tag}/submission.csv", dtype=str, keep_default_na=False)
_c = {}


def key(s, taut=True):
    if (s, taut) in _c:
        return _c[(s, taut)]
    m = Chem.MolFromSmiles(s)
    k = None
    if m is not None:
        try:
            k = Chem.MolToInchiKey(TE.Canonicalize(m) if taut else m)[:14]
        except Exception:
            k = None
    _c[(s, taut)] = k
    return k


rows = []
for mid, smis in zip(sub.molecule_id, sub.smiles):
    lst = [s for s in smis.split(";") if s]
    tk = truth.get(mid)
    pk = [key(s) for s in lst[:25]]
    prank = pk.index(tk) + 1 if tk in pk else None
    a = A.get(mid)
    d = dict(molecule_id=mid, pipe_rank=prank, pipe_hit1=int(prank == 1), has_analog=a is not None)
    if a is not None:
        c = sorted(a["cands"].items(), key=lambda kv: -kv[1])
        ks = [k for k, _ in c]
        d.update(direct=a["direct"], n_c=len(c), top_key=ks[0], top_pred=c[0][1],
                 gap=c[0][1] - c[1][1] if len(c) > 1 else np.nan,
                 a_rank=ks.index(tk) + 1 if tk in ks else None)
        d["a_hit1"] = int(ks[0] == tk)
        # analog top-1 already the pipeline's rank 1? (pipeline keys are tautomer-canonical; analog keys plain)
        top_smiles_key = ks[0]
        d["same_as_pipe1"] = int(bool(pk) and (pk[0] == top_smiles_key or key(lst[0], False) == top_smiles_key))
        d["top_in_pipe"] = int(top_smiles_key in pk or top_smiles_key in [key(s, False) for s in lst[:25]])
    rows.append(d)
df = pd.DataFrame(rows)
df.to_csv(f"{OUT}/a2_visible_{tag}.csv", index=False)
print(f"[{tag}] molecules {len(df)}; pipeline rank-1 hits {df.pipe_hit1.sum()}; pipeline truth in list {df.pipe_rank.notna().sum()}")
a = df[df.has_analog]
print(f"analog dumped {len(a)}; direct >= 0.8: {(a.direct >= 0.8).sum()}; truth among analog cands {a.a_rank.notna().sum()};"
      f" analog top-1 hits {a.a_hit1.sum()}")
for lab, s in (("direct<0.8", a[a.direct < 0.8]), ("direct>=0.8", a[a.direct >= 0.8])):
    print(f"-- {lab}: n={len(s)} top1 hits={s.a_hit1.sum()} truth among cands={s.a_rank.notna().sum()} "
          f"pipe rank-1 hits={s.pipe_hit1.sum()} analog top == pipe rank1: {s.same_as_pipe1.sum()} top in pipe list: {s.top_in_pipe.sum()}")
    for x in (-1, 0, 1, 2, 3):
        t = s[s.top_pred >= x]
        print(f"   pred>={x}: n={len(t)} a_hit1={t.a_hit1.sum()} prec={t.a_hit1.mean() if len(t) else float('nan'):.3f}"
              f" pipe_hit1={t.pipe_hit1.sum()}")
print(df[df.a_hit1 == 1][["molecule_id", "direct", "top_pred", "gap", "pipe_rank"]].to_string())
