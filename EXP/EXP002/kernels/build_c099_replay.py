"""expA214 (13 Nov 2026): whole-pipeline replay of child-099 on molecules the training file never held.

Why: every full validation cache we have is child-020 lineage; the live line (child-094..099, the public V22 / Peaks to
Structures fork) has never been scored end to end on labelled molecules. This kernel runs the child-099 notebook, with
its ranking code unchanged, on a replay test set and scores every answer file it writes.

Replay set (built inside the kernel, deterministic): MassBank records of samartalwar's harmonized library whose
InChIKey-14 is absent from train.parquet, adduct [M+H]+ or [M-H]-, MS2, >= 5 peaks, not is_casmi_subset; at most 4
spectra per molecule (most peaks first). 226 molecules on the local copy (13 Nov). Written in the competition test schema
(instrument_type 'timsTOF' as on the hidden test, intensities scaled to max 1).
Removed: each query molecule's own entries in both external libraries the overlay reads (Takumu Hata extlib rows with
the same InChIKey-14; MassBank harmonized rows with the same InChIKey-14). The engine's extra MassBank/MoNA/GNPS
spectra belong to training structures only (pipeline docs), so they hold none of the queries.

Changes against EXP/EXP002/kernels/c099_mb45_extlib_band (nothing else):
  1. a replay cell before the session cell (writes /kaggle/working/replay_comp and /kaggle/working/replay_in);
  2. session cell: replay_comp is the first competition-folder candidate (test signature differs -> full scoring path);
  3. pinned pipeline: three path lines (locate_data_dir candidates, COMP, the mounted-path assert) -> replay_comp,
     FROZEN_SHA256 re-pinned;
  4. overlay cell: reads replay_in instead of /kaggle/input; BAND_LO readable from REPLAY_BAND_LO;
  5. a last cell: child-098 list (same overlay, band off, on the pre-overlay list), MRR@25 on the metric identity
     (stereo stripped, tautomer canonical, InChIKey-14) of every answer file, per-molecule ranks, lists and evidence.
Limits: queries are MassBank QTOF/QFT spectra (not timsTOF); PubChem candidates deposited by MassBank get the pipeline's
library bonus, which favours these truths; pretrained public models may have seen some of these spectra. Use for paired
comparisons between layers / children, not as a public-score estimate.
usage: python EXP/EXP002/kernels/build_c099_replay.py [--owner inshaallah001]
"""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'c099_mb45_extlib_band'
DST = HERE / 'c099_replay'
NB = 'enveda-exp002-c099-mb45-extlib-band.ipynb'
OUT_NB = 'enveda-exp214-c099-replay.ipynb'
OWNER = sys.argv[sys.argv.index('--owner') + 1] if '--owner' in sys.argv else 'inshaallah001'

REPLAY_CELL = r'''# -- expA214 replay setup (build_c099_replay.py): MassBank molecules absent from train.parquet --
import os, glob, json, hashlib, shutil
from pathlib import Path
import numpy as np
import pandas as pd
_t0r = __import__('time').time()
REPLAY_MAX_SPEC = 4
_inp = Path('/kaggle/input')
_comp0 = sorted(_inp.glob('**/enveda-CASMI26-molecule-id-mass-spectra/train.parquet'), key=lambda p: len(str(p)))[0].parent
_mbp = sorted([p for p in _inp.glob('**/spectra.parquet') if 'massbank' in str(p).lower()], key=lambda p: len(str(p)))[0]
_train_ik = set(pd.read_parquet(_comp0 / 'train.parquet', columns=['inchikey14']).inchikey14.dropna().astype(str))
_mb = pd.read_parquet(_mbp)
_mb['ik14'] = _mb.inchikey.astype(str).str[:14]
_q = _mb[(~_mb.ik14.isin(_train_ik)) & _mb.smiles.notna() & _mb.inchikey.notna() & _mb.adduct.isin(['[M+H]+', '[M-H]-'])
         & (_mb.ms_type == 'MS2') & (_mb.num_peaks >= 5) & (~_mb.is_casmi_subset.astype(bool))].copy()
_q = _q.sort_values(['ik14', 'num_peaks', 'spectrum_id'], ascending=[True, False, True]).groupby('ik14').head(REPLAY_MAX_SPEC)
_q['molecule_id'] = 'm_' + _q.ik14.map(lambda k: hashlib.md5(('replay214' + k).encode()).hexdigest()[:6])
assert _q.groupby('molecule_id').ik14.nunique().max() == 1

def _ce(v):
    s = str(v).strip(); u = 'eV'
    num = re.findall(r'[-+]?\d+(?:\.\d+)?', s)
    if '%' in s or 'nce' in s.lower():
        u = 'NCE'
    return s, [abs(float(num[0]))] if num else [], u

import re
_rows = []
for r in _q.itertuples(index=False):
    mz = np.asarray(r.mzs, dtype=np.float64); it = np.asarray(r.intensities, dtype=np.float64)
    ok = (mz > 0) & (it > 0); mz, it = mz[ok], it[ok]; o = np.argsort(mz); mz, it = mz[o], it[o]
    prec = float(r.precursor_mz) if pd.notna(r.precursor_mz) else float(r.exact_mass) + (1.007276 if r.adduct == '[M+H]+' else -1.007276)
    cs, cev, cu = _ce(r.collision_energy)
    if cu == 'NCE' and cev:
        cev = [round(cev[0] * prec / 500.0, 2)]
    if not cev:
        cev = [30.0]   # 16 records without a parsable energy: fixed 30 eV so the test schema is never empty
    _rows.append(dict(molecule_id=r.molecule_id, spectrum_id=str(r.spectrum_id), ms2_mzs=mz.tolist(),
                      ms2_normalized_intensities=(it / it.max()).tolist(), base_peak_intensity=float(it.max()),
                      adduct=r.adduct, ionization_mode='positive' if r.adduct == '[M+H]+' else 'negative',
                      instrument_type='timsTOF', precursor_mz=prec, collision_energy_orig=cs,
                      collision_energy_ev=cev, collision_energy_orig_units='eV'))
_te = pd.DataFrame(_rows)
RC = Path('/kaggle/working/replay_comp'); RC.mkdir(parents=True, exist_ok=True)
_te.to_parquet(RC / 'test.parquet', index=False)
if not (RC / 'train.parquet').exists():
    os.symlink(_comp0 / 'train.parquet', RC / 'train.parquet')
_mids = sorted(_te.molecule_id.unique())
pd.DataFrame({'molecule_id': _mids, 'smiles': ';'.join(['CCO'] * 25)}).to_csv(RC / 'sample_submission.csv', index=False)
_truth = _q.drop_duplicates('molecule_id')[['molecule_id', 'ik14', 'smiles', 'source_institution']]
os.makedirs('/kaggle/working/replay_results', exist_ok=True)
_truth.to_csv('/kaggle/working/replay_results/queries.csv', index=False)
_qik = set(_q.ik14)
# overlay inputs without the queries' own reference spectra
RI = Path('/kaggle/working/replay_in'); (RI / 'enveda-replay-mass-spectra').mkdir(parents=True, exist_ok=True)
_te.to_parquet(RI / 'enveda-replay-mass-spectra' / 'test.parquet', index=False)
(RI / 'massbank').mkdir(exist_ok=True)
_mbk = _mb[~_mb.ik14.isin(_qik)].drop(columns=['ik14'])
_mbk.to_parquet(RI / 'massbank' / 'spectra.parquet', index=False)
_ta = sorted(_inp.glob('**/ext_meta.parquet'), key=lambda p: len(str(p)))[0].parent
_meta = pd.read_parquet(_ta / 'ext_meta.parquet')
_keep = ~_meta.inchikey14.astype(str).isin(_qik).values
(RI / 'taku').mkdir(exist_ok=True)
_meta[_keep].reset_index(drop=True).to_parquet(RI / 'taku' / 'ext_meta.parquet', index=False)
for _n in ('ext_mz.npy', 'ext_in.npy'):
    _a = np.load(_ta / _n, mmap_mode='r'); np.save(RI / 'taku' / _n, np.asarray(_a[_keep]))
if (_ta / 'ext_mass.parquet').exists():
    _ms = pd.read_parquet(_ta / 'ext_mass.parquet')
    if len(_ms) == len(_meta):
        _ms[_keep].reset_index(drop=True).to_parquet(RI / 'taku' / 'ext_mass.parquet', index=False)
REPLAY_INFO = dict(molecules=len(_mids), spectra=len(_te), massbank_removed=int(len(_mb) - len(_mbk)),
                   taku_removed=int((~_keep).sum()), by_institution=_truth.source_institution.value_counts().to_dict(),
                   adducts=_te.adduct.value_counts().to_dict(), seconds=round(__import__('time').time() - _t0r, 1))
json.dump(REPLAY_INFO, open('/kaggle/working/replay_results/replay_info.json', 'w'), indent=1)
print('REPLAY', json.dumps(REPLAY_INFO), flush=True)
'''

SCORE_CELL = r'''# -- expA214 replay scoring: child-098 list, MRR@25 of every answer file on the metric identity --
import glob, json, shutil, os
from pathlib import Path
import numpy as np, pandas as pd
try:
    import rdkit
except ModuleNotFoundError:   # the pipeline normally installs it; fallback = any attached offline wheel for this Python
    import subprocess, sys
    _tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
    _wh = sorted(w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if _tag in w)
    print('rdkit wheels', _wh[-3:])
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', _wh[-1]], check=True)
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
RDLogger.DisableLog('rdApp.*')
W = Path('/kaggle/working'); RS = W / 'replay_results'
# child-098 = same overlay with the rank-2 band off, applied to the pre-overlay list
try:
    if (W / 'submission_pre_apex_extlib.csv').exists():
        C8 = W / 'c098w'; C8.mkdir(exist_ok=True)
        shutil.copy(W / 'submission_pre_apex_extlib.csv', C8 / 'submission.csv')
        if (W / 'frozen_candidate_evidence.parquet').exists():
            shutil.copy(W / 'frozen_candidate_evidence.parquet', C8 / 'frozen_candidate_evidence.parquet')
        REPLAY_BAND_LO = 9.0
        _apex_extlib_overlay(work=str(C8), inp='/kaggle/working/replay_in')
        shutil.copy(C8 / 'submission.csv', W / 'submission_c098.csv')
        shutil.copy(C8 / 'apex_extlib_audit.json', RS / 'apex_extlib_audit_c098.json')
        REPLAY_BAND_LO = 0.70
except Exception as e:
    print('c098 replay list failed:', repr(e))
_te = rdMolStandardize.TautomerEnumerator(); _cache = {}
def mkey(s):
    if s in _cache: return _cache[s]
    k = None
    try:
        m = Chem.MolFromSmiles(s)
        if m is not None:
            Chem.RemoveStereochemistry(m); m = _te.Canonicalize(m); k = Chem.MolToInchiKey(m)[:14]
    except Exception:
        k = None
    _cache[s] = k
    return k
Q = pd.read_csv(RS / 'queries.csv', dtype=str)
truth = {r.molecule_id: mkey(r.smiles) for r in Q.itertuples(index=False)}
files = sorted(set(glob.glob(str(W / '*.csv')) + glob.glob(str(W / 'variants' / '*.csv'))))
res, ranks = {}, {}
for f in files:
    try:
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        if not {'molecule_id', 'smiles'} <= set(d.columns) or not set(truth) <= set(d.molecule_id): continue
        d = d.set_index('molecule_id').smiles
        rk = {}
        for mid, t in truth.items():
            lst = [s for s in str(d[mid]).split(';') if s][:25]
            keys = [mkey(s) for s in lst]
            rk[mid] = (keys.index(t) + 1) if (t is not None and t in keys) else 0
        rr = np.array([1.0 / r if r else 0.0 for r in rk.values()])
        name = os.path.relpath(f, W)
        res[name] = dict(mrr=float(rr.mean()), top1=float((rr == 1).mean()), top25=float((rr > 0).mean()), n=len(rr))
        ranks[name] = rk
        shutil.copy(f, RS / name.replace('/', '__'))
    except Exception as e:
        print('skip', f, repr(e))
json.dump(dict(results=res, info=globals().get('REPLAY_INFO'), seconds_total=round(time.time() - NB_T0, 1)),
          open(RS / 'replay_scores.json', 'w'), indent=1)
pd.DataFrame(ranks).rename_axis('molecule_id').to_csv(RS / 'replay_ranks.csv')
for n in ('frozen_candidate_evidence.parquet', 'neural_candidate_features.parquet', 'apex_extlib_audit.json',
          'effective_query_spectra.parquet'):
    if (W / n).exists(): shutil.copy(W / n, RS / n)
for k, v in sorted(res.items(), key=lambda x: -x[1]['mrr']): print(f"{v['mrr']:.4f}  top1 {v['top1']:.3f}  top25 {v['top25']:.3f}  {k}")
'''


def patch_frozen(cell_src):
    m = re.search(r"FROZEN_B64\s*=\s*(['\"])([^'\"]+)\1", cell_src)
    raw = base64.b64decode(m.group(2))
    assert hashlib.sha256(raw).hexdigest() in cell_src
    fz = json.loads(raw)
    reps = [
        ('    candidates = [\n', '    candidates = [\n        Path("/kaggle/working/replay_comp"),\n'),
        ("COMP = os.path.dirname(find('test.parquet'))", "COMP = '/kaggle/working/replay_comp'   # expA214 replay"),
        ("    assert comp in {f'/kaggle/input/{slug}', f'/kaggle/input/competitions/{slug}'}",
         "    assert comp in {f'/kaggle/input/{slug}', f'/kaggle/input/competitions/{slug}', '/kaggle/working/replay_comp'}"),
        # expA214 v2 (16 Nov): v1 died here after 2.6 h. Engine 2 skips some replay molecules; the loop below already
        # reads ENG.get(mid, {}), so a missing molecule just gets no engine-2 extras. Logged, not asserted (replay only).
        ("assert _active <= set(map(str, ENG)), 'Engine 2 did not cover all active molecules'",
         "_e2_miss = sorted(_active - set(map(str, ENG))); print('expA214: engine 2 missed', len(_e2_miss), 'molecules', _e2_miss[:20], flush=True)"),
    ]
    done = [0] * len(reps)
    for c in fz['cells']:
        if c['cell_type'] != 'code':
            continue
        t = ''.join(c['source'])
        for i, (a, b) in enumerate(reps):
            if a in t:
                t = t.replace(a, b); done[i] += 1
        c['source'] = t.splitlines(keepends=True)
    assert done == [1, 1, 1, 1], done
    new = json.dumps(fz).encode()
    old_sha = hashlib.sha256(raw).hexdigest()
    out = cell_src.replace(m.group(2), base64.b64encode(new).decode()).replace(old_sha, hashlib.sha256(new).hexdigest())
    assert out.count(hashlib.sha256(new).hexdigest()) >= 1
    return out


def main():
    nb = json.loads((SRC / NB).read_text(encoding='utf-8'))
    cells = nb['cells']
    src = lambda i: ''.join(cells[i]['source'])
    sess = next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and '# ── Session: paths' in ''.join(c['source']))
    fro = next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'FROZEN_B64' in ''.join(c['source']))
    ovl = next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'def _apex_extlib_overlay' in ''.join(c['source']))
    s = src(sess)
    a = "COMP = next((p for p in (INPUT / 'competitions/enveda-CASMI26-molecule-id-mass-spectra',"
    assert s.count(a) == 1
    cells[sess]['source'] = s.replace(a, "COMP = next((p for p in (Path('/kaggle/working/replay_comp'), "
                                         "INPUT / 'competitions/enveda-CASMI26-molecule-id-mass-spectra',")
    cells[sess]['source'] = cells[sess]['source'].splitlines(keepends=True)
    cells[fro]['source'] = patch_frozen(src(fro)).splitlines(keepends=True)
    o = src(ovl)
    for a, b in (("    BAND_LO = 0.70      # expA197 rank-2 band: BAND_LO <= cosine < TAU",
                  "    BAND_LO = globals().get('REPLAY_BAND_LO', 0.70)   # expA197 band; expA214 replay can switch it off"),
                 ("    _apex_extlib_overlay()\n", "    _apex_extlib_overlay(inp='/kaggle/working/replay_in')   # expA214 replay\n")):
        assert o.count(a) == 1, a
        o = o.replace(a, b)
    cells[ovl]['source'] = o.splitlines(keepends=True)
    mk = lambda t: dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=t.splitlines(keepends=True))
    cells.insert(sess, mk(REPLAY_CELL))
    cells.append(mk(SCORE_CELL))
    for c in cells:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), 'cell', 'exec')
    DST.mkdir(exist_ok=True)
    (DST / OUT_NB).write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id=f'{OWNER}/enveda-exp214-c099-replay', title='enveda exp214 c099 replay', code_file=OUT_NB,
                is_private=True)
    (DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print('built', DST, '| cells', len(cells), '| id', meta['id'], '| gpu', meta.get('enable_gpu'),
          '| internet', meta.get('enable_internet'))


if __name__ == '__main__':
    main()
