# x1own K1 (D-2026-11-29-02), CPU: the public scorer kit's prepare step, competition train.parquet only (no external
# spectra). Same recipe as expA191 K1 (D-2026-11-02-09); the kit config's cache-shaping keys (seed 20261023, fp_bits 2048,
# max_peaks 96, min_peaks 3, val_fraction 0.1) equal ishankarnick/casmi-scorer-x1full's config_used.json. Output: the prepared
# cache for K2 (peaks.bin, metadata.bin, fingerprints.npy, molecules.parquet, spectra.parquet, data_audit.json, cfg_k1.json).
import json, os, sys, time, shutil, subprocess, threading
from pathlib import Path
T0 = time.time()
def log(*a): print(*a, flush=True)
def heartbeat():
    while True:
        time.sleep(60); log(f'HEARTBEAT {round(time.time() - T0)}s')
threading.Thread(target=heartbeat, daemon=True).start()
import numpy as np, pandas as pd, pyarrow.parquet as pq
try:
    from rdkit import rdBase
except ImportError:
    _wh = sorted(Path('/kaggle/input').rglob('rdkit-*.whl'))
    assert _wh, 'rdkit wheel dataset not attached'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--find-links', str(_wh[0].parent), 'rdkit==2026.03.3'], check=True)
    from rdkit import rdBase
assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
_hits = sorted(Path('/kaggle/input').rglob('casmi_spectrum_model_v1/train.py')); assert len(_hits) == 1, _hits
kit_dir = _hits[0].parent
stage = Path('/kaggle/working/kit_staged'); shutil.copytree(kit_dir, stage, dirs_exist_ok=True)
prep = stage / 'prepare.py'; src = prep.read_text()
OLD = "'smiles':['smiles','canonical_smiles']"; NEW = "'smiles':['smiles','canonical_smiles','normalized_smiles']"
assert OLD in src; prep.write_text(src.replace(OLD, NEW)); log('KIT_DELTA applied: normalized_smiles alias')
sys.path.insert(0, str(stage))
import prepare  # noqa: E402
from features import structure  # noqa: E402

cfg = json.loads((kit_dir / 'config.json').read_text())
_comp = sorted(Path('/kaggle/input').rglob('train.parquet')); _comp = [p for p in _comp if 'competitions' in str(p)]
assert len(_comp) == 1, _comp
cfg['train_path'] = str(_comp[0])
cfg['work'] = '/kaggle/working/cache_real'
cfg['output'] = '/kaggle/working/casmi_spectrum_model_real2'
cfg['epochs'] = 80; cfg['holdout_hours'] = 5.0; cfg['refit_hours'] = 6.0
cfg['external_paths'] = []
log('CFG', json.dumps(cfg))
audit = prepare.prepare(cfg)
log('PREP_AUDIT', json.dumps(audit)[:1500])
json.dump(cfg, open('/kaggle/working/cache_real/cfg_k1.json', 'w'), indent=1)

# ---- kit keys of timsTOF enveda molecules (R1 subset): standard InChIKey14 first, kit structure() where it differs
t = pq.read_table(cfg['train_path'], columns=['ingest_lib', 'normalized_smiles', 'inchikey14']).to_pandas()
t = t[t.ingest_lib.isin(['enveda-180', 'enveda-np-examples'])].drop_duplicates('normalized_smiles')
mol = pd.read_parquet('/kaggle/working/cache_real/molecules.parquet'); kitkeys = set(mol.key)
keys = set()
for s_, k_ in zip(t.normalized_smiles, t.inchikey14):
    try:
        keys.add(structure(s_, 2048)[0])
    except Exception:
        keys.add(k_)
keys &= kitkeys
json.dump(sorted(keys), open('/kaggle/working/cache_real/enveda_keys.json', 'w'))
log('ENVEDA_KEYS', len(keys), 'of', len(kitkeys), 'kit molecules')
log('X1OWN_K1_DONE', round(time.time() - T0), 's')
