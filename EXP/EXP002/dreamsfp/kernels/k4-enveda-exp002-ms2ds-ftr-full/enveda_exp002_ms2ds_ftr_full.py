FORCE_SMOKE = False
"""expA175 (D-2026-10-24-28): MS2DeepScore fine-tune with a LISTWISE retrieval objective. Everything as expA173 (ms2ds_finetune.py: data, NP-example exclusion, 3 % held-out structures, tensoriser, evaluation, outputs) except the training step: 64 anchors x 16 candidates (8 of 64 nearest daylight neighbours + 8 random training structures within +-200 Da), loss = cross-entropy from softmax(Tanimoto / 0.05) to softmax(cosine / 0.05) + MSE(cosine, Tanimoto); lr 1e-4, 20,000 steps.
expA173 (pairwise MSE) plateaued at retrieval best-of-6 0.384 (pretrained 0.367).
"""
"""MS2DeepScore in-domain fine-tune (lab v11 candidate): continue training the public dual-mode model on train.parquet.

Start: MS2DeepScore dual-mode model (Zenodo 17826815, CC BY 4.0; GNPS / MassBank / MoNA / MSnLib, Apache-2.0 code).
Data: the competition spectrum cache (casmi26-spec-cache, built by casmi.build from train.parquet), structures from
casmi26-v2-pool train_structs.parquet. Excluded from training: every enveda-np-examples structure and spectrum (the lab
queries). 3 % of the remaining structures (seed 0) are held out for validation.
Recipe = the model's own settings.json: Tanimoto of RDKit daylight 4096-bit fingerprints as the target, MSE on the cosine
of the two embeddings, pairs balanced over ten Tanimoto bins, the same three augmentations (low peak removal, intensity
jitter, noise peaks); fine-tuning learning rate 5e-5 (pre-training 2.5e-4), warm-up then cosine decay.
Validation (pre-registered reading in DECISION_LOG): on held-out structures, (a) RMSE of the predicted Tanimoto on 20,000
fixed pairs, overall and per bin; (b) retrieval: one enveda-180 timsTOF spectrum per held-out structure as the query
against one representative spectrum per (training structure, polarity, library) within +-200 Da; mean Tanimoto of the
top-1 retrieved structure and mean best Tanimoto among the top 6, pretrained vs fine-tuned.
Outputs (/kaggle/working/ms2ds_ft): model_ft.pt (state_dict), idx.npy + emb.npy (fine-tuned embeddings of the stage-1
spectrum set: library representatives + NP lab queries), train_log.json; small copies in /kaggle/working/dfp_out.
usage: python ms2ds_finetune.py [--steps N] [--smoke]
"""
import os, sys, time, json, glob, math, argparse, subprocess, urllib.request

T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)


ap = argparse.ArgumentParser()
ap.add_argument('--steps', type=int, default=20000)
ap.add_argument('--bs', type=int, default=64)
ap.add_argument('--lr', type=float, default=1e-4)
ap.add_argument('--warm', type=int, default=1000)
ap.add_argument('--eval_every', type=int, default=4000)
ap.add_argument('--smoke', action='store_true')
A, _ = ap.parse_known_args()
if A.smoke or globals().get('FORCE_SMOKE'):
    A.steps, A.eval_every, A.warm = 300, 150, 50
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'ms2deepscore==2.11.0', 'onnxruntime'], check=True)
import numpy as np                                   # noqa: E402
import pandas as pd                                  # noqa: E402
import torch                                         # noqa: E402
from rdkit import Chem, RDLogger                     # noqa: E402
RDLogger.DisableLog('rdApp.*')
dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
log('torch', torch.__version__, '| device', dev, '| args', vars(A))
OUT = '/kaggle/working/ms2ds_ft'
os.makedirs(OUT, exist_ok=True)
os.makedirs('/kaggle/working/dfp_out', exist_ok=True)
MP = '/tmp/ms2deepscore_model.pt'
URL = 'https://zenodo.org/records/17826815/files/ms2deepscore_model.pt?download=1'
for attempt in range(6):
    try:
        urllib.request.urlretrieve(URL, MP)
        break
    except Exception as exc:
        log('download retry', attempt, type(exc).__name__, exc)
        time.sleep(30)
from ms2deepscore.models import load_model           # noqa: E402
from ms2deepscore.tensorize_spectra import tensorize_spectra   # noqa: E402
from matchms import Spectrum                         # noqa: E402
model = load_model(MP)
S = model.model_settings
assert (S.min_mz, S.max_mz, S.mz_bin_width, S.intensity_scaling) == (10, 1000, 0.1, 0.5), 'unexpected binning settings'
assert S.fingerprint_type == 'daylight' and int(S.fingerprint_nbits) == 4096, (S.fingerprint_type, S.fingerprint_nbits)
NBIN = int(round((S.max_mz - S.min_mz) / S.mz_bin_width))


def find(name):
    c = sorted(glob.glob(f'/kaggle/input/**/{name}', recursive=True), key=len)
    assert c, name
    return c[0]


off = np.load(find('spec_off.npy'))
MZ = np.load(find('spec_mz.npy'))                    # in RAM: random access during training (smoke: mmap page faults)
IT = np.load(find('spec_it.npy'))
meta = pd.read_parquet(find('spec_meta.parquet'), columns=['sid', 'lib', 'mode', 'precursor_mz', 'n_clean'])
SID = meta.sid.values.astype(np.int64)
LIB = meta.lib.values.astype(np.int64)
MODE = meta['mode'].values.astype(np.int8)
PREC = meta.precursor_mz.values.astype(np.float64)
NCL = meta.n_clean.values.astype(np.int32)
st = pd.read_parquet(find('train_structs.parquet'), columns=['sid', 'smiles', 'mass'])
assert np.array_equal(st.sid.values, np.arange(len(st))), 'train_structs sid must equal the row number'
SMI = st.smiles.values
SMASS = st.mass.values.astype(np.float64)
NP_LIB = 9                                            # casmi.build.LIBS index of 'enveda-np-examples'
EX = np.zeros(len(st), bool)
EX[np.unique(SID[(LIB == NP_LIB) & (SID >= 0)])] = True
Q = pd.read_parquet(find('sim1x_oof_np_nplib.parquet'))
Qnp = Q[(Q.fold == 'np') & (Q.regime == 'c3')]
EX[np.unique(Qnp.sid.values.astype(np.int64))] = True
ok = (SID >= 0) & np.isfinite(PREC) & (NCL >= 3)
ok &= ~EX[np.clip(SID, 0, None)]
log('spectra', len(SID), '| usable for training / reps', int(ok.sum()), '| excluded NP-example structures', int(EX.sum()))
rng = np.random.default_rng(0)
S_ALL = np.unique(SID[ok])
va_mask = rng.random(len(S_ALL)) < 0.03
S_VA, S_TR = S_ALL[va_mask], S_ALL[~va_mask]
IS_TR = np.zeros(len(st), bool); IS_TR[S_TR] = True
IS_VA = np.zeros(len(st), bool); IS_VA[S_VA] = True
log('structures with spectra', len(S_ALL), '| train', len(S_TR), '| held out', len(S_VA))
# spectra per structure (CSR over usable spectra)
us = np.where(ok)[0]
us = us[np.argsort(SID[us], kind='stable')]
s_sid = SID[us]
st_lo = np.searchsorted(s_sid, np.arange(len(st)), 'left')
st_hi = np.searchsorted(s_sid, np.arange(len(st)), 'right')


def rand_spec(s, r):
    a, b = st_lo[s], st_hi[s]
    return int(us[a + r.integers(b - a)])


# ---- daylight 4096 fingerprints (RDKFingerprint, as ms2deepscore's fingerprint_type 'daylight')
from multiprocessing import Pool                     # noqa: E402


def fp_one(smi):
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    return np.packbits(np.frombuffer(Chem.RDKFingerprint(m, fpSize=4096).ToBitString().encode(), np.uint8) - 48)


t1 = time.time()
with Pool(os.cpu_count() or 4) as pool:
    fps = pool.map(fp_one, list(SMI[S_ALL]), chunksize=2000)
good = np.array([f is not None for f in fps])
FPP = np.zeros((len(st), 512), np.uint8)
for s, f in zip(S_ALL[good], [f for f in fps if f is not None]):
    FPP[s] = f
HASFP = np.zeros(len(st), bool); HASFP[S_ALL[good]] = True
S_TR = S_TR[HASFP[S_TR]]; S_VA = S_VA[HASFP[S_VA]]
log('fingerprints', int(good.sum()), 'of', len(S_ALL), f'{time.time() - t1:.0f}s')
POP = np.unpackbits(FPP, axis=1).sum(1).astype(np.float32)
enc = model.encoder.to(dev)


def tanimoto_pairs(a, b):
    x = np.unpackbits(FPP[a] & FPP[b], axis=1).sum(1).astype(np.float32)
    return x / np.maximum(POP[a] + POP[b] - x, 1.0)


# ---- top-64 daylight neighbours (among TRAINING structures) of every training and held-out structure (GPU, fp16 counts)
K_NB = 64
ROWS = np.concatenate([S_TR, S_VA])
XG = torch.from_numpy(np.unpackbits(FPP[S_TR], axis=1)).to(dev, torch.float16)
PG = torch.from_numpy(POP[S_TR]).to(dev)
NB_I = np.zeros((len(ROWS), K_NB), np.int64); NB_T = np.zeros((len(ROWS), K_NB), np.float32)
t1 = time.time()
CH = 2048
for a in range(0, len(ROWS), CH):
    b = min(len(ROWS), a + CH)
    XR = torch.from_numpy(np.unpackbits(FPP[ROWS[a:b]], axis=1)).to(dev, torch.float16)
    PR = torch.from_numpy(POP[ROWS[a:b]]).to(dev)
    c = (XR @ XG.T).float()
    t = c / (PR[:, None] + PG[None, :] - c).clamp(min=1.0)
    self_r = np.arange(a, b); self_r = self_r[self_r < len(S_TR)]          # a training row's own column = its row
    if len(self_r):
        t[torch.from_numpy(self_r - a).to(dev), torch.from_numpy(self_r).to(dev)] = -1.0
    v, i = torch.topk(t, K_NB, dim=1)
    NB_I[a:b] = S_TR[i.cpu().numpy()]; NB_T[a:b] = v.cpu().numpy()
del XG, PG, XR, PR, c, t
if dev.type == 'cuda':
    torch.cuda.empty_cache()
TR_POS = np.full(len(st), -1, np.int64); TR_POS[ROWS] = np.arange(len(ROWS))
log('neighbour table', NB_I.shape, f'{time.time() - t1:.0f}s', '| median top-1 Tanimoto', float(np.median(NB_T[:, 0])))
BINS = np.array(S.same_prob_bins, np.float64)
BINS = BINS[np.argsort(BINS[:, 0])]


def sample_pairs(n, r, pool_s):
    """Anchors from pool_s; partner by a uniformly chosen Tanimoto bin (neighbour table for high bins, best of 8 random
    training structures otherwise); label = exact daylight Tanimoto."""
    an = pool_s[r.integers(len(pool_s), size=n)]
    pa = np.empty(n, np.int64)
    for k in range(n):
        lo, hi = BINS[r.integers(len(BINS))]
        p = TR_POS[an[k]]
        if p >= 0 and lo >= 0.45:
            tv = NB_T[p]; sel = np.where((tv >= lo) & (tv < hi))[0]
            j = sel[r.integers(len(sel))] if len(sel) else int(np.argmin(np.abs(tv - 0.5 * (lo + hi))))
            pa[k] = NB_I[p, j]
        else:
            cand = S_TR[r.integers(len(S_TR), size=8)]
            cand = cand[cand != an[k]] if (cand != an[k]).any() else cand
            tv = tanimoto_pairs(np.full(len(cand), an[k]), cand)
            pa[k] = cand[int(np.argmin(np.abs(tv - 0.5 * (lo + hi))))]
    return an, pa, tanimoto_pairs(an, pa)


def peaks(i):
    a, b = int(off[i]), int(off[i + 1])
    m = np.asarray(MZ[a:b], np.float64); x = np.asarray(IT[a:b], np.float64)
    k = np.isfinite(m) & np.isfinite(x) & (x > 0)
    m, x = m[k], x[k]
    if len(x):
        x = x / x.max()
    return m, x


def augment(m, x, prec, r):
    if len(x) == 0:
        return m, x
    low = np.where(x < 0.2)[0]
    if len(low):
        drop = r.random(len(low)) < r.random() * 0.2 * len(x) / max(1, len(low))
        keep = np.ones(len(x), bool); keep[low[drop]] = False
        m, x = m[keep], x[keep]
    x = x * (1.0 + r.uniform(-0.2, 0.2, size=len(x)))
    nn_ = r.integers(0, 11)
    if nn_:
        m = np.concatenate([m, r.uniform(S.min_mz, max(S.min_mz + 1.0, prec), size=nn_)])
        x = np.concatenate([x, r.uniform(0.0, 0.02, size=nn_)])
    x = np.clip(x, 0.0, None)
    return m, x / max(x.max(), 1e-9)


def tensorize(idx, r=None):
    ms, xs, rw = [], [], []
    M = np.zeros((len(idx), 2), np.float32)
    for k, i in enumerate(idx):
        m, x = peaks(i)
        if r is not None:
            m, x = augment(m, x, PREC[i], r)
        sel = (m >= S.min_mz) & (m < S.max_mz)
        ms.append(m[sel]); xs.append(x[sel]); rw.append(np.full(int(sel.sum()), k, np.int64))
        M[k, 0] = 1.0 if MODE[i] > 0 else 0.0
        M[k, 1] = PREC[i] / 1000.0
    m = np.concatenate(ms) if ms else np.zeros(0)
    x = np.concatenate(xs) if xs else np.zeros(0)
    flat = np.concatenate(rw) * NBIN + ((m - S.min_mz) / S.mz_bin_width).astype(np.int64)
    X = torch.zeros(len(idx) * NBIN, dtype=torch.float32, device=dev)
    if len(flat):
        X.scatter_reduce_(0, torch.from_numpy(flat).to(dev), torch.from_numpy((x ** S.intensity_scaling).astype(np.float32)).to(dev),
                          reduce='amax', include_self=True)
    return X.view(len(idx), NBIN), torch.from_numpy(M).to(dev)


# ---- the hand-written tensoriser must reproduce ms2deepscore's (binning, metadata order) exactly
chk = rng.choice(us, 200, replace=False)
spx = []
for i in chk:
    m, x = peaks(i)
    o = np.argsort(m, kind='stable'); m, x = m[o], x[o]
    kk = np.ones(len(m), bool); kk[1:] = np.diff(m) > 0
    spx.append(Spectrum(mz=m[kk], intensities=x[kk], metadata_harmonization=False,
                        metadata={'precursor_mz': float(PREC[i]), 'ionmode': 'positive' if MODE[i] > 0 else 'negative'}))
Xr, Mr = tensorize_spectra(spx, S)
Xm, Mm = tensorize(chk)
Xm, Mm = Xm.cpu(), Mm.cpu()
log('tensoriser check: max |dX|', float((Xr - Xm).abs().max()), '| max |dM|', float((Mr - Mm).abs().max()))
assert float((Xr - Xm).abs().max()) < 1e-5 and float((Mr - Mm).abs().max()) < 1e-6, 'tensoriser mismatch'


@torch.no_grad()
def embed(idx, bs=1024):
    enc.eval()
    out = np.empty((len(idx), int(S.embedding_dim)), np.float32)
    for a in range(0, len(idx), bs):
        X, M = tensorize(idx[a:a + bs])
        e = enc(X, M).float()
        out[a:a + len(X)] = torch.nn.functional.normalize(e, dim=1).cpu().numpy()
    return out


# ---- fixed validation pairs (held-out anchors; partners from all structures) and the retrieval set
rv = np.random.default_rng(1)
va_a, va_b, va_t = sample_pairs(4000 if A.smoke else 20000, rv, S_VA)
va_ia = np.array([rand_spec(s, rv) for s in va_a]); va_ib = np.array([rand_spec(s, rv) for s in va_b])
grp = (SID[us] * 2 + (MODE[us] > 0)) * 16 + LIB[us]
o = np.lexsort((-NCL[us], grp)); g = grp[o]
first = np.ones(len(o), bool); first[1:] = g[1:] != g[:-1]
REP = us[o[first]]
REP_TR = REP[IS_TR[SID[REP]]]
REP_TR = REP_TR[np.argsort(SMASS[SID[REP_TR]], kind='stable')]
REP_M = SMASS[SID[REP_TR]]
qv = [s for s in S_VA if any(LIB[us[st_lo[s]:st_hi[s]]] == 0)]
qv = np.array(qv[:150 if A.smoke else 1500], np.int64)
q_spec = np.array([int(us[st_lo[s]:st_hi[s]][LIB[us[st_lo[s]:st_hi[s]]] == 0][0]) for s in qv], np.int64)
log('validation pairs', len(va_t), '| retrieval queries (timsTOF, held out)', len(qv), '| training representatives', len(REP_TR))


def evaluate(tag):
    t1 = time.time()
    ea = embed(va_ia); eb = embed(va_ib)
    pred = (ea * eb).sum(1)
    err = pred - va_t
    per = {}
    for lo, hi in BINS:
        s_ = (va_t >= lo) & (va_t < hi)
        if s_.any():
            per[f'{lo:.1f}'] = round(float(np.sqrt((err[s_] ** 2).mean())), 4)
    er = embed(REP_TR); eq = embed(q_spec)
    top1, top6 = [], []
    for k, s in enumerate(qv):
        lo = np.searchsorted(REP_M, SMASS[s] - 200.0, 'left'); hi = np.searchsorted(REP_M, SMASS[s] + 200.0, 'right')
        if hi <= lo:
            continue
        sc = er[lo:hi] @ eq[k]
        cs = SID[REP_TR[lo:hi]]
        o_ = np.argsort(-sc, kind='stable')
        uniq = list(dict.fromkeys(cs[o_[:400]].tolist()))[:6]
        tt = tanimoto_pairs(np.full(len(uniq), s), np.array(uniq, np.int64))
        top1.append(float(tt[0])); top6.append(float(tt.max()))
    res = dict(tag=tag, rmse=round(float(np.sqrt((err ** 2).mean())), 4), rmse_per_bin=per,
               retrieval_top1_tan=round(float(np.mean(top1)), 4), retrieval_best6_tan=round(float(np.mean(top6)), 4),
               retrieval_n=len(top1), sec=round(time.time() - t1, 1))
    log('EVAL', json.dumps(res))
    return res


hist = [evaluate('pretrained')]
M_LIST, K_NB_LIST, TAU_S, TAU_T, LAM_MSE = 16, 8, 0.05, 0.05, 1.0
_tro = np.argsort(SMASS[S_TR], kind='stable'); TR_SORTED = S_TR[_tro]; TR_SM = SMASS[TR_SORTED]


def sample_lists(n, r):
    """n anchors; per anchor 8 of its 64 nearest daylight neighbours + 8 random training structures within +-200 Da;
    exact daylight Tanimoto of every (anchor, candidate) pair."""
    an = S_TR[r.integers(len(S_TR), size=n)]
    cd = np.empty((n, M_LIST), np.int64)
    for i, s in enumerate(an):
        p = TR_POS[s]
        nb = NB_I[p, r.choice(K_NB, K_NB_LIST, replace=False)]
        lo = np.searchsorted(TR_SM, SMASS[s] - 200.0, 'left'); hi = np.searchsorted(TR_SM, SMASS[s] + 200.0, 'right')
        w = TR_SORTED[lo + r.integers(0, hi - lo, size=M_LIST - K_NB_LIST)] if hi > lo else S_TR[r.integers(len(S_TR), size=M_LIST - K_NB_LIST)]
        c = np.concatenate([nb, w])
        c[c == s] = nb[0] if nb[0] != s else S_TR[(TR_POS[s] + 1) % len(S_TR)]
        cd[i] = c
    T = tanimoto_pairs(np.repeat(an, M_LIST), cd.reshape(-1)).reshape(n, M_LIST)
    return an, cd, T


opt = torch.optim.Adam(enc.parameters(), lr=A.lr)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / A.warm) * (0.5 * (1 + math.cos(math.pi * min(1.0, s / A.steps)))))
scaler = torch.amp.GradScaler('cuda', enabled=dev.type == 'cuda')
rt = np.random.default_rng(2)
t1 = time.time(); run = 0.0
for step in range(1, A.steps + 1):
    enc.train()
    an, cd, T = sample_lists(A.bs, rt)
    ia = np.array([rand_spec(s, rt) for s in an]); ic = np.array([rand_spec(s, rt) for s in cd.reshape(-1)])
    Xa, Ma = tensorize(ia, rt); Xc, Mc = tensorize(ic, rt)
    with torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=dev.type == 'cuda'):
        ea = enc(Xa, Ma); ec = enc(Xc, Mc)
    ea = torch.nn.functional.normalize(ea.float(), dim=1)
    ec = torch.nn.functional.normalize(ec.float(), dim=1).view(len(an), M_LIST, -1)
    s_ = torch.einsum('bd,bmd->bm', ea, ec)
    Tt = torch.from_numpy(T).to(dev)
    pt = torch.softmax(Tt / TAU_T, dim=1)
    loss = -(pt * torch.log_softmax(s_ / TAU_S, dim=1)).sum(1).mean() + LAM_MSE * torch.nn.functional.mse_loss(s_, Tt)
    opt.zero_grad(set_to_none=True)
    scaler.scale(loss).backward()
    scaler.step(opt); scaler.update(); sched.step()
    run = 0.98 * run + 0.02 * float(loss) if step > 1 else float(loss)
    if step % 500 == 0 or step == 1:
        log(f'step {step}/{A.steps} loss {run:.5f} lr {sched.get_last_lr()[0]:.2e} {(time.time() - t1) / step:.3f}s/step')
    if step % A.eval_every == 0 or step == A.steps:
        hist.append(evaluate(f'step{step}'))
        torch.save(model.state_dict(), f'{OUT}/model_ft.pt')
# ---- fine-tuned embeddings of the stage-1 spectrum set (library representatives + NP lab queries), same idx order
grp_all = (SID * 2 + (MODE > 0)) * 16 + LIB
o = np.lexsort((-NCL, grp_all)); g = grp_all[o]
first = np.ones(len(o), bool); first[1:] = g[1:] != g[:-1]
rep_all = np.sort(o[first])                          # Engine._reps over ALL spectra (as the stage-1 kernel)
ridx = np.union1d(rep_all, np.array(sorted({int(x) for r in Qnp.qidx for x in list(r)[:16]}), np.int64))
emb = embed(ridx).astype(np.float16)
np.save(f'{OUT}/idx.npy', ridx); np.save(f'{OUT}/emb.npy', emb)
summary = dict(args=vars(A), n_train_structs=int(len(S_TR)), n_val_structs=int(len(S_VA)), history=hist,
               n_emb=int(len(ridx)), wall_s=round(time.time() - T0, 1))
json.dump(summary, open(f'{OUT}/train_log.json', 'w'), indent=1)
json.dump(summary, open('/kaggle/working/dfp_out/ms2ds_ft_log.json', 'w'), indent=1)
log('done', json.dumps(hist[0]), json.dumps(hist[-1]))
