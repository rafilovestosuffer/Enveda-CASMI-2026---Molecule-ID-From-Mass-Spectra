import sys
import numpy as np
import pandas as pd
src, pq_path, out, code, fold0 = sys.argv[1:6]
sys.path.insert(0, code)
sys.path.insert(0, src)
from casmi import chem, fpnet
from casmi.spectra import merge_spectra
import analog_fpnet as af
bank = fpnet.ModelBank([fold0], device="cpu")
df = pd.read_parquet(pq_path)
keys, zs = [], []
for mid, sub in df.groupby("molecule_id", sort=False):
    sp = af.spectra_of(sub)
    try:
        z = af.molecule_logits(bank, sp, chem, fpnet, merge_spectra)
    except Exception as exc:
        print("logits failed", mid, repr(exc), flush=True)
        continue
    if z is None:
        continue
    keys.append(str(mid))
    zs.append(z.astype(np.float16))
np.savez(out, keys=np.array(keys), ab=np.stack(zs), f0=np.stack(zs))
print("fpnet fold0 logits", len(keys), "molecules on cpu", flush=True)
