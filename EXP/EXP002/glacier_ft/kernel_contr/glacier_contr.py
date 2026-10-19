"""E1-v3 PILOT (EXP002): retrieval-aligned (contrastive) fine-tune of E1, the timsTOF GLACIER checkpoint.

Why: on organizer NPX dbdrop, 178/185 final-list errors with the truth in the list are same-formula heads, and E1
already scores truth and head in 172 of them (reports/MEDAL_DECISION_2026-10-14.md). E1 was trained with the cosine
intensity loss only. GLACIER (arXiv 2606.29161, Appendix E) adds a contrastive step: entropy distance of each
candidate's predicted spectrum to the observed one, Sinkhorn soft-ranking, loss relu(-log(P_top1 + delta)), with the
intensity loss kept. It reports NIST'20 scaffold-split top-1 0.384 -> 0.460, random 0.390 -> 0.525, MassSpecGym
~flat. This script reuses that loss as implemented in the vendored ms_pred (glacier/joint_model.py _common_step);
pygmtools is stubbed on Kaggle, so Sinkhorn is a small log-domain torch implementation (same arguments).

Starting point: E1 v1 (dataset rafiurrahman01/enveda-glacier-ft, ckpt/glacier.pt), the checkpoint c020 deploys.
Training rows: enveda-180 spectra with a test adduct, structure NOT withheld by the fold-safe split (as E1).
Negatives per row: N_NEG; half same-formula train structures that are not withheld (random), half one-step
formula-preserving graph mutations (ms_pred.iceberg.graph_mutate.mutate, GLACIER's own decoy generator).
Eval: CLEAN_EVAL as E1-v2: one enveda-180 spectrum per HOLD-180 structure (withheld, spectra only in enveda-180),
19 hard same-formula HOLD-180 decoys (top ECFP4 Tanimoto), gl_runner's own score. Unseen by E1 and by MassSpecGym.

PRE-REGISTERED PILOT RULE (15 Oct 2026, before any run): continue to a full run only if, on the clean eval,
post (E1-v3) minus pre (E1) hard-decoy MRR has a paired bootstrap 95% CI lower bound > 0 over all adducts AND the
[M+H]+ delta is >= -0.005. Otherwise stop this line. A pass is model evidence only, not a pipeline or LB gain.
No competition rows are printed; logs carry counts and aggregate metrics only.
"""

import argparse
import glob
import json
import os
import random
import shutil
import subprocess
import sys
import time
import zlib

import numpy as np

T0 = time.time()
CFG = dict(
    SEED=0,
    PILOT=True,              # True: ~25 min of training on a 15% sample (the 30-minute iteration contract)
    N_TRAIN={'[M+H]+': 60000, '[M-H]-': 60000, '[M+CH2O2-H]-': 20000, '[M+Na]+': 8000, '[M+NH4]+': 4000,
             '[M+Cl]-': 2000, '[M+K]+': 1000},
    N_EVAL={'[M+H]+': 600, '[M-H]-': 600, '[M+CH2O2-H]-': 150, '[M+Na]+': 75, '[M+NH4]+': 75},
    HARD_POOL=400,
    N_DECOY=19,
    MAX_HEAVY=60,
    N_NEG=6,                 # negatives per training spectrum: N_NEG//2 same-formula + rest graph mutations
    NEG_POOL=200,            # same-formula candidates kept per formula for sampling
    BS=8,                    # targets per step (each brings N_NEG negatives)
    LR=1e-5,
    WARMUP=200,
    CLIP=1.0,
    CONTR_W=1.0,             # GLACIER contr_weight (checkpoint hparam 1.0)
    CONTR_DELTA=0.5,         # GLACIER contr_threshold (checkpoint hparam 0.5; 0.4 was the paper's harsher setting)
    SK_TAU=0.05,             # GLACIER sk_tau (checkpoint hparam 0.05)
    SK_ITERS=20,
    INTEN_W=1.0,
    TRAIN_BUDGET_S=4.5 * 3600,
    TOTAL_BUDGET_S=8.3 * 3600,
    EVAL_BS=32,
    EVAL_BUDGET_S=2400,
    INSTR='QTOF',
    NUM_WORKERS=3,
    CKPT_EVERY_S=1800,
    CLEAN_EVAL=True,
)
if CFG['PILOT']:
    CFG.update(TRAIN_BUDGET_S=1500, EVAL_BUDGET_S=900, TOTAL_BUDGET_S=2.5 * 3600)
ADDUCT_MAP = {'[M+H]+': '[M+H]+', '[M+Na]+': '[M+Na]+', '[M+K]+': '[M+K]+', '[M+NH4]+': '[M+NH4]+',
              '[M-H2O+H]+': '[M-H2O+H]+', '[M-2H2O+H]+': '[M-H4O2+H]+', '[M-H]-': '[M-H]-',
              '[M-H2O-H]-': '[M-H2O-H]-', '[M+CH2O2-H]-': '[M+CHO2]-', '[M+Cl]-': '[M+Cl]-'}
WORK = '/kaggle/working'
LOG = []


def log(*a):
    s = f'[{time.time() - T0:7.0f}s] ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


def find(pattern):
    hits = sorted(glob.glob(os.path.join('/kaggle/input', '**', pattern), recursive=True), key=len)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]


def e1_ckpt():
    hits = [h for h in glob.glob('/kaggle/input/**/ckpt/glacier.pt', recursive=True) if 'enveda-glacier-ft' in h]
    if not hits:
        raise FileNotFoundError('E1 checkpoint (rafiurrahman01/enveda-glacier-ft ckpt/glacier.pt) not attached')
    return sorted(hits, key=len)[0]


# ------------------------------------------------------------------------------------------- environment ----------
def preseed_site(ice_pkg, site):
    """Same as glacier_ft.py: casmi26-iceberg wheels except the cp312 RDKit, plus the cp313 RDKit 2025.3.6 wheel."""
    srcs = sorted(glob.glob(os.path.join(ice_pkg, 'wheels', '*.whl.ice')) + glob.glob(os.path.join(ice_pkg, 'wheels', '*.whl')))
    keep = [w for w in srcs if not os.path.basename(w).lower().startswith('rdkit')]
    new = sorted(glob.glob('/kaggle/input/**/rdkit-2025.3.6-cp313*.whl', recursive=True))
    if not new:
        new = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if 'cp313' in w]
    if not new:
        raise FileNotFoundError('cp313 rdkit wheel not found')
    keep = keep + new[:1]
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
        raise RuntimeError('preseed pip failed: ' + (r.stdout or '')[-600:])
    shutil.rmtree(wdir, ignore_errors=True)
    with open(os.path.join(site, '.ice_site_ok'), 'w') as f:
        f.write('\n'.join(os.path.basename(w) for w in srcs))
    log('site ready', os.path.basename(new[0]))


def setup():
    gl_pkg = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))
    ice_pkg = os.path.dirname(find('casmi26-iceberg/**/ice_runner.py'))
    site = os.path.join(WORK, 'gl_site')
    preseed_site(ice_pkg, site)
    sys.path.insert(0, gl_pkg)
    import gl_runner as gl
    a = argparse.Namespace(pkg=gl_pkg, site=site, wheels=os.path.join(ice_pkg, 'wheels'), any_rdkit=False)
    rd = gl.setup_env(a, log)
    log('rdkit', rd)
    return gl, gl_pkg


# ------------------------------------------------------------------------------------------------- data -----------
def load_rows(gl):
    import pandas as pd
    import pyarrow.parquet as pq
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    comp = os.path.dirname(find('train.parquet'))
    split = pd.read_parquet(find('casmi26-fold-safe-fpnet/**/split.parquet'))
    withheld = set(split.inchikey14)
    hold = set(split.inchikey14[split.fold == 'hold'])
    log('withheld structures', len(withheld), '| hold', len(hold))
    pf = pq.ParquetFile(os.path.join(comp, 'train.parquet'))
    meta_cols = ['ingest_lib', 'inchikey14', 'adduct', 'normalized_smiles', 'molecular_formula']
    metas = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=meta_cols).to_pandas()
        t['rg'] = rg
        t['ri'] = np.arange(len(t))
        metas.append(t)
    meta = pd.concat(metas, ignore_index=True)
    structs_all = meta.drop_duplicates('inchikey14')[['inchikey14', 'normalized_smiles', 'molecular_formula']]
    structs = structs_all
    env = meta[(meta.ingest_lib == 'enveda-180') & meta.adduct.isin(list(ADDUCT_MAP))]
    tr_pool = env[~env.inchikey14.isin(withheld)]
    ev_pool = env[env.inchikey14.isin(hold)]
    if CFG['CLEAN_EVAL']:
        only180 = meta.groupby('inchikey14').ingest_lib.agg(lambda x: bool((x == 'enveda-180').all()))
        h180 = hold & set(only180[only180].index)
        ev_pool = env[env.inchikey14.isin(h180)]
        structs = structs_all[structs_all.inchikey14.isin(h180)]          # eval decoys from HOLD-180 only
        log('CLEAN_EVAL: HOLD-180 structures', len(h180))
    scale_tr = 0.15 if CFG['PILOT'] else 1.0
    scale_ev = 0.5 if CFG['PILOT'] else 1.0
    pick_tr, pick_ev = [], []
    for ad, n in CFG['N_TRAIN'].items():
        g = tr_pool[tr_pool.adduct == ad]
        k = min(len(g), max(1, int(n * scale_tr)))
        pick_tr.append(g.sample(k, random_state=CFG['SEED'] + 1))   # +1: not E1's own row sample
    for ad, n in CFG['N_EVAL'].items():
        g = ev_pool[ev_pool.adduct == ad].drop_duplicates('inchikey14')
        k = min(len(g), max(1, int(n * scale_ev)))
        pick_ev.append(g.sample(k, random_state=CFG['SEED']))
    tr = pd.concat(pick_tr)
    ev = pd.concat(pick_ev)
    log('train rows', len(tr), tr.adduct.value_counts().to_dict())
    log('eval rows', len(ev), ev.adduct.value_counts().to_dict())
    assert not set(tr.inchikey14) & withheld, 'fold-safety violated'
    want = {}
    for df, tag in ((tr, 'tr'), (ev, 'ev')):
        for rg, ri, idx in zip(df.rg.values, df.ri.values, df.index.values):
            want.setdefault(int(rg), []).append((int(ri), tag, idx))
    peak_cols = ['precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'collision_energy_ev', 'ionization_mode']
    rows = {'tr': [], 'ev': []}
    for rg, lst in want.items():
        t = pf.read_row_group(rg, columns=peak_cols)
        ris = [x[0] for x in lst]
        sub = t.take(ris).to_pylist()
        for (ri, tag, idx), r in zip(lst, sub):
            m = meta.loc[idx]
            ce = r['collision_energy_ev']
            ce = float(np.mean(ce)) if ce is not None and len(ce) else np.nan
            rows[tag].append(dict(smiles=m.normalized_smiles, ik=m.inchikey14, formula=m.molecular_formula,
                                  adduct=ADDUCT_MAP[m.adduct], prec=float(r['precursor_mz']),
                                  mz=np.asarray(r['ms2_mzs'], np.float64),
                                  it=np.asarray(r['ms2_normalized_intensities'], np.float64), ce=ce,
                                  mode=1 if str(r['ionization_mode']).lower().startswith('pos') else -1))
    for tag in rows:
        keep = []
        for r in rows[tag]:
            ok, _ = gl.smiles_ok(r['smiles'])
            if not ok:
                continue
            c, heavy, _ = gl._CANON[r['smiles']]
            if heavy > CFG['MAX_HEAVY']:
                continue
            r['canon'] = c
            keep.append(r)
        rows[tag] = keep
    log('after canon/heavy filter: train', len(rows['tr']), 'eval', len(rows['ev']))
    # eval decoys: exactly glacier_ft.py's CLEAN_EVAL recipe (hard = top ECFP4 Tanimoto among same-formula HOLD-180)
    by_f = structs.groupby('molecular_formula')
    ev_f = set(r['formula'] for r in rows['ev'])
    pools = {f: list(zip(g.inchikey14, g.normalized_smiles)) for f, g in by_f if f in ev_f}
    from rdkit import DataStructs
    from rdkit.Chem import rdFingerprintGenerator
    mg = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)

    def fp(smi):
        m = Chem.MolFromSmiles(smi)
        return mg.GetFingerprint(m) if m is not None else None

    for r in rows['ev']:
        cands = [s for k, s in pools.get(r['formula'], []) if k != r['ik']]
        random.Random(zlib.crc32(r['ik'].encode())).shuffle(cands)
        ok_c = []
        for s in cands:
            ok, _ = gl.smiles_ok(s)
            if ok and gl._CANON[s][1] <= CFG['MAX_HEAVY']:
                ok_c.append(s)
            if len(ok_c) >= CFG['HARD_POOL']:
                break
        r['decoys_rand'] = ok_c[:CFG['N_DECOY']]
        ft = fp(r['canon'])
        sims = []
        for s in ok_c:
            f2 = fp(s)
            if ft is not None and f2 is not None:
                sims.append((DataStructs.TanimotoSimilarity(ft, f2), s))
        sims.sort(key=lambda x: -x[0])
        r['decoys'] = [s for _, s in sims[:CFG['N_DECOY']]]
        r['hard_tanimoto'] = float(np.mean([t for t, _ in sims[:CFG['N_DECOY']]])) if sims else 0.0
    rows['ev'] = [r for r in rows['ev'] if len(r['decoys']) >= 4]
    log('eval queries with >= 4 same-formula decoys', len(rows['ev']),
        'hard Tanimoto', round(float(np.mean([r['hard_tanimoto'] for r in rows['ev']])), 3) if rows['ev'] else None)
    # training negatives: same-formula, NOT withheld train structures (never HOLD-180, never the NP panel)
    nonheld = structs_all[~structs_all.inchikey14.isin(withheld)]
    tr_f = set(r['formula'] for r in rows['tr'])
    neg_pool = {}
    for f, g in nonheld.groupby('molecular_formula'):
        if f in tr_f:
            lst = list(zip(g.inchikey14, g.normalized_smiles))
            random.Random(zlib.crc32(str(f).encode())).shuffle(lst)
            neg_pool[f] = lst[:CFG['NEG_POOL'] + 1]
    n_sf = 0
    for r in rows['tr']:
        r['neg_sf'] = [s for k, s in neg_pool.get(r['formula'], []) if k != r['ik']][:CFG['NEG_POOL']]
        n_sf += bool(r['neg_sf'])
    log('training rows with >= 1 same-formula negative', n_sf, 'of', len(rows['tr']))
    return rows


def target_peaks(r):
    import gl_runner as gl
    m1, i1 = gl.clean_peaks(r['mz'], r['it'], r['prec'], 0.002, 100, 2.0)
    if len(m1) == 0:
        return None
    return np.stack([m1.astype(np.float32), i1.astype(np.float32)], axis=1)


# ------------------------------------------------------------------------------------------------- eval -----------
def evaluate(gl, model, rows, dev, tag, dkey='decoys'):
    """Same as glacier_ft.py: rank the truth among same-formula decoys with gl_runner's own GLACIER score."""
    gl.COV = tuple(set(ADDUCT_MAP.values()))
    gl.is_covered = lambda sp: sp.get('adduct') in gl.COV
    pred = gl.Predictor(model, dev, CFG['EVAL_BS'], log)
    per, byq = {}, {}
    jobs, plans = set(), []
    for qi, r in enumerate(rows):
        sp = dict(mz=r['mz'], it=r['it'], prec=r['prec'], adduct=r['adduct'], mode=1 if r['adduct'].endswith('+') else -1,
                  instr=CFG['INSTR'], ce=r['ce'])
        plan = gl.molecule_plan({'spectra': [sp]})
        cands = [r['canon']] + [gl._CANON[d][0] for d in r[dkey]]
        plans.append((qi, r, plan, cands))
        jobs |= gl.molecule_jobs(plan, cands)
    t = time.time()
    done = pred.predict(jobs, deadline=time.time() + CFG['EVAL_BUDGET_S'])
    log(f'eval[{tag}] {len(jobs)} jobs in {time.time() - t:.0f}s, complete {done}, fails {pred.n_fail}')
    for qi, r, plan, cands in plans:
        if any(j not in pred.cache for j in gl.molecule_jobs(plan, cands)):
            continue
        sc = gl.score_molecule(plan, cands, pred.cache)
        if any(sc.get(c) is None for c in cands):
            continue
        s_true = sc[cands[0]]
        others = [sc[c] for c in cands[1:]]
        rank = 1 + sum(1 for x in others if x > s_true) + 0.5 * sum(1 for x in others if x == s_true)
        d = per.setdefault(r['adduct'], dict(rr=[], top1=[]))
        d['rr'].append(1.0 / rank)
        d['top1'].append(float(rank == 1))
        byq[qi] = (r['adduct'], 1.0 / rank)
    out, allrr = {}, []
    for ad, d in per.items():
        out[ad] = dict(n=len(d['rr']), mrr=round(float(np.mean(d['rr'])), 4), top1=round(float(np.mean(d['top1'])), 4))
        allrr += d['rr']
    out['all'] = dict(n=len(allrr), mrr=round(float(np.mean(allrr)), 4) if allrr else None)
    log(f'eval[{tag}]', json.dumps(out))
    return out, byq


# ------------------------------------------------------------------------------------------------ train -----------
def sinkhorn(s, tau, iters):
    """pygmtools.sinkhorn(s, tau=tau) for square [B, n, n] inputs, log domain (pygmtools is stubbed on Kaggle)."""
    import torch
    log_p = s / tau
    for _ in range(iters):
        log_p = log_p - torch.logsumexp(log_p, dim=2, keepdim=True)
        log_p = log_p - torch.logsumexp(log_p, dim=1, keepdim=True)
    return torch.exp(log_p)


class ContrSet:
    """One training spectrum -> (target item, N_NEG negative items sharing its observed spectrum)."""

    def __init__(self, rows, fz):
        self.rows, self.fz = rows, fz

    def __len__(self):
        return len(self.rows)

    def _negatives(self, r, rng):
        import gl_runner as gl
        from rdkit import Chem
        from ms_pred.iceberg.graph_mutate import mutate
        out, seen = [], {r['canon']}
        n_sf = CFG['N_NEG'] // 2
        for s in rng.sample(r['neg_sf'], min(len(r['neg_sf']), 4 * n_sf)):
            ok, _ = gl.smiles_ok(s)
            if ok and gl._CANON[s][1] <= CFG['MAX_HEAVY'] and gl._CANON[s][0] not in seen:
                seen.add(gl._CANON[s][0]); out.append(gl._CANON[s][0])
            if len(out) >= n_sf:
                break
        mol = Chem.MolFromSmiles(r['canon'])
        tries = 0
        while mol is not None and len(out) < CFG['N_NEG'] and tries < 6 * CFG['N_NEG']:
            tries += 1
            try:
                m2 = mutate(Chem.Mol(mol), mutation_rate=1.0)
                s = Chem.MolToSmiles(m2) if m2 is not None else None
            except Exception:
                s = None
            if not s or '.' in s:
                continue
            ok, _ = gl.smiles_ok(s)
            if ok and gl._CANON[s][1] <= CFG['MAX_HEAVY'] and gl._CANON[s][0] not in seen:
                seen.add(gl._CANON[s][0]); out.append(gl._CANON[s][0])
        return out

    def __getitem__(self, i):
        r = self.rows[i]
        try:
            import gl_runner as gl
            tg = target_peaks(r)
            if tg is None:
                return None
            rng = random.Random(zlib.crc32(f"{r['ik']}|{i}|{time.time_ns()}".encode()))
            negs = self._negatives(r, rng)
            if len(negs) < 2:
                return None
            ceb = gl.ce_bucket(r['ce']) if np.isfinite(r['ce']) else 30.0
            items = []
            for smi in [r['canon']] + negs:
                it = self.fz.item(smi, r['adduct'], float(ceb), CFG['INSTR'])
                it['precursor'] = r['prec']
                it['inten_targs'] = tg
                items.append(it)
            return items[0], items[1:]
        except Exception:
            return None


def save_ckpt(model, hp, path):
    import torch
    sd = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    torch.save({'hyper_parameters': hp, 'state_dict': sd}, path + '.tmp')
    os.replace(path + '.tmp', path)


def _fwd(model, b):
    return model.forward(graphormer_input=b['graphormer_input'], num_atoms=b['num_atoms'], adducts=b['adducts'],
                         collision_engs=b['collision_engs'], root_form_vecs=b['root_form_vecs'], masses=b['masses'],
                         adduct_mass_shifts=b['adduct_mass_shifts'], atom_form_vecs=b['atom_form_vecs'],
                         adj_matrices=b['adj_matrices'], atom_hs=b['atom_hs'], total_hs=b['total_hs'],
                         instruments=b['instruments'] if model.embed_instrument else None, include_magma=False)


def train(gl, gl_pkg, ckpt, rows, dev):
    import torch
    from ms_pred.glacier import dataset as gl_ds
    torch.manual_seed(CFG['SEED'])
    hp = dict(torch.load(ckpt, map_location='cpu', weights_only=True)['hyper_parameters'])
    model = gl.load_model(gl_pkg, dev, log, ckpt=ckpt)
    model.unfreeze()
    model.train()
    fz = gl.Featurizer(model, cache=4096)
    ds = ContrSet(rows, fz)
    collate = gl_ds.IntenDataset.collate_fn

    def coll(b):
        b = [x for x in b if x is not None]
        if not b:
            return None
        k = torch.LongTensor([len(x[1]) for x in b])
        return dict(targ=collate([x[0] for x in b]), decoy=collate([d for x in b for d in x[1]]), k=k)

    dl = torch.utils.data.DataLoader(ds, batch_size=CFG['BS'], shuffle=True, num_workers=CFG['NUM_WORKERS'],
                                     collate_fn=coll, drop_last=False, persistent_workers=CFG['NUM_WORKERS'] > 0)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=CFG['LR'], weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / CFG['WARMUP']))
    hist, step, t_last_ck, t_start = [], 0, time.time(), time.time()
    acc = dict(inten=0.0, contr=0.0, top1=0.0, n=0)
    ck = os.path.join(WORK, 'glacier_contr.pt')
    stop = False
    while not stop:
        for batch in dl:
            if batch is None:
                continue
            tb = gl._batch_to_device(batch['targ'], dev)
            db = gl._batch_to_device(batch['decoy'], dev)
            k = batch['k'].to(dev)
            pt = _fwd(model, tb)['inten_pred_end_to_end']['output']
            pd_ = _fwd(model, db)['inten_pred_end_to_end']['output']
            targ = tb['inten_targs'].float()
            inten = model.inten_loss_fn(pt, targ, parent_mass=tb['precursor_mzs'])['loss']
            d_t = model.entropy_loss_sparse(pt, targ, parent_mass=tb['precursor_mzs'])['loss']
            d_d = model.entropy_loss_sparse(pd_, targ.repeat_interleave(k, dim=0),
                                            parent_mass=db['precursor_mzs'])['loss']
            end = torch.cumsum(k, 0)
            d_d = torch.nn.utils.rnn.pad_sequence([d_d[e - n:e] for e, n in zip(end.tolist(), k.tolist())],
                                                  batch_first=True, padding_value=1.0)
            dist = torch.cat((d_t.unsqueeze(1), d_d), dim=1)                     # [B, 1 + max k]
            srt = torch.sort(dist, dim=-1).values.detach()
            rank_dist = torch.abs(dist[:, :, None] - srt[:, None, :])
            top1 = sinkhorn(-rank_dist, CFG['SK_TAU'], CFG['SK_ITERS'])[:, 0, 0]
            contr = torch.relu(-torch.log(top1 + CFG['CONTR_DELTA']))
            loss = CFG['INTEN_W'] * inten.mean() + CFG['CONTR_W'] * contr.mean()
            if not torch.isfinite(loss):
                opt.zero_grad(set_to_none=True)
                continue
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, CFG['CLIP'])
            opt.step()
            sched.step()
            step += 1
            acc['inten'] += float(inten.mean()); acc['contr'] += float(contr.mean())
            acc['top1'] += float((dist.argmin(1) == 0).float().mean()); acc['n'] += 1
            if step % 50 == 0:
                hist.append(dict(step=step, inten=round(acc['inten'] / acc['n'], 5), contr=round(acc['contr'] / acc['n'], 5),
                                 train_top1=round(acc['top1'] / acc['n'], 4), s=round(time.time() - t_start)))
                log('step', step, json.dumps(hist[-1]), f'{(time.time() - t_start) / step:.3f}s/step')
                acc = dict(inten=0.0, contr=0.0, top1=0.0, n=0)
            if time.time() - t_last_ck > CFG['CKPT_EVERY_S']:
                save_ckpt(model, hp, ck); t_last_ck = time.time()
            if time.time() - t_start > CFG['TRAIN_BUDGET_S'] or time.time() - T0 > CFG['TOTAL_BUDGET_S'] - 1800:
                stop = True
                break
        else:
            log('epoch done at step', step)
    save_ckpt(model, hp, ck)
    log('saved', ck, 'steps', step)
    model.eval()
    model.freeze()
    return model, hist, step


def paired(pre, post):
    rng = np.random.default_rng(0)
    groups = {}
    for q in sorted(set(pre) & set(post)):
        groups.setdefault(pre[q][0], []).append(q)
        groups.setdefault('all', []).append(q)
    out = {}
    for ad, qs in groups.items():
        d = np.asarray([post[q][1] - pre[q][1] for q in qs])
        bs = d[rng.integers(0, len(d), (2000, len(d)))].mean(1)
        out[ad] = dict(delta=round(float(d.mean()), 4), ci=[round(float(np.quantile(bs, .025)), 4),
                                                            round(float(np.quantile(bs, .975)), 4)], n=len(d))
    return out


def main():
    import torch
    gl, gl_pkg = setup()
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    log('device', dev, torch.__version__)
    ckpt = e1_ckpt()
    log('start checkpoint: E1 v1', os.path.basename(os.path.dirname(os.path.dirname(ckpt))))
    rows = load_rows(gl)
    res = dict(cfg={k: v for k, v in CFG.items()}, n_train=len(rows['tr']), n_eval=len(rows['ev']))
    pre_model = gl.load_model(gl_pkg, dev, log, ckpt=ckpt)
    res['eval_pre_e1'], rr_pre = evaluate(gl, pre_model, rows['ev'], dev, 'pre-e1')
    del pre_model
    torch.cuda.empty_cache()
    json.dump(res, open(os.path.join(WORK, 'eval.json'), 'w'), indent=1)
    model, hist, steps = train(gl, gl_pkg, ckpt, rows['tr'], dev)
    res['steps'] = steps
    res['eval_post'], rr_post = evaluate(gl, model, rows['ev'], dev, 'post-contr')
    res['delta_post_minus_e1'] = deltas = paired(rr_pre, rr_post)
    a, mh = deltas.get('all', {}), deltas.get('[M+H]+', {})
    res['pilot_rule_pass'] = bool(a and a['ci'][0] > 0 and mh and mh['delta'] >= -0.005)
    json.dump(res, open(os.path.join(WORK, 'eval.json'), 'w'), indent=1)
    json.dump(dict(hist=hist, log=LOG[-400:]), open(os.path.join(WORK, 'train_log.json'), 'w'), indent=1)
    log('DONE', json.dumps(deltas), 'pilot_rule_pass', res['pilot_rule_pass'])


if __name__ == '__main__':
    main()
