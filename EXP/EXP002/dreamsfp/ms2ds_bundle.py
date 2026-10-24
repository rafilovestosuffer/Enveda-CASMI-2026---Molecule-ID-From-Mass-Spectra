"""Offline MS2DeepScore bundle for internet-off scoring kernels (lab v10 follow-up, D-2026-10-24-22).

Runs on the SAME pinned docker image as child-060b (Python 3.12), internet on: resolves what `pip install
ms2deepscore==2.11.0 onnxruntime` would add to this image, downloads exactly those wheels (no torch / numpy that the image
already has), proves an index-free install from them, loads the dual-mode model (Zenodo 17826815, CC BY 4.0) and embeds
three test spectra. Output (/kaggle/working/ms2ds_bundle): wheels/*.whl, ms2deepscore_model.pt, manifest.json.
Scoring kernels then run: pip install --no-index --find-links <bundle>/wheels ms2deepscore==2.11.0 onnxruntime
"""
import os, sys, json, time, subprocess, urllib.request, glob

T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)


OUT = '/kaggle/working/ms2ds_bundle'
W = OUT + '/wheels'
os.makedirs(W, exist_ok=True)
log('python', sys.version)
REQ = ['ms2deepscore==2.11.0', 'onnxruntime']
subprocess.run([sys.executable, '-m', 'pip', 'install', '--dry-run', '--quiet', '--report', '/tmp/need.json'] + REQ, check=True)
need = [f"{x['metadata']['name']}=={x['metadata']['version']}" for x in json.load(open('/tmp/need.json'))['install']]
log('to install on this image:', need)
subprocess.run([sys.executable, '-m', 'pip', 'download', '--no-deps', '-d', W] + need, check=True)
log('wheels', sorted(os.path.basename(p) for p in glob.glob(W + '/*')))
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--find-links', W] + REQ, capture_output=True, text=True)
log('index-free install rc', r.returncode, r.stdout[-1500:], r.stderr[-1500:])
assert r.returncode == 0
MP = OUT + '/ms2deepscore_model.pt'
URL = 'https://zenodo.org/records/17826815/files/ms2deepscore_model.pt?download=1'
for attempt in range(6):
    try:
        urllib.request.urlretrieve(URL, MP)
        break
    except Exception as exc:
        log('download retry', attempt, type(exc).__name__, exc)
        time.sleep(30)
log('model file', os.path.getsize(MP))
import numpy as np                                   # noqa: E402
from ms2deepscore.models import load_model           # noqa: E402
from matchms import Spectrum                         # noqa: E402
model = load_model(MP)
sp = [Spectrum(mz=np.array([100.0, 150.5, 201.1]), intensities=np.array([0.2, 1.0, 0.5]), metadata_harmonization=False,
               metadata={'precursor_mz': 300.1, 'ionmode': md}) for md in ('positive', 'negative', 'positive')]
e = model.compute_embedding_array(sp, datatype='numpy', batch_size=8, progress_bar=False)
log('test embeddings', e.shape, float(np.linalg.norm(e[0])))
import torch                                         # noqa: E402
import pandas, numpy, matchms, ms2deepscore          # noqa: E402,F401
man = dict(python=sys.version.split()[0], torch=torch.__version__, numpy=numpy.__version__, pandas=pandas.__version__,
           matchms=matchms.__version__, ms2deepscore=ms2deepscore.__version__, wheels=sorted(os.listdir(W)), installed=need,
           model='zenodo 17826815 ms2deepscore_model.pt (CC BY 4.0)', model_bytes=os.path.getsize(MP),
           test_embedding_shape=list(e.shape), wall_s=round(time.time() - T0, 1))
json.dump(man, open(OUT + '/manifest.json', 'w'), indent=1)
os.makedirs('/kaggle/working/dfp_out', exist_ok=True)
json.dump(man, open('/kaggle/working/dfp_out/ms2ds_bundle_manifest.json', 'w'), indent=1)
log('done', man)
