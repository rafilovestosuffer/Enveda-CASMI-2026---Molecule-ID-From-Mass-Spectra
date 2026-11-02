# expA189 SIM-SCORER K1 (D-2026-11-02-02), CPU: the public scorer kit's prepare step with bgunshui's exact config
# (casmi26-scorer-train-public) plus one change: the expA188 S1 store (E1-simulated spectra of 60,000 COCONUT
# structures) written as one parquet and passed through the kit's own external_paths. Output: the prepared cache
# (peaks.bin, metadata.bin, fingerprints.npy, molecules.parquet, spectra.parquet, data_audit.json) for K2, plus
# enveda_keys.json (kit keys of timsTOF enveda molecules, for the R1 subset).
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

# ---- the S1 store as one external parquet
SD = [p.parent for p in Path('/kaggle/input').rglob('sim_mz.npy')]; assert len(SD) == 1, SD; SD = SD[0]
sm_ = json.load(open(SD / 'summary.json'))
assert sm_['status'] == 'OK' and sm_['seed'] == 188 and sm_['n_selected'] == 60000
meta = pd.read_parquet(SD / 'sim_meta.parquet'); ss = pd.read_parquet(SD / 'sim_structs.parquet')
off = np.load(SD / 'sim_off.npy'); mz = np.load(SD / 'sim_mz.npy'); it = np.load(SD / 'sim_it.npy')
assert len(off) == len(meta) + 1 and off[-1] == len(mz) == len(it)
smi = dict(zip(ss.key, ss.smiles))
ext = pd.DataFrame(dict(smiles=meta.key.map(smi).values,
                        ms2_mzs=[mz[off[i]:off[i + 1]].astype(float).tolist() for i in range(len(meta))],
                        ms2_normalized_intensities=[it[off[i]:off[i + 1]].astype(float).tolist() for i in range(len(meta))],
                        precursor_mz=meta.precursor_mz.values, adduct=meta.adduct.values,
                        ionization_mode=np.where(meta['mode'].values > 0, 'positive', 'negative'),
                        collision_energy_ev=meta.ce_mean.values))
assert ext.smiles.notna().all()
EXT = '/kaggle/working/sim_external.parquet'; ext.to_parquet(EXT, index=False)
log('EXTERNAL', len(ext), 'spectra,', ext.smiles.nunique(), 'structures', dict(ext.adduct.value_counts()))
del mz, it, ext

cfg = json.loads((kit_dir / 'config.json').read_text())
_comp = sorted(Path('/kaggle/input').rglob('train.parquet')); _comp = [p for p in _comp if 'competitions' in str(p)]
assert len(_comp) == 1, _comp
cfg['train_path'] = str(_comp[0])
cfg['work'] = '/kaggle/working/cache_sim'
cfg['output'] = '/kaggle/working/casmi_spectrum_model_simscorer'
cfg['epochs'] = 80; cfg['holdout_hours'] = 5.0; cfg['refit_hours'] = 6.0
cfg['external_paths'] = [EXT]
log('CFG', json.dumps(cfg))
audit = prepare.prepare(cfg)
log('PREP_AUDIT', json.dumps(audit)[:1500])
json.dump(cfg, open('/kaggle/working/cache_sim/cfg_k1.json', 'w'), indent=1)
os.remove(EXT)

# ---- kit keys of timsTOF enveda molecules (R1 subset): standard InChIKey14 first, kit structure() where it differs
t = pq.read_table(cfg['train_path'], columns=['ingest_lib', 'normalized_smiles', 'inchikey14']).to_pandas()
t = t[t.ingest_lib.isin(['enveda-180', 'enveda-np-examples'])].drop_duplicates('normalized_smiles')
mol = pd.read_parquet('/kaggle/working/cache_sim/molecules.parquet'); kitkeys = set(mol.key)
keys = set()
for s_, k_ in zip(t.normalized_smiles, t.inchikey14):
    try:
        keys.add(structure(s_, 2048)[0])
    except Exception:
        keys.add(k_)
keys &= kitkeys
json.dump(sorted(keys), open('/kaggle/working/cache_sim/enveda_keys.json', 'w'))
log('ENVEDA_KEYS', len(keys), 'of', len(kitkeys), 'kit molecules')
log('K1_DONE', round(time.time() - T0), 's')
