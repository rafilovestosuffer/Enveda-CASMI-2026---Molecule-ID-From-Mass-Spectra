"""D-2026-11-19-02: reproduce dmitriigluzdov/casmi26-fold-safe-fpnet fp_bits.npy (10,226 indices) from train.parquet with the
published rule (ahmedberatozer/casmi26-training-code, MIT): scripts/01_build_train_structs.py (one structure per InChIKey-14,
first normalized_smiles, groupby sort=False, RDKit failures dropped) -> casmi.structs.select_bits(lo=0.005, hi=0.995,
sample=200000, seed=0) over the 16,551-bit raw layout of casmi/chem.py. Host ruling (thread 758233, Marie Killian, 18 Nov):
"There needs to be justification for the choice of indices." CPU only; writes outputs/fpbits_repro.json + fp_bits_repro.npy."""
import glob, json, os, shutil, subprocess, sys, time, hashlib
t0 = time.time()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit'], check=False)
import numpy as np, pandas as pd, pyarrow.parquet as pq, rdkit
OUT = os.environ.get('OUT_DIR', '/kaggle/working/outputs'); os.makedirs(OUT, exist_ok=True)
def one(pat):
    h = sorted(glob.glob(pat, recursive=True)); assert h, pat; return h[0]
code = os.path.dirname(one('/kaggle/input/**/casmi/structs.py'))
src = '/kaggle/working/src'; shutil.rmtree(src, ignore_errors=True); shutil.copytree(code, os.path.join(src, 'casmi'))
sys.path.insert(0, src)
from casmi import structs, chem
train = one('/kaggle/input/**/train.parquet')
ref = np.load(one('/kaggle/input/**/casmi26-fold-safe-fpnet/**/fp_bits.npy'))
# --- scripts/01_build_train_structs.py (verbatim logic; workers = cpu count) ---
df = pq.read_table(train, columns=['inchikey14', 'normalized_smiles']).to_pandas()
st = df.groupby('inchikey14', sort=False).agg(smiles=('normalized_smiles', 'first')).reset_index()
print('spectra', len(df), 'unique structures', len(st), flush=True)
rec, fp = structs.process_smiles(st.smiles.tolist(), workers=os.cpu_count(), standardize=False, desc='train')
# --- scripts/04_make_split.py ---
bits = structs.select_bits(fp, lo=0.005, hi=0.995, sample=200000)
np.save(f'{OUT}/fp_bits_repro.npy', bits)
same = bits.shape == ref.shape and bool(np.array_equal(bits, ref))
r = dict(rdkit=rdkit.__version__, numpy=np.__version__, n_unique=int(len(st)), n_fp_ok=int(len(fp)),
         n_bits_repro=int(len(bits)), n_bits_ref=int(len(ref)), bit_exact=same,
         only_repro=int(len(np.setdiff1d(bits, ref))), only_ref=int(len(np.setdiff1d(ref, bits))),
         sha256_repro=hashlib.sha256(bits.astype(np.int32).tobytes()).hexdigest(),
         sha256_ref=hashlib.sha256(ref.astype(np.int32).tobytes()).hexdigest(),
         seconds=round(time.time() - t0, 1))
json.dump(r, open(f'{OUT}/fpbits_repro.json', 'w'), indent=2); print(json.dumps(r, indent=2))
