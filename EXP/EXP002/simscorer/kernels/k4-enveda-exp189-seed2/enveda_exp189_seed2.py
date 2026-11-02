# expA190 ensemble member (seed variant of expA189 K2, no reading; D-2026-11-02-07), T4: train.run() of the public scorer kit on K1's prepared cache (bgunshui's
# config + the E1-simulated store as external spectra), then the registered one-shot reading: A = bgunshui's
# best_validation_model.pt, B = ours, both scored with the kit's validate formula on A's exact validation candidate sets.
import json, os, sys, time, shutil, threading
from pathlib import Path
T0 = time.time()
def log(*a): print(*a, flush=True)
def heartbeat():
    while True:
        time.sleep(60); log(f'HEARTBEAT {round(time.time() - T0)}s')
threading.Thread(target=heartbeat, daemon=True).start()
import numpy as np, pandas as pd, torch
# Kaggle: inputs under /kaggle/input, outputs in /kaggle/working. gpu tool (Colab): $DATA_DIR / $OUT_DIR.
IN = Path(os.environ.get('DATA_DIR', '/kaggle/input')); WK = Path(os.environ.get('OUT_DIR', '/kaggle/working'))
log('ENV torch', torch.__version__, 'cuda', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE')
_hits = sorted(IN.rglob('casmi_spectrum_model_v1/train.py'))
_hits = [h for h in _hits if 'kit_staged' not in str(h)]; assert len(_hits) == 1, _hits
stage = WK / 'kit_staged'; shutil.copytree(_hits[0].parent, stage, dirs_exist_ok=True)
sys.path.insert(0, str(stage))
import train  # noqa: E402
from model import SpectrumCandidateModel  # noqa: E402

CACHE = [p.parent for p in IN.rglob('cfg_k1.json')]; assert len(CACHE) == 1, CACHE; CACHE = CACHE[0]
cfg = json.load(open(CACHE / 'cfg_k1.json'))
cfg['work'] = str(CACHE)
cfg['output'] = str(WK / 'casmi_spectrum_model_simscorer')
cfg['seed'] = 20261023 + 2   # expA190 ensemble member: training-seed variant of expA189 (holdout split is fixed in the K1 cache, so identical to A); no reading
audit = json.load(open(CACHE / 'data_audit.json'))
log('AUDIT', json.dumps({k: audit[k] for k in ('spectra', 'molecules', 'competition_identities', 'validation_identities',
                                              'excluded_external_validation_spectra', 'unique_external_only_identities')}))
assert len(audit['sources']) == 2 and audit['sources'][1]['accepted'] > 120000, audit['sources'][1]
assert audit['sources'][0]['sha256'] == '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'   # bgunshui's train.parquet
result = train.run(cfg)
log('TRAIN_RESULT', json.dumps(result))
out = Path(cfg['output']); (out / 'training_result.json').write_text(json.dumps(result, indent=2))
shutil.copy2(CACHE / 'cfg_k1.json', out / 'config_used.json'); shutil.copy2(CACHE / 'data_audit.json', out / 'data_audit.json')
log('TRAIN_DONE', round(time.time() - T0), 's')

log('SEED_MEMBER_DONE', cfg['seed'], round(time.time() - T0), 's')
