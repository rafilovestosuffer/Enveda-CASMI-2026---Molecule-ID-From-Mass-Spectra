# x1own K2 (D-2026-11-29-02), T4: our own retrain of the virtual tier's second scorer (ishankarnick/casmi-scorer-x1full,
# VT re-order weight 0.375) with the public Saner kit (sanpier/casmi-spectrum-model-v1 train.py, unchanged) and x1full's
# published config_used.json (copied below as constants), on K1's cache = competition train.parquet only.
# x1full's own run notebook is gone (403); its training_result.json says 'full data refit', 210 completed epochs, no holdout.
# The kit's train_stage(refit=True, epochs=210) is exactly that: all cache identities, seed + 1, 500 steps per epoch.
# Output in x1full's file layout (config_used.json, final_model.pt, refit_history.json, training_result.json) so a scoring
# notebook can read it in place of the published dataset. Sanity reading (no leak-free holdout exists: both models saw every
# identity): final-epoch loss vs x1full's 1.3295, and per-molecule Spearman of our vs x1full's scores on the kit's
# 256-candidate diagnostic sets of 1,000 molecules. Pass = loss in [1.28, 1.38] and median Spearman >= 0.70.
import json, os, sys, time, shutil, threading
from pathlib import Path
T0 = time.time()
def log(*a): print(*a, flush=True)
def heartbeat():
    while True:
        time.sleep(300); log(f'HEARTBEAT {round(time.time() - T0)}s')
threading.Thread(target=heartbeat, daemon=True).start()
import numpy as np, pandas as pd, torch
IN = Path('/kaggle/input'); WK = Path('/kaggle/working')
log('ENV torch', torch.__version__, 'cuda', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE')
assert torch.cuda.is_available(), 'needs the T4'
_hits = [h for h in sorted(IN.rglob('casmi_spectrum_model_v1/train.py')) if 'kit_staged' not in str(h)]; assert len(_hits) == 1, _hits
stage = WK / 'kit_staged'; shutil.copytree(_hits[0].parent, stage, dirs_exist_ok=True,
                                           ignore=shutil.ignore_patterns('*.pt', '*.npz', '*.csv'))
sys.path.insert(0, str(stage))
import train  # noqa: E402
from model import SpectrumCandidateModel  # noqa: E402

X1 = {"seed": 20261023, "fp_bits": 2048, "max_peaks": 96, "min_peaks": 3, "width": 192, "heads": 6, "layers": 3,
      "embedding": 192, "dropout": 0.1, "temperature": 0.1, "aux_weight": 0.5, "fp_score_weight": 2.0, "batch_size": 96,
      "hard_negatives": 16, "negative_pool": 128, "epochs": 1000, "steps_per_epoch": 500, "patience": 1000, "lr": 0.0002,
      "weight_decay": 0.01, "val_fraction": 0.1, "val_candidates": 256, "max_validation_molecules": 2000,
      "holdout_hours": 3.0, "refit_hours": 3.0, "refit_full": False, "require_gpu": False,
      "train_path": "/kaggle/input/competitions/enveda-CASMI26-molecule-id-mass-spectra/train.parquet",
      "external_paths": [], "val_every": 5, "model_seed": 1, "refit_epochs": 210}
CACHE = [p.parent for p in IN.rglob('cfg_k1.json')]; assert len(CACHE) == 1, CACHE; CACHE = CACHE[0]
k1 = json.load(open(CACHE / 'cfg_k1.json'))
for k in ('seed', 'fp_bits', 'max_peaks', 'min_peaks', 'val_fraction'):
    assert k1[k] == X1[k], (k, k1[k], X1[k])
audit = json.load(open(CACHE / 'data_audit.json'))
log('AUDIT', json.dumps({k: audit.get(k) for k in ('spectra', 'molecules', 'competition_identities', 'unique_external_only_identities')}))
assert len(audit['sources']) == 1 and audit['unique_external_only_identities'] == 0
cfg = dict(X1); cfg['work'] = str(CACHE); cfg['output'] = str(WK / 'x1own')
out = Path(cfg['output']); out.mkdir(parents=True, exist_ok=False)
dev = torch.device('cuda'); torch.set_num_threads(min(4, os.cpu_count() or 1))
data = train.Data(cfg)
log('DATA', len(data.mol), 'molecules', len(data.spec), 'spectra')
res = train.train_stage(data, cfg, out, dev, refit=True, epochs=cfg['refit_epochs'])
res['final_model_training'] = 'full data refit'
(out / 'training_result.json').write_text(json.dumps(res, indent=2))
(out / 'config_used.json').write_text(json.dumps(cfg, indent=1))
log('TRAIN_RESULT', json.dumps(res)); log('TRAIN_DONE', round(time.time() - T0), 's')

# ---- sanity reading (pre-registered in D-2026-11-29-02)
hist = json.load(open(out / 'refit_history.json')); loss_last = float(hist[-1]['loss'])
A = [p.parent for p in IN.rglob('final_model.pt') if 'x1full' in str(p).lower()]
rd = dict(epochs=len(hist), loss_last=loss_last, loss_x1full=1.32945028591156, seconds_train=round(time.time() - T0))
if len(A) == 1:
    def load(path):
        m = SpectrumCandidateModel(cfg).to(dev); m.load_state_dict(torch.load(path, map_location=dev)['state_dict']); m.eval(); return m
    MA, MB = load(A[0] / 'final_model.pt'), load(out / 'final_model.pt')
    rng = np.random.default_rng(20261129)
    mols = rng.choice(len(data.mol), 1000, replace=False)
    # the kit's hard_pools logic (same formula first, then nearest mass) for the 1,000 sampled molecules only
    import collections
    fo, mv = data.mol.formula.values, data.mol.mass.values; groups = collections.defaultdict(list)
    for j in range(len(fo)): groups[fo[j]].append(j)
    order = np.argsort(mv, kind='stable'); masses = mv[order]; cnt = cfg['val_candidates'] - 1; pools = {}
    for i in mols:
        i = int(i); same = [j for j in groups[fo[i]] if j != i]; pos = int(np.searchsorted(masses, mv[i]))
        near = order[max(0, pos - cnt):min(len(order), pos + cnt + 1)].tolist(); near.sort(key=lambda j: (abs(mv[j] - mv[i]), j))
        seen = {i}; o = []
        for j in same + near:
            if j not in seen: seen.add(j); o.append(j)
            if len(o) >= cnt: break
        pools[i] = np.asarray(o, np.int64)
    src = data.spec.source.values; rho = []
    from scipy.stats import spearmanr
    with torch.inference_mode():
        for i in mols:
            sr = data.by_mol[int(i)]; sr = sr[src[sr] == 0]
            if not len(sr):
                continue
            ids = np.r_[i, pools[int(i)]]
            fp = torch.tensor(np.asarray(data.fp[ids]), device=dev, dtype=torch.float32)
            sc = []
            for m in (MA, MB):
                zs = 0; ps = 0; n = 0
                for st in range(0, len(sr), cfg['batch_size']):
                    b = sr[st:st + cfg['batch_size']]; z, p = m.encode_spectra(*data.batch(b, dev)); zs = zs + z.sum(0); ps = ps + p.sum(0); n += len(b)
                sc.append(((m.encode_molecules(fp) @ (zs / n)) / cfg['temperature'] + cfg['fp_score_weight'] * (fp @ (ps / n)) / cfg['fp_bits']).cpu().numpy())
            rho.append(spearmanr(sc[0], sc[1]).correlation)
    rho = np.asarray(rho, float)
    rd.update(molecules=int(len(rho)), spearman_median=float(np.nanmedian(rho)), spearman_q10=float(np.nanquantile(rho, .1)))
else:
    rd.update(molecules=0, note=f'x1full dataset not found ({len(A)})')
rd['PASS'] = bool(1.28 <= loss_last <= 1.38 and rd.get('spearman_median', 0) >= 0.70)
json.dump(rd, open(WK / 'x1own_reading.json', 'w'), indent=1)
shutil.rmtree(stage, ignore_errors=True)
log('READING', json.dumps(rd)); log('X1OWN_K2_DONE', round(time.time() - T0), 's')
