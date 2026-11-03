# expA194 (D-2026-11-03-07), TPU v5e-8 host used as a 224-core CPU: four more real-data scorer members with expA191's
# exact recipe (public kit, bgunshui's config, K1 cache of shahedtheboss/enveda-exp191-prep, competition data only),
# only the training seed changes (20261025..20261028). Each member trains in its own subprocess (script kernels are
# wrapped in a notebook, so the trainer is written to /tmp and run with subprocess). Then expA191's guard, unchanged,
# per member: A = bgunshui's best_validation_model.pt, B = the member, on A's exact validation candidate sets.
import json, os, sys, time, shutil, threading, subprocess
from pathlib import Path
T0 = time.time()
def log(*a): print(*a, flush=True)
IN = Path('/kaggle/input'); WK = Path('/kaggle/working')
SEEDS = [20261025, 20261026, 20261027, 20261028]
HOLD_H, REFIT_H = 3.25, 3.25          # kit budgets per stage; patience-4 early stopping usually ends the holdout sooner
NCPU = os.cpu_count() or 4; THR = max(1, NCPU // len(SEEDS))
log('ENV cpus', NCPU, 'threads per member', THR)

_hits = [h for h in sorted(IN.rglob('casmi_spectrum_model_v1/train.py')) if 'kit_staged' not in str(h)]
assert len(_hits) == 1, _hits
stage = WK / 'kit_staged'; shutil.copytree(_hits[0].parent, stage, dirs_exist_ok=True)
CACHE = [p.parent for p in IN.rglob('cfg_k1.json')]; assert len(CACHE) == 1, CACHE; CACHE = CACHE[0]
audit = json.load(open(CACHE / 'data_audit.json'))
assert len(audit['sources']) == 1 and audit['unique_external_only_identities'] == 0
assert audit['sources'][0]['sha256'] == '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'   # bgunshui's train.parquet
log('CACHE', CACHE, 'AUDIT spectra', audit['spectra'], 'molecules', audit['molecules'])

MEMBER = r'''
import json, os, sys, time, shutil
from pathlib import Path
stage, cache, out, seed, thr, hold_h, refit_h = sys.argv[1:8]
import torch
torch.set_num_threads(int(thr)); torch.set_num_interop_threads(2)
torch.set_num_threads = lambda n: None      # the kit hard-codes min(4, cpu_count) threads; keep ours
sys.path.insert(0, stage)
import train
cfg = json.load(open(Path(cache) / 'cfg_k1.json'))
cfg.update(work=cache, output=out, seed=int(seed), require_gpu=False, holdout_hours=float(hold_h), refit_hours=float(refit_h))
t = time.time()
result = train.run(cfg)
print('TRAIN_RESULT', json.dumps(result), flush=True)
o = Path(out); (o / 'training_result.json').write_text(json.dumps(result, indent=2))
shutil.copy2(Path(cache) / 'cfg_k1.json', o / 'config_used.json'); shutil.copy2(Path(cache) / 'data_audit.json', o / 'data_audit.json')
print('MEMBER_DONE', seed, round(time.time() - t), 's', flush=True)
'''
Path('/tmp/member.py').write_text(MEMBER)
(WK / 'logs').mkdir(exist_ok=True)
procs = {}
for s in SEEDS:
    env = dict(os.environ, OMP_NUM_THREADS=str(THR), MKL_NUM_THREADS=str(THR), PYTHONUNBUFFERED='1')
    for k in [k for k in env if k.startswith('TPU_') or k.startswith('XLA_') or k == 'PJRT_DEVICE']: env.pop(k)
    f = open(WK / 'logs' / f'member_{s}.log', 'w')
    procs[s] = (subprocess.Popen([sys.executable, '/tmp/member.py', str(stage), str(CACHE), str(WK / f'casmi_spectrum_model_m{s}'),
                                  str(s), str(THR), str(HOLD_H), str(REFIT_H)], stdout=f, stderr=subprocess.STDOUT, env=env), f)
    log('LAUNCHED member', s)

def tail(s, n=2):
    try: return ' | '.join(open(WK / 'logs' / f'member_{s}.log').read().strip().splitlines()[-n:])[-400:]
    except Exception as e: return repr(e)
last = 0
while any(p.poll() is None for p, _ in procs.values()):
    time.sleep(30)
    if time.time() - last > 600:
        last = time.time()
        for s in SEEDS: log(f'[{round(time.time() - T0)}s] m{s} rc={procs[s][0].poll()} :: {tail(s)}')
for s, (p, f) in procs.items():
    f.close(); log('MEMBER', s, 'rc', p.returncode, '::', tail(s, 3))
log('TRAIN_ALL_DONE', round(time.time() - T0), 's')

# ---- guard per member (expA191 code, CPU)
import numpy as np, pandas as pd, torch
torch.set_num_threads(NCPU)
sys.path.insert(0, str(stage))
import train  # noqa: E402
from model import SpectrumCandidateModel  # noqa: E402
cfg = json.load(open(CACHE / 'cfg_k1.json')); cfg['work'] = str(CACHE)
A = [p.parent for p in IN.rglob('best_validation_model.pt') if 'casmi_spectrum_model_ours_v2' in str(p)]
assert len(A) == 1, A; A = A[0]
dev = torch.device('cpu')
data = train.Data(cfg); mol, spec = data.mol, data.spec
compkeys = sorted(set(spec.key.values[spec.source.values == 0]))
assert len(compkeys) == 273833, len(compkeys)
keyidx = {k: i for i, k in enumerate(mol.key.values)}
cand = np.load(A / 'validation_candidates.npz'); predA = pd.read_csv(A / 'validation_predictions.csv')
vids = [int(i) for i in cand.files]; vkeys = [compkeys[i] for i in vids]
assert set(vkeys) == set(predA.key), 'A candidate indices do not map to A validation keys'
repA = dict(zip(predA.key, predA['rank']))
assert all(mol.split.values[keyidx[k]] == 'validation' for k in vkeys), 'holdout differs from A'
env = set(json.load(open(CACHE / 'enveda_keys.json')))
def load(path):
    m = SpectrumCandidateModel(cfg).to(dev); m.load_state_dict(torch.load(path, map_location=dev)['state_dict']); m.eval(); return m
def ranks(m):
    src = spec.source.values; out = {}
    with torch.inference_mode():
        for i, k in zip(vids, vkeys):
            ids = cand[str(i)]; ib = keyidx[k]; sr = data.by_mol[ib]; sr = sr[src[sr] == 0]
            fp = torch.tensor(np.asarray(data.fp[[keyidx[compkeys[j]] for j in ids]]), device=dev, dtype=torch.float32)
            zs = 0; ps = 0; n = 0
            for st in range(0, len(sr), cfg['batch_size']):
                b = sr[st:st + cfg['batch_size']]; z, p = m.encode_spectra(*data.batch(b, dev)); zs = zs + z.sum(0); ps = ps + p.sum(0); n += len(b)
            sc = ((m.encode_molecules(fp) @ (zs / n)) / cfg['temperature'] + cfg['fp_score_weight'] * (fp @ (ps / n)) / cfg['fp_bits']).cpu().numpy()
            out[k] = 1 + int(np.sum(sc[1:] >= sc[0]))
    return out
rA = ranks(load(A / 'best_validation_model.pt'))
F = pd.DataFrame(dict(key=vkeys)); F['rank_A'] = F.key.map(rA); F['rank_A_reported'] = F.key.map(repA)
F['enveda'] = F.key.isin(env); F['rr_A'] = np.where(F.rank_A <= 25, 1 / F.rank_A, 0.)
self_match = float((F.rank_A == F.rank_A_reported).mean())
log('SELF_MATCH', self_match)
def boot(d, seed=194):
    rng = np.random.default_rng(seed); bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
    return dict(n=int(len(d)), mean=float(d.mean()), ci90=[float(np.quantile(bs, .05)), float(np.quantile(bs, .95))],
                wins=int((d > 0).sum()), losses=int((d < 0).sum()))
readings = {}
for s in SEEDS:
    b = WK / f'casmi_spectrum_model_m{s}' / 'best_validation_model.pt'
    if not (b.exists() and (b.parent / 'final_model.pt').exists()):
        readings[s] = dict(missing=True, PASS=False); log('GUARD', s, 'missing model files'); continue
    r = ranks(load(b)); F[f'rank_{s}'] = F.key.map(r); F[f'rr_{s}'] = np.where(F[f'rank_{s}'] <= 25, 1 / F[f'rank_{s}'], 0.)
    d = (F[f'rr_{s}'] - F.rr_A).values
    rd = dict(void=self_match < 0.99, A_mrr=float(F.rr_A.mean()), B_mrr=float(F[f'rr_{s}'].mean()),
              R1=boot(d[F.enveda.values]), R2=boot(d),
              training=json.load(open(b.parent / 'training_result.json')))
    rd['PASS'] = bool(not rd['void'] and rd['R1']['mean'] >= -0.005 and rd['R2']['mean'] >= -0.005)   # D-2026-11-02-09 guard
    readings[s] = rd; log('GUARD', s, json.dumps({k: v for k, v in rd.items() if k != 'training'}))
F.to_csv(WK / 'exp194_per_molecule.csv', index=False)
json.dump(dict(self_match=self_match, members=readings), open(WK / 'exp194_reading.json', 'w'), indent=1)
log('EXP194_DONE', round(time.time() - T0), 's', 'PASS', [s for s in SEEDS if readings[s].get('PASS')])
