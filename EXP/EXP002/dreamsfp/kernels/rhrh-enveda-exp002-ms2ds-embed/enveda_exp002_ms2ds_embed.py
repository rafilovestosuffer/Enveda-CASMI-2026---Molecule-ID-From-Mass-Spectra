"""MS2DeepScore embeddings of engine 1's library representative spectra and the NP-example lab queries (lab v10 stage 1).

Model: MS2DeepScore dual-mode model (Zenodo record 17826815, CC BY 4.0, de Jonge et al.), trained on GNPS, MassBank, MoNA
and MSnLib with the public matchms / ms2deepscore code (Apache-2.0); no NIST data (host ruling, discussion 751373: models
trained only on public libraries are allowed). Code: pip ms2deepscore==2.11.0 (internet-on lab kernel only).

Embeds, from the competition spectrum cache used by engine 1 (casmi26-spec-cache):
  * one representative spectrum per (structure, polarity, library), exactly as Engine._reps (most cleaned peaks);
  * the first 16 spectra of every NP-example class-3 lab query (sim1x fold np, regime c3), as the labs read them.
Output (/kaggle/working/ms2ds_out): idx.npy (int64 spectrum indices, sorted), emb.npy (float16, L2-normalised rows, so
cosine = dot), info.json. Never downloaded to the laptop; later kernels attach this kernel's output.
"""
import os, sys, time, json, glob, subprocess, urllib.request

T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'ms2deepscore==2.11.0', 'onnxruntime'], check=True)
import numpy as np                                  # noqa: E402
import pandas as pd                                 # noqa: E402
import torch                                        # noqa: E402
log('torch', torch.__version__, '| cuda', torch.cuda.is_available())
OUT = '/kaggle/working/ms2ds_out'
os.makedirs(OUT, exist_ok=True)
MP = '/tmp/ms2deepscore_model.pt'
URL = 'https://zenodo.org/records/17826815/files/ms2deepscore_model.pt?download=1'
for attempt in range(6):
    try:
        urllib.request.urlretrieve(URL, MP)
        break
    except Exception as exc:
        log('download retry', attempt, type(exc).__name__, exc)
        time.sleep(30)
log('model file', os.path.getsize(MP))
from ms2deepscore.models import load_model           # noqa: E402
from matchms import Spectrum                         # noqa: E402
model = load_model(MP)
S = model.model_settings
SET = {k: (str(getattr(S, k)) if hasattr(S, k) else None) for k in
       ('embedding_dim', 'min_mz', 'max_mz', 'mz_bin_width', 'intensity_scaling', 'additional_metadata', 'base_dims')}
log('settings', SET)


def find(name):
    c = sorted(glob.glob(f'/kaggle/input/**/{name}', recursive=True))
    assert c, name
    return c[0]


off = np.load(find('spec_off.npy'))
mz = np.load(find('spec_mz.npy'), mmap_mode='r')
it = np.load(find('spec_it.npy'), mmap_mode='r')
meta = pd.read_parquet(find('spec_meta.parquet'), columns=['sid', 'lib', 'mode', 'precursor_mz', 'n_clean'])
sid = meta.sid.values.astype(np.int64)
lib = meta.lib.values.astype(np.int64)
mode = meta['mode'].values.astype(np.int8)
prec = meta.precursor_mz.values.astype(np.float64)
ncl = meta.n_clean.values.astype(np.int32)
log('spectra', len(sid), '| peaks', len(mz), mz.dtype)

grp = (sid * 2 + (mode > 0)) * 16 + lib                # Engine._reps grouping (structure, polarity, library)
order = np.lexsort((-ncl, grp))
g = grp[order]
first = np.ones(len(order), bool)
first[1:] = g[1:] != g[:-1]
rep = np.sort(order[first])
Q = pd.read_parquet(find('sim1x_oof_np_nplib.parquet'))
Q = Q[(Q.fold == 'np') & (Q.regime == 'c3')]
qidx = np.array(sorted({int(x) for r in Q.qidx for x in list(r)[:16]}), np.int64)
idx = np.union1d(rep, qidx)
log('representatives', len(rep), '| lab query spectra', len(qidx), '| to embed', len(idx))


def spectrum(i):
    a, b = int(off[i]), int(off[i + 1])
    m = np.asarray(mz[a:b], np.float64)
    x = np.asarray(it[a:b], np.float64)
    ok = np.isfinite(m) & np.isfinite(x) & (x > 0)
    m, x = m[ok], x[ok]
    if len(m):
        o = np.argsort(m, kind='stable')
        m, x = m[o], x[o]
        keep = np.ones(len(m), bool)
        keep[1:] = np.diff(m) > 0                     # strictly increasing m/z (first of exact duplicates)
        m, x = m[keep], x[keep]
        x = x / x.max()
    return Spectrum(mz=m, intensities=x, metadata_harmonization=False,
                    metadata={'precursor_mz': float(prec[i]), 'ionmode': 'positive' if mode[i] > 0 else 'negative'})


emb = np.empty((len(idx), int(S.embedding_dim)), np.float16)
n_empty = 0
CH = 50000
for a in range(0, len(idx), CH):
    t1 = time.time()
    sp = [spectrum(int(i)) for i in idx[a:a + CH]]
    n_empty += sum(1 for s in sp if len(s.peaks.mz) == 0)
    e = model.compute_embedding_array(sp, datatype='numpy', batch_size=2048, progress_bar=False)
    e = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
    emb[a:a + len(sp)] = e.astype(np.float16)
    log(f'{a + len(sp)}/{len(idx)}', f'{time.time() - t1:.1f}s / chunk')
np.save(f'{OUT}/idx.npy', idx)
np.save(f'{OUT}/emb.npy', emb)
info = dict(n=int(len(idx)), n_rep=int(len(rep)), n_query=int(len(qidx)), n_empty=int(n_empty), dim=int(emb.shape[1]),
            settings=SET, model='zenodo 17826815 ms2deepscore_model.pt', package='ms2deepscore==2.11.0',
            wall_s=round(time.time() - T0, 1))
json.dump(info, open(f'{OUT}/info.json', 'w'), indent=1)
os.makedirs('/kaggle/working/dfp_out', exist_ok=True)
json.dump(info, open('/kaggle/working/dfp_out/ms2ds_info.json', 'w'), indent=1)
log('done', info)
