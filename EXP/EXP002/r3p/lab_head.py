# expA192 lab (D-2026-11-02-10), CPU: how often heliosli's r3p library-analog edit fires on held-out molecules and how
# often its top product is the truth. The edit site is ranked by (i) his evidence site_score, (ii) the public kit
# scorers' holdout-stage models (public v1 + bgunshui A, z-mean), (iii) (ii) + 2 x (i). Leak-free for (ii): queries are
# kit-validation molecules (never trained on by those holdout models); every query's own spectra are removed from the
# analog library (leave-one-out). His LightGBM site model is private and is not used.
import os, sys, json, time, glob, shutil, threading
from itertools import combinations
from pathlib import Path
T0 = time.time()
def log(*a): print(*a, flush=True)
def _hb():
    while True:
        time.sleep(60); log('HEARTBEAT', round(time.time() - T0))
threading.Thread(target=_hb, daemon=True).start()
import subprocess
import numpy as np, pandas as pd, numba, pyarrow.parquet as pq, torch
try:
    from rdkit import rdBase
except ImportError:
    _wh = sorted(Path('/kaggle/input').rglob('rdkit-*.whl')); assert _wh, 'rdkit wheel dataset not attached'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--find-links', str(_wh[0].parent), 'rdkit==2026.03.3'], check=True)
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, Descriptors
RDLogger.DisableLog('rdApp.*')
NQ = int(os.environ.get('NQ', '1500')); OUT = Path('/kaggle/working')
