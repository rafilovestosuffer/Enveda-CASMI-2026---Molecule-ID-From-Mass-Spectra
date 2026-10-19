"""Exactness test of child-054's probe_one against the base notebook's v17 probe_one (local, RDKit 2026.03.3).

    .venv/Scripts/python.exe EXP/EXP002/children/child-054/test_probe_one.py

Real pool SMILES in a mass window, the real fp_bits layout, the casmi chem module of the training-code package, mock
popularity and pool keys. Checks: (1) task without zE -> identical output and diag to the v17 probe; (2) zE == z ->
identical list and gate values; (3) zE != z -> identical gate values (fz_top, S, top_pop), list reordered.
"""
import ast, json, sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "external" / "training_code"))
from casmi import chem  # noqa: E402

nb = json.loads(next((ROOT / "EXP/EXP002/kernels/c053_c027_pcl").glob("*.ipynb")).read_text(encoding="utf-8"))
cell = [c for c in nb["cells"] if c["cell_type"] == "code" and "V17_PATCH" in "".join(c["source"]) and "RUNNER = " in "".join(c["source"])][0]
src = "".join(cell["source"])
tree = ast.parse("\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("!", "%"))))
lit = {t.id: ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign) for t in n.targets
       if getattr(t, "id", None) in ("CORE", "V17_PATCH")}
new_probe = (Path(__file__).parent / "probe_one_v054.py").read_text(encoding="utf-8")
v17_new = lit["V17_PATCH"][:lit["V17_PATCH"].index("def probe_one(task):")] + new_probe


def make_ns(v17):
    ns = {"__name__": "probe_core2_test"}
    exec(compile(lit["CORE"] + v17, "probe_core2", "exec"), ns)
    return ns


A, B = make_ns(lit["V17_PATCH"]), make_ns(v17_new)
pool = pd.read_parquet(ROOT / "data/external/v2pool/pool_meta.parquet", columns=["key", "smiles", "mass"])
bits = np.load(ROOT / "tmp/v2pool_small/fp_bits.npy")
rng = np.random.default_rng(0)
target = 342.116                                     # a dense window (C12H22O11-like masses)
win = pool[(pool.mass > target * (1 - 30e-6)) & (pool.mass < target * (1 + 30e-6))]
smis = win.smiles.tolist()
print("window structures", len(smis))
from rdkit import Chem  # noqa: E402
from rdkit.Chem import rdFingerprintGenerator as rfg  # noqa: E402
LS = rng.uniform(0, 5, len(smis)).astype(np.float32); LP = rng.uniform(0, 3, len(smis)).astype(np.float32)
for ns in (A, B):
    W = ns["_W"]
    # popularity is read at offset a0 = searchsorted(mass, target - tol): all masses above -> a0 = 0
    W.update(chem=chem, Chem=Chem, ecfp4=rfg.GetMorganGenerator(radius=2, fpSize=4096), bits=bits,
             sel_e=np.where(bits < 4096)[0], raw_e=bits[np.where(bits < 4096)[0]],
             pool_keys=set(win.key.values[::3].tolist()), mass=np.full(len(smis), target + 1.0), ls=LS, lp=LP)
    ns["_window"] = lambda t, s=smis: list(s)
    ns["_POP_LAM"] = 0.25; ns["_POP_UNION"] = 50; ns["PC_N1"] = 120
z = rng.normal(0, 1, len(bits)).astype(np.float32)
zE = (z + rng.normal(0, 1.5, len(bits))).astype(np.float32)
rA = A["probe_one"](("m", target, z))
rB = B["probe_one"](("m", target, z))
same = rA[1] == rB[1] and rA[2] == rB[2] and rA[3] == rB[3]
gate = lambda d: (d.get("fz_top"), d.get("S"), d.get("top_pop"))
print("(1) no zE: identical list", same, "| identical gates", gate(rA[4]) == gate(rB[4]), "| listed", len(rA[1]))
rC = B["probe_one"](("m", target, z, z.copy()))
print("(2) zE == z: identical list", rC[1] == rA[1] and rC[3] == rA[3], "| identical gates", gate(rC[4]) == gate(rA[4]))
rD = B["probe_one"](("m", target, z, zE))
print("(3) zE != z: identical gates", gate(rD[4]) == gate(rA[4]), "| list changed", rD[3] != rA[3],
      "| top1 changed", rD[4].get("top1_changed"), "| n_pass2", rA[4]["n_pass2"], "->", rD[4].get("n_pass2_E"))
assert same and gate(rA[4]) == gate(rB[4]) and rC[1] == rA[1] and gate(rC[4]) == gate(rA[4]) and gate(rD[4]) == gate(rA[4])
# (4) child-056: NP-likeness in the ordering only (no zE) -> gates identical; list = independent recomputation
B["_NPL_LAM"] = 0.25
rN = B["probe_one"](("m", target, z))
B["_NPL_LAM"] = 0.0
from rdkit.Chem import RDConfig  # noqa: E402
import os  # noqa: E402
sys.path.append(os.path.join(RDConfig.RDContribDir, "NP_Score"))
import npscorer  # noqa: E402
npm = npscorer.readNPModel()
W = B["_W"]; bits_e = W["sel_e"]
fp_all, nl = {}, {}
E = np.zeros((len(smis), len(W["raw_e"])), np.float32); ok = np.zeros(len(smis), bool)
for i, s in enumerate(smis):
    m = Chem.MolFromSmiles(s)
    if m is not None:
        E[i] = W["ecfp4"].GetFingerprintAsNumPy(m)[W["raw_e"]]; ok[i] = True
sc1 = E @ z[bits_e]; sc1[~ok] = -np.inf
n1 = min(B["PC_N1"], int(ok.sum()))
top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < len(smis) else np.where(ok)[0]
pop = LS + LP
pp = np.where(ok, pop, -np.inf); top1 = np.union1d(top1, np.argpartition(-pp, 49)[:50])
idx = [int(i) for i in top1 if chem.raw_fingerprint(smis[i]) is not None]
fz = np.array([float(chem.raw_fingerprint(smis[i])[bits].astype(np.float32) @ z) for i in idx])
npl = np.array([npscorer.scoreMol(Chem.MolFromSmiles(smis[i]), npm) for i in idx])
sc = (fz - fz.mean()) / (fz.std() + 1e-9) + 0.25 * pop[idx] + 0.25 * npl
seen, ref = set(), []
for j in np.argsort(-sc, kind="stable"):
    k = chem.score_key(smis[idx[j]])
    if k is None or k in seen:
        continue
    seen.add(k)
    if k in W["pool_keys"]:
        continue
    ref.append(k)
    if len(ref) >= 25:
        break
print("(4) NPL 0.25: identical gates", gate(rN[4]) == gate(rA[4]), "| list == independent recomputation", rN[3] == ref,
      "| list changed vs v17", rN[3] != rA[3], "| top1 changed", rN[4].get("top1_changed"))
assert gate(rN[4]) == gate(rA[4]) and rN[3] == ref
print("ALL CHECKS PASS")
