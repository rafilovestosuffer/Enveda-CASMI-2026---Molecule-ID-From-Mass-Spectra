"""D-2026-10-20-07 step 1: the substituent library for the SWAP generator.

Every pool structure (casmi26-v2-pool pool_meta: train + COCONUT + other, 710,701) is cut at every single acyclic bond
(RDKit rdMMPA.FragmentMol, maxCuts=1); the smaller side (<= MAXH heavy atoms, not larger than the other side) is kept
with its attachment point [*:1]. Output (parquet): sub (canonical fragment SMILES), mass (exact mass with [*:1] -> H),
n_src (distinct source structures), src_keys (up to 3 pool keys, so a lab query can drop substituents whose only source
is its own truth). Structures, not labels.
usage: python swaplib_build.py --cfg cfg.json  (keys: pool, out_dir, workers)
"""
import os, sys, json, time, argparse, subprocess
import multiprocessing as mp
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); A = ap.parse_args()
C = json.load(open(A.cfg))
T0 = time.time()
MAXH = int(C.get('maxh', 30))
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)
try:
    import rdkit
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
except (ImportError, AssertionError):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3'], check=True)


def heavy_of(smi):
    s = smi.replace('Cl', 'X').replace('Br', 'Y')
    return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')


def work(chunk):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMMPA
    RDLogger.DisableLog('rdApp.*')
    out = {}
    for key, smi in chunk:
        m = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
        if m is None or m.GetNumHeavyAtoms() > 120:
            continue
        try:
            fr = rdMMPA.FragmentMol(m, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        seen = set()
        for core, chains in fr:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            a, b = parts
            ha, hb = heavy_of(a), heavy_of(b)
            small, hs, hl = (a, ha, hb) if ha <= hb else (b, hb, ha)
            if hs > MAXH or small in seen:
                continue
            seen.add(small)
            v = out.get(small)
            if v is None:
                out[small] = [1, [key]]
            else:
                v[0] += 1
                if len(v[1]) < 3:
                    v[1].append(key)
    return out


if __name__ == '__main__':
    os.makedirs(C['out_dir'], exist_ok=True)
    pm = pd.read_parquet(os.path.join(C['pool'], 'pool_meta.parquet'), columns=['key', 'smiles'])
    items = list(zip(pm.key.astype(str).values, pm.smiles.values))
    n = int(C.get('limit', 0)) or len(items)
    items = items[:n]
    chunks = [items[i:i + 2000] for i in range(0, len(items), 2000)]
    log('pool structures', len(items), 'chunks', len(chunks))
    lib = {}
    with mp.get_context('fork' if 'fork' in mp.get_all_start_methods() else 'spawn').Pool(int(C.get('workers', os.cpu_count() or 4))) as pool:
        for i, part in enumerate(pool.imap_unordered(work, chunks, chunksize=1)):
            for s, (c, ks) in part.items():
                v = lib.get(s)
                if v is None:
                    lib[s] = [c, list(ks)]
                else:
                    v[0] += c
                    for k in ks:
                        if len(v[1]) < 3 and k not in v[1]:
                            v[1].append(k)
            if (i + 1) % 50 == 0:
                log(f'{i + 1}/{len(chunks)} chunks, {len(lib)} substituents')
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*')
    subs, mass, nsrc, keys = [], [], [], []
    for s, (c, ks) in lib.items():
        m = Chem.MolFromSmiles(s.replace('[*:1]', '[H]'))
        if m is None:
            continue
        subs.append(s); mass.append(ExactMolWt(m)); nsrc.append(c); keys.append(ks)
    df = pd.DataFrame(dict(sub=subs, mass=np.asarray(mass, np.float64), n_src=np.asarray(nsrc, np.int32), src_keys=keys))
    df = df.sort_values('mass', kind='mergesort').reset_index(drop=True)
    df.to_parquet(os.path.join(C['out_dir'], 'swaplib.parquet'), index=False)
    log('SWAPLIB', len(df), 'substituents;', 'n_src==1:', int((df.n_src == 1).sum()))
    log('[dfp] ALL_DONE')
