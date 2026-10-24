"""MS2DeepScore plain-torch export + library representative embeddings for internet-off kernels (D-2026-10-24-25).

Internet-on CPU kernel. Loads the MS2DeepScore dual-mode model (Zenodo 17826815, CC BY 4.0; pip ms2deepscore==2.11.0,
Apache-2.0) and writes its encoder as plain tensors, so scoring kernels need neither matchms nor ms2deepscore:
    z = tanh(W2 @ relu(W1 @ [ionmode, precursor_mz / 1000, bins] + b1) + b2)
bins = 9,900 bins of 0.1 Da from m/z 10 to 1000, value = max(intensity ** 0.5) per bin, intensities normalised to max 1
(ms2deepscore's tensorize_spectra; checked equal below). The plain encoder is checked against the package encoder.
Then embeds one representative spectrum per (structure, polarity, library) of the competition spectrum cache, exactly as
Engine._reps chooses them, L2-normalised (cosine = dot).
Output (/kaggle/working/ms2ds_plain): encoder_plain.pt {W1, b1, W2, b2}, ms2ds_plain.json, rep_idx.npy (int64 spectrum
indices, sorted), rep_sid.npy (their structure ids, for an alignment check in the consumer), rep_emb.npy (float16).
"""
import os, sys, json, time, glob, subprocess, urllib.request

T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'ms2deepscore==2.11.0', 'onnxruntime'], check=True)
import numpy as np                                   # noqa: E402
import pandas as pd                                  # noqa: E402
import torch                                         # noqa: E402
torch.set_num_threads(os.cpu_count() or 4)
OUT = '/kaggle/working/ms2ds_plain'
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
model = load_model(MP).eval()
S = model.model_settings
enc = model.encoder.eval()
assert not S.train_binning_layer and list(S.base_dims) == [10000] and int(S.embedding_dim) == 500, (S.train_binning_layer, S.base_dims)
d0, em = enc.dense_layers[0], enc.embedding_layer
assert isinstance(d0[0], torch.nn.Linear) and isinstance(d0[1], torch.nn.ReLU), d0
assert isinstance(em[0], torch.nn.Linear) and isinstance(em[1], torch.nn.Tanh), em
W1, b1 = d0[0].weight.detach().float().contiguous(), d0[0].bias.detach().float().contiguous()
W2, b2 = em[0].weight.detach().float().contiguous(), em[0].bias.detach().float().contiguous()
NBIN = int(round((S.max_mz - S.min_mz) / S.mz_bin_width))
assert W1.shape == (10000, NBIN + 2) and W2.shape == (500, 10000), (W1.shape, W2.shape)
torch.save(dict(W1=W1, b1=b1, W2=W2, b2=b2), f'{OUT}/encoder_plain.pt')
CFG = dict(min_mz=float(S.min_mz), max_mz=float(S.max_mz), mz_bin_width=float(S.mz_bin_width), nbin=NBIN,
           intensity_scaling=float(S.intensity_scaling), metadata=['ionmode_positive_is_1', 'precursor_mz_div_1000'],
           layers=['linear+relu', 'linear+tanh'], model='zenodo 17826815 ms2deepscore_model.pt (CC BY 4.0)', package='ms2deepscore==2.11.0')
json.dump(CFG, open(f'{OUT}/ms2ds_plain.json', 'w'), indent=1)


def find(name):
    c = sorted(glob.glob(f'/kaggle/input/**/{name}', recursive=True), key=len)
    assert c, name
    return c[0]


off = np.load(find('spec_off.npy'))
MZ = np.load(find('spec_mz.npy'))
IT = np.load(find('spec_it.npy'))
meta = pd.read_parquet(find('spec_meta.parquet'), columns=['sid', 'lib', 'mode', 'precursor_mz', 'n_clean'])
SID = meta.sid.values.astype(np.int64); LIB = meta.lib.values.astype(np.int64)
MODE = meta['mode'].values.astype(np.int8); PREC = meta.precursor_mz.values.astype(np.float64)
NCL = meta.n_clean.values.astype(np.int32)
grp = (SID * 2 + (MODE > 0)) * 16 + LIB                # Engine._reps grouping (structure, polarity, library)
o = np.lexsort((-NCL, grp)); g = grp[o]
first = np.ones(len(o), bool); first[1:] = g[1:] != g[:-1]
REP = np.sort(o[first])
log('spectra', len(SID), '| representatives', len(REP))


def peaks(i):
    a, b = int(off[i]), int(off[i + 1])
    m = np.asarray(MZ[a:b], np.float64); x = np.asarray(IT[a:b], np.float64)
    k = np.isfinite(m) & np.isfinite(x) & (x > 0)
    m, x = m[k], x[k]
    if len(x):
        x = x / x.max()
    return m, x


def tensorize(idx):
    X = np.zeros(len(idx) * NBIN, np.float32)
    M = np.zeros((len(idx), 2), np.float32)
    fl, vl = [], []
    for k, i in enumerate(idx):
        m, x = peaks(i)
        sel = (m >= S.min_mz) & (m < S.max_mz)
        m, x = m[sel], x[sel]
        fl.append(k * NBIN + ((m - S.min_mz) / S.mz_bin_width).astype(np.int64)); vl.append((x ** S.intensity_scaling).astype(np.float32))
        M[k, 0] = 1.0 if MODE[i] > 0 else 0.0
        M[k, 1] = PREC[i] / 1000.0
    if fl:
        np.maximum.at(X, np.concatenate(fl), np.concatenate(vl))
    return torch.from_numpy(X.reshape(len(idx), NBIN)), torch.from_numpy(M)


@torch.no_grad()
def plain(X, M):
    h = torch.relu(torch.cat([M, X], 1) @ W1.T + b1)
    return torch.tanh(h @ W2.T + b2)


rng = np.random.default_rng(0)
chk = rng.choice(REP, 1000, replace=False)
spx = []
for i in chk:
    m, x = peaks(i)
    oo = np.argsort(m, kind='stable'); m, x = m[oo], x[oo]
    kk = np.ones(len(m), bool); kk[1:] = np.diff(m) > 0
    spx.append(Spectrum(mz=m[kk], intensities=x[kk], metadata_harmonization=False,
                        metadata={'precursor_mz': float(PREC[i]), 'ionmode': 'positive' if MODE[i] > 0 else 'negative'}))
Xr, Mr = tensorize_spectra(spx, S)
Xm, Mm = tensorize(chk)
dX, dM = float((Xr.float() - Xm).abs().max()), float((Mr.float() - Mm).abs().max())
with torch.no_grad():
    er = enc(Xr.float(), Mr.float())
ep = plain(Xm, Mm)
dE = float((er - ep).abs().max())
log('checks: max |dX|', dX, '| max |dM|', dM, '| max |d embedding| package vs plain', dE)
assert dX < 1e-5 and dM < 1e-6 and dE < 1e-4, (dX, dM, dE)
emb = np.empty((len(REP), 500), np.float16)
t1 = time.time()
for a in range(0, len(REP), 2048):
    X, M = tensorize(REP[a:a + 2048])
    e = torch.nn.functional.normalize(plain(X, M), dim=1)
    emb[a:a + len(X)] = e.numpy().astype(np.float16)
    if (a // 2048) % 25 == 0:
        log(f'{a + len(X)}/{len(REP)}', f'{time.time() - t1:.0f}s')
np.save(f'{OUT}/rep_idx.npy', REP); np.save(f'{OUT}/rep_sid.npy', SID[REP]); np.save(f'{OUT}/rep_emb.npy', emb)
info = dict(cfg=CFG, n_rep=int(len(REP)), checks=dict(dX=dX, dM=dM, dE=dE), wall_s=round(time.time() - T0, 1))
json.dump(info, open('/kaggle/working/dfp_out/ms2ds_export_info.json', 'w'), indent=1)
log('done', json.dumps(info))
