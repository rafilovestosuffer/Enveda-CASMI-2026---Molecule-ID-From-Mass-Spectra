"""expA184 S3 evaluation (D-2026-10-28-05; plan reports/NEURAL_ISOMER_PLAN_2026-10-28.md sec. 6, 7).

What: scores the panel lists (panels_nis: H, N_lib, N_dbdrop) with each seed's FRAGX model and applies the FIXED blend
(eval_rrf.order_within, a = 1): inside each same-formula group of size >= 2 of the 25-list, order by z(-log rank) +
z(model), slots of the group kept, FREEZE candidates left in place. Paired bootstrap by molecule, 10,000 resamples,
seed 184 (eval_nrr.ci). Test (B): the expA179 5-fold-by-molecule LightGBM lambdarank (learned_fusion's fixed defaults)
on reports/val/mfl/hold_feats.parquet columns fz, ice, gl, neural (+ their within-list z), base rank (pos) and group
size (grp), without and with the seed-mean model score (mean over seeds of the within-list z of each seed's score; raw
logits of different seeds have different scales) + its z; d = with - without, by molecule.
Refuses to run unless the S1 pilot (--pilot, required) PASSed (train_fragx.check_pilot: stage s1, seed 0, sha256 equal
to its manifest, same S0), and every run folder holds an s2 verdict that passed the dev gates and a freeze.json whose
sha256 equals the training kernel's manifest_sha256.json (written before any H / N read). Asserts that no H candidate
key is in any seen set (leak check 4: 0 H candidates frozen).
PASS iff (A) every seed: H blend d >= +0.010, CI90 low > 0, top-1 wins >= 1.3 x losses; (B) d >= +0.015, CI90 low > 0;
(C) seed-mean N_dbdrop d (mean of the per-seed d, as eval_rrf) >= -0.002; and no STOP: seed-0 H blend d < 0 (seeds 1-2
are then not read), line GPU-h >= 12 before the full 3-seed reading is done. Gates use unrounded means (d_raw); d is
rounded for display only. Line GPU-h = max(--gpu-hours, the recorded pilot + run session hours) + this eval session's
hours (from env NIS_T0 = kernel start); --gpu-hours is the Kaggle session accounting of the line before this eval (k4
pilot + train sessions, failed / restarted ones included; e.g. scripts/gpu_quota.py used-hours before vs after). It is
checked before H is opened and again at the end. Reported only: N_lib, pure-model permutation (base weight 0),
standalone H MRR (vs ICE 0.516 / GL 0.530), within-group Spearman with ICE and GL, per polarity / per adduct, share of
N_dbdrop candidates frozen.
    python EXP/EXP002/nis/eval_nis.py --s0 DIR --runs DIR0,DIR1,DIR2 --pilot DIR --gpu-hours H --out DIR
    python EXP/EXP002/nis/eval_nis.py --selftest       # order / bootstrap unit check on reports/val/mfl/cache.pkl
"""
import argparse
import hashlib
import importlib.util
import json
import os
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIFT_S2III = False   # D-2026-10-31-11 (Rafi lifted S2(iii)); set by --lift-s2iii, which also makes (C) strict


def _load(name, rel):
    m = sys.modules.get(name)
    if m is not None and Path(getattr(m, '__file__', '') or '.').resolve() == (ROOT / rel).resolve():
        return m
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s)
    sys.modules[name] = m; s.loader.exec_module(m)
    return m


RRF = _load('eval_rrf', 'EXP/EXP002/rrf/eval_rrf.py')        # order_within (the fixed blend)
MFL = RRF.MFL                                                  # z, rr
EV = MFL.EV                                                    # ci
np, pd = EV.np, EV.pd
B_BOOT, SEED_BOOT = 10000, 184
GPU_CAP = 13.5   # D-2026-10-31-13 (Rafi lifted the 12 GPU-h line cap for the S3 reading only)
SEEDS = (0, 1, 2)


def ci(d):
    return EV.ci(np.asarray(d, float), B=B_BOOT, seed=SEED_BOOT)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def stats(r, b):
    r, b = np.asarray(r), np.asarray(b); d = r - b
    return dict(mrr=round(float(r.mean()), 4), d=round(float(d.mean()), 4), d_raw=float(d.mean()), ci90=ci(d), wins=int((d > 0).sum()),
                losses=int((d < 0).sum()), top1_w=int(((r == 1) & (b < 1)).sum()), top1_l=int(((r < 1) & (b == 1)).sum()))


def base_rr(xs):
    return np.asarray([MFL.rr(np.arange(len(x['keys'])), x) if x else 0.0 for x in xs])


def blend_rr(xs, S, frozen_fn, wb=1.0):
    out = []
    for x, s in zip(xs, S):
        if not x:
            out.append(0.0); continue
        fr = np.array([frozen_fn(k) for k in x['keys']], bool)
        out.append(MFL.rr(RRF.order_within(x, np.asarray(s, float), fr, wb), x))
    return np.asarray(out)


# ------------------------------------------------------------------------------------------------ runs -------------
def load_run(d):
    d = Path(d)
    for f in ('manifest_sha256.json', 'freeze.json', 'verdict.json', 'model.pt', 'seen_pos.parquet', 'seen_dec.parquet'):
        if not (d / f).exists():
            raise SystemExit(f'REFUSED: {d / f} missing (freeze.json must come from the training kernel)')
    man = json.loads((d / 'manifest_sha256.json').read_text())
    for f in ('freeze.json', 'model.pt', 'seen_pos.parquet', 'seen_dec.parquet', 'verdict.json'):
        if man.get(f) != sha256(d / f):
            raise SystemExit(f'REFUSED: sha256 of {d / f} differs from the training manifest')
    V = json.loads((d / 'verdict.json').read_text()); Z = json.loads((d / 'freeze.json').read_text())
    lifted = LIFT_S2III and V['verdict'] == 'KILL' and V['kills'] and all(k.startswith('provenance shift') for k in V['kills'])
    if V['stage'] != 's2' or (V['verdict'] != 'PASS' and not lifted):   # D-2026-10-31-11: --lift-s2iii admits a provenance-only KILL
        raise SystemExit(f'REFUSED: {d} is not a passed s2 run ({V["stage"]} {V["verdict"]} {V["kills"]})')
    sp, sd = pd.read_parquet(d / 'seen_pos.parquet'), pd.read_parquet(d / 'seen_dec.parquet')
    keys = lambda t: set(t.key.dropna()) | set(t.ik14.dropna())
    seen = dict(seen_pos=keys(sp), seen_dec=keys(sd))
    frozen = set().union(*[seen[c] for c in Z['frozen_classes']]) if Z['frozen_classes'] else set()
    return dict(dir=d, verdict=V, freeze=Z, seen_all=seen['seen_pos'] | seen['seen_dec'], frozen=frozen)


def score_panels(run, s0dir, panels, dev):
    import torch
    MF = _load('model_fragx', 'EXP/EXP002/nis/model_fragx.py'); BN = _load('build_nis', 'EXP/EXP002/nis/build_nis.py')
    pd_ = Path(s0dir) / 'panels'
    st, sp = BN.load_arrays(pd_, 'pstore_'), BN.load_arrays(pd_, 'pspec_')
    model = MF.FragX().to(dev)
    model.load_state_dict(torch.load(run['dir'] / 'model.pt', map_location=dev, weights_only=False)['state_dict']); model.eval()
    out = {}
    for p, xs in panels.items():
        S = [np.full(len(x['keys']), np.nan) if x else None for x in xs]
        todo = [j for j, x in enumerate(xs) if x and len(x['spec']) and (x['cand'] >= 0).sum()]
        for i in range(0, len(todo), 16):
            js = todo[i:i + 16]
            b = MF.make_batch(st, sp, [(xs[j]['spec'], xs[j]['cand']) for j in js], 25)
            with torch.no_grad(), torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=dev.type == 'cuda'):
                o = model(MF.to_device(b, dev)).float().cpu().numpy()
            for j, row in zip(js, o):
                n = len(xs[j]['keys']); v = row[:n].astype(float); v[~np.isfinite(v)] = np.nan; S[j] = v
        out[p] = S
    return out


# ------------------------------------------------------------------------------------------------ reports ----------
def standalone(xs, S):
    r = []
    for x, s in zip(xs, S):
        if not x:
            r.append(0.0); continue
        v = np.where(np.isfinite(s), s, -np.inf)
        r.append(MFL.rr(np.argsort(-v, kind='stable'), x))
    return round(float(np.mean(r)), 4)


def spearman_within(xs, S, hf, col):
    out = []
    for j, (x, s) in enumerate(zip(xs, S)):
        if not x:
            continue
        g = hf.get(j)
        if g is None:
            continue
        other = g[col].values
        for f in set(x['forms']):
            idx = np.array([i for i, ff in enumerate(x['forms']) if ff == f])
            if f is None or len(idx) < 2:
                continue
            a, b = s[idx], other[idx]; ok = np.isfinite(a) & np.isfinite(b)
            if ok.sum() >= 3 and np.std(a[ok]) > 0 and np.std(b[ok]) > 0:
                out.append(np.corrcoef(pd.Series(a[ok]).rank(), pd.Series(b[ok]).rank())[0, 1])
    return dict(mean=round(float(np.mean(out)), 4) if out else None, n_groups=len(out))


def split_by(xs, d, fn):
    keys = [fn(x) if x else '' for x in xs]; out = {}
    for k in sorted(set(keys)):
        m = np.array([kk == k for kk in keys])
        if k and m.sum() >= 10:
            out[k] = dict(n=int(m.sum()), d=round(float(d[m].mean()), 4))
    return out


def test_b(H, Sm, hold_feats):
    """expA179 LightGBM (learned_fusion setup) without / with the seed-mean model score."""
    LF = _load('learned_fusion', 'EXP/EXP002/mfl/learned_fusion.py')
    df = pd.read_parquet(hold_feats).reset_index(drop=True)
    nis = np.full(len(df), np.nan)
    rows = {m: g.sort_values('pos').index.values for m, g in df.groupby('mol', sort=False)}
    nonnull = [j for j, x in enumerate(H) if x]
    assert sorted(rows) == nonnull, 'hold_feats molecules differ from the H panel'
    for j in nonnull:
        r = rows[j]; x = H[j]
        assert [str(k) for k in x['keys']] == df.key.values[r].tolist(), f'hold_feats keys differ, mol {j}'
        nis[r] = Sm[j]
    nz = np.full(len(df), np.nan)
    for j in nonnull:
        nz[rows[j]] = LF.zs(nis[rows[j]])
    df['nis'], df['nis_z'] = nis, nz
    base = ['fz', 'ice', 'gl', 'neural']
    c0 = base + [c + '_z' for c in base] + ['pos', 'grp']; c1 = c0 + ['nis', 'nis_z']
    gkf = LF.GroupKFold(n_splits=5); res = {}
    for tag, cols in (('without', c0), ('with', c1)):
        oof = np.zeros(len(df))
        for tr, te in gkf.split(df, groups=df.mol):
            A, T = df.iloc[tr], df.iloc[te]
            m = LF.lgb.LGBMRanker(objective='lambdarank', n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=20,
                                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1)
            m.fit(A[cols], A['truth'].astype(int), group=A.groupby('mol', sort=False).size().values)
            oof[te] = m.predict(T[cols])
        df['oof_' + tag] = oof; res[tag] = LF.mrr(df, 'oof_' + tag)
    d = res['with'] - res['without']
    return dict(mrr_without=round(float(res['without'].mean()), 4), mrr_with=round(float(res['with'].mean()), 4),
                d=round(float(d.mean()), 4), d_raw=float(d.mean()), ci90=ci(d), wins=int((d > 0).sum()), losses=int((d < 0).sum()), cols_without=c0, cols_with=c1)


def a_pass(h):
    return h['d_raw'] >= 0.010 and h['ci90'][0] > 0 and h['top1_w'] >= 1.3 * max(h['top1_l'], 1e-9)


# ------------------------------------------------------------------------------------------------ main -------------
def line_gpu(gpu_line_arg, recorded, t0):
    """Line GPU-h now: Kaggle accounting (or the recorded session hours if larger) + this eval session so far."""
    return max(float(gpu_line_arg), float(recorded)) + (time.time() - t0) / 3600


def gpu_stop(h, done):
    return None if h < GPU_CAP else f'{h:.2f} GPU-h >= {GPU_CAP} ' + ('at the end of' if done else 'before') + ' the 3-seed reading: STOP'


def evaluate(a):
    t0 = float(os.environ.get('NIS_T0', time.time()))     # eval session start (kernel BOOT) for the line GPU-h
    if a.gpu_hours is None:
        raise SystemExit('REFUSED: --gpu-hours (Kaggle session accounting of the line so far) is required')
    TF = _load('train_fragx', 'EXP/EXP002/nis/train_fragx.py')
    pilot = TF.check_pilot(a.pilot, a.s0)                 # S1 kill: no PASSed pilot, no S3 reading
    import torch
    dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    runs = [load_run(d) for d in a.runs.split(',')]
    assert [r['verdict']['seed'] for r in runs] == list(SEEDS)[:len(runs)], 'runs must be seeds 0, 1, 2 in order'
    panels = pickle.loads((Path(a.s0) / 'panels' / 'panels_nis.pkl').read_bytes())
    pm = json.loads((Path(a.s0) / 'panels' / 'panels_meta.json').read_text())
    assert pm['limit'] == 0 and all(v['parity'] == 'exact' for v in pm['parity'].values()), 'panels not full / not at parity'
    hk = {k for x in panels['H'] if x for k in x['keys'] if k is not None}
    for r in runs:
        assert not hk & r['seen_all'], 'H candidate in a seen set (leak check 4)'
    rec = sum(r['verdict']['gpu_hours'] for r in runs) + pilot['gpu_hours']
    res = dict(rule='D-2026-10-28-05', gpu_hours_kaggle_arg=a.gpu_hours, gpu_hours_recorded=round(rec, 3),
               gpu_hours=round(line_gpu(a.gpu_hours, rec, t0), 3), pilot=dict(dir=str(a.pilot), dev_top1=pilot['dev_top1'],
               dev_mfl_top1=pilot['dev_mfl_top1'], verdict=pilot['verdict']), n_seeds=len(runs), seeds={}, stop=None)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    write = lambda: (out / 'eval_expA184.json').write_text(json.dumps(res, indent=1))
    res['stop'] = gpu_stop(line_gpu(a.gpu_hours, rec, t0), False)
    if res['stop']:                                       # H is not opened
        res['pass'] = False; write(); print(res['stop']); return res
    base = {p: base_rr(xs) for p, xs in panels.items()}
    res['base'] = {p: round(float(b.mean()), 4) for p, b in base.items()}
    scores = {}
    for r in runs:
        seed = r['verdict']['seed']; t = time.time()
        S = score_panels(r, a.s0, {'H': panels['H']}, dev)['H']
        h = stats(blend_rr(panels['H'], S, lambda k: False), base['H'])
        res['seeds'][seed] = dict(H=dict(blend=h)); scores[seed] = {'H': S}
        print('seed', seed, 'H blend', json.dumps(h), f'{time.time() - t:.0f}s', flush=True)
        if seed == 0 and h['d_raw'] < 0:
            res['stop'] = 'seed-0 H blend d < 0: STOP, seeds 1-2 not read'; res['pass'] = False; write(); print(res['stop']); return res
    for r in runs:
        seed = r['verdict']['seed']; fz = r['frozen']
        S = score_panels(r, a.s0, {k: v for k, v in panels.items() if k != 'H'}, dev); scores[seed].update(S)
        R = res['seeds'][seed]; Sh = scores[seed]['H']
        b, xs = base['H'], panels['H']
        pure = blend_rr(xs, Sh, lambda k: False, wb=0.0)
        rb = blend_rr(xs, Sh, lambda k: False)
        R['H'].update(pure_posthoc=stats(pure, b), standalone_mrr=standalone(xs, Sh),
                      by_pol=split_by(xs, rb - b, lambda x: x['pol']), by_adduct=split_by(xs, rb - b, lambda x: '+'.join(x['adducts'])))
        for p in ('N_lib', 'N_dbdrop'):
            xs, b = panels[p], base[p]
            rr_ = blend_rr(xs, scores[seed][p], lambda k: k in fz)
            nf = sum(k in fz for x in xs if x for k in x['keys']); nc = sum(len(x['keys']) for x in xs if x)
            R[p] = dict(blend=stats(rr_, b), pure_posthoc=stats(blend_rr(xs, scores[seed][p], lambda k: k in fz, 0.0), b),
                        frozen_share=round(nf / max(nc, 1), 4), frozen_classes=r['freeze']['frozen_classes'],
                        by_pol=split_by(xs, rr_ - b, lambda x: x['pol']))
        print('seed', seed, json.dumps({p: R[p]['blend'] for p in R}), flush=True)
    hf = {m: g.sort_values('pos') for m, g in pd.read_parquet(a.hold_feats).groupby('mol', sort=False)}
    Sm = []
    for j, x in enumerate(panels['H']):
        if not x:
            Sm.append(None); continue
        Z = np.stack([MFL.z(np.asarray(scores[s]['H'][j], float)) for s in scores])
        allnan = ~np.isfinite(np.stack([np.asarray(scores[s]['H'][j], float) for s in scores])).any(0)
        v = Z.mean(0); v[allnan] = np.nan; Sm.append(v)
    res['reported'] = dict(spearman_ice=spearman_within(panels['H'], Sm, hf, 'ice'), spearman_gl=spearman_within(panels['H'], Sm, hf, 'gl'),
                           standalone_seedmean_H=standalone(panels['H'], Sm), ref_standalone=dict(ICE=0.516, GL=0.530))
    res['B'] = test_b(panels['H'], Sm, a.hold_feats); print('B', json.dumps(res['B']), flush=True)
    per = {s: a_pass(res['seeds'][s]['H']['blend']) for s in res['seeds']}
    nd = float(np.mean([res['seeds'][s]['N_dbdrop']['blend']['d_raw'] for s in res['seeds']]))
    okB = res['B']['d_raw'] >= 0.015 and res['B']['ci90'][0] > 0
    # D-2026-10-31-11: with S2(iii) lifted, (C) becomes the provenance-free check: N truths share no ik14 with enveda-180,
    # so the train-identity bias cannot lift them. Seed-mean N_dbdrop d > 0 and every seed's N_dbdrop d >= -0.002.
    okC = (nd > 0 and all(res['seeds'][s]['N_dbdrop']['blend']['d_raw'] >= -0.002 for s in res['seeds'])) if LIFT_S2III else nd >= -0.002
    res.update(A_per_seed=per, B_pass=bool(okB), C_n_dbdrop_mean_d=round(nd, 4), C_n_dbdrop_mean_d_raw=nd, C_pass=bool(okC),
               lift_s2iii=LIFT_S2III)
    g = line_gpu(a.gpu_hours, rec, t0); res['gpu_hours'] = round(g, 3)
    res['stop'] = gpu_stop(g, len(runs) == 3)
    res['pass'] = bool(len(runs) == 3 and all(per.values()) and okB and okC and not res['stop'])
    write(); print('PASS' if res['pass'] else 'FAIL', per, okB, round(nd, 4), res['stop'], flush=True)
    return res


def selftest():
    """Unit check of order / rr / bootstrap on reports/val/mfl/cache.pkl (no model): base MRR must be eval_mfl's, the
    blend with s = MFL (a = 1, nothing frozen) must reproduce eval_mfl's a = 1 reading, a constant score must change
    nothing, and freezing every candidate must change nothing."""
    cache = pickle.loads((ROOT / 'reports/val/mfl/cache.pkl').read_bytes())
    ref = json.loads((ROOT / 'reports/val/mfl/eval_mfl.json').read_text())
    out = {}
    for p, xs in cache.items():
        b = base_rr(xs)
        r = blend_rr(xs, [x['mfl'] if x else None for x in xs], lambda k: False)
        c = blend_rr(xs, [np.zeros(len(x['keys'])) if x else None for x in xs], lambda k: False)
        f = blend_rr(xs, [x['mfl'] if x else None for x in xs], lambda k: True)
        d = r - b
        out[p] = dict(base_mrr=round(float(b.mean()), 4), ref_base=ref[p]['base_mrr'], mfl_a1_d=round(float(d.mean()), 4),
                      ref_d=ref[p]['by_a']['1.0']['d'], ci90_B2000_seed0=EV.ci(d), ref_ci90=ref[p]['by_a']['1.0']['ci90'],
                      ci90_B10000_seed184=ci(d), const_unchanged=bool(np.array_equal(c, b)), frozen_unchanged=bool(np.array_equal(f, b)))
        o = out[p]
        assert o['base_mrr'] == o['ref_base'] and o['mfl_a1_d'] == o['ref_d'] and o['ci90_B2000_seed0'] == o['ref_ci90'], o
        assert o['const_unchanged'] and o['frozen_unchanged'], o
        print(p, json.dumps(o), flush=True)
    print('SELFTEST PASS', flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s0'); ap.add_argument('--runs'); ap.add_argument('--out')
    ap.add_argument('--pilot', default='', help='S1 pilot output folder (required; its verdict must PASS)')
    ap.add_argument('--gpu-hours', type=float, default=None, help='line GPU-h so far from Kaggle session accounting (required)')
    ap.add_argument('--hold-feats', default=str(ROOT / 'reports/val/mfl/hold_feats.parquet'))
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--lift-s2iii', action='store_true', help='D-2026-10-31-11: admit provenance-only S2 KILLs; strict (C)')
    a = ap.parse_args()
    global LIFT_S2III
    LIFT_S2III = a.lift_s2iii
    selftest() if a.selftest else evaluate(a)


if __name__ == '__main__':
    main()
