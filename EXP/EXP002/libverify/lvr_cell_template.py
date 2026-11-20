# ── Ours · 4 (child-107, expA221): LVR - library-verified rejection on the final list ──
# Basis (official data page): class 2 and class 3 answers have NO public reference MS/MS spectra; a class-1 answer has
# public spectra, and its own spectra match the query. So a guess whose own public reference spectra exist in the query's
# ionization mode, but all match the query poorly, is wrong in every class. train.parquet is the aggregation of the public
# libraries, so "public reference spectra" = train.parquet rows with that structure's InChIKey14 (any ingest_lib).
# Rule: for each guess with >= 1 same-mode reference spectrum, S = max weighted spectral-entropy similarity between any
# query spectrum of the molecule and any reference spectrum of the guess (same ionization mode). S < LV_T -> rejected.
# Rejected guesses move below the other guesses; the order inside both groups is kept; nothing is added or removed.
# Protected: rank 1 when the pipeline's library_max >= 0.90, and rank 1 when the external-library overlay set it.
# Calibration (expA221, enveda-np-examples, same instrument and pipeline as the test): see reports/expA221_*.
# Safety: runs only on a real pipeline answer in the scoring rerun; time guard; any exception, failed check or time-out
# keeps the input submission.csv byte for byte. Fast commit: self-test + a timed reference-stream dry run only.
# Names use the prefix _lv_. Audit: /kaggle/working/lvr_audit.json
import csv as _lv_csv, glob as _lv_glob, hashlib as _lv_hashlib, json as _lv_json, os as _lv_os, time as _lv_time
import traceback as _lv_tb
from pathlib import Path as _LV_Path

_LV_VERSION = '1.0.0'
_LV_T = __LV_T__
_LV_MAX_REFS = 400              # reference spectra kept per structure (first seen); S < LV_T over them -> rejected
_LV_BUDGET_S = 1500.0           # whole step in the scoring run
_LV_SESSION_S = 8.75 * 3600     # session guard (seconds after NB_T0): no LVR start later than this minus _LV_NEED_S
_LV_NEED_S = 900.0
_LV_SIM_SRC = __LV_SIM_SRC__
_LV_SIM_SHA256 = '__LV_SIM_SHA__'
_lv_ns = {}
assert _lv_hashlib.sha256(_LV_SIM_SRC.encode('utf-8')).hexdigest() == _LV_SIM_SHA256, 'lvr: similarity source hash'
exec(compile(_LV_SIM_SRC, 'lvr_sim.py', 'exec'), _lv_ns)
_lv_clean, _lv_sim = _lv_ns['clean'], _lv_ns['entropy_sim']


def _lv_selftest():
    a = _lv_clean([100.0, 150.0, 200.0], [1.0, 0.5, 0.25], 300.0)
    assert abs(_lv_sim(a, a) - 1.0) < 1e-9, 'lvr: self-similarity'
    b = _lv_clean([110.0, 160.0], [1.0, 1.0], 300.0)
    assert _lv_sim(a, b) == 0.0, 'lvr: disjoint similarity'
    c = _lv_clean([100.0, 150.0, 250.0], [1.0, 0.5, 0.25], 300.0)
    assert 0.0 < _lv_sim(a, c) < 1.0, 'lvr: partial similarity'
    assert _lv_clean([299.0], [1.0], 300.0) is None, 'lvr: precursor window'
    return 'ok'


def _lv_read(path):
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(_lv_csv.DictReader(f))
    assert rows and all(list(r) == ['molecule_id', 'smiles'] and r['smiles'] is not None for r in rows), 'lvr: columns'
    ids = [r['molecule_id'] for r in rows]
    assert len(ids) == len(set(ids)), 'lvr: duplicate molecule_id'
    return ids, {r['molecule_id']: r['smiles'] for r in rows}


def _lv_write(path, ids, lists):
    tmp = str(path) + '.lv'
    with open(tmp, 'w', newline='', encoding='utf-8') as f:
        wr = _lv_csv.writer(f, lineterminator='\n')
        wr.writerow(['molecule_id', 'smiles'])
        for m in ids:
            wr.writerow([m, lists[m]])
    return tmp


def _lv_paths():
    def pick(name):
        hits = sorted(_lv_glob.glob(f'/kaggle/input/**/{name}', recursive=True),
                      key=lambda p: ('mass-spectra' not in p.lower(), len(p)))
        assert hits, f'lvr: {name} not found'
        return hits[0]
    return pick('train.parquet'), pick('test.parquet')


def _lv_mode(x):
    return 'n' if 'neg' in str(x).lower() else 'p'


def _lv_queries(test_path):
    import pandas as pd
    te = pd.read_parquet(test_path, columns=['molecule_id', 'ionization_mode', 'precursor_mz', 'ms2_mzs',
                                             'ms2_normalized_intensities'])
    q = {}
    for r in te.itertuples(index=False):
        pk = _lv_clean(r.ms2_mzs, r.ms2_normalized_intensities, float(r.precursor_mz))
        if pk is not None:
            q.setdefault(str(r.molecule_id), []).append((_lv_mode(r.ionization_mode), pk))
    return q


def _lv_keys(guesses):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    out = {}
    for g in guesses:
        k = None
        try:
            m = Chem.MolFromSmiles(g)
            if m is not None:
                k = Chem.MolToInchiKey(m)[:14] or None
        except Exception:
            k = None
        out[g] = k
    return out


def _lv_refs(train_path, want, deadline):
    import pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq
    pf = pq.ParquetFile(train_path)
    vs = pa.array(sorted(want))
    refs, n_rows = {}, 0
    for b in pf.iter_batches(batch_size=100_000, columns=['inchikey14', 'ionization_mode', 'precursor_mz', 'ms2_mzs',
                                                          'ms2_normalized_intensities']):
        if _lv_time.monotonic() > deadline:
            raise TimeoutError('lvr: reference stream past its deadline')
        sub = b.filter(pc.is_in(b.column('inchikey14'), value_set=vs))
        if sub.num_rows == 0:
            continue
        d = sub.to_pydict()
        for k, mo, pr, mz, it in zip(d['inchikey14'], d['ionization_mode'], d['precursor_mz'], d['ms2_mzs'],
                                     d['ms2_normalized_intensities']):
            lst = refs.setdefault(k, [])
            if len(lst) >= _LV_MAX_REFS:
                continue
            pk = _lv_clean(mz, it, float(pr) if pr is not None else -1.0)
            if pk is not None:
                lst.append((_lv_mode(mo), pk)); n_rows += 1
    return refs, n_rows


def _lv_rejected(qs, rs, t):
    """True when the guess has >= 1 reference in a query mode and every (query, reference) pair scores below t."""
    modes = {m for m, _ in qs}
    seen = False
    for rm, rp in rs:
        if rm not in modes:
            continue
        seen = True
        for qm, qp in qs:
            if qm == rm and _lv_sim(qp, rp) >= t:
                return False
    return seen


def _lv_protected_rank1(root):
    """Rank-1 guesses that must not move: library_max >= 0.90, or set by the external-library overlay."""
    prot = {}
    try:
        import pandas as pd
        ev = root / 'frozen_candidate_evidence.parquet'
        if ev.exists():
            e = pd.read_parquet(ev, columns=['molecule_id', 'library_max'])
            for m, v in e.groupby('molecule_id', sort=False).library_max.first().items():
                if v is not None and float(v) >= 0.90:
                    prot[str(m)] = 'library_max'
    except Exception:
        pass
    try:
        pre = root / 'submission_pre_apex_extlib.csv'
        if pre.exists():
            _, a = _lv_read(pre)
            return prot, a
    except Exception:
        pass
    return prot, {}


def _lv_apply(ids, lists, q, keys, refs, prot, pre_ext, t):
    out, n = {}, dict(molecules=len(ids), with_queries=0, guesses=0, guesses_with_refs=0, rejected=0,
                      lists_changed=0, rank1_changed=0, rank1_protected=0, rejected_at_rank1=0, rejected_rank2_5=0)
    for m in ids:
        g = [x.strip() for x in lists[m].split(';')]
        qs = q.get(m)
        if not qs or len(g) < 2:
            out[m] = lists[m]; continue
        n['with_queries'] += 1
        rej = []
        for i, x in enumerate(g):
            n['guesses'] += 1
            k = keys.get(x)
            rs = refs.get(k) if k else None
            if rs:
                n['guesses_with_refs'] += 1
            r = bool(rs) and _lv_rejected(qs, rs, t)
            if r and i == 0 and (m in prot or (m in pre_ext and pre_ext[m].split(';')[0].strip() != g[0])):
                n['rank1_protected'] += 1; r = False
            rej.append(r)
        n['rejected'] += sum(rej)
        n['rejected_at_rank1'] += int(rej[0])
        n['rejected_rank2_5'] += sum(rej[1:5])
        new = [x for x, r in zip(g, rej) if not r] + [x for x, r in zip(g, rej) if r]
        assert sorted(new) == sorted(g) and len(new) == len(g), 'lvr: reorder changed the guess set'
        if new != g:
            n['lists_changed'] += 1
            n['rank1_changed'] += int(new[0] != g[0])
            out[m] = ';'.join(new)
        else:
            out[m] = lists[m]
    return out, n


# ---- run (everything above is definitions) ----
_lv_audit = dict(item='expA221 LVR library-verified rejection', cell_version=_LV_VERSION, threshold=_LV_T,
                 sim_sha256=_LV_SIM_SHA256, status='not started')
globals().pop('_lv_parent_bytes', None)
_lv_t0 = _lv_time.monotonic()
_lv_root = _LV_Path(globals().get('ROOT', '/kaggle/working'))
_lv_sub = _lv_root / 'submission.csv'
try:
    _lv_audit['p5tail_status'] = (globals().get('_p5_audit') or {}).get('status')
    _lv_audit['selftest'] = _lv_selftest()
    _lv_left = None
    if isinstance(globals().get('NB_T0'), (int, float)):
        _lv_left = _LV_SESSION_S - (_lv_time.time() - NB_T0)
    _lv_allow = _LV_BUDGET_S if _lv_left is None else min(_LV_BUDGET_S, _lv_left)
    _lv_audit['seconds_allowed'] = round(_lv_allow, 1)
    _lv_deadline = _lv_t0 + _lv_allow
    _lv_train, _lv_test = _lv_paths()
    if globals().get('PIPELINE_DONE'):
        if _lv_allow < _LV_NEED_S:
            raise TimeoutError('lvr: session-time guard')
        _lv_parent_bytes = _lv_sub.read_bytes()
        _lv_audit['input_sha256'] = _lv_hashlib.sha256(_lv_parent_bytes).hexdigest()
        _lv_ids, _lv_lists = _lv_read(_lv_sub)
        _lv_q = _lv_queries(_lv_test)
        _lv_guess = sorted({x.strip() for s in _lv_lists.values() for x in s.split(';') if x.strip()})
        _lv_keys_map = _lv_keys(_lv_guess)
        _lv_want = {k for k in _lv_keys_map.values() if k}
        _lv_audit['keys'] = dict(guesses=len(_lv_guess), keys=len(_lv_want), t_s=round(_lv_time.monotonic() - _lv_t0, 1))
        _lv_refs_map, _lv_audit['ref_rows'] = _lv_refs(_lv_train, _lv_want, _lv_deadline - 120)
        _lv_audit['structures_with_refs'] = len(_lv_refs_map)
        _lv_prot, _lv_pre = _lv_protected_rank1(_lv_root)
        _lv_new, _lv_audit['counts'] = _lv_apply(_lv_ids, _lv_lists, _lv_q, _lv_keys_map, _lv_refs_map, _lv_prot,
                                                 _lv_pre, _LV_T)
        if _lv_audit['counts']['lists_changed']:
            _lv_tmp = _lv_write(_lv_sub, _lv_ids, _lv_new)
            _lv_ids2, _lv_back = _lv_read(_lv_tmp)
            assert _lv_ids2 == _lv_ids and _lv_back == _lv_new, 'lvr: written file differs'
            if _lv_time.monotonic() > _lv_deadline:
                raise TimeoutError('lvr: time budget exceeded before the file replace')
            _lv_tmp_bytes = _LV_Path(_lv_tmp).read_bytes()
            _lv_os.replace(_lv_tmp, _lv_sub)
            assert _lv_sub.read_bytes() == _lv_tmp_bytes, 'lvr: replaced file differs'
        _lv_audit.update(status='applied' if _lv_audit['counts']['lists_changed'] else 'applied: no list changed',
                         output_sha256=_lv_hashlib.sha256(_lv_sub.read_bytes()).hexdigest())
    elif not globals().get('IS_RERUN'):
        # fast commit: dry run of the reference stream on 300 structures of the visible test placeholder's source
        import pyarrow.parquet as _lv_pq
        _lv_before = _lv_sub.read_bytes() if _lv_sub.exists() else None
        _lv_first = next(_lv_pq.ParquetFile(_lv_train).iter_batches(batch_size=20_000, columns=['inchikey14']))
        _lv_want = set(_lv_first.column('inchikey14').to_pylist()[:300])
        _lv_q = _lv_queries(_lv_test)
        _lv_audit['dry_run'] = dict(queries_molecules=len(_lv_q), want=len(_lv_want))
        _lv_refs_map, _lv_rows = _lv_refs(_lv_train, _lv_want, _lv_deadline)
        _lv_audit['dry_run'].update(structures_with_refs=len(_lv_refs_map), ref_rows=_lv_rows,
                                    stream_s=round(_lv_time.monotonic() - _lv_t0, 1))
        assert (_lv_sub.read_bytes() if _lv_sub.exists() else None) == _lv_before, 'lvr: fast commit changed submission.csv'
        _lv_audit['status'] = 'fast commit: self-test and reference-stream dry run only, submission.csv unchanged'
    else:
        _lv_audit['status'] = 'input file kept: no pipeline answer in a scoring run'
except Exception as _lv_exc:
    _lv_tb.print_exc()
    _lv_audit.update(status='input file kept after an error', exception=repr(_lv_exc)[:500])
    try:
        if '_lv_parent_bytes' in globals() and _lv_sub.read_bytes() != _lv_parent_bytes:
            _lv_sub.write_bytes(_lv_parent_bytes)
            _lv_audit['restored_input_bytes'] = True
        if _lv_os.path.exists(str(_lv_sub) + '.lv'):
            _lv_os.remove(str(_lv_sub) + '.lv')
    except Exception as _lv_exc2:
        _lv_audit['restore_error'] = repr(_lv_exc2)[:300]
    print('LVR FAILED', repr(_lv_exc)[:300], flush=True)
_lv_audit['total_s'] = round(_lv_time.monotonic() - _lv_t0, 1)
try:
    (_lv_root / 'lvr_audit.json').write_text(_lv_json.dumps(_lv_audit, indent=1, default=str), encoding='utf-8')
except Exception:
    pass
print('[lvr]', _lv_json.dumps({k: _lv_audit.get(k) for k in ('status', 'threshold', 'selftest', 'keys', 'ref_rows',
                                                             'structures_with_refs', 'counts', 'dry_run', 'total_s',
                                                             'exception')}, default=str), flush=True)
