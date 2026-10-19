"""DreamsFP f.z scores for every candidate in the NPX stage caches, from the logits saved by dfp_pcwin_eval.py.

usage: .venv/Scripts/python.exe EXP/EXP002/dreamsfp/npx_dfp_scores.py <npx_z.npz> <tag>
Writes reports/val/<panel>/npx/stage_cache/dfp_<tag>.json = {molecule_id: {smiles: f.z}} for the full NPX panels
(lib-full, dbdrop-full, nospece2-ccby), the same layout as e1.json, so c027_stack_study-style replays can use it as one
more re-rank score dict. Candidates = BASE U PC U ENG lists of each molecule; fingerprints = casmi.chem.raw_fingerprint
[fp_bits] with the training-code package (RDKit 2026.03.3). npx_z.npz holds z_o per panel molecule (InChIKey14 of the
truth structure, matched through the stage cache's val_labels.csv). No labels are printed.
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "external" / "training_code"))
from casmi import chem  # noqa: E402
from rdkit import Chem, RDLogger  # noqa: E402
RDLogger.DisableLog("rdApp.*")
PANELS = ["enveda-exp002-npx-lib-full", "enveda-exp002-npx-dbdrop-full", "enveda-exp002-npx-nospece2-ccby"]


def ik14(smi):
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToInchiKey(m)[:14] if m is not None else None


def main(npz_path, tag):
    Z = np.load(npz_path, allow_pickle=False)
    zmap = {str(m): Z["z_o"][i].astype(np.float32) for i, m in enumerate(Z["molecules"])}
    bits = np.load(ROOT / "tmp/v2pool_small/fp_bits.npy")
    fpc = {}
    for panel in PANELS:
        st = ROOT / "reports/val" / panel / "npx" / "stage_cache"
        lab = pd.read_csv(st / "val_labels.csv", dtype={"molecule_id": str})
        base = json.loads((st / "base.json").read_text()); pc = json.loads((st / "pc.json").read_text())
        eng = json.loads((st / "eng.json").read_text())
        out, miss = {}, 0
        for mid, smi in zip(lab.molecule_id, lab.smiles):
            z = zmap.get(ik14(smi))
            if z is None:
                miss += 1; continue
            cands = list(dict.fromkeys(list(base.get(mid, [[]])[0]) + list((pc.get(mid) or {}).get("pc", []))
                                       + list((eng.get(mid) or {}).get("smiles", []))))
            d = {}
            for s in cands:
                if not s or s == "CCO":
                    continue
                if s not in fpc:
                    fp = chem.raw_fingerprint(s)
                    fpc[s] = None if fp is None else fp[bits].astype(np.float32)
                if fpc[s] is not None:
                    d[s] = float(fpc[s] @ z)
            out[mid] = d
        (st / f"dfp_{tag}.json").write_text(json.dumps(out))
        print(panel, "molecules", len(out), "no z", miss, "candidates", sum(len(v) for v in out.values()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
