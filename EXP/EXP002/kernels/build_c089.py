"""D-2026-11-02-11 (post-hoc, labelled): child-089 = child-086 + our r3p overlay (heliosli/casmi26-0-481 cell 24 mechanics,
copied: analog search over the training library, 19 modifications, modified cosine >= 0.85, single-edit products, the best
product not already in the list / pools goes to rank 2). Two replacements for his private datasets: the analog library is
built in the kernel from the competition's train.parquet (as the expA192 lab did), and the edit site is ranked by his
evidence site_score (the lab's best ranker) instead of his private LightGBM site model. The cell runs after child-086's
final layer, on submission.csv; any failure leaves submission.csv unchanged.
    python EXP/EXP002/kernels/build_c089.py"""
import json, os, sys, textwrap
# optional: python build_c089.py c090 CH2,CH2O  -> child-090, edits restricted to those kinds (D-2026-11-03-02)
CHILD = sys.argv[1] if len(sys.argv) > 1 else 'c089'
KEEP = sys.argv[2].split(',') if len(sys.argv) > 2 else None
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
src = open(R + '/tmp/pub_1102/h481/code.py', encoding='utf-8').read()
R3P0 = src.index('def _r3p_overlay(')
cut = lambda a, b: src[src.index(a, R3P0):src.index(b, R3P0)]
mods = src[src.index('R3P_MODS = {'):src.index('\n}\n', src.index('R3P_MODS = {')) + 3]
modcos = textwrap.dedent(cut('    @numba.njit(cache=False)\n    def modcos', '    Z = np.load(os.path.join(lib_dir, "lib_peaks.npz"))'))
helpers = textwrap.dedent(cut('    def site_edits(', '    def evid_feats('))
evid = textwrap.dedent(cut('    def evid_feats(', '    def atom_env('))
qblock = textwrap.dedent(cut('    te_df = globals().get("te")', '    ev = pd.read_parquet(paths["ev"]'))
SRC_CELL = '''# ===== our r3p overlay (D-2026-11-02-11, post-hoc, labelled) after the final layer =====
# heliosli/casmi26-0-481 cell 24's library-analog edit at rank 2, his code copied where marked. Replaced: the analog library
# (built here from train.parquet: [M+H]+ / [M-H]- / [M+Na]+, top 32 peaks <= precursor + 1, sqrt(intensity / max)) and the
# site model (his evidence site_score instead of his private LightGBM). Rank 1 and the order of the rest are unchanged.
def _r3p_ours(work='/kaggle/working', inp='/kaggle/input'):
    import glob, json, os, shutil, subprocess, sys, time
    from itertools import combinations
    import numba
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    t0 = time.monotonic()
    budget = 2400.0
    if "NB_T0" in globals():
        budget = max(0.0, min(budget, 7.9 * 3600 - (time.time() - float(globals()["NB_T0"]))))
    try:
        from rdkit import Chem
    except ImportError:
        wh = sorted(glob.glob(inp + '/**/rdkit-*cp%d%d*.whl' % sys.version_info[:2], recursive=True))
        assert wh, 'no rdkit wheel for this Python'
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', wh[0]], check=True)
    from rdkit import Chem, RDLogger
    from rdkit.Chem import AllChem, Descriptors
    RDLogger.DisableLog("rdApp.*")
    tau = 0.85
    # ---- copied from heliosli/casmi26-0-481 cell 24
''' + textwrap.indent(mods + modcos + '''rxn = {k: [AllChem.ReactionFromSmarts(f"{s}>>[*:1]{g}") for s, g in v[1]] for k, v in R3P_MODS.items()}
HM, EM, NA = 1.00782503207, 0.00054858, 22.98976928
PT = Chem.GetPeriodicTable()
''' + helpers + evid, '    ') + '''    # ---- end of copied block
    # analog library from train.parquet (replaces his lib_peaks.npz / lib_struct.parquet / lib_groups.parquet)
    GR = ['positive|[M+H]+', 'negative|[M-H]-', 'positive|[M+Na]+']; gid_of = {g: i for i, g in enumerate(GR)}
    tr = sorted(glob.glob(inp + '/**/train.parquet', recursive=True), key=len)[0]
    pf = pq.ParquetFile(tr); n_all = pf.metadata.num_rows
    LM = np.zeros((n_all, 32), np.float32); LI = np.zeros((n_all, 32), np.float32)
    LN = np.zeros(n_all, np.int16); LP = np.zeros(n_all); LG = np.zeros(n_all, np.int8); SS = []
    n = 0
    for b in pf.iter_batches(batch_size=50000, columns=['normalized_smiles', 'adduct', 'ionization_mode', 'precursor_mz',
                                                        'ms2_mzs', 'ms2_normalized_intensities']):
        for r in b.to_pandas().itertuples(index=False):
            g = gid_of.get(f'{r.ionization_mode}|{r.adduct}')
            if g is None:
                continue
            mz = np.asarray(r.ms2_mzs, np.float32); it = np.asarray(r.ms2_normalized_intensities, np.float32); prec = float(r.precursor_mz)
            idx = np.flatnonzero((mz <= prec + 1.0) & (it > 0))
            if not len(idx):
                continue
            o = np.argsort(-it[idx])[:32]; k = len(o)
            LM[n, :k] = mz[idx[o]]; LI[n, :k] = np.sqrt(it[idx[o]] / it[idx[o[0]]]); LN[n] = k; LP[n] = prec; LG[n] = g
            SS.append(str(r.normalized_smiles)); n += 1
    LM, LI, LN, LP, LG, SS = LM[:n], LI[:n], LN[:n], LP[:n], LG[:n], np.array(SS)
    groups = {}
    for g in range(len(GR)):
        rows = np.flatnonzero(LG == g); o = np.argsort(LP[rows], kind="stable"); groups[g] = (rows[o], LP[rows[o]])
    targets = [(k, v[0], "add") for k, v in R3P_MODS.items()] + [(k, -v[0], "remove") for k, v in R3P_MODS.items()]
    KEEP_KINDS = __KEEP__
    if KEEP_KINDS:
        targets = [t for t in targets if t[0] in KEEP_KINDS]
    print('[r3p-ours] kinds %d, library %d spectra, %.0f s' % (len(targets), n, time.monotonic() - t0), flush=True)
    paths = {k: os.path.join(work, f) for k, f in (("ev", "frozen_candidate_evidence.parquet"), ("pc", "pc_lists.json"), ("eng", "eng_lists.json"))}
''' + textwrap.indent(qblock, '    ') + '''    ev_key = {}
    if os.path.exists(paths["ev"]):
        ev = pd.read_parquet(paths["ev"], columns=["molecule_id", "smiles", "metric_key"]); ev["molecule_id"] = ev["molecule_id"].astype(str)
        ev_key = {m: {s: str(k) for s, k in zip(g["smiles"].astype(str), g["metric_key"]) if isinstance(k, str) and k}
                  for m, g in ev.groupby("molecule_id", sort=False)}
    pcl = json.load(open(paths["pc"])) if os.path.exists(paths["pc"]) else {}
    engl = json.load(open(paths["eng"])) if os.path.exists(paths["eng"]) else {}
    kcache = {}
    def key14(s):
        if s not in kcache:
            try:
                mm = Chem.MolFromSmiles(s); kcache[s] = Chem.MolToInchiKey(mm)[:14] if mm is not None else None
            except Exception:
                kcache[s] = None
        return kcache[s]
    modcos(np.zeros(1), np.zeros(1), 0, np.zeros(1), np.zeros(1), 0, 0.0, 0.01)
    sub_path = os.path.join(work, "submission.csv")
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    shutil.copy(sub_path, os.path.join(work, "submission_pre_r3p.csv"))
    audit = dict(molecules=len(sub), with_spectra=0, analog_ge_tau=0, inserted=0, all_products_excluded=0, no_products=0, failed=0,
                 timed_out=0, tau=tau, budget_s=round(budget, 1), pools=dict(ev=bool(ev_key), pc=bool(pcl), eng=bool(engl)))
    out = []
    for mid, smiles in zip(sub["molecule_id"].astype(str), sub["smiles"].astype(str)):
        L = [s for s in smiles.split(";") if s]
        new = L
        specs = Q.get(mid, [])[:4]
        if specs and time.monotonic() - t0 > budget:
            audit["timed_out"] += 1; specs = []
        if specs and L:
            audit["with_spectra"] += 1
            try:
                best = None
                for g, prec, qm, qi, ce, tims in specs:
                    rows_g, precs = groups[g]
                    for kind, d, direction in targets:
                        lo, hi = np.searchsorted(precs, prec - d - 0.005), np.searchsorted(precs, prec - d + 0.005)
                        for t in range(lo, hi):
                            row = rows_g[t]; nl = int(LN[row])
                            s = modcos(qm, qi, len(qm), LM[row, :nl].astype(np.float64), LI[row, :nl].astype(np.float64), nl, float(prec - LP[row]), 0.01)
                            if best is None or s > best[0]:
                                best = (s, kind, direction, (g, prec, qm, qi, ce, tims), row)
                if best is not None and best[0] >= tau:
                    audit["analog_ge_tau"] += 1
                    s, kind, direction, (g, prec, qm, qi, ce, tims), row = best
                    sp = site_edits(SS[row], kind, direction)
                    if not sp:
                        audit["no_products"] += 1
                    else:
                        mol = Chem.MolFromSmiles(SS[row]); nl = int(LN[row])
                        lm, li = LM[row, :nl].astype(np.float64), LI[row, :nl].astype(np.float64)
                        pairs = align(qm, qi, lm, li, prec - float(LP[row])); ann = annotate(lm, frags(mol), GR[g])
                        keys = list(sp)
                        sc = np.array([max(evid_feats(x, pairs, ann)["site_score"] for x in sp[k][1]) for k in keys])
                        s2k = ev_key.get(mid, {}); pc, eng = pcl.get(mid) or {}, engl.get(mid) or {}
                        excl = set()
                        for x in L + list(pc.get("pc") or []) + list(eng.get("smiles") or []):
                            excl |= {y for y in (s2k.get(x), key14(x)) if isinstance(y, str) and y}
                        excl |= {y for y in list(pc.get("pc_keys") or []) + list(eng.get("keys") or []) if isinstance(y, str) and y}
                        order = [i for i in np.argsort(-sc, kind="stable") if keys[i] not in excl]
                        if order:
                            top = sp[keys[order[0]]][0]
                            new = [L[0], top] + [x for x in L[1:] if x != top][:23]
                            audit["inserted"] += 1
                        else:
                            audit["all_products_excluded"] += 1
            except Exception:
                audit["failed"] += 1; new = L
        out.append(";".join(new))
    res = sub.copy(); res["smiles"] = out
    assert len(res) == len(sub) and list(res["molecule_id"]) == list(sub["molecule_id"])
    assert res["smiles"].str.split(";").map(len).max() <= 25
    assert all(len(set(x.split(";"))) == len(x.split(";")) for x in res["smiles"])
    res.to_csv(os.path.join(work, "submission.tmp.csv"), index=False); os.replace(os.path.join(work, "submission.tmp.csv"), sub_path)
    audit["seconds"] = round(time.monotonic() - t0, 1)
    json.dump(audit, open(os.path.join(work, "r3p_ours_audit.json"), "w"), indent=1)
    print("[r3p-ours] done:", json.dumps(audit), flush=True)


try:
    _r3p_ours()
except Exception:
    import traceback
    traceback.print_exc()
    print("[r3p-ours] overlay failed; the submission is unchanged")
'''
SRC_CELL = SRC_CELL.replace('__KEEP__', repr(set(KEEP)) if KEEP else 'None')
compile(SRC_CELL, 'cell', 'exec')
SRC = R + '/EXP/EXP002/kernels/c086_m1_pcn15k_midx_nens'; OUT = R + f'/EXP/EXP002/kernels/{CHILD}_m1_midx_nens_r3p' + ('k' if KEEP else '')
s86 = 'enveda-exp002-c086-m1-pcn15k-midx-nens'; slug = f'enveda-exp002-{CHILD}-m1-midx-nens-r3p' + ('k' if KEEP else '')
nb = json.load(open(f'{SRC}/{s86}.ipynb', encoding='utf-8'))
pos = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith('LIB_MAX = {}')]
assert len(pos) == 1
cell = dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=SRC_CELL.splitlines(keepends=True))
nb['cells'].insert(pos[0] + 1, cell)
for c in nb['cells']:
    if c['cell_type'] == 'code':
        c['outputs'] = []; c['execution_count'] = None
os.makedirs(OUT, exist_ok=True)
json.dump(nb, open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
m = json.load(open(f'{SRC}/kernel-metadata.json'))
m.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb')
json.dump(m, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write((f'exp002 child-{CHILD[1:]} = child-086 + our r3p library-analog edit at rank 2 (heliosli 0.481 mechanics, '
    'library from train.parquet, site by evidence score); post-hoc (lab precision 0.13 failed the 0.25 rule), judged by public; D-2026-11-02-11')
    + (f'; kinds restricted to {",".join(KEEP)} (expA192 lab, D-2026-11-03-02)' if KEEP else ''))
print('built', OUT, 'cell after index', pos[0])
