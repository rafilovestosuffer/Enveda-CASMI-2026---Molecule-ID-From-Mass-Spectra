"""expA74 E1-big eval (EXP002): E1 and E1-big GLACIER scores on the HOLD-180 PubChem candidates, same rows, same spectra.

Kaggle GPU script kernel (rhrh), internet off. Inputs: competition data (train.parquet), dmitriigluzdov/casmi26-fold-safe-fpnet
(split.parquet), ahmedberatozer/casmi26-glacier + casmi26-iceberg (runner, wheels), eveliaveldrine/rdkit-wheels,
rhrhrhrhrh/enveda-glacier-ft (E1: runner + ckpt/glacier.pt), rhrhrhrhrh/enveda-fwdhold-eval-inputs (the candidate and
molecule tables written by the fwd_hold / fwd_hold_h180 kernels + their dump constants) and the output of kernel
rhrhrhrhrh/enveda-exp002-e1big (glacier_ft.pt = E1-big).

For each half ('hold' = fwd_hold shards 0-3, 'h180' = fwd_hold_h180 shards 4-7) the query spectra are re-derived with the
fwd_hold kernels' own rule (pc_dump.main: hold structures of the shards minus EXCLUDE -> dump adducts -> base peak >= 1000
or NaN -> sample(frac=1, SEED) -> stable sort by inchikey14 -> head(MAX_SPEC); 'hold180' also drops structures with a
non-enveda-180 spectrum) and checked against mols.parquet (n_spec, adduct set). Runner input = one item per molecule
(all its spectra) plus one per (molecule, adduct) keyed 'mid|adduct', exactly as fwd_hold, so
EXP/EXP002/harness/fwd_hold_eval.py reads the outputs unchanged. E1 and E1-big run in their own subprocesses with the same
input and budget. Outputs (/kaggle/working/<half>_e1/ and <half>_e1big/): gl_e1.json, gl_e1_by_adduct.json, cands.parquet,
mols.parquet, meta.json. The decision is made offline by EXP/EXP002/harness/e1big_compare.py (rule in
glacier_ft/kernel_big/glacier_big.py). Prints counts and timings only; runner logs are filtered (they can hold SMILES).
"""
import gc
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import zlib

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc_
import pyarrow.parquet as pq

T0 = time.time()
WORK = '/kaggle/working'
TMP = '/tmp/e1big_eval'
os.makedirs(TMP, exist_ok=True)
BUDGET_S = 3000            # per model per half (E1 took 1,267 s on one half in fwd_hold)
META = dict(status={}, counts={}, timings={}, runner={})


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


def find_all(pattern):
    return sorted(glob.glob(os.path.join('/kaggle/input', '**', pattern), recursive=True), key=len)


def find(pattern):
    hits = find_all(pattern)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]


INP = os.path.dirname(find('dumps.json'))
DUMPS = json.load(open(os.path.join(INP, 'dumps.json')))
E1_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))
BIG = [h for h in find_all('glacier_ft.pt') if 'e1big' in h]
assert BIG, 'E1-big checkpoint (kernel output rhrhrhrhrh/enveda-exp002-e1big glacier_ft.pt) not attached'
BIG = BIG[0]
# exploratory (not part of the pre-registered rule): the two E1-v2 seeds, same recipe as E1, for an ensemble read-out
EXTRA = {}
for name, slug in (('e1v2s0', 'enveda-exp002-glacier-ft-v2'), ('e1v2s1', 'enveda-exp002-glacier-ft-v2-s1')):
    hits = [h for h in find_all('glacier_ft.pt') if os.path.basename(os.path.dirname(h)) == slug]
    if hits:
        EXTRA[name] = hits[0]
log('extra checkpoints found', sorted(EXTRA))
ICE_PKG = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
GL_PKG = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))
sys.path.append(ICE_PKG)
import fuse as ice_fuse  # noqa: E402
sys.path.append(GL_PKG)
import gl_fuse  # noqa: E402
log('inputs ok | halves', sorted(DUMPS))


def simulator_rdkit_wheel(pkg):   # = fwd_hold / c009 cell 6
    from pip._vendor.packaging.tags import sys_tags
    from pip._vendor.packaging.utils import parse_wheel_filename
    compatible = set(sys_tags())
    bundled = sorted(glob.glob(os.path.join(pkg, 'wheels', 'rdkit-2025.3.6-*.whl*')))
    external = sorted(glob.glob('/kaggle/input/**/rdkit-2025.3.6-*.whl', recursive=True))
    for path in bundled + external:
        name = os.path.basename(path).removesuffix('.ice')
        _, version, _, tags = parse_wheel_filename(name)
        if str(version) == '2025.3.6' and compatible.intersection(tags):
            return path
    raise FileNotFoundError('RDKit 2025.3.6 wheel for this interpreter not found')


def preseed_site(pkg, site):   # = fwd_hold _claw_preseed_site
    srcs = sorted(glob.glob(os.path.join(pkg, 'wheels', '*.whl.ice')) + glob.glob(os.path.join(pkg, 'wheels', '*.whl')))
    keep = [w for w in srcs if not os.path.basename(w).lower().startswith('rdkit')] + [simulator_rdkit_wheel(pkg)]
    os.makedirs(site, exist_ok=True)
    wdir = os.path.join(site, '.wheels')
    os.makedirs(wdir, exist_ok=True)
    whl = []
    for w in keep:
        dst = os.path.join(wdir, os.path.basename(w)[:-4] if w.endswith('.ice') else os.path.basename(w))
        shutil.copyfile(w, dst)
        whl.append(dst)
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', '--no-compile',
                        '--disable-pip-version-check', '--upgrade', '--target', site] + whl,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        raise RuntimeError('site preseed pip failed rc %d' % r.returncode)
    shutil.rmtree(wdir, ignore_errors=True)
    with open(os.path.join(site, '.ice_site_ok'), 'w') as f:
        f.write('\n'.join(os.path.basename(w) for w in srcs))


SITE = os.path.join(TMP, 'ice_site')
preseed_site(ICE_PKG, SITE)


def quiet_log(x):
    if isinstance(x, dict):
        print({k: x.get(k) for k in ('status', 'n_mols', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds',
                                     'pred_per_s', 'device')}, flush=True)
        return
    for line in str(x).splitlines():
        if line.startswith('[') and ('status' in line or 'model loaded' in line or 'GLACIER loaded' in line) \
                and 'fail' not in line and 'reject' not in line:
            print(line[:200], flush=True)


# ---------------------------------------------------------------------------------------------- spectra ----------
t = time.time()
TRAIN = ([h for h in find_all('train.parquet') if 'enveda' in h.lower()] or find_all('train.parquet'))[0]
lib = pd.read_parquet(TRAIN, columns=['inchikey14', 'ingest_lib'])
non180 = set(lib.inchikey14[lib.ingest_lib.notna() & (lib.ingest_lib != 'enveda-180')].unique())
del lib
gc.collect()
split = pd.read_parquet(find('casmi26-fold-safe-fpnet/**/split.parquet'))
cols = ['inchikey14', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'collision_energy_ev',
        'ionization_mode', 'base_peak_intensity', 'ingest_lib', 'instrument_type', 'collision_energy_orig',
        'collision_energy_orig_units']
HALVES = {}
for half, D in sorted(DUMPS.items()):
    mols = pd.read_parquet(os.path.join(INP, f'{half}_mols.parquet'))
    cands = pd.read_parquet(os.path.join(INP, f'{half}_cands.parquet'))
    excl = set(D['exclude'])
    h = split[(split.fold == 'hold') & ~split.inchikey14.isin(excl)]
    shard_of = {ik: zlib.crc32(str(ik).encode()) % D['nshard'] for ik in h.inchikey14}
    want_by = {s: set(ik for ik, v in shard_of.items() if v == s) for s in D['shards']}
    want_all = pa.array(sorted(set().union(*want_by.values())))   # all shard structures: sample() order depends on it
    pf = pq.ParquetFile(TRAIN)
    parts = []
    for rg in range(pf.num_row_groups):
        tb = pf.read_row_group(rg, columns=cols)
        m = pc_.and_(pc_.is_in(tb['inchikey14'], value_set=want_all), pc_.is_in(tb['adduct'], value_set=pa.array(D['adducts'])))
        tb = tb.filter(m)
        if tb.num_rows:
            parts.append(tb.to_pandas())
    Qall = pd.concat(parts, ignore_index=True)
    del parts
    SPEC = {}
    for s in D['shards']:
        q = Qall[Qall.inchikey14.isin(want_by[s])].reset_index(drop=True)
        if D['population'] == 'hold180':
            q = q[~q.inchikey14.isin(non180)]
        q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]
        q = q.sample(frac=1.0, random_state=D['seed']).sort_values('inchikey14', kind='stable')
        q = q.groupby('inchikey14', group_keys=False).head(D['max_spec']).reset_index(drop=True)
        for ik, sub in q.groupby('inchikey14', sort=True):
            SPEC[ik] = sub.reset_index(drop=True)
    del Qall
    gc.collect()
    ok_n = ok_ad = 0
    for r in mols.itertuples():
        sub = SPEC.get(r.ik14)
        if sub is None:
            continue
        ok_n += int(len(sub) == int(r.n_spec))
        ok_ad += int(';'.join(sorted(set(sub.adduct))) == str(r.adducts))
    META['counts'][half] = dict(mols=len(mols), with_spec=int(sum(ik in SPEC for ik in mols.ik14)), n_spec_match=ok_n,
                                adduct_match=ok_ad, cand_rows=int(len(cands)))
    assert ok_n >= 0.99 * len(mols) and ok_ad >= 0.99 * len(mols), ('spectra differ from the fwd_hold selection', half)
    CANDS = {m: list(dict.fromkeys(sub.smiles)) for m, sub in cands.groupby('mid', sort=False)}
    frames = []
    for r in mols.sort_values('sel_rank').itertuples():
        sub = SPEC.get(r.ik14)
        if sub is None or r.mid not in CANDS:
            continue
        frames.append(sub.assign(molecule_id=r.mid))
        for a in sorted(set(sub.adduct)):
            frames.append(sub[sub.adduct == a].assign(molecule_id=f'{r.mid}|{a}'))
    QD = pd.concat(frames, ignore_index=True)
    cands_by = {}
    for r in mols.sort_values('sel_rank').itertuples():
        if r.mid in CANDS and r.ik14 in SPEC:
            cands_by[r.mid] = CANDS[r.mid]
            for a in sorted(set(SPEC[r.ik14].adduct)):
                cands_by[f'{r.mid}|{a}'] = CANDS[r.mid]
    items = [it for it in ice_fuse.build_ice_input(QD, cands_by, covered_only=False) if it['spectra']]
    HALVES[half] = (mols, cands, items)
    META['counts'][half].update(items=len(items), item_cands=int(sum(len(it['cands']) for it in items if '|' not in it['mid'])))
    log(half, json.dumps(META['counts'][half]))
META['timings']['spectra'] = round(time.time() - t)


# ---------------------------------------------------------------------------------------------- runners ----------
def split_out(out):
    comb, by = {}, {}
    for k, v in (out or {}).items():
        if '|' in k:
            m, a = k.split('|', 1)
            by.setdefault(m, {})[a] = v
        else:
            comb[k] = v
    return comb, by


os.environ['GL_COV_ALL'] = '1'          # E1 runner: every mapped adduct, negative mode included (= fwd_hold)
JOBS = [(h, n, x) for n, x in (('e1', []), ('e1big', ['--ckpt', BIG])) for h in sorted(HALVES)]   # rule first
JOBS += [(h, k, ['--ckpt', v]) for k, v in sorted(EXTRA.items()) for h in sorted(HALVES)]          # exploratory
for half, name, extra in JOBS:
    mols, cands, items = HALVES[half]
    if True:
        t = time.time()
        d = os.path.join(WORK, f'{half}_{name}')
        os.makedirs(d, exist_ok=True)
        try:
            out = gl_fuse.run_gl(E1_PKG, items, workdir=os.path.join(TMP, f'{half}_{name}_work'), device='cuda',
                                 budget_s=BUDGET_S, site=SITE, wheels=os.path.join(ICE_PKG, 'wheels'),
                                 extra_args=['--any-rdkit'] + extra, log=quiet_log)
            comb, by = split_out(out)
            json.dump(comb, open(os.path.join(d, 'gl_e1.json'), 'w'))
            json.dump(by, open(os.path.join(d, 'gl_e1_by_adduct.json'), 'w'))
            mols.to_parquet(os.path.join(d, 'mols.parquet'), index=False)
            cands.to_parquet(os.path.join(d, 'cands.parquet'), index=False)
            n_m = sum(1 for v in comb.values() if any(x is not None for x in v.values()))
            n_c = sum(1 for v in comb.values() for x in v.values() if x is not None)
            META['status'][f'{half}_{name}'] = 'ok'
            META['counts'][f'{half}_{name}'] = dict(mols_scored=n_m, cands_scored=n_c)
            try:
                mm = json.load(open(os.path.join(TMP, f'{half}_{name}_work', 'gl_out.json.meta.json')))
                META['runner'][f'{half}_{name}'] = {k: mm.get(k) for k in ('status', 'n_mols_scored', 'n_scored',
                                                                          'n_pred_fail', 'seconds', 'pred_per_s')}
            except Exception as e:
                META['runner'][f'{half}_{name}'] = dict(meta_missing=repr(e)[:100])
            json.dump(dict(status={'e1': 'ok'}, half=half, model=name, ckpt=(os.path.basename(os.path.dirname(extra[1])) if extra else 'E1')),
                      open(os.path.join(d, 'meta.json'), 'w'))
        except Exception as e:
            META['status'][f'{half}_{name}'] = f'FAILED: {e!r}'[:200]
        META['timings'][f'{half}_{name}'] = round(time.time() - t)
        log(half, name, META['status'][f'{half}_{name}'], META['counts'].get(f'{half}_{name}'),
            f'{META["timings"][f"{half}_{name}"]}s')
        gc.collect()
json.dump(META, open(os.path.join(WORK, 'e1big_eval_meta.json'), 'w'), indent=1)
log('DONE', json.dumps(META['status']))
