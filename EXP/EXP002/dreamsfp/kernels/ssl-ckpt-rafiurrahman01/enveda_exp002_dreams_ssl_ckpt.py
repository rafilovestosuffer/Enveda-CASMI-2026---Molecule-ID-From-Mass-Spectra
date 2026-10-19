# Cache the official DreaMS self-supervised checkpoint (Bushuiev et al., Nat Biotechnol 2025; Zenodo 10997887, CC BY 4.0;
# Hugging Face roman-bushuiev/DreaMS, MIT) as this kernel's output, so TPU / GPU training kernels attach it instead of
# downloading 1.4 GB each time. md5 and size checked against the Zenodo listing.
import os, hashlib, time, urllib.request
T0 = time.time()
OUT = '/kaggle/working/ssl_model.ckpt'
MD5 = '4deee91dd4486c2b6cbcde1f200b8f50'; SIZE = 1392710212
URLS = ['https://huggingface.co/roman-bushuiev/DreaMS/resolve/main/ssl_model.ckpt',
        'https://zenodo.org/records/10997887/files/ssl_model.ckpt?download=1']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()
for u in URLS:
    try:
        print('downloading', u, flush=True); urllib.request.urlretrieve(u, OUT)
        if os.path.getsize(OUT) == SIZE and md5(OUT) == MD5:
            print('ok', u, f'{time.time() - T0:.0f}s', flush=True); break
        print('mismatch', os.path.getsize(OUT), flush=True)
    except Exception as e:
        print('failed', u, repr(e), flush=True)
assert os.path.getsize(OUT) == SIZE and md5(OUT) == MD5
open('/kaggle/working/LICENSE_NOTE.txt', 'w').write('ssl_model.ckpt: DreaMS self-supervised weights, Bushuiev R. et al., '
    'Nat Biotechnol (2025); Zenodo 10997887 (CC BY 4.0), Hugging Face roman-bushuiev/DreaMS (MIT). Unmodified.\n')
print('done', f'{time.time() - T0:.0f}s')
