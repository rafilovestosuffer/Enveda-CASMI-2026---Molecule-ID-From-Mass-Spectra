"""E1-big (EXP002, expA74): continue E1 (the timsTOF GLACIER fine-tune c028 deploys) on ~3.9x more enveda-180
spectra, intensity loss only (same recipe as E1, warm start from rhrhrhrhrh/enveda-glacier-ft ckpt/glacier.pt, LR 1e-5).
E1 used 60k [M+H]+ of 588k and 60k [M-H]- of 185k, and its training loss was still falling at the 4.5 h budget.
Pre-eval is E1 itself, post-eval is E1-big, both on the CLEAN_EVAL HOLD-180 decoy task (a regression guard only: it
is saturated, E1 0.928). PRE-REGISTERED DECISION (16 Oct 2026, before any run), made OUTSIDE this kernel on real
HOLD-180 PubChem candidates (the fwd_hold / fwd_hold_h180 candidate sets, E1-only rescoring of the same rows):
E1-big replaces E1 only if, on BOTH halves (shards 0-3 and 4-7, 1,200 molecules each), the E1-only within-formula
PubChem-list MRR delta (E1-big - E1) has a paired bootstrap 95% CI lower bound > 0, AND this kernel's clean-eval
all-adduct delta >= -0.005. A pass then needs the panel rescoring + c028_gate-style check before any submission.

Original E1 header follows.
E1 (EXP002): fine-tune GLACIER (ms-pred, MIT, MassSpecGym checkpoint) on enveda-180 timsTOF spectra.

Kaggle GPU script kernel, internet off. Inputs (attached datasets):
  competition data (train.parquet), ahmedberatozer/casmi26-glacier (ms_pred src + shims + ckpt + gl_runner),
  ahmedberatozer/casmi26-iceberg (wheels), eveliaveldrine/rdkit-wheels (cp313 RDKit 2025.3.6),
  dmitriigluzdov/casmi26-fold-safe-fpnet (split.parquet: withheld 'hold' + 'np' structures).

What it does
  1. Builds the GLACIER environment exactly as gl_runner does (shims, offline wheel site, RDKit 2025.03).
  2. Training rows: enveda-180 spectra with a test adduct whose InChIKey14 is NOT withheld by the fold-safe split
     (so the fold0_np / NPX validation slices stay unseen). Stratified by adduct to up-weight negative mode.
  3. Eval rows: one enveda-180 spectrum per withheld 'hold' structure (same instrument as the hidden test), with up to
     19 same-formula decoy structures from train. Metric = rank of the truth by gl_runner's own score
     (mean entropy similarity, prep_query / entropy_sim), reported as MRR@20 / top-1 per adduct, before and after.
  4. Fine-tunes with the end-to-end intensity loss only (include_magma=False: no MAGMa trees needed). The breakpoint
     head stays as pretrained (no fragment targets). Plain PyTorch loop, AdamW, warmup, grad clip, time budget.
  5. Writes /kaggle/working/glacier_ft.pt in the same {hyper_parameters, state_dict} format as ckpt/glacier.pt
     (gl_runner --ckpt can load it), eval.json and train_log.json.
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
    N_TRAIN={'[M+H]+': 400000, '[M-H]-': 150000, '[M+CH2O2-H]-': 22000, '[M+Na]+': 14000, '[M+NH4]+': 4500,
             '[M+Cl]-': 2300, '[M+K]+': 1000},   # E1-big: capped by availability after the withheld filter
    HARD_POOL=400,           # hard decoys: top N_DECOY by ECFP4 Tanimoto among up to HARD_POOL same-formula structures
    N_EVAL={'[M+H]+': 600, '[M-H]-': 600, '[M+CH2O2-H]-': 150, '[M+Na]+': 75, '[M+NH4]+': 75},
    N_DECOY=19,
    MAX_HEAVY=60,
    BS=16,
    LR=1e-5,                 # E1-big: warm start from E1 (E1 used 2e-5 from the MassSpecGym checkpoint)
    WARMUP=300,
    CLIP=1.0,
    TRAIN_BUDGET_S=6.8 * 3600,
    TOTAL_BUDGET_S=8.6 * 3600,
    EVAL_BS=32,
    EVAL_BUDGET_S=2400,
    INSTR='QTOF',            # gl_runner maps timsTOF -> 'QTOF'; keep the same token so inference needs no change
    NUM_WORKERS=3,
    CKPT_EVERY_S=1800,
    SMOKE=False,             # True: tiny run for a quick end-to-end check
    CLEAN_EVAL=True,         # True: eval truths AND decoys are HOLD-180 (hold, spectra only in enveda-180): unseen by
                             #   the fine-tune and absent from MassSpecGym, so neither model has memorised them
)
# test-parquet adduct strings -> ms_pred.common keys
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
        raise FileNotFoundError('E1 checkpoint (enveda-glacier-ft ckpt/glacier.pt) not attached')
    return sorted(hits, key=len)[0]


# ------------------------------------------------------------------------------------------- environment ----------
def preseed_site(ice_pkg, site):
    """Same as the validation notebooks' _claw_preseed_site: install the casmi26-iceberg wheels except the cp312 RDKit,
    add the cp313 RDKit 2025.3.6 wheel, and write the marker gl_runner.install_site expects."""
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
    import pyarrow.compute as pc
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    rng = np.random.default_rng(CFG['SEED'])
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
    structs = meta.drop_duplicates('inchikey14')[['inchikey14', 'normalized_smiles', 'molecular_formula']]
    env = meta[(meta.ingest_lib == 'enveda-180') & meta.adduct.isin(list(ADDUCT_MAP))]
    tr_pool = env[~env.inchikey14.isin(withheld)]
    ev_pool = env[env.inchikey14.isin(hold)]
    if CFG['CLEAN_EVAL']:
        only180 = meta.groupby('inchikey14').ingest_lib.agg(lambda x: bool((x == 'enveda-180').all()))
        h180 = hold & set(only180[only180].index)
        ev_pool = env[env.inchikey14.isin(h180)]
        structs = structs[structs.inchikey14.isin(h180)]          # decoys from HOLD-180 only
        log('CLEAN_EVAL: HOLD-180 structures', len(h180))
    scale = 0.01 if CFG['SMOKE'] else 1.0
    pick_tr, pick_ev = [], []
    for ad, n in CFG['N_TRAIN'].items():
        g = tr_pool[tr_pool.adduct == ad]
        k = min(len(g), max(1, int(n * scale)))
        pick_tr.append(g.sample(k, random_state=CFG['SEED']))
    for ad, n in CFG['N_EVAL'].items():
        g = ev_pool[ev_pool.adduct == ad].drop_duplicates('inchikey14')
        k = min(len(g), max(1, int(n * (0.1 if CFG['SMOKE'] else 1.0))))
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
    # canonical SMILES + heavy-atom filter (gl_runner rules)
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
    # same-formula decoys for eval queries, from all train structures (structure only; no spectra)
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
        r['decoys'] = [s for _, s in sims[:CFG['N_DECOY']]]       # hard: the close same-formula isomers
        r['hard_tanimoto'] = float(np.mean([t for t, _ in sims[:CFG['N_DECOY']]])) if sims else 0.0
    rows['ev'] = [r for r in rows['ev'] if len(r['decoys']) >= 4]
    log('hard decoys: mean Tanimoto to truth', round(float(np.mean([r['hard_tanimoto'] for r in rows['ev']])), 3)
        if rows['ev'] else None)
    log('eval queries with >= 4 same-formula decoys', len(rows['ev']),
        'mean decoys', round(float(np.mean([len(r['decoys']) for r in rows['ev']])), 1) if rows['ev'] else 0)
    return rows


def target_peaks(r):
    """Observed spectrum -> [N, 2] float32 (m/z, intensity), cleaned like the query side (<= prec + 2, top 100)."""
    import gl_runner as gl
    m1, i1 = gl.clean_peaks(r['mz'], r['it'], r['prec'], 0.002, 100, 2.0)
    if len(m1) == 0:
        return None
    return np.stack([m1.astype(np.float32), i1.astype(np.float32)], axis=1)


# ------------------------------------------------------------------------------------------------- eval -----------
def evaluate(gl, model, rows, dev, tag, dkey='decoys'):
    """Rank the truth among same-formula decoys with gl_runner's own GLACIER score."""
    gl.COV = tuple(set(ADDUCT_MAP.values()))           # cover negative mode / other adducts too
    gl.is_covered = lambda sp: sp.get('adduct') in gl.COV   # gl_runner's version also requires positive mode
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
            continue                                     # budget hit before this query was predicted
        sc = gl.score_molecule(plan, cands, pred.cache)
        if any(sc.get(c) is None for c in cands):
            continue                                     # every candidate must be scored, or the rank is biased
        s_true = sc[cands[0]]
        others = [sc[c] for c in cands[1:]]
        rank = 1 + sum(1 for x in others if x > s_true) + 0.5 * sum(1 for x in others if x == s_true)
        d = per.setdefault(r['adduct'], dict(rr=[], top1=[], sim=[]))
        d['rr'].append(1.0 / rank)
        d['top1'].append(float(rank == 1))
        d['sim'].append(float(s_true))
        byq[qi] = (r['adduct'], 1.0 / rank)
    out = {}
    allrr = []
    for ad, d in per.items():
        out[ad] = dict(n=len(d['rr']), mrr=round(float(np.mean(d['rr'])), 4), top1=round(float(np.mean(d['top1'])), 4),
                       sim_true=round(float(np.mean(d['sim'])), 4))
        allrr += d['rr']
    out['all'] = dict(n=len(allrr), mrr=round(float(np.mean(allrr)), 4) if allrr else None)
    log(f'eval[{tag}]', json.dumps(out))
    return out, byq


# ------------------------------------------------------------------------------------------------ train -----------
class TrainSet:
    def __init__(self, rows, fz):
        self.rows, self.fz = rows, fz

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        try:
            import gl_runner as gl
            tg = target_peaks(r)
            if tg is None:
                return None
            ceb = gl.ce_bucket(r['ce']) if np.isfinite(r['ce']) else 30.0
            it = self.fz.item(r['canon'], r['adduct'], float(ceb), CFG['INSTR'])
            it['precursor'] = r['prec']
            it['inten_targs'] = tg
            return it
        except Exception:
            return None


def save_ckpt(model, hp, path):
    import torch
    sd = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    torch.save({'hyper_parameters': hp, 'state_dict': sd}, path + '.tmp')
    os.replace(path + '.tmp', path)


def train(gl, gl_pkg, rows, dev, ckpt):
    import torch
    from ms_pred.glacier import dataset as gl_ds
    torch.manual_seed(CFG['SEED'])
    base = torch.load(ckpt, map_location='cpu', weights_only=True)          # E1-big: E1 hyper-parameters
    hp = dict(base['hyper_parameters'])
    model = gl.load_model(gl_pkg, dev, log, ckpt=ckpt)                     # E1-big: warm start from E1
    model.unfreeze()
    model.train()
    fz = gl.Featurizer(model, cache=4096)
    ds = TrainSet(rows, fz)
    collate = gl_ds.IntenDataset.collate_fn

    def coll(b):
        b = [x for x in b if x is not None]
        return collate(b) if b else None

    dl = torch.utils.data.DataLoader(ds, batch_size=CFG['BS'], shuffle=True, num_workers=CFG['NUM_WORKERS'],
                                     collate_fn=coll, drop_last=False, persistent_workers=CFG['NUM_WORKERS'] > 0)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=CFG['LR'], weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / CFG['WARMUP']))
    hist, step, t_last_ck = [], 0, time.time()
    t_start = time.time()
    run_loss, run_n = 0.0, 0
    stop = False
    ck = os.path.join(WORK, 'glacier_ft.pt')
    while not stop:
        for batch in dl:
            if batch is None:
                continue
            batch = gl._batch_to_device(batch, dev)
            out = model.forward(graphormer_input=batch['graphormer_input'], num_atoms=batch['num_atoms'],
                                adducts=batch['adducts'], collision_engs=batch['collision_engs'],
                                root_form_vecs=batch['root_form_vecs'], masses=batch['masses'],
                                adduct_mass_shifts=batch['adduct_mass_shifts'], atom_form_vecs=batch['atom_form_vecs'],
                                adj_matrices=batch['adj_matrices'], atom_hs=batch['atom_hs'],
                                total_hs=batch['total_hs'],
                                instruments=batch['instruments'] if model.embed_instrument else None,
                                include_magma=False)
            pred = out['inten_pred_end_to_end']['output']
            loss = model.inten_loss_fn(pred, batch['inten_targs'].float(), parent_mass=batch['precursor_mzs'])['loss'].mean()
            if not torch.isfinite(loss):
                opt.zero_grad(set_to_none=True)
                continue
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, CFG['CLIP'])
            opt.step()
            sched.step()
            step += 1
            run_loss += float(loss); run_n += 1
            if step % 100 == 0:
                hist.append(dict(step=step, loss=round(run_loss / run_n, 5), s=round(time.time() - t_start)))
                log('step', step, 'loss', hist[-1]['loss'], f'{(time.time() - t_start) / step:.3f}s/step')
                run_loss, run_n = 0.0, 0
            if time.time() - t_last_ck > CFG['CKPT_EVERY_S']:
                save_ckpt(model, hp, ck); t_last_ck = time.time()
            if time.time() - t_start > CFG['TRAIN_BUDGET_S'] or time.time() - T0 > CFG['TOTAL_BUDGET_S'] - 3600:
                stop = True
                break
        else:
            log('epoch done at step', step)
            if CFG['SMOKE']:
                stop = True
    save_ckpt(model, hp, ck)
    log('saved', ck, 'steps', step)
    model.eval()
    model.freeze()
    return model, hist, step


def main():
    import torch
    gl, gl_pkg = setup()
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    log('device', dev, torch.__version__)
    rows = load_rows(gl)
    res = dict(cfg={k: v for k, v in CFG.items()}, n_train=len(rows['tr']), n_eval=len(rows['ev']))
    ckpt = e1_ckpt()
    log('start checkpoint: E1', os.path.basename(os.path.dirname(os.path.dirname(ckpt))))
    base_model = gl.load_model(gl_pkg, dev, log, ckpt=ckpt)                 # E1-big: pre-eval is E1 itself
    res['eval_pre'], rr_pre = evaluate(gl, base_model, rows['ev'], dev, 'pre')
    res['eval_pre_rand'], rr_pre_rand = evaluate(gl, base_model, rows['ev'], dev, 'pre-rand', 'decoys_rand')
    del base_model
    torch.cuda.empty_cache()
    json.dump(res, open(os.path.join(WORK, 'eval.json'), 'w'), indent=1)
    model, hist, steps = train(gl, gl_pkg, rows['tr'], dev, ckpt)
    res['steps'] = steps
    res['eval_post'], rr_post = evaluate(gl, model, rows['ev'], dev, 'post')
    res['eval_post_rand'], rr_post_rand = evaluate(gl, model, rows['ev'], dev, 'post-rand', 'decoys_rand')
    # paired bootstrap on the shared queries, per adduct and overall, for hard and random decoys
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
    deltas = paired(rr_pre, rr_post)
    res['delta_post_minus_pre'] = deltas
    res['clean_guard_pass'] = bool(deltas.get('all') and deltas['all']['delta'] >= -0.005)   # E1-big regression guard
    res['delta_post_minus_pre_rand'] = paired(rr_pre_rand, rr_post_rand)
    json.dump(res, open(os.path.join(WORK, 'eval.json'), 'w'), indent=1)
    json.dump(dict(hist=hist, log=LOG[-400:]), open(os.path.join(WORK, 'train_log.json'), 'w'), indent=1)
    log('DONE', json.dumps(deltas))


if __name__ == '__main__':
    main()
