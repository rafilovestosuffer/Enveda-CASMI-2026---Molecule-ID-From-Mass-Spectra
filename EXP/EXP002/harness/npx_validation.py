"""Organizer-NPX validation: one implementation shared by the npx kernels (embedded) and the local checks.

Population: train rows with ingest_lib == 'enveda-np-examples' (1,184 timsTOF spectra, 250 metric identities; manifest
reports/val/npx_contract, builder EXP/EXP002/harness/build_npx_manifest.py). Every mask uses the same query rows and the
same molecule ids; SMOKE keeps the first 10 molecule ids and still purges for all 250.

Purge identity = metric identity: the official tautomer-canonical InChIKey14 after stereo removal (verbatim copy of the
notebook's canonicalize_smiles_to_ik14) OR the manifest's no-strip tautomer key. Candidates are prefiltered by heavy-atom
composition, which every structure sharing an InChIKey14 has in common. Stored InChIKey14 values are not used.

  lib     only the query rows leave train.parquet; other libraries' spectra of these structures stay searchable;
          every candidate pool is unchanged.
  nospec  every train row of a metric-equivalent structure leaves train.parquet (all libraries); the engine-1 pool,
          engine-2 COCONUT/ChEBI/LIPID MAPS and the PubChem tier are unchanged. Engine 2 adds training structures from
          the purged train file, as production would for a structure without spectra.
  dbdrop  nospec, plus every metric-equivalent entry leaves the engine-1 pool (window filter), the engine-2 pool
          (COCONUT/ChEBI/LIPID MAPS/train) and the DreaMS mass tail; the PubChem channel treats those pool rows as
          absent, so the PubChem tier is the only database route back. Generated candidates are not a database and
          are counted separately.

Nothing in this module prints SMILES, spectra or label rows; outputs under npx_summary/ are aggregates only.
"""
from __future__ import annotations

import base64
import collections
import hashlib
import json
import os
import re
import sys
import time
import traceback
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog('rdApp.*')
_tautomer_canonicalizer = rdMolStandardize.TautomerEnumerator()

NP_LIB = 'enveda-np-examples'
MASKS = ('lib', 'nospec', 'dbdrop')
VARIANTS = ('c009', 'c015', 'c020', 'c021_singlepass')
SMOKE_N = 10
QUERY_COLS = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'adduct', 'instrument_type', 'ms2_mzs',
              'ms2_normalized_intensities', 'base_peak_intensity', 'ionization_mode', 'precursor_mz',
              'collision_energy_ev', 'collision_energy_orig', 'collision_energy_orig_units']
TEST_COLS = ['molecule_id', 'spectrum_id', 'ms2_mzs', 'ms2_normalized_intensities', 'base_peak_intensity', 'adduct',
             'ionization_mode', 'instrument_type', 'precursor_mz', 'collision_energy_orig', 'collision_energy_ev',
             'collision_energy_orig_units']

# Every model or table whose training could have seen the 250 NPX structures. status: fold-safe = replaced in validation
# by a checkpoint that withheld them; exposed = production model kept, results through this channel are diagnostic,
# not novel-structure evidence; not-a-model = data table, listed for completeness.
EXPOSURE = [
    dict(channel='engine-1 FPNet (spectrum -> fingerprint)', production='ahmedberatozer/casmi26-fpnet-full1 fpnet_full1.pt',
         validation='dmitriigluzdov/casmi26-fold-safe-fpnet fpnet_fold0.pt', status='fold-safe',
         note='fpnet_full1 trained on np-examples (D-2026-10-09-02); fold0 withheld the np partition, which contains all '
              '250 stored InChIKey14s (checked again in the kernel)'),
    dict(channel='PubChem channel FPNet', production='ahmedberatozer/casmi26-v3-models fpnet_*.pt (A+B ensemble)',
         validation='dmitriigluzdov/casmi26-fold-safe-fpnet fpnet_fold0.pt (CASMI_PC_MODELS)', status='fold-safe',
         note='B training identities undocumented; single fold-safe model replaces the A+B ensemble (deviation)'),
    dict(channel='engine-1 ranker', production='ahmedberatozer/casmi26-v4b-models MANIFEST ranker (4 LightGBM boosters)',
         validation='same', status='exposed', note='trained on simulated rows of training structures'),
    dict(channel='engine-1 feature families', production='ahmedberatozer/casmi26-v4b-models fe_models '
         '(derivation, frag2, analog_struct, model_views, fragnet)', validation='same', status='exposed',
         note='fitted on training structures; model_views reads the (fold-safe) engine FPNet bank'),
    dict(channel='engine-2 fingerprint models', production='prvsiyan/casmi26-fp-models-v2 fp_*.pt', validation='same',
         status='exposed', note='no identity-disjoint replacement available'),
    dict(channel='engine-2 rankers (fitted in the run)', production='megayak/casmi26-simulated-ranker-rows + '
         'prvsiyan/casmi26-ranker-features', validation='same', status='exposed',
         note='rows built from training structures; uninhibitedscholar NP-excluded rankers are source-excluded only and '
              'not a drop-in'),
    dict(channel='ICEBERG', production='ahmedberatozer/casmi26-iceberg (MassSpecGym msg_all)', validation='same',
         status='exposed', note='MassSpecGym structures are ~99.7% inside train'),
    dict(channel='GLACIER', production='ahmedberatozer/casmi26-glacier (MassSpecGym msg_all)', validation='same',
         status='exposed', note='same MassSpecGym exposure'),
    dict(channel='GLACIER-E1', production='rafiurrahman01/enveda-glacier-ft', validation='same', status='exposed',
         note='fine-tuned on enveda-180 (0/250 overlap) from the exposed msg_all GLACIER base'),
    dict(channel='engine-1 pool training-structure tables', production='casmi26-v2-pool train_structs / train_fp_sel',
         validation='same', status='exposed',
         note='lib/nospec: the 250 keep their training-structure flag in the pool (dbdrop removes them from windows)'),
    dict(channel='popularity priors', production='dmitriigluzdov/casmi26-pubchem-popularity-prior', validation='same',
         status='not-a-model', note='documentation counts; famous-NP bias, not training exposure'),
    dict(channel='DreaMS mass tail', production='hengck23/hengck23-dreams-enveda-casmi26 dreams_np_*.npy',
         validation='same (dbdrop: metric-equivalents removed)', status='not-a-model', note='candidate list only'),
]


# ---- official metric functions: verbatim copy of the c020 notebook cell (tests/test_npx_kernels.py checks equality)
def canonicalize_smiles_to_ik14(smiles: str) -> str:
    """Canonicalize SMILES to InChIKey14, or None if parsing fails.

    Stereochemistry is removed *before* the tautomer canonicalization, not left to fall out of
    the InChIKey14 truncation afterwards. Truncating to InChIKey14 discards the stereo block, so
    it looks like it should already make stereochemistry free -- but the canonicalization runs
    first, and `TautomerEnumerator` will not move a double bond whose position a neighbouring
    stereocentre constrains. The same skeleton drawn with and without that stereocentre can
    therefore land on two different canonical tautomers, and different tautomers are different
    connectivity, which is the part of the InChIKey14 that survives truncation. Stripping first
    makes the canonical form depend only on the skeleton, which is what the competition promises.

    Both the answer key and the submission go through this function, so the two sides can never
    be treated asymmetrically.
    """
    if not isinstance(smiles, str):
        return None
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        Chem.RemoveStereochemistry(mol)
        canonical_mol = _tautomer_canonicalizer.Canonicalize(mol)
        inchikey = Chem.MolToInchiKey(canonical_mol)
        return inchikey[:14]
    # RDKit's MolSanitizeException family subclasses ValueError; RuntimeError covers the C++
    # layer and TypeError covers Boost.Python argument errors. One participant's malformed
    # SMILES must never take the whole scoring run down, so a failure here is just a non-match.
    except (ValueError, RuntimeError, TypeError):
        return None

def heavy_atom_composition(smiles: str):
    """Heavy-atom element counts (excluding H, ignoring charge) as a hashable key, or None
    if parsing fails.

    Cheap (no tautomer enumeration) -- used to gate the expensive canonicalization. Anything
    that shares an InChIKey14 with an accepted structure has the same heavy-atom skeleton, so
    a heavy-atom-composition mismatch lets us skip canonicalization with no change to any
    score. We deliberately do NOT gate on full molecular formula: protomers / charge variants
    (e.g. a zwitterion C(=O)[O-]...[N+] vs its neutral-acid protomer C(=O)O...[N+]) share an
    InChIKey14 but differ in H count and charge, so a formula gate would wrongly reject them.
    """
    mol = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if mol is None:
        return None
    counts = {}
    for atom in mol.GetAtoms():
        sym = atom.GetSymbol()
        if sym != 'H':
            counts[sym] = counts.get(sym, 0) + 1
    return tuple(sorted(counts.items()))


# ---- end of the verbatim copy


def taut_key_nostrip(smiles):
    """The manifest builder's key (npx_harness._taut_key): tautomer canonical InChIKey14 without stereo removal."""
    try:
        return Chem.MolToInchiKey(_tautomer_canonicalizer.Canonicalize(Chem.MolFromSmiles(smiles)))[:14]
    except Exception:
        return None


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def blob(text):
    """zlib+base64, so embedded sources cannot collide with the notebook-cell markers production_replay searches for."""
    return base64.b64encode(zlib.compress(text.encode('utf-8'), 9)).decode('ascii')


def unblob(b):
    return zlib.decompress(base64.b64decode(b)).decode('utf-8')


# ------------------------------------------------------------------------------------------------ queries / manifest
def manifest_digest(manifest):
    m = manifest.sort_values('np_source_row')
    # pandas 3 string columns use NaN; pandas 2/Arrow object columns may use None.
    # Preserve the existing local contract's "nan" bytes for either null sentinel.
    rows = ['|'.join('nan' if pd.isna(v) else str(v) for v in r) for r in m[['np_source_row', 'molecule_id', 'inchikey14', 'metric_key', 'adduct',
                                                'instrument_type']].itertuples(index=False)]
    return sha256_bytes('\n'.join(rows).encode('utf-8'))


def read_queries(train_path, columns):
    import pyarrow.dataset as ds
    return ds.dataset(train_path, format='parquet').to_table(
        columns=columns, filter=ds.field('ingest_lib') == NP_LIB).to_pandas()


def build_queries(train_path, smoke_n=0):
    """Same rows, keys and molecule ids as build_npx_manifest.py.

    Returns (manifest, labels_all, labels, test, query_smiles, info); labels/test are the SMOKE subset when smoke_n."""
    q = read_queries(train_path, QUERY_COLS)
    keys = {s: taut_key_nostrip(s) for s in q.normalized_smiles.unique()}
    if not all(keys.values()):
        raise ValueError('metric canonicalization failure in the query set')
    q['metric_key'] = q.normalized_smiles.map(keys)
    mapping = {k: f'npx_{i:04d}' for i, k in enumerate(sorted(q.metric_key.unique()))}
    q['molecule_id'] = q.metric_key.map(mapping)
    q['np_source_row'] = np.arange(len(q))
    manifest = q[['np_source_row', 'molecule_id', 'inchikey14', 'metric_key', 'adduct', 'instrument_type']]
    official = {s: canonicalize_smiles_to_ik14(s) for s in q.normalized_smiles.unique()}
    q['official_key'] = q.normalized_smiles.map(official)
    per_mol = q.groupby('molecule_id').official_key.nunique()
    per_key = q.groupby('official_key').molecule_id.nunique()
    labels_all = q.drop_duplicates('metric_key')[['molecule_id', 'normalized_smiles', 'inchikey14', 'metric_key']]
    labels_all = labels_all.rename(columns={'normalized_smiles': 'smiles'}).reset_index(drop=True)
    info = dict(spectra=int(len(q)), molecules=int(q.molecule_id.nunique()), manifest_sha256=manifest_digest(manifest),
                instruments=q.instrument_type.value_counts().to_dict(),
                official_keys=int(q.official_key.nunique()), official_missing=int(q.official_key.isna().sum()),
                molecules_with_one_official_key=int((per_mol == 1).sum()),
                official_keys_shared_by_molecules=int((per_key > 1).sum()))
    labels = labels_all
    if smoke_n:
        keep = sorted(labels_all.molecule_id)[:smoke_n]
        q = q[q.molecule_id.isin(keep)]
        labels = labels_all[labels_all.molecule_id.isin(keep)].reset_index(drop=True)
    test = q.assign(spectrum_id=[f'npxs_{r:05d}' for r in q.np_source_row])[TEST_COLS].reset_index(drop=True)
    info.update(query_molecules=int(labels.molecule_id.nunique()), query_spectra=int(len(test)))
    return manifest, labels_all, labels, test, sorted(official), info


# ------------------------------------------------------------------------------------------------ metric-identity sets
def _heavy_chunk(chunk):
    return [heavy_atom_composition(s) for s in chunk]


def compositions(smiles, workers=1):
    smiles = list(smiles)
    if workers <= 1 or len(smiles) < 20000:
        return _heavy_chunk(smiles)
    import multiprocessing as mp
    step = 20000
    chunks = [smiles[i:i + step] for i in range(0, len(smiles), step)]
    ctx = mp.get_context('fork' if sys.platform != 'win32' else 'spawn')
    with ctx.Pool(workers) as pool:
        out = []
        for part in pool.imap(_heavy_chunk, chunks):
            out.extend(part)
    return out


class TruthSets:
    """Metric identities of the held-out structures. matches(s) is True when s is metric-equivalent to any of them."""

    def __init__(self, official, taut, comps):
        self.official, self.taut = set(official) - {None}, set(taut) - {None}
        self.comps = {tuple(tuple(x) for x in c) for c in comps if c is not None}
        self.last_stats = {}

    @classmethod
    def from_smiles(cls, smiles):
        smiles = sorted(set(smiles))
        return cls([canonicalize_smiles_to_ik14(s) for s in smiles], [taut_key_nostrip(s) for s in smiles],
                   [heavy_atom_composition(s) for s in smiles])

    def to_json(self, path):
        Path(path).write_text(json.dumps(dict(official=sorted(self.official), taut=sorted(self.taut),
                                              comps=sorted([list(map(list, c)) for c in self.comps]))))

    @classmethod
    def from_json(cls, path):
        d = json.loads(Path(path).read_text())
        return cls(d['official'], d['taut'], d['comps'])

    def _key_match(self, s):
        return canonicalize_smiles_to_ik14(s) in self.official or taut_key_nostrip(s) in self.taut

    def matches(self, smiles):
        c = heavy_atom_composition(smiles)
        return c is not None and c in self.comps and self._key_match(smiles)

    def match_array(self, smiles, workers=1):
        """Composition prefilter and key check, chunked over worker processes (fork on Kaggle)."""
        smiles = list(smiles)
        step = 5000
        chunks = [smiles[i:i + step] for i in range(0, len(smiles), step)]
        args = [(c, self.official, self.taut, self.comps) for c in chunks]
        if workers <= 1 or len(chunks) < 2:
            parts = [_match_chunk(a) for a in args]
        else:
            import multiprocessing as mp
            ctx = mp.get_context('fork' if sys.platform != 'win32' else 'spawn')
            with ctx.Pool(workers) as pool:
                parts = list(pool.imap(_match_chunk, args))
        out = np.concatenate([p[0] for p in parts]) if parts else np.zeros(0, bool)
        self.last_stats = dict(checked=len(smiles), unparsed=sum(p[1] for p in parts),
                               composition_hits=sum(p[2] for p in parts), matches=int(out.sum()))
        return out


def _match_chunk(arg):
    chunk, official, taut, comps = arg
    out, unparsed, hits = np.zeros(len(chunk), bool), 0, 0
    for i, s in enumerate(chunk):
        c = heavy_atom_composition(s)
        if c is None:
            unparsed += 1
        elif c in comps:
            hits += 1
            out[i] = canonicalize_smiles_to_ik14(s) in official or taut_key_nostrip(s) in taut
    return out, unparsed, hits


# ------------------------------------------------------------------------------------------------ train purge
_TRAIN_MATCH = {}


def train_drop_mask(train_path, mask, truth, workers=1):
    """Boolean drop mask over train.parquet rows (file order) and aggregate stats."""
    import pyarrow.parquet as pq
    if mask not in MASKS:
        raise ValueError(mask)
    t = pq.read_table(train_path, columns=['ingest_lib', 'normalized_smiles', 'inchikey14']).to_pandas()
    query = (t.ingest_lib == NP_LIB).values
    memo = (str(train_path), id(truth))
    if memo not in _TRAIN_MATCH:          # one composition/key pass per (file, truth set), reused across masks
        uniq = pd.unique(t.normalized_smiles.dropna())
        _TRAIN_MATCH[memo] = (set(uniq[truth.match_array(uniq, workers)]), dict(truth.last_stats))
    hitset, match_stats = _TRAIN_MATCH[memo]
    equiv = t.normalized_smiles.isin(hitset).values
    drop = query.copy() if mask == 'lib' else (query | equiv)
    remaining = equiv & ~drop
    official = {s: canonicalize_smiles_to_ik14(s) for s in hitset}
    remaining_ids = set(t.normalized_smiles[remaining].map(official)) & truth.official
    stats = dict(mask=mask, rows=int(len(t)), rows_dropped=int(drop.sum()), query_rows=int(query.sum()),
                 equivalent_rows=int(equiv.sum()), equivalent_rows_outside_query_lib=int((equiv & ~query).sum()),
                 equivalent_smiles=int(len(hitset)), stored_ik14_dropped=int(t.inchikey14[drop].nunique()),
                 equivalent_rows_remaining=int(remaining.sum()),
                 official_identities_with_remaining_spectra=int(len(remaining_ids)), match=match_stats)
    if mask != 'lib' and stats['equivalent_rows_remaining']:
        raise AssertionError('metric-equivalent spectra remain after a full purge')
    if int((query & ~equiv).sum()):
        raise AssertionError('query rows that are not metric-equivalent to themselves')
    return drop, stats


def write_train(src, out, drop):
    import pyarrow as pa
    import pyarrow.parquet as pq
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    pf, writer, off, kept_rows = pq.ParquetFile(src), None, 0, 0
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg)
        keep = ~drop[off:off + t.num_rows]
        off += t.num_rows
        kept = t.filter(pa.array(keep))
        kept_rows += kept.num_rows
        writer = writer or pq.ParquetWriter(out, kept.schema)
        writer.write_table(kept)
    writer.close()
    if off != len(drop):
        raise AssertionError('row count changed while purging train.parquet')
    return kept_rows


# ------------------------------------------------------------------------------------------------ pool purges (dbdrop)
def pool_drop(pool_meta_path, truth, workers=1):
    """Engine-1 pool rows (= pids, row order) metric-equivalent to a held-out structure, and the pool keys the PubChem
    channel must treat as absent (keys whose every row is dropped)."""
    import pyarrow.parquet as pq
    names = pq.read_schema(pool_meta_path).names
    col = next((c for c in ('smiles', 'smi', 'canonical_smiles', 'normalized_smiles') if c in names), None)
    if col is None:
        raise KeyError(f'pool_meta.parquet has no SMILES column; columns: {names}')
    pm = pd.read_parquet(pool_meta_path, columns=[col, 'key'] + (['pid'] if 'pid' in names else []))
    if 'pid' in pm and not (pm.pid.values == np.arange(len(pm))).all():
        raise AssertionError('pool pid is not the row index; window filter would be wrong')
    hit = truth.match_array(pm[col].values, workers)
    pids = np.flatnonzero(hit).astype(np.int64)
    absent = sorted(set(pm.key.values[hit].tolist()) - set(pm.key.values[~hit].tolist()))
    return pids, absent, dict(pool_rows=int(len(pm)), smiles_column=col, dropped_rows=int(len(pids)),
                              absent_keys=len(absent), match=truth.last_stats)


def drop_pool_window(P, pids, truth, stats):
    """Engine-1: every Pool.window call (candidates and the generation known-key set) skips the dropped pids."""
    d = np.asarray(sorted(int(x) for x in pids), np.int64)
    stats.update(calls=0, removed=0, pool_len=int(len(P.key)),
                 dropped_pids_verified=int(sum(truth.matches(P.smiles[int(i)]) for i in d)), dropped_pids=int(len(d)))
    w0 = P.window

    def window(*args, **kwargs):
        w = np.asarray(w0(*args, **kwargs))
        stats['calls'] += 1
        if len(d) and len(w):
            m = np.isin(w, d)
            if m.any():
                stats['removed'] += int(m.sum())
                w = w[~m]
        return w
    P.window = window
    return P


def wrap_eng_build_pool(build_pool, truth_json, audit_path=None):
    """Engine 2 (subprocess): drop metric-equivalent structures from COCONUT/ChEBI/LIPID MAPS/train before indexing."""
    def wrapped(L, workers):
        P = build_pool(L, workers)
        truth = TruthSets.from_json(truth_json)
        n = len(P['keys'])
        keep = ~truth.match_array(P['smiles'], max(1, int(workers)))
        out = {}
        for k, v in P.items():
            if k == 'k2i':
                continue
            out[k] = v[keep] if hasattr(v, '__len__') and len(v) == n else v
        out['k2i'] = pd.Series(np.arange(int(keep.sum())), index=out['keys'])
        out['k2i'] = out['k2i'][~out['k2i'].index.duplicated()]
        audit = dict(pool_rows=int(n), dropped_rows=int((~keep).sum()), match=truth.last_stats)
        print('npx dbdrop: engine-2 pool rows dropped', audit['dropped_rows'], 'of', n, flush=True)
        if audit_path:
            Path(audit_path).write_text(json.dumps(audit, indent=1))
        return out
    return wrapped


def _replace_once(text, old, new, where):
    if new.replace(old, '') and new.replace(old, '') in text:
        raise ValueError(f'{where}: already patched')
    if text.count(old) != 1:
        raise ValueError(f'{where}: patch anchor must occur exactly once, found {text.count(old)}')
    return text.replace(old, new)


ENG_ANCHOR = '    import casmi_engine as E\n'
ENG_BLOCK = ('''    if os.environ.get('NPX_TRUTH_JSON'):          # npx dbdrop validation: equivalents leave the engine-2 pool
        sys.path.insert(0, os.environ['NPX_CODE'])
        import npx_validation as NV
        E.build_pool = NV.wrap_eng_build_pool(E.build_pool, os.environ['NPX_TRUTH_JSON'], os.environ.get('NPX_ENG_AUDIT'))
''')


def patch_eng_runner_file(path):
    p = Path(path)
    p.write_text(_replace_once(p.read_text(), ENG_ANCHOR, ENG_ANCHOR + ENG_BLOCK, 'eng_runner'))


PC_MODELS_ANCHOR = "    assert len(models) == 2, models\n"
PC_MODELS_BLOCK = '''    if os.environ.get('CASMI_PC_MODELS'):          # npx validation: fold-safe checkpoint instead of A+B
        models = sorted(glob.glob(os.environ['CASMI_PC_MODELS']))
        assert models, 'CASMI_PC_MODELS matched nothing'
        print('PubChem channel models override:', [os.path.basename(m) for m in models], flush=True)
'''
PC_FP_ANCHOR = "    pfp = np.load(os.path.join(POOL_DIR, 'pool_fp.npy'), mmap_mode='r')\n"
PC_FP_BLOCK = '''    pdrop = None
    if os.environ.get('CASMI_DROP_PIDS'):          # npx dbdrop validation: these pool rows count as absent
        pdrop = np.zeros(len(pmass), bool)
        pdrop[np.load(os.environ['CASMI_DROP_PIDS'])] = True
        print('dbdrop: pool rows treated as absent', int(pdrop.sum()), flush=True)
'''
PC_BEST_OLD = '''        tol = target * 10e-6
        a = np.searchsorted(pmass, target - tol, 'left'); b = np.searchsorted(pmass, target + tol, 'right')
        if b <= a:
            tol = target * 30e-6
            a = np.searchsorted(pmass, target - tol, 'left'); b = np.searchsorted(pmass, target + tol, 'right')
        if b > a:
            F = np.unpackbits(np.asarray(pfp[a:b]), axis=1)[:, :nbits].astype(np.float64)
            best = float((F @ z.astype(np.float64)).max())
        else:
            best = float('nan')
'''
PC_BEST_NEW = '''        if pdrop is not None:                        # npx dbdrop: same 10 / 30 ppm windows without the dropped rows
            def _npx_win(t):
                ix = np.arange(np.searchsorted(pmass, target - t, 'left'), np.searchsorted(pmass, target + t, 'right'))
                return ix[~pdrop[ix]]
            ix = _npx_win(target * 10e-6)
            if len(ix) == 0:
                ix = _npx_win(target * 30e-6)
            if len(ix):
                F = np.unpackbits(np.asarray(pfp[ix]), axis=1)[:, :nbits].astype(np.float64)
                best = float((F @ z.astype(np.float64)).max())
            else:
                best = float('nan')
        else:
''' + ''.join('    ' + line + '\n' for line in PC_BEST_OLD.splitlines())
PC_CORE_ANCHOR = "    _W['pool_keys'] = set(pd.read_parquet(pool_meta_path, columns=['key']).key.values.tolist())\n"
PC_CORE_BLOCK = '''    if os.environ.get('CASMI_DROP_KEYS'):          # npx dbdrop validation: keys of dropped pool rows count as absent
        _W['pool_keys'] -= set(open(os.environ['CASMI_DROP_KEYS']).read().split())
'''


def patch_pc_runner(text):
    """Env-gated: unset CASMI_PC_MODELS / CASMI_DROP_PIDS leave the production runner behaviour unchanged."""
    text = _replace_once(text, PC_MODELS_ANCHOR, PC_MODELS_ANCHOR + PC_MODELS_BLOCK, 'pc_runner models')
    text = _replace_once(text, PC_FP_ANCHOR, PC_FP_ANCHOR + PC_FP_BLOCK, 'pc_runner pool')
    return _replace_once(text, PC_BEST_OLD, PC_BEST_NEW, 'pc_runner best_pool_fz')


def patch_pc_core(text):
    return _replace_once(text, PC_CORE_ANCHOR, PC_CORE_ANCHOR + PC_CORE_BLOCK, 'probe_core2 pool keys')


# ------------------------------------------------------------------------------------------------ DreaMS mass tail
def dreams_candidates(dm_paths, targets, drop=None):
    """The c020 final-pass mass tail (+-10 ppm, nearest mass first) per molecule, exactly as the notebook builds it."""
    stats = dict(available=bool(dm_paths), molecules=0, candidates=0, dropped=0)
    if not dm_paths:
        return {}, stats
    dd = Path(dm_paths[0]).parent
    mass = np.load(dd / 'dreams_np_mass.npy').astype(np.float64)
    smi = np.load(dd / 'dreams_np_smiles.npy', allow_pickle=True)
    assert len(mass) == len(smi)
    order = np.argsort(mass, kind='stable')
    srt = mass[order]
    out = {}
    for mid, t in targets.items():
        t = float(t)
        if not (np.isfinite(t) and t > 0):
            continue
        lo, hi = np.searchsorted(srt, [t * (1 - 10e-6), t * (1 + 10e-6)])
        ix = order[lo:hi]
        ix = ix[np.argsort(np.abs(mass[ix] - t), kind='stable')]
        c = [s.decode() if isinstance(s, bytes) else str(s) for s in smi[ix]]
        if drop is not None:
            n0 = len(c)
            c = [s for s in c if not drop(s)]
            stats['dropped'] += n0 - len(c)
        if c:
            out[str(mid)] = c
            stats['molecules'] += 1
            stats['candidates'] += len(c)
    return out, stats


# ------------------------------------------------------------------------------------------------ dumps and checks
def _json_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, tuple):
        return list(o)
    raise TypeError(f'not JSON serializable: {type(o).__name__}')


def dump_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, default=_json_default), encoding='utf-8')


def dump_stage(stage, **objs):
    for name, obj in objs.items():
        dump_json(Path(stage) / f'{name}.json', obj)


def read_lists(path):
    df = pd.read_csv(path, dtype={'molecule_id': str}, keep_default_na=False)
    return {str(m): [x for x in str(s).split(';')] for m, s in zip(df.molecule_id, df.smiles)}


def write_lists(path, lists):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([(m, ';'.join(v)) for m, v in lists.items()], columns=['molecule_id', 'smiles']).to_csv(path, index=False)


def compare_lists(a, b):
    """List-by-list equality of two {molecule_id: [smiles, ...]} maps. Aggregates only."""
    common = sorted(set(a) & set(b))
    differ = [m for m in common if list(a[m]) != list(b[m])]
    return dict(n_a=len(a), n_b=len(b), common=len(common), equal=len(common) - len(differ), differ=len(differ),
                top1_differ=sum(list(a[m])[:1] != list(b[m])[:1] for m in differ),
                only_in_a=len(set(a) - set(b)), only_in_b=len(set(b) - set(a)),
                identical=not differ and set(a) == set(b))


def score_lists(lists, truth_keys, keyfn):
    rr = []
    for m, k in truth_keys.items():
        r = 0.0
        if k is not None:
            for i, s in enumerate(lists.get(m, [])[:25], 1):
                if keyfn(s) == k:
                    r = 1.0 / i
                    break
        rr.append(r)
    rr = np.asarray(rr)
    return dict(n=int(len(rr)), mrr=float(rr.mean()) if len(rr) else None, top1=float((rr == 1).mean()) if len(rr) else None,
                hit25=float((rr > 0).mean()) if len(rr) else None), rr


def safe_error(e):
    """Exception type and the location in our code, never the message (messages can carry SMILES)."""
    tb = traceback.extract_tb(e.__traceback__)
    return dict(type=type(e).__name__, where=[f'{Path(f.filename).name}:{f.lineno}' for f in tb[-3:]])


class _Tee:
    """Pass-through stdout that counts failure lines by category (no text is stored)."""
    CATS = ('ENGINE FAILED', 'PUBCHEM CHANNEL FAILED', 'ICE FAILED', 'GL FAILED', 'E1 FAILED', 'ERROR logits',
            'pc rerank failed', 'gl rerank failed', 'fused ICE rerank failed', 'rerank failed', 'poolpop failed',
            'Traceback')

    def __init__(self, stream):
        self._s, self.counts, self._buf = stream, collections.Counter(), ''

    def write(self, x):
        self._buf += x
        *lines, self._buf = self._buf.split('\n')
        for line in lines:
            cat = next((c for c in self.CATS if c in line), None)
            if cat is None and re.match(r'^ERROR \S', line):
                cat = 'ERROR (base inference)'
            elif cat is None and ('FAILED' in line or 'failed' in line):
                cat = 'other failed'
            if cat:
                self.counts[cat] += 1
        return self._s.write(x)

    def flush(self):
        return self._s.flush()

    def __getattr__(self, name):
        return getattr(self._s, name)


def install_tee():
    try:
        if not isinstance(sys.stdout, _Tee):
            sys.stdout = _Tee(sys.stdout)
        return sys.stdout
    except Exception:
        return None


def channel_presence(stage_data, lists, truth_keys, keyfn):
    """How often each channel's list holds the truth (aggregate counts; purge verification for dbdrop)."""
    out = collections.Counter()
    for m, k in truth_keys.items():
        if k is None:
            continue
        b = stage_data['base'].get(m) or [[], [], 0.0, [], []]
        for s, f in zip(b[0], b[4]):
            if keyfn(s) == k:
                out['base_generated' if str(f).endswith('|gen') else 'base_pool'] += 1
                break
        if any(keyfn(s) == k for s in (stage_data['eng'].get(m) or {}).get('smiles', [])):
            out['engine2'] += 1
        if any(keyfn(s) == k for s in (stage_data['pc'].get(m) or {}).get('pc', [])):
            out['pubchem'] += 1
        if any(keyfn(s) == k for s in (stage_data.get('dreams') or {}).get(m, [])):
            out['dreams_tail'] += 1
        if any(keyfn(s) == k for s in lists.get(m, [])[:25]):
            out['final_c020_top25'] += 1
    return dict(out)


def _scored(d):
    return sum(1 for v in (d or {}).values() if isinstance(v, dict) and any(x is not None for x in v.values()))


def _meta_status(path):
    p = Path(path)
    if not p.is_file():
        return dict(status='missing')
    try:
        m = json.loads(p.read_text())
    except Exception:
        return dict(status='unreadable')
    return dict(status=m.get('status'), n_mols=m.get('n_mols'), n_mols_scored=m.get('n_mols_scored'),
                n_mols_covered=m.get('n_mols_covered'), n_cands=m.get('n_cands'), n_scored=m.get('n_scored'),
                errors=len(m.get('errors') or []))


def finalize(*, out_dir, summary_dir, mask, smoke, score_key, metric_key, te, cells, replay_module, production_csv,
             dm_paths, truth, fail, tee_counts, extra_meta, session_inputs=None):
    """After the production cells: key maps, the DreaMS tail, the in-kernel final list of every child from the stage dump
    (production_replay.replay, the same function the CPU replay uses), parity with the production c020 list, scores,
    channel health. Writes only aggregates to summary_dir."""
    t0 = time.time()
    out_dir, summary_dir = Path(out_dir), Path(summary_dir)
    stage = out_dir / 'stage_cache'
    summary_dir.mkdir(parents=True, exist_ok=True)
    lab = pd.read_csv(stage / 'val_labels.csv', dtype={'molecule_id': str})
    targets = te.groupby('molecule_id').nm.median().to_dict()
    dreams, dstats = dreams_candidates(dm_paths, targets, truth.matches if mask == 'dbdrop' else None)
    dump_json(stage / 'dreams.json', dreams)
    load = lambda n: json.loads((stage / f'{n}.json').read_text(encoding='utf-8'))
    base, pc, eng = load('base'), load('pc'), load('eng')
    smiles = {'CCO'} | set(lab.smiles.astype(str))
    for v in base.values():
        smiles.update(x for x in v[0] if isinstance(x, str))
    for v in pc.values():
        smiles.update(x for x in (v.get('pc') or []) if isinstance(x, str))
    for v in eng.values():
        smiles.update(x for x in (v.get('smiles') or []) if isinstance(x, str))
    for v in dreams.values():
        smiles.update(v)
    smiles = sorted(smiles)
    dump_json(stage / 'score_key.json', {s: score_key(s) for s in smiles})
    dump_json(stage / 'metric_key.json', {s: metric_key(s) for s in smiles})
    keys_s = round(time.time() - t0)
    cells_sha = sha256_bytes(json.dumps(cells, sort_keys=True).encode())
    meta = dict(load('meta'), cells_sha256=cells_sha, key_map_smiles=len(smiles), dreams=dstats)
    dump_json(stage / 'meta.json', meta)
    data = replay_module.load_npx_stage(stage)
    lists, replay_stats = {}, {}
    for v in VARIANTS:
        try:
            sub, _, st = replay_module.replay(data, v, cells)
            lists[v] = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(';')))
            write_lists(stage / 'final_lists' / f'{v}.csv', lists[v])
            replay_stats[v] = st
        except Exception as e:
            fail[f'replay_{v}'] = safe_error(e)
    prod = read_lists(production_csv)
    write_lists(stage / 'final_lists' / 'production_c020.csv', prod)
    parity = dict(rule='in-kernel production c020 submission == production_replay.replay(dump, c020)',
                  c020=compare_lists(prod, lists['c020']) if 'c020' in lists else None, cells_sha256=cells_sha)
    if session_inputs is not None:
        executed = '\n'.join(map(str, session_inputs))
        parity['ranking_cells_executed_in_this_session'] = {k: (v in executed) for k, v in cells.items()}
    truth_keys = {str(m): metric_key(s) for m, s in zip(lab.molecule_id, lab.smiles)}
    scores, rrs = {}, {}
    for v, l in list(lists.items()) + [('production_c020', prod)]:
        scores[v], rrs[v] = score_lists(l, truth_keys, data['key'])
    paired = {}
    for v in lists:
        for ref in ('c020', 'c009'):
            if ref in rrs and v != ref:
                d = rrs[v] - rrs[ref]
                paired[f'{v}_vs_{ref}'] = dict(delta=float(d.mean()), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
    stage_data = dict(base=base, pc=pc, eng=eng, dreams=dreams)
    presence = channel_presence(stage_data, lists.get('c020', prod), truth_keys, data['key'])
    n = len(truth_keys)
    violations = {k: presence.get(k, 0) for k in ('base_pool', 'engine2', 'dreams_tail')} if mask == 'dbdrop' else {}
    health = dict(molecules=n, base_nonempty=sum(bool((base.get(m) or [[]])[0]) for m in truth_keys),
                  engine2_covered=sum(m in eng and bool(eng[m].get('smiles')) for m in truth_keys),
                  pubchem_lists=sum(bool((pc.get(m) or {}).get('pc')) for m in truth_keys),
                  ice_molecules_scored=_scored(data['ice']), gl_molecules_scored=_scored(data['gl']),
                  e1_molecules_scored=_scored(data['e1']),
                  ice_meta=_meta_status('/kaggle/working/ice_work/ice_out.json.meta.json'),
                  gl_meta=_meta_status('/kaggle/working/gl_work/gl_out.json.meta.json'),
                  e1_meta=_meta_status('/kaggle/working/e1_work/gl_out.json.meta.json'),
                  stdout_failure_lines=dict(tee_counts or {}), soft_assert_failures=dict(fail),
                  dbdrop_purge_violations=violations, short_final_lists=sum(len(v) < 25 for v in prod.values()))
    healthy = (not fail and parity['c020'] is not None and parity['c020']['identical'] and health['engine2_covered'] == n
               and health['pubchem_lists'] > 0 and not any(violations.values())
               and all(health[k]['status'] == 'ok' for k in ('ice_meta', 'gl_meta', 'e1_meta')))
    exposed = [e['channel'] for e in EXPOSURE if e['status'] == 'exposed']
    result = dict(mask=mask, smoke=bool(smoke), molecules=n, healthy=bool(healthy), scores=scores, paired=paired,
                  channel_truth_presence=presence, replay_stats=replay_stats, exposed_channels=exposed,
                  qualification=('Production-matched candidate generation on the organizer NPX population; channels '
                                 'listed in exposed_channels kept production models that may have seen these '
                                 'structures, so results are diagnostic for those channels, not novel-structure proof.'),
                  runtime_s=dict(finalize=round(time.time() - t0), key_maps=keys_s), **extra_meta)
    dump_json(summary_dir / 'npx_result.json', result)
    dump_json(summary_dir / 'parity.json', parity)
    dump_json(summary_dir / 'channel_health.json', dict(healthy=bool(healthy), **health))
    dump_json(summary_dir / 'exposure.json', EXPOSURE)
    return result, parity, health


# ------------------------------------------------------------------------------------------------ local expectations
def expect_main(argv=None):
    """Aggregate expectations embedded in the kernels (manifest digest, purge row counts). No rows are written."""
    import argparse
    root = Path(__file__).resolve().parents[3]
    ap = argparse.ArgumentParser(description=expect_main.__doc__)
    ap.add_argument('--train', type=Path, default=root / 'data/raw/train.parquet')
    ap.add_argument('--manifest', type=Path, default=root / 'reports/val/npx_contract/query_manifest.parquet')
    ap.add_argument('--out', type=Path, default=root / 'reports/val/npx_contract/kernel_expect.json')
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args(argv)
    t0 = time.time()
    manifest, labels_all, _, _, query_smiles, info = build_queries(args.train)
    stored = pd.read_parquet(args.manifest)
    if manifest_digest(stored) != info['manifest_sha256']:
        raise AssertionError('build_queries does not reproduce the prepared manifest')
    truth = TruthSets.from_smiles(query_smiles)
    out = dict(manifest_sha256=info['manifest_sha256'], query=info, truth_sets=dict(
        official=len(truth.official), taut=len(truth.taut), compositions=len(truth.comps)), train={})
    for mask in MASKS:
        _, st = train_drop_mask(args.train, mask, truth, args.workers)
        out['train'][mask] = st
        print(mask, json.dumps({k: v for k, v in st.items() if k != 'match'}), flush=True)
    out['seconds'] = round(time.time() - t0)
    args.out.write_text(json.dumps(out, indent=2), encoding='utf-8')
    print('wrote', args.out)


if __name__ == '__main__':
    if sys.argv[1:2] == ['expect']:
        expect_main(sys.argv[2:])
    else:
        raise SystemExit('usage: npx_validation.py expect [--train ...] [--manifest ...] [--out ...]')
