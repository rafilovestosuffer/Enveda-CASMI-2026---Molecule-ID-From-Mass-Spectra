"""Runtime check for child-096/097 (D-2026-11-08-05): compare the smoke's PubChem-only lists with child-094's smoke lists.
    .venv python reports/mass_lab/check_mb_smoke.py <new pc_lists.json> <child-094 smoke pc_lists.json>
PASS needs: same molecules, every new list non-empty where the old one was non-empty unless no old candidate lies in band,
and every listed new candidate within 4.5 ppm of -1.5 ppm (exact mass of the listed SMILES vs the stored target; 0.05 ppm slack
for stored-mass rounding)."""
import json, sys
import numpy as np
from rdkit import Chem, RDLogger
from rdkit.Chem.Descriptors import ExactMolWt
RDLogger.DisableLog('rdApp.*')
new, old = (json.load(open(p)) for p in sys.argv[1:3])

def ppm(smi, target):
    m = Chem.MolFromSmiles(smi)
    return np.nan if m is None else (ExactMolWt(m) - target) / target * 1e6 + 1.5

out_new, out_old, changed, top_changed, empty_bad, n_new, n_old = 0, 0, 0, 0, 0, 0, 0
for mid, o in old.items():
    n = new.get(mid)
    assert n is not None, ('missing molecule', mid)
    t = float(o['target']); assert abs(float(n['target']) - t) < 1e-9
    po = [ppm(s, t) for s in o['pc']]; pn = [ppm(s, t) for s in n['pc']]
    n_new += len(pn); n_old += len(po)
    out_new += sum(abs(x) > 4.55 for x in pn if np.isfinite(x)); out_old += sum(abs(x) > 4.55 for x in po if np.isfinite(x))
    changed += o['pc'] != n['pc']; top_changed += (o['pc'][:1] != n['pc'][:1])
    if o['pc'] and not n['pc'] and any(abs(x) <= 4.5 for x in po if np.isfinite(x)):
        empty_bad += 1
print(f'molecules {len(old)} | listed old {n_old} new {n_new} | out of band old {out_old} new {out_new} | '
      f'lists changed {changed} (top-1 changed {top_changed}) | lists emptied with in-band old candidates {empty_bad}')
ok = len(new) == len(old) and out_new == 0 and empty_bad == 0 and (out_old == 0 or changed > 0)
print('RUNTIME CHECK', 'PASS' if ok else 'FAIL')
