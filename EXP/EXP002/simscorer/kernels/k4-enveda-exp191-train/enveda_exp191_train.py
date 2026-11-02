# expA191 K2 (D-2026-11-02-09), T4: train.run() of the public scorer kit on K1's prepared cache (bgunshui's
# config, competition data only, training seed 20261024), then the registered one-shot reading: A = bgunshui's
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
cfg['output'] = str(WK / 'casmi_spectrum_model_real2')
cfg['seed'] = 20261024   # training seed only; the holdout split is fixed in the K1 cache (seed 20261023 = A's)
audit = json.load(open(CACHE / 'data_audit.json'))
log('AUDIT', json.dumps({k: audit[k] for k in ('spectra', 'molecules', 'competition_identities', 'validation_identities',
                                              'excluded_external_validation_spectra', 'unique_external_only_identities')}))
assert len(audit['sources']) == 1 and audit['unique_external_only_identities'] == 0
assert audit['sources'][0]['sha256'] == '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'   # bgunshui's train.parquet
result = train.run(cfg)
log('TRAIN_RESULT', json.dumps(result))
out = Path(cfg['output']); (out / 'training_result.json').write_text(json.dumps(result, indent=2))
shutil.copy2(CACHE / 'cfg_k1.json', out / 'config_used.json'); shutil.copy2(CACHE / 'data_audit.json', out / 'data_audit.json')
log('TRAIN_DONE', round(time.time() - T0), 's')

# ---- reading (D-2026-11-02-02)
A = [p.parent for p in IN.rglob('best_validation_model.pt') if 'casmi_spectrum_model_ours_v2' in str(p)]
assert len(A) == 1, A; A = A[0]
dev = torch.device('cuda')
data = train.Data(cfg); mol, spec = data.mol, data.spec
compkeys = sorted(set(spec.key.values[spec.source.values == 0]))
assert len(compkeys) == 273833, len(compkeys)          # bgunshui's data_audit: 273,833 competition identities
keyidx = {k: i for i, k in enumerate(mol.key.values)}
cand = np.load(A / 'validation_candidates.npz'); predA = pd.read_csv(A / 'validation_predictions.csv')
vids = [int(i) for i in cand.files]
vkeys = [compkeys[i] for i in vids]
assert set(vkeys) == set(predA.key), 'A candidate indices do not map to A validation keys'
repA = dict(zip(predA.key, predA['rank']))
assert all(mol.split.values[keyidx[k]] == 'validation' for k in vkeys), 'holdout differs from A'
def load(path):
    m = SpectrumCandidateModel(cfg).to(dev); m.load_state_dict(torch.load(path, map_location=dev)['state_dict']); m.eval(); return m
MA, MB = load(A / 'best_validation_model.pt'), load(out / 'best_validation_model.pt')
src = spec.source.values; rows = []
with torch.inference_mode():
    for i, k in zip(vids, vkeys):
        ids = cand[str(i)]; ib = keyidx[k]
        sr = data.by_mol[ib]; sr = sr[src[sr] == 0]
        fp = torch.tensor(np.asarray(data.fp[[keyidx[compkeys[j]] for j in ids]]), device=dev, dtype=torch.float32)
        r = dict(key=k, n_cand=len(ids), spectra=len(sr))
        for nm, m in (('A', MA), ('B', MB)):
            zs = 0; ps = 0; n = 0
            for st in range(0, len(sr), cfg['batch_size']):
                b = sr[st:st + cfg['batch_size']]; z, p = m.encode_spectra(*data.batch(b, dev)); zs = zs + z.sum(0); ps = ps + p.sum(0); n += len(b)
            sc = ((m.encode_molecules(fp) @ (zs / n)) / cfg['temperature'] + cfg['fp_score_weight'] * (fp @ (ps / n)) / cfg['fp_bits']).cpu().numpy()
            rk = 1 + int(np.sum(sc[1:] >= sc[0])); r['rank_' + nm] = rk; r['rr_' + nm] = 1 / rk if rk <= 25 else 0.
        rows.append(r)
F = pd.DataFrame(rows)
F['rank_A_reported'] = F.key.map(repA)
self_match = float((F.rank_A == F.rank_A_reported).mean())
env = set(json.load(open(CACHE / 'enveda_keys.json'))); F['enveda'] = F.key.isin(env)
F.to_csv(str(WK) + '/exp191_per_molecule.csv', index=False)
rng = np.random.default_rng(189)
def boot(d):
    bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
    return dict(n=int(len(d)), mean=float(d.mean()), ci90=[float(np.quantile(bs, .05)), float(np.quantile(bs, .95))],
                wins=int((d > 0).sum()), losses=int((d < 0).sum()))
d_env = (F.rr_B - F.rr_A).values[F.enveda.values]; d_all = (F.rr_B - F.rr_A).values
R1 = boot(d_env); R2 = boot(d_all)
rd = dict(self_match=self_match, void=self_match < 0.99, A_mrr=float(F.rr_A.mean()), B_mrr=float(F.rr_B.mean()),
          A_mrr_enveda=float(F.rr_A[F.enveda].mean()), B_mrr_enveda=float(F.rr_B[F.enveda].mean()),
          A_reported=float(predA.mrr25.mean()), R1=R1, R2=R2,
          R1_pass=bool(R1['mean'] > 0 and R1['ci90'][0] > 0), R2_pass=bool(R2['mean'] >= -0.005))
rd['PASS'] = bool(not rd['void'] and rd['R1_pass'] and rd['R2_pass'])
json.dump(rd, open(str(WK) + '/exp191_reading.json', 'w'), indent=1)
log('READING', json.dumps(rd))
log('K2_DONE', round(time.time() - T0), 's')
