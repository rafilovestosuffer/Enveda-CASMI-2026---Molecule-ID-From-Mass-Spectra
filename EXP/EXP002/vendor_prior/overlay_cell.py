# ===== exp002 child-103 (expA217): vendor reference-standard prior, last layer =====
# Catalogue = AnalytiCon Discovery NPs + PhytoLab phyproof reference substances, InChIKey-14 from COCONUT 2026-11 (CC0),
# built by build_catalogue.py in the attached dataset. Idea: heliosli's MEGx prior (his public demo, 0.495).
# Rule (reports/expA217_prereg_2026-11-17.md): molecules with pipeline library_max >= 0.90 and molecules whose rank 1 the
# ExtLib overlay changed are left alone; otherwise, if rank 1 is not in the catalogue and rank 2 or 3 is, the best-ranked
# catalogue member moves to rank 1. Any failure leaves submission.csv as it was.
def _vendor_prior(work='/kaggle/working', inp='/kaggle/input', K=3, LIB_TAU=0.90):
    import os, glob, json, time, shutil
    import pandas as pd
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    t0 = time.time()
    sp = os.path.join(work, 'submission.csv')
    ev_path = os.path.join(work, 'frozen_candidate_evidence.parquet')
    cat = sorted(glob.glob(inp + '/**/vendor_catalogue.parquet', recursive=True), key=len)
    audit = dict(K=K, lib_tau=LIB_TAU, status='')
    if not os.path.exists(sp) or not os.path.exists(ev_path) or not cat:
        audit['status'] = 'skipped: submission %s, evidence %s, catalogue %s' % (
            os.path.exists(sp), os.path.exists(ev_path), bool(cat))
        print('[vendor]', audit['status'])
        json.dump(audit, open(os.path.join(work, 'vendor_prior_audit.json'), 'w'), indent=2)
        return
    C = set(pd.read_parquet(cat[0], columns=['key14']).key14)
    ev = pd.read_parquet(ev_path, columns=['molecule_id', 'library_max'])
    lib_max = {str(m): float(v) for m, v in ev.groupby('molecule_id', sort=False).library_max.max().items()}
    pre_x = os.path.join(work, 'submission_pre_apex_extlib.csv')
    x_r1 = {}
    if os.path.exists(pre_x):
        _px = pd.read_csv(pre_x, dtype=str, keep_default_na=False)
        x_r1 = {str(m): s.split(';')[0] for m, s in zip(_px.molecule_id, _px.smiles)}
    sub = pd.read_csv(sp, dtype=str, keep_default_na=False)
    shutil.copy(sp, os.path.join(work, 'submission_pre_vendor.csv'))
    _k = {}
    def k14(s):
        if s not in _k:
            try:
                m = Chem.MolFromSmiles(s)
                _k[s] = Chem.MolToInchiKey(m)[:14] if m is not None else None
            except Exception:
                _k[s] = None
        return _k[s]
    n = dict(lists=len(sub), protected_lib=0, protected_extlib=0, rank1_in_cat=0, eligible=0, fired=0, fired_at=[0] * K)
    out = []
    for mid, s in zip(sub.molecule_id.astype(str), sub.smiles.astype(str)):
        L = [x for x in s.split(';') if x]
        try:
            if lib_max.get(mid, 1.0) >= LIB_TAU:
                n['protected_lib'] += 1; out.append(s); continue
            if mid in x_r1 and L and x_r1[mid] != L[0]:
                n['protected_extlib'] += 1; out.append(s); continue
            if not L or k14(L[0]) in C:
                n['rank1_in_cat'] += int(bool(L)); out.append(s); continue
            n['eligible'] += 1
            j = next((i for i in range(1, min(K, len(L))) if k14(L[i]) in C), None)
            if j is None:
                out.append(s); continue
            L = [L[j]] + L[:j] + L[j + 1:]
            n['fired'] += 1; n['fired_at'][j] += 1
            out.append(';'.join(L))
        except Exception:
            out.append(s)
    res = sub.copy(); res['smiles'] = out
    assert len(res) == len(sub) and res.smiles.str.split(';').map(len).max() <= 25
    tmp = os.path.join(work, 'submission.vendor.tmp.csv')
    res.to_csv(tmp, index=False); os.replace(tmp, sp)
    audit.update(n, catalogue=cat[0], catalogue_keys=len(C), status='ok', elapsed_s=round(time.time() - t0, 1))
    json.dump(audit, open(os.path.join(work, 'vendor_prior_audit.json'), 'w'), indent=2)
    print('[vendor] SUCCESS', audit)

try:
    _vendor_prior()
except Exception:
    import traceback
    traceback.print_exc()
    print('[vendor] failed; existing submission preserved.')
