# expA184 overlay cell for the m1 base (child-083 / child-084 lineage) -- DRAFT, not wired into any child.
# Used only after S3 PASS and a logged child decision (D-2026-10-28-05 names child-078b-a as the base; moving the overlay
# onto the m1 base needs its own DECISION_LOG entry). Appended as the last code cell, after m1's MERGE cell.
# Inputs (all written by m1's own stages): /kaggle/working/submission.csv (the merged answer),
# /kaggle/working/frozen_candidate_evidence.parquet (metric_key and library_max per final candidate, export_evidence.py),
# the competition test.parquet, and the P1 dataset with nis_deploy.json + cell_nis.py (EXP/EXP002/nis/cell_nis.py).
# Rule as registered: lists with library max >= 0.9 untouched; same-formula groups of size >= 2 re-ordered inside their
# slots by z(-log rank) + z(model); FREEZE-class candidates kept in place; strict on the scoring rerun (any error, a
# self-test r < 0.999 or < 95 % of eligible lists scored stops the run instead of falling back silently).
import glob, importlib.util, json, os, shutil, sys, time
import numpy as np
import pandas as pd

NIS_STRICT = IS_RERUN or COMMIT_MODE != 'fast'
_t0 = time.time()
_hits = sorted(glob.glob('/kaggle/input/**/nis_deploy.json', recursive=True), key=len)
assert _hits, 'expA184 P1 dataset (nis_deploy.json) not attached'
_spec = importlib.util.spec_from_file_location('cell_nis', os.path.join(os.path.dirname(_hits[0]), 'cell_nis.py'))
cell_nis = importlib.util.module_from_spec(_spec); sys.modules['cell_nis'] = cell_nis; _spec.loader.exec_module(cell_nis)

_sub = pd.read_csv(ROOT / 'submission.csv', dtype=str, keep_default_na=False)
assert _sub.molecule_id.tolist() == SAMPLE_IDS
_ev = pd.read_parquet(ROOT / 'frozen_candidate_evidence.parquet', columns=['molecule_id', 'smiles', 'metric_key', 'library_max'])
_lib = _ev.groupby('molecule_id', sort=False).library_max.max().to_dict()
_mkey = dict(zip(_ev.smiles.astype(str), _ev.metric_key))
from rdkit import Chem


def _nis_key(s):
    k = _mkey.get(s)
    if isinstance(k, str) and k:
        return k
    m = Chem.MolFromSmiles(s)
    return Chem.MolToInchiKey(m)[:14] if m is not None else None


_final = {str(m): dict(smiles=[x for x in s.split(';') if x], lib=float(_lib.get(str(m), np.nan)))
          for m, s in zip(_sub.molecule_id, _sub.smiles)}
_te = pd.read_parquet(COMP / 'test.parquet')
shutil.copyfile(ROOT / 'submission.csv', ROOT / 'submission_pre_nis.csv')
try:
    _out = cell_nis.apply(_final, _te, keys_fn=_nis_key, strict=NIS_STRICT)
except Exception:
    if NIS_STRICT:
        raise
    _out = _final
_new = pd.DataFrame({'molecule_id': _sub.molecule_id, 'smiles': [';'.join(_out[str(m)]['smiles']) for m in _sub.molecule_id]})
assert _new.smiles.str.split(';').map(lambda a: 1 <= len(a) <= 25 and len(set(a)) == len(a)).all()
assert all(sorted(a.split(';')) == sorted(b.split(';')) for a, b in zip(_new.smiles, _sub.smiles)), 'overlay changed a candidate set'
_new.to_csv(ROOT / 'submission.nis.tmp', index=False); os.replace(ROOT / 'submission.nis.tmp', ROOT / 'submission.csv')
print('NIS_OVERLAY_APPLIED', json.dumps(dict(changed=int((_new.smiles != _sub.smiles).sum()),
      top1_changed=int((_new.smiles.str.split(';').str[0] != _sub.smiles.str.split(';').str[0]).sum()),
      strict=bool(NIS_STRICT), seconds=round(time.time() - _t0, 1))), flush=True)
