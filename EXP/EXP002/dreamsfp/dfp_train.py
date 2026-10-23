"""DreamsFP-v2 trainer: DreaMS SSL backbone fine-tuned to the 10,226-bit pool fingerprint (FPNet interface), on a
Kaggle TPU VM (torch_xla, data-parallel over all chips) or on CPU for debugging.

Recipe = ahmedberatozer's `dreams_ft/train_dreams_fp.py` (MIT, casmi26-training-code; run d2_p100_60k): same model
(dreams_model.build_dreams_fp: conditioning on adduct / polarity / CE, head on [precursor token, mean peak token]),
same losses (BCE(z, fp) + lam * window-softmax over f.z of the positive and K holdout-clean +-10 ppm negatives
+ mu * element MSE), same sampler / augmentation (casmi.traindata.Data: merge, peak dropout, intensity / ppm jitter),
same holdout folds (np, nplib, syn, plusk, twin) and the same frozen evaluator (fpnet_v2/v2lib.Evaluator), so its
numbers compare directly with FPNet A / B, DreamsFP D20k and d2 in that package's reports.

Changes, all device-level, none to the model function:
  * Fourier features: t = m/z * b elementwise in float32, phase reduced exactly (t - round(t)) before cos / sin.
    The original computes (2*pi*x) @ b; on a TPU a K=1 matmul runs in bf16 by default and would erase the m/z
    digits, and very large cos / sin arguments are not evaluated identically on TPU and GPU. Equal to the original
    up to float rounding for all but the ~20 highest frequencies (where the original's own f32 rounding is ~1 rad).
  * Batches are built on the host (numpy, DataLoader workers) as DreaMS input (B, n_peaks + 1, 2); no float64 on
    the device. Pool fingerprints are gathered and unpacked on the device.
  * Optimiser = AdamW written with device-tensor learning rate / bias corrections / EMA decay (no recompilation
    when the schedule moves); gradients all-reduced across chips before clipping.
usage: python dfp_train.py --cfg cfg.json      (cfg keys: see DEFAULTS)
"""
import os, sys, time, json, math, copy, argparse, importlib.util, glob

DEFAULTS = dict(
    name='dfp_smoke', device='xla', steps=200, bs=64, n_peaks=100,
    lr_backbone=3e-5, lr_head=3e-4, wd_backbone=0.01, wd_head=0.05, warm=100, lr_end=0.05,
    K=63, lam=1.0, mu=0.1, merge_p=0.5, ema=0.999, seed=12, neg_arm='control', dropout=0.1,
    holdout='np,nplib,syn,plusk,twin', workers=4, prefetch=4, log_every=20, eval_every=0, eval_final=True,
    eval_bs=256, save_every=0, max_minutes=0.0, out_dir='/kaggle/working/dfp_out', work='/tmp/dfpwork',
    tc='', ssl_ckpt='', init_ckpt='', nprocs=0, eval_ema=True, resume=False, eval_limit=0,
    cond_instr=False, eval_instr=-1, eval_extra=True, baselines={}, fourier='exact', eval_ckpt='',
    hard_k=0, hard_m=32)


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def load_module(name, path, patch=None):
    src = open(path, encoding='utf-8').read()
    if patch:
        for a, b in patch:
            assert a in src, f'patch anchor missing in {path}: {a[:60]}'
            src = src.replace(a, b)
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(src, path, 'exec'), mod.__dict__)
    return mod


def setup_modules(cfg):
    """casmi package from the training-code dataset; dreams_model with the exact-phase Fourier; v2lib with paths."""
    tc = cfg['tc']
    if tc not in sys.path:
        sys.path.insert(0, tc)
    import torch, math as _m
    dm = load_module('dreams_model', os.path.join(tc, 'dreams_ft', 'dreams_model.py'))

    def _fourier_forward(self, x):                      # x (..., 1) -> (..., 2 * 5997)
        with torch.autocast(device_type=x.device.type, enabled=False):
            t = dm._hi(x) * self.b                      # elementwise: exact f32 product on every device
            r = t - torch.round(t)                      # exact phase reduction (|t| < 2^23 for m/z < 1600)
            a = (2 * _m.pi) * r
            return torch.cat((torch.cos(a), torch.sin(a)), dim=-1)
    if cfg.get('fourier', 'exact') == 'exact':       # 'original': evaluate checkpoints trained with the original code (fe_D)
        dm.FourierFeatures.forward = _fourier_forward

    class DreamsFPI(dm.DreamsFP):
        """DreamsFP + instrument-family conditioning (casmi.build.INSTR: 0 timsTOF, 1 Orbitrap, 2 QTOF, 3 IT, 4 QQQ,
        5 other), zero-initialised and added to the precursor-token conditioning like the adduct embedding."""

        def __init__(self, fcfg=None, bcfg=None, n_instr=6):
            super().__init__(fcfg, bcfg)
            self.instr_emb = torch.nn.Embedding(n_instr, self.backbone.d_model)
            torch.nn.init.zeros_(self.instr_emb.weight)

        def forward_spec(self, spec, ad, ce, ce_known, merged, mode, return_emb=False, instr=None):
            cond, tok = self.condition(ad, ce, ce_known, merged, mode)
            if instr is not None:
                cond = cond + self.instr_emb(instr)
            x = self.backbone(spec, prec_add=cond, tok_add=tok)
            real = spec[..., 0] != 0
            real = torch.cat([torch.zeros_like(real[:, :1]), real[:, 1:]], 1)
            m = real.unsqueeze(-1).to(x.dtype)
            mean = (x * m).sum(1) / m.sum(1).clamp(min=1.0)
            emb = torch.cat([x[:, 0], mean], -1)
            z = self.head(emb); el = self.elem_head(emb)
            return (z, el, emb) if return_emb else (z, el)
    dm.DreamsFPI = DreamsFPI
    v2 = load_module('v2lib', os.path.join(tc, 'fpnet_v2', 'v2lib.py'), patch=[
        ("ROOT = 'C:/Users/omen/Desktop/envedaCasmi'", f"ROOT = {cfg['work']!r}"),
        ("V2 = ROOT + '/work/analysis/fpnet_v2'", f"V2 = {os.path.join(tc, 'fpnet_v2')!r}")])
    return dm, v2


def dreams_batch_np(dm, items, n_peaks):
    """fpnet-style items (sqrt intensities) -> DreaMS arrays, exactly dreams_model.dreams_collate (numpy side)."""
    import numpy as np
    B = len(items)
    spec = np.zeros((B, n_peaks + 1, 2), np.float32)
    for r, x in enumerate(items):
        sh = 2 * dm.PROTON if x['mode'] < 0 else 0.0
        spec[r] = dm.dreams_preprocess(x['mz'], np.asarray(x['it'], np.float64) ** 2, x['prec'], n_peaks, mz_shift=sh)
    f32 = lambda k, s=1.0: np.asarray([x[k] / s for x in items], np.float32)
    return dict(spec=spec, ad=np.asarray([x['adduct_ix'] for x in items], np.int64), ce=f32('ce'),
                ce_known=f32('ce_known'), merged=f32('n_merged', 4.0), mode=f32('mode'))


class HardNeg:
    """23 Oct (D-2026-10-23-07): hard negatives. The last hard_k of the K window negatives drawn by the base NegSampler
    are replaced by draws (with replacement) from the hard_m most Tanimoto-similar structures of the positive's own
    +-ppm window (the arm's eligible sub-pool, the positive excluded; windows above 2,000 structures are subsampled);
    a window with fewer than 2 eligible structures keeps its random negatives. rng is the base sampler's (each data
    worker reseeds it), so hard_k = 0 is never constructed and existing recipes are unchanged."""

    def __init__(self, base, pfp, pmass, cat, hard_k, hard_m, arm, ppm=10.0):
        import numpy as np
        self.base, self.hard_k, self.hard_m, self.ppm = base, int(hard_k), int(hard_m), ppm
        self.elig = np.where(cat == 0)[0] if arm == 'trainneg' else np.where(cat != 1)[0]
        self.em = pmass[self.elig]; self.pmass = pmass; self.pfp = pfp
        self.pc8 = np.array([bin(i).count('1') for i in range(256)], np.int32)
        assert np.all(np.diff(self.em) >= 0), 'pool ids are not mass-sorted'

    @property
    def rng(self):
        return self.base.rng

    @rng.setter
    def rng(self, r):
        self.base.rng = r

    def hard_block(self, pos):
        """(len(pos), hard_k) hard negatives, or -1 rows where the window is too small; also the top-m mean Tanimoto."""
        import numpy as np
        rng = self.base.rng
        m = self.pmass[pos]; tol = m * self.ppm * 1e-6
        lo = np.searchsorted(self.em, m - tol, 'left'); hi = np.searchsorted(self.em, m + tol, 'right')
        out = np.full((len(pos), self.hard_k), -1, np.int64); tans = []
        for r in range(len(pos)):
            w = self.elig[lo[r]:hi[r]]
            w = w[w != pos[r]]
            if len(w) < 2:
                continue
            if len(w) > 2000:
                w = w[rng.choice(len(w), 2000, replace=False)]
            fa = self.pfp[w]; fq = self.pfp[pos[r]]
            inter = self.pc8[fa & fq].sum(1)
            uni = self.pc8[fa].sum(1) + self.pc8[fq].sum() - inter
            tan = inter / np.maximum(uni, 1)
            k = min(self.hard_m, len(w))
            top = np.argpartition(-tan, k - 1)[:k] if len(w) > k else np.arange(len(w))
            out[r] = w[top][rng.integers(0, len(top), self.hard_k)]
            tans.append(float(tan[top].mean()))
        return out, (float(np.mean(tans)) if tans else float('nan'))

    def __call__(self, pos):
        import numpy as np
        out = self.base(pos)
        hb, _ = self.hard_block(np.asarray(pos, np.int64))
        ok = hb[:, 0] >= 0
        out[ok, -self.hard_k:] = hb[ok]
        return out


def make_stream(cfg, D, neg, dm, rank):
    import numpy as np, torch

    class Stream(torch.utils.data.IterableDataset):
        def __iter__(self):
            wi = torch.utils.data.get_worker_info()
            wid = wi.id if wi is not None else 0
            s = cfg['seed'] * 100003 + rank * 1009 + wid * 17 + 1
            D.rng = np.random.default_rng(s); neg.rng = np.random.default_rng(s + 7)
            bs = cfg['bs']
            while True:
                ids = D.sample_ids(bs)
                items = [D.item(int(i), cfg['merge_p'], True) for i in ids]
                b = dreams_batch_np(dm, items, cfg['n_peaks'])
                if cfg['cond_instr']:
                    b['instr'] = D.instr[ids].astype(np.int64)
                pos = D.sid2pid[D.sid[ids]].astype(np.int64)
                b['cand'] = np.concatenate([pos[:, None], neg(pos)], 1).astype(np.int64)
                yield {k: torch.from_numpy(v) for k, v in b.items()}
    return Stream()


class XAdamW:
    """AdamW with all step-dependent scalars as device tensors (lr scale, bias corrections)."""

    def __init__(self, groups, device, betas=(0.9, 0.98), eps=1e-8):
        import torch
        self.groups = groups; self.b1, self.b2 = betas; self.eps = eps
        self.m = [[torch.zeros_like(p) for p in g['params']] for g in groups]
        self.v = [[torch.zeros_like(p) for p in g['params']] for g in groups]
        self.t = torch.zeros((), device=device)

    def params(self):
        return [p for g in self.groups for p in g['params']]

    def step(self, scale):
        import torch
        with torch.no_grad():
            self.t.add_(1.0)
            bc1 = 1.0 - torch.pow(torch.full_like(self.t, self.b1), self.t)
            bc2 = 1.0 - torch.pow(torch.full_like(self.t, self.b2), self.t)
            for gi, g in enumerate(self.groups):
                lr = scale * g['lr']
                for p, m, v in zip(g['params'], self.m[gi], self.v[gi]):
                    if p.grad is None:
                        continue
                    gr = p.grad
                    m.mul_(self.b1).add_(gr, alpha=1.0 - self.b1)
                    v.mul_(self.b2).addcmul_(gr, gr, value=1.0 - self.b2)
                    if g['wd'] > 0:
                        p.mul_(1.0 - lr * g['wd'])
                    p.sub_(lr * (m / bc1) / ((v / bc2).sqrt() + self.eps))

    def state_dict(self):
        return dict(m=[[x.cpu() for x in l] for l in self.m], v=[[x.cpu() for x in l] for l in self.v], t=self.t.cpu())

    def load_state_dict(self, sd, device):
        for gi in range(len(self.groups)):
            for j in range(len(self.m[gi])):
                self.m[gi][j].copy_(sd['m'][gi][j].to(device)); self.v[gi][j].copy_(sd['v'][gi][j].to(device))
        self.t.copy_(sd['t'].to(device))


def param_groups(model, cfg):
    """Layer-wise groups as train_dreams_fp.py (llrd 1.0): backbone lr / wd, new modules lr_head / wd_head; no decay
    on 1-d parameters and embeddings."""
    out = []
    for g, plist in model.param_groups().items():
        lr, wd = (cfg['lr_head'], cfg['wd_head']) if g == 'new' else (cfg['lr_backbone'], cfg['wd_backbone'])
        dec = [p for n, p in plist if p.ndim >= 2 and 'emb' not in n.split('.')[-2]]
        nod = [p for n, p in plist if not (p.ndim >= 2 and 'emb' not in n.split('.')[-2])]
        for ps, w in ((dec, wd), (nod, 0.0)):
            if ps:
                out.append(dict(params=ps, lr=lr, wd=w, name=g, backbone=g != 'new'))
    return out


def unpack_bits(packed, nbits):
    import torch
    shifts = torch.arange(7, -1, -1, device=packed.device, dtype=torch.uint8)
    bits = (packed.unsqueeze(-1) >> shifts) & 1
    return bits.reshape(*packed.shape[:-1], -1)[..., :nbits]


def lr_scale(s, cfg):
    if s < cfg['warm']:
        return (s + 1) / cfg['warm']
    p = min(1.0, (s - cfg['warm']) / max(1, cfg['steps'] - cfg['warm']))
    return cfg['lr_end'] + (1 - cfg['lr_end']) * 0.5 * (1 + math.cos(math.pi * p))


def eval_logits(model, dm, items, cfg, dev, mark_step=None, instr=None):
    """(N, nbits) float32 CPU logits of fpnet-style items, fixed batch size (last batch padded) so XLA compiles once.
    instr: (N,) instrument families for an instrument-conditioned model (None otherwise)."""
    import numpy as np, torch
    model.eval(); bs = cfg['eval_bs']; outs = []
    with torch.no_grad():
        for s in range(0, len(items), bs):
            chunk = items[s:s + bs]; n = len(chunk)
            if n < bs:
                chunk = chunk + [chunk[-1]] * (bs - n)
            b = dreams_batch_np(dm, chunk, cfg['n_peaks'])
            if instr is not None:
                ii = np.asarray(instr[s:s + bs], np.int64)
                b['instr'] = np.concatenate([ii, np.full(bs - n, ii[-1], np.int64)]) if n < bs else ii
            t = {k: torch.from_numpy(v).to(dev) for k, v in b.items()}
            kw = dict(instr=t['instr']) if 'instr' in t else {}
            z, _ = model.forward_spec(t['spec'], t['ad'], t['ce'], t['ce_known'], t['merged'], t['mode'], **kw)
            if mark_step:
                mark_step()
            outs.append(z.float().cpu()[:n])
    return torch.cat(outs, 0)


def limit_evaluator(ev, D, n_windows):
    """Debug only: keep the first n windows of the frozen query set (recomputes the per-query fields)."""
    import numpy as np
    keep = set(sorted(ev.groups)[:n_windows])
    idx = np.flatnonzero(ev.Q.pid.isin(keep).values)
    ev.Q = ev.Q.iloc[idx].reset_index(drop=True)
    ev.items = [ev.items[i] for i in idx]
    ev.lo = ev.lo[idx]; ev.hi = ev.hi[idx]
    ev.groups = ev.Q.groupby('pid').indices
    return ev


def extra_queries(D, folds=('syn', 'plusk'), seed=2028):
    """Extra frozen query sets built like evalsets.py's lib_recipe (deterministic): per structure up to 4 single
    spectra; per (structure, mode) the library with most spectra, up to 6 of its spectra merged. syn = enveda-180-only
    held-out structures (timsTOF, obscure synthetic), plusk = held-out pluskal_ms2 structures."""
    import numpy as np, pandas as pd
    rng = np.random.default_rng(seed); rows = []
    fold_of_spec = D.fold[D.sid]
    for f in folds:
        idx = np.flatnonzero(fold_of_spec == f)
        df = pd.DataFrame(dict(i=idx, sid=D.sid[idx], lib=D.lib[idx], mode=D.mode[idx]))
        for s, g in df.groupby('sid', sort=True):
            pid = int(D.sid2pid[s])
            if pid < 0:
                continue
            ids = g.i.values
            for i in np.sort(rng.choice(ids, min(4, len(ids)), replace=False)):
                rows.append(dict(qset=f, level='single', sid=int(s), pid=pid, mode=int(D.mode[i]), lib=int(D.lib[i]),
                                 n_spec=1, specs=[int(i)]))
            for md, gm in g.groupby('mode', sort=True):
                cnt = gm.groupby('lib').size(); best = int(cnt.index[np.argmax(cnt.values)])
                ids2 = gm[gm.lib == best].i.values
                m = np.sort(rng.choice(ids2, min(6, len(ids2)), replace=False))
                rows.append(dict(qset=f, level='merged', sid=int(s), pid=pid, mode=int(md), lib=best, n_spec=len(m),
                                 specs=[int(x) for x in m]))
    Q = pd.DataFrame(rows); Q['npsplit'] = ''
    return Q


def make_evaluator(v2, D, extra=True):
    """v2lib.Evaluator on evalq.parquet (frozen np / nplib / npo) plus the extra syn / plusk sets."""
    import numpy as np, pandas as pd
    ev = v2.Evaluator.__new__(v2.Evaluator)
    ev.D = D; ev.dev = 'cpu'
    Q = pd.read_parquet(v2.V2 + '/evalq.parquet')
    if extra:
        X = extra_queries(D)
        X['q'] = np.arange(len(Q), len(Q) + len(X))
        Q = pd.concat([Q, X[Q.columns]], ignore_index=True)
    ev.Q = Q
    ev.items = [v2.item_of(D, s) for s in Q.specs.values]
    import torch
    ev.cat = torch.as_tensor(v2.pool_categories().astype(np.int64))
    pid = Q.pid.values; m = D.pmass[pid]; tol = m * 10e-6
    ev.lo = np.searchsorted(D.pmass, m - tol, 'left'); ev.hi = np.searchsorted(D.pmass, m + tol, 'right')
    ev.groups = Q.groupby('pid').indices
    log(f'[eval] {len(Q)} queries ({Q.groupby("qset").size().to_dict()}), {len(ev.groups)} windows')
    return ev


def fpnet_logits_cpu(path, items, bs=256):
    """Logits of a public FPNet checkpoint (casmi.fpnet, e.g. FPNet A / B) for fpnet-style items, on the host CPU."""
    import torch
    from casmi import fpnet
    nc = os.cpu_count() or 4
    torch.set_num_threads(nc - 8 if nc > 16 else nc)        # TPU VM: leave cores for the data workers
    m = fpnet.load_model(path, 'cpu'); outs = []
    with torch.no_grad():
        for s in range(0, len(items), bs):
            outs.append(m(*fpnet.collate(items[s:s + bs], 'cpu'))[0].float())
    return torch.cat(outs, 0)


def summarize(res):
    s = res.groupby(['qset', 'level']).rr.mean()
    return {f'{a}_{b}': round(float(v), 4) for (a, b), v in s.items()}


def run_eval(model, dm, v2, D, cfg, dev, tag, mark_step=None, baselines=False):
    import torch
    ev = make_evaluator(v2, D, extra=cfg['eval_extra'])
    if cfg.get('eval_limit'):
        ev = limit_evaluator(ev, D, cfg['eval_limit'])
    t0 = time.time()
    instr = None
    if cfg['cond_instr']:
        instr = [int(D.instr[s[0]]) if cfg['eval_instr'] < 0 else cfg['eval_instr'] for s in ev.Q.specs.values]
    Z = eval_logits(model, dm, ev.items, cfg, dev, mark_step, instr)
    log(f'[eval] logits {tuple(Z.shape)} {time.time() - t0:.0f}s')
    ev.logits = lambda models, bs=128: Z
    res = ev.run(None, tag=tag)
    out = {'ours': summarize(res)}
    if baselines and cfg.get('baselines'):
        Zs = {'ours': Z}
        for name, path in cfg['baselines'].items():
            t1 = time.time(); Zs[name] = fpnet_logits_cpu(path, ev.items); log(f'[eval] {name} logits {time.time() - t1:.0f}s')
        names = [n for n in Zs if n != 'ours']
        combos = [[n] for n in names] + ([names] if len(names) > 1 else []) + [names + ['ours']] + \
                 ([[n, 'ours'] for n in names] if len(names) > 1 else [])
        for c in combos:
            Zc = sum(Zs[n] for n in c)
            ev.logits = lambda models, bs=128, Zc=Zc: Zc
            r = ev.run(None, tag='+'.join(c)); out['+'.join(c)] = summarize(r)
            r.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval_{'+'.join(c)}.parquet"), index=False)
    return res, out


def worker(index, cfg):
    import numpy as np, torch, torch.nn.functional as F
    xla = cfg['device'] == 'xla'
    cuda = cfg['device'] == 'cuda'
    if xla:
        import torch_xla, torch_xla.core.xla_model as xm, torch_xla.runtime as xr
        import torch_xla.distributed.parallel_loader as pl
        dev = xm.xla_device(); rank = xr.global_ordinal(); world = xr.world_size()
        mark_step = xm.mark_step
    elif cuda:                                       # GPU fallback (e.g. Kaggle T4 x2): one process per GPU, fp16 autocast
        import torch.distributed as dist
        rank, world = index, int(cfg.get('_world', 1))
        torch.cuda.set_device(rank); dev = torch.device('cuda', rank); mark_step = None
        if world > 1:
            dist.init_process_group('nccl', init_method='tcp://127.0.0.1:29533', rank=rank, world_size=world)
    else:
        dev = torch.device('cpu'); rank, world = 0, 1; mark_step = None
    os.chdir(cfg['work'])
    torch.manual_seed(cfg['seed'] + rank)
    dm, v2 = setup_modules(cfg)
    from casmi.traindata import Data
    hold = tuple(x for x in cfg['holdout'].split(',') if x)
    D = Data('cpu', K=cfg['K'], seed=cfg['seed'] + rank, holdout_folds=hold)
    if hold:
        cat = v2.pool_categories()
    else:
        import pandas as pd
        cat = np.where(pd.read_parquet('work/pool_meta.parquet', columns=['src']).src.values == 2, 2, 0).astype(np.int8)
    neg = v2.NegSampler(D.pmass, cat, cfg['neg_arm'], cfg['K'], seed=10_000 + cfg['seed'] + rank)
    if cfg.get('hard_k', 0) > 0:                      # 23 Oct (D-2026-10-23-07): hard negatives from the positive's window
        assert 0 < cfg['hard_k'] < cfg['K'], (cfg['hard_k'], cfg['K'])
        neg = HardNeg(neg, D.PFP.numpy(), D.pmass, cat, cfg['hard_k'], cfg['hard_m'], cfg['neg_arm'])
        if rank == 0:                                 # mechanism check: Tanimoto of the hard block vs the random block
            _chk = np.unique(D.sid2pid[D.sid[D.tr[np.random.default_rng(1).choice(len(D.tr), 512, replace=False)]]])
            _hb, _ht = neg.hard_block(_chk)
            _rb = neg.base(_chk)[:, :8]
            _pc8 = neg.pc8; _f = neg.pfp
            _rt = [float((_pc8[_f[b] & _f[p]].sum()) / max(1, _pc8[_f[b]].sum() + _pc8[_f[p]].sum() - _pc8[_f[b] & _f[p]].sum()))
                   for p, row in zip(_chk, _rb) for b in row]
            log(f"[dfp] hard negatives k={cfg['hard_k']} m={cfg['hard_m']}: windows with hard block "
                f"{int((_hb[:, 0] >= 0).sum())}/{len(_chk)}, top-m Tanimoto {_ht:.3f} vs random-window {np.mean(_rt):.3f}")
    tr_pids = np.unique(D.sid2pid[D.sid[D.tr]])
    assert (cat[tr_pids] != 1).all(), 'a positive is a holdout structure'
    if cfg.get('eval_ens'):                           # 22 Oct: seed ensemble = logit mean of several checkpoints (= ModelBank)
        os.makedirs(cfg['out_dir'], exist_ok=True)
        ms = []
        for p in cfg['eval_ens']:
            ck = torch.load(p, map_location='cpu', weights_only=False)
            assert ck.get('arch') == 'dreams_fp' and ck.get('fourier', 'original') == 'exact_phase', (p, ck.get('arch'))
            bc = dict(ck['bcfg']); bc['ssl_heads'] = False
            bc['fourier_chunk'] = 0; bc['fourier_ckpt'] = False
            m = dm.DreamsFP(dm.FPCfg(**ck['fcfg']), dm.BackboneCfg(**bc)); m.load_state_dict(ck['model']); ms.append(m.to(dev).eval())
            log(f"[dfp] eval_ens member {p} step {ck.get('step')}"); del ck

        class _Ens(torch.nn.Module):
            def __init__(self, ms):
                super().__init__(); self.ms = torch.nn.ModuleList(ms); self.n_peaks = ms[0].n_peaks
                assert all(x.n_peaks == self.n_peaks for x in ms)

            def forward_spec(self, *a, **k):
                o = [x.forward_spec(*a, **k) for x in self.ms]
                return torch.stack([z for z, _ in o]).mean(0), torch.stack([e for _, e in o]).mean(0)
        mdl = _Ens(ms)
        cfg = dict(cfg, n_peaks=mdl.n_peaks, cond_instr=False)
        torch.set_num_threads(os.cpu_count() or 4)
        res, out = run_eval(mdl, dm, v2, D, cfg, dev, cfg['name'], mark_step, baselines=True)
        res.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval.parquet"), index=False)
        json.dump(out, open(os.path.join(cfg['out_dir'], f"{cfg['name']}_summary.json"), 'w'), indent=1)
        log('EVAL', json.dumps(out)); log('[dfp] ALL_DONE')
        return
    if cfg.get('eval_ckpt'):                          # evaluate an existing DreamsFP checkpoint (+ baselines), no training
        os.makedirs(cfg['out_dir'], exist_ok=True)
        ck = torch.load(cfg['eval_ckpt'], map_location='cpu', weights_only=False)
        fourier = ck.get('fourier', 'original')
        assert fourier == ('exact_phase' if cfg['fourier'] == 'exact' else 'original'), (fourier, cfg['fourier'])
        bc = dict(ck['bcfg']); bc['ssl_heads'] = False
        for k in ('fourier_chunk', 'fourier_ckpt'):
            bc[k] = 0 if k == 'fourier_chunk' else False
        mdl = (dm.DreamsFPI if ck.get('arch') == 'dreams_fp_instr' else dm.DreamsFP)(dm.FPCfg(**ck['fcfg']), dm.BackboneCfg(**bc))
        mdl.load_state_dict(ck['model']); mdl.to(dev).eval()
        cfg = dict(cfg, n_peaks=mdl.n_peaks, cond_instr=ck.get('arch') == 'dreams_fp_instr')
        if cfg['cond_instr']:
            import pandas as pd
            D.instr = pd.read_parquet('work/spec_meta.parquet', columns=['instr']).instr.values.astype(np.int64)
        log(f"[dfp] eval_ckpt {cfg['eval_ckpt']} arch {ck.get('arch')} fourier {fourier} n_peaks {mdl.n_peaks} step {ck.get('step')}")
        torch.set_num_threads(os.cpu_count() or 4)
        res, out = run_eval(mdl, dm, v2, D, cfg, dev, cfg['name'], mark_step, baselines=True)
        res.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval.parquet"), index=False)
        json.dump(out, open(os.path.join(cfg['out_dir'], f"{cfg['name']}_summary.json"), 'w'), indent=1)
        log('EVAL', json.dumps(out)); log('[dfp] ALL_DONE')
        return
    if cfg.get('eval_ckpts'):                         # several checkpoints of one run, no training (D-2026-10-20-16): snapshot =
        os.makedirs(cfg['out_dir'], exist_ok=True)    # argmax 0.5 np-dev single + 0.5 nplib single (ties -> later step); baselines at it
        torch.set_num_threads(os.cpu_count() or 4)
        results, best = {}, None
        for p in cfg['eval_ckpts']:
            if not os.path.exists(p):
                log('[dfp] eval_ckpts: missing', p)
                continue
            ck = torch.load(p, map_location='cpu', weights_only=False)
            assert ck.get('fourier', 'original') == ('exact_phase' if cfg['fourier'] == 'exact' else 'original'), (p, ck.get('fourier'))
            bc = dict(ck['bcfg']); bc['ssl_heads'] = False; bc['fourier_chunk'] = 0; bc['fourier_ckpt'] = False
            mdl = (dm.DreamsFPI if ck.get('arch') == 'dreams_fp_instr' else dm.DreamsFP)(dm.FPCfg(**ck['fcfg']), dm.BackboneCfg(**bc))
            mdl.load_state_dict(ck['model']); mdl.to(dev).eval()
            c2 = dict(cfg, n_peaks=mdl.n_peaks, cond_instr=ck.get('arch') == 'dreams_fp_instr')
            if c2['cond_instr'] and getattr(D, 'instr', None) is None:
                import pandas as pd
                D.instr = pd.read_parquet('work/spec_meta.parquet', columns=['instr']).instr.values.astype(np.int64)
            st = int(ck.get('step') or 0)
            res, summ = run_eval(mdl, dm, v2, D, c2, dev, f"{cfg['name']}@{st}", mark_step)
            o = summ['ours']
            npd = res[(res.qset == 'np') & (res.npsplit == 'dev') & (res.level == 'single')].rr
            score = 0.5 * float(npd.mean()) + 0.5 * o.get('nplib_single', 0)
            results[st] = dict(score=round(score, 4), path=p, **o)
            log('EVAL', st, json.dumps(results[st]))
            res.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval_s{st}.parquet"), index=False)
            if best is None or (score, st) >= (results[best[0]]['score'], best[0]):
                best = (st, p, mdl, c2, res)
        assert best is not None, 'eval_ckpts: no checkpoint found'
        st, p, mdl, c2, res = best
        log(f'[dfp] best step {st} -> {p}')
        res.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval.parquet"), index=False)
        _, out = run_eval(mdl, dm, v2, D, c2, dev, f"{cfg['name']}@best", mark_step, baselines=True)
        json.dump(dict(evals=results, best_step=st, best_path=p, baselines_at_best=out),
                  open(os.path.join(cfg['out_dir'], f"{cfg['name']}_summary.json"), 'w'), indent=1, default=str)
        log('EVAL baselines', json.dumps(out)); log('[dfp] ALL_DONE')
        return
    if cfg.get('baseline_only'):                     # evaluator check: public FPNet checkpoints only, no training
        os.makedirs(cfg['out_dir'], exist_ok=True)
        ev = make_evaluator(v2, D, extra=cfg['eval_extra'])
        Zs, out = {}, {}
        for name, path in cfg['baselines'].items():
            t1 = time.time(); Zs[name] = fpnet_logits_cpu(path, ev.items); log(f'[eval] {name} logits {time.time() - t1:.0f}s')
        names = list(Zs)
        for c in [[n] for n in names] + ([names] if len(names) > 1 else []):
            Zc = sum(Zs[n] for n in c)
            ev.logits = lambda models, bs=128, Zc=Zc: Zc
            r = ev.run(None, tag='+'.join(c)); out['+'.join(c)] = summarize(r)
            r.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval_{'+'.join(c)}.parquet"), index=False)
        json.dump(out, open(os.path.join(cfg['out_dir'], f"{cfg['name']}_summary.json"), 'w'), indent=1)
        log('BASELINES', json.dumps(out)); log('[dfp] ALL_DONE')
        return
    if rank == 0:
        log(f'[dfp] world {world}; train spectra {len(D.tr):,}; positives {len(tr_pids):,}; nbits {D.nbits}; holdout {hold}')
    bkw = dict(dropout=cfg['dropout'], att_dropout=cfg['dropout'], ff_dropout=cfg['dropout'],
               residual_dropout=cfg['dropout'], attn_fp32=True, fourier_fp32=True, fourier_chunk=0, fourier_ckpt=False)
    if cfg['cond_instr']:
        import pandas as pd
        D.instr = pd.read_parquet('work/spec_meta.parquet', columns=['instr']).instr.values.astype(np.int64)
        assert len(D.instr) == len(D.sid)
        model = dm.DreamsFPI(dm.FPCfg(nbits=D.nbits, n_peaks=cfg['n_peaks'], neg_shift=True, cond_target='prec'),
                             dm.BackboneCfg(**bkw))
        rep = dm.load_ssl_state(model.backbone, cfg['ssl_ckpt'], verbose=rank == 0) if cfg['ssl_ckpt'] else None
        if rank == 0:
            log('[dfp] instrument conditioning on; train spectra per family',
                np.bincount(D.instr[D.tr], minlength=6).tolist())
    else:
        model, rep = dm.build_dreams_fp(D.nbits, cfg['ssl_ckpt'] or None, n_peaks=cfg['n_peaks'], neg_shift=True,
                                        cond_target='prec', verbose=rank == 0, **bkw)
    if cfg['init_ckpt']:
        ck = torch.load(cfg['init_ckpt'], map_location='cpu', weights_only=False)
        model.load_state_dict(ck['model']); log('[dfp] init from', cfg['init_ckpt'], 'step', ck.get('step'))
    ema = copy.deepcopy(model)                     # copied on the host, then both moved to the device
    model.to(dev).train(); ema.to(dev).eval()
    for p in ema.parameters():
        p.requires_grad_(False)
    groups = param_groups(model, cfg)
    opt = XAdamW(groups, dev)
    params = opt.params(); ema_p = list(ema.parameters()); mod_p = list(model.parameters())
    PFP = D.PFP.to(dev); ELEM = D.elem.to(dev); nb = D.nbits
    start = 0
    os.makedirs(cfg['out_dir'], exist_ok=True)
    last = os.path.join(cfg['out_dir'], f"{cfg['name']}_last.pt")
    if cfg['resume'] and os.path.exists(last):
        ck = torch.load(last, map_location='cpu', weights_only=False)
        model.load_state_dict(ck['model']); ema.load_state_dict(ck['ema']); opt.load_state_dict(ck['opt'], dev)
        start = ck['step']; log('[dfp] resumed at', start)
    loader = torch.utils.data.DataLoader(make_stream(cfg, D, neg, dm, rank), batch_size=None,
                                         num_workers=cfg['workers'], prefetch_factor=cfg['prefetch'],
                                         persistent_workers=True,
                                         multiprocessing_context='fork')   # spawned ranks default to spawn; Stream is local and D is large
    it = iter(pl.MpDeviceLoader(loader, dev)) if xla else iter(loader)
    scale_t = torch.zeros((), device=dev)
    ema_d = torch.zeros((), device=dev)
    zeros_t = torch.zeros(cfg['bs'], dtype=torch.long, device=dev)
    acc = torch.zeros(5, device=dev); n_acc = 0
    loss_scale, good_steps, n_skip = 2.0 ** 15, 0, 0
    t0 = time.time(); t_last = t0; hist = []; snaps = []
    step = start
    for step in range(start, cfg['steps']):
        b = next(it)
        if not xla:
            b = {k: v.to(dev) for k, v in b.items()}
        scale_t.copy_(torch.tensor(lr_scale(step, cfg), dtype=torch.float32))
        ema_d.copy_(torch.tensor(min(cfg['ema'], (1 + step) / (10 + step)), dtype=torch.float32))
        kw = dict(instr=b['instr']) if 'instr' in b else {}
        with torch.autocast('cuda', dtype=torch.float16, enabled=cuda):
            z, el = model.forward_spec(b['spec'], b['ad'], b['ce'], b['ce_known'], b['merged'], b['mode'], **kw)
        z = z.float(); el = el.float()
        cand = b['cand']
        FPc = unpack_bits(PFP[cand], nb).float()                                   # (B, K+1, nbits)
        lb = F.binary_cross_entropy_with_logits(z, FPc[:, 0])
        raw = torch.bmm(FPc, z.unsqueeze(-1)).squeeze(-1)
        sc = (raw - raw.mean(1, keepdim=True)) / math.sqrt(nb)
        lc = F.cross_entropy(sc, zeros_t)
        le = F.mse_loss(el, ELEM[cand[:, 0]])
        loss = lb + cfg['lam'] * lc + cfg['mu'] * le
        for p in params:
            p.grad = None
        (loss * loss_scale if cuda else loss).backward()           # fp16: dynamic loss scaling (custom optimiser)
        grads = [p.grad for p in params if p.grad is not None]
        if xla and world > 1:
            xm.all_reduce(xm.REDUCE_SUM, grads, scale=1.0 / world)
        if cuda:
            flat = torch.cat([g.reshape(-1) for g in grads])
            if world > 1:
                dist.all_reduce(flat)
            flat.div_(world * loss_scale)
            o = 0
            for g in grads:
                g.copy_(flat[o:o + g.numel()].view_as(g)); o += g.numel()
            del flat
            if not bool(torch.isfinite(torch.stack([g.abs().max() for g in grads])).all()):   # same on every rank
                loss_scale = max(loss_scale / 2.0, 1.0); n_skip += 1
                for p in params:
                    p.grad = None
                continue
            good_steps += 1
            if good_steps % 2000 == 0:
                loss_scale = min(loss_scale * 2.0, 2.0 ** 24)
        gn = torch.nn.utils.clip_grad_norm_(params, 1.0)
        ok = torch.isfinite(gn)
        with torch.no_grad():
            for g in grads:
                g.copy_(torch.where(ok, g, torch.zeros_like(g)))
        opt.step(scale_t)
        with torch.no_grad():
            for pe, pm in zip(ema_p, mod_p):
                pe.mul_(ema_d).add_(pm.detach() * (1.0 - ema_d))
            acc += torch.stack([lb.detach(), lc.detach(), le.detach(), (sc.argmax(1) == 0).float().mean(),
                                gn.detach().float()])
        n_acc += 1
        if mark_step:
            mark_step()
        if (step + 1) % cfg['log_every'] == 0 or step + 1 == cfg['steps']:
            v = (acc / max(n_acc, 1)).cpu().tolist(); now = time.time()
            rate = n_acc * cfg['bs'] * world / max(now - t_last, 1e-6)
            if rank == 0:
                log(f"step {step + 1} bce {v[0]:.4f} ctr {v[1]:.4f} top1 {v[3]:.3f} el {v[2]:.3f} gn {v[4]:.2f} "
                    f"scale {lr_scale(step, cfg):.3f} {now - t0:.0f}s {rate:.0f} spec/s (global)")
            hist.append(dict(step=step + 1, bce=v[0], ctr=v[1], el=v[2], top1=v[3], gn=v[4], spec_s=rate, secs=now - t0))
            acc.zero_(); n_acc = 0; t_last = now
        stop = False
        if cfg['max_minutes'] and (step + 1) % cfg['log_every'] == 0:   # agreed by every process (no all-reduce deadlock)
            stop = int((time.time() - t0) / 60 > cfg['max_minutes'])
            if xla and world > 1:
                stop = xm.mesh_reduce(f'stop{step + 1}', stop, max)
            if cuda and world > 1:
                st_t = torch.tensor([stop], device=dev); dist.all_reduce(st_t, op=dist.ReduceOp.MAX); stop = int(st_t.item())
            stop = bool(stop)
        snap = cfg['eval_every'] and (step + 1) % cfg['eval_every'] == 0 and step + 1 < cfg['steps']
        if snap or (cfg['save_every'] and (step + 1) % cfg['save_every'] == 0) or stop:
            p = save_all(cfg, model, ema, opt, step + 1, rank, xla, dm, last, snapshot=snap)
            if snap:
                snaps.append((step + 1, p))
        if stop:
            if rank == 0:
                log(f"max_minutes reached at step {step + 1}")
            break
    steps_done = step + 1
    final_path = save_all(cfg, model, ema, opt, steps_done, rank, xla, dm, last, final=True)
    train_secs = time.time() - t0
    if xla:
        xm.rendezvous('done')            # every process has finished training; only rank 0 evaluates
    if cuda and world > 1:
        dist.barrier()
    if cuda and rank == 0 and n_skip:
        log(f'[dfp] fp16 loss scaling skipped {n_skip} steps; final scale {loss_scale:.0f}')
    if rank != 0:
        if xla:      # torch_xla.launch runs the ranks in a process pool: os._exit breaks the pool, which kills rank 0 mid-evaluation (r1i, 20 Oct)
            return
        os._exit(0)
    results, best = {}, None
    if cfg['eval_final']:
        evm = ema if cfg['eval_ema'] else model
        for st, p in snaps + [(steps_done, final_path)]:
            if p != final_path:
                evm.load_state_dict(torch.load(p, map_location='cpu', weights_only=False)['model'])
            else:
                evm.load_state_dict(torch.load(final_path, map_location='cpu', weights_only=False)['model'])
            res, summ = run_eval(evm, dm, v2, D, cfg, dev, f"{cfg['name']}@{st}", mark_step)
            o = summ['ours']
            npd = res[(res.qset == 'np') & (res.npsplit == 'dev') & (res.level == 'single')].rr   # D-2026-10-19-03: np-dev, not np(all)
            score = 0.5 * (float(npd.mean()) if len(npd) else o.get('np_single', 0)) + 0.5 * o.get('nplib_single', 0)
            results[st] = dict(score=round(score, 4), **o)
            log('EVAL', st, json.dumps(results[st]))
            if best is None or score > results[best[0]]['score']:
                best = (st, p, res)
        st, p, res = best
        res.to_parquet(os.path.join(cfg['out_dir'], f"{cfg['name']}_eval.parquet"), index=False)
        bp = os.path.join(cfg['out_dir'], f"{cfg['name']}_best.pt")
        if p != bp:
            import shutil
            shutil.copyfile(p, bp)
        for s2, p2 in snaps:
            if os.path.exists(p2):
                os.remove(p2)
        log(f'[dfp] best step {st} -> {bp}')
        if cfg.get('baselines'):
            evm.load_state_dict(torch.load(bp, map_location='cpu', weights_only=False)['model'])
            _, out = run_eval(evm, dm, v2, D, cfg, dev, f"{cfg['name']}@best", mark_step, baselines=True)
            results['baselines_at_best'] = out
            log('EVAL baselines', json.dumps(out))
    json.dump(dict(cfg=cfg, steps_done=steps_done, train_secs=train_secs, secs=time.time() - t0, evals=results,
                   best_step=best[0] if best else None, hist=hist, load_report=rep),
              open(os.path.join(cfg['out_dir'], f"{cfg['name']}_summary.json"), 'w'), indent=1, default=str)
    log('[dfp] ALL_DONE')
    if xla:
        return
    os._exit(0)


def save_all(cfg, model, ema, opt, step, rank, xla, dm, last, final=False, snapshot=False):
    """EMA weights in the dreams_model.save_dreams_fp format (+ arch / fourier tags). final -> <name>.pt;
    snapshot -> <name>_s<step>.pt (evaluated after training); otherwise <name>_step.pt plus the resume file."""
    import torch
    suffix = '' if final else (f'_s{step}' if snapshot else '_step')
    out = os.path.join(cfg['out_dir'], f"{cfg['name']}{suffix}.pt")
    sd_e = {k: v.detach().cpu() for k, v in ema.state_dict().items()}
    sd_m = None if (final or snapshot) else {k: v.detach().cpu() for k, v in model.state_dict().items()}
    if rank == 0:
        from dataclasses import asdict
        arch = 'dreams_fp_instr' if cfg['cond_instr'] else 'dreams_fp'
        torch.save(dict(arch=arch, model=sd_e, step=step, nbits=ema.nbits, fcfg=asdict(ema.fcfg),
                        bcfg=asdict(ema.backbone.cfg), args=cfg, fourier='exact_phase'), out)
        if sd_m is not None:
            torch.save(dict(model=sd_m, ema=sd_e, opt=opt.state_dict(), step=step), last)
        log(f'[dfp] saved {out} (step {step})')
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); a = ap.parse_args()
    cfg = dict(DEFAULTS); cfg.update(json.load(open(a.cfg)))
    log('[dfp] cfg', json.dumps(cfg))
    if cfg['device'] == 'xla':
        import torch_xla
        # Kaggle's TPU VM pre-sets single-process values (e.g. TPU_PROCESS_ADDRESSES=local); torch_xla only fills these
        # per-process variables when unset, so 8 spawned processes inherited 1 address (r1, 20 Oct: "Expected 8 worker
        # addresses, got 1"). Clear them; if the multiprocess launch still fails, train in one process on one chip.
        for k in ('TPU_PROCESS_ADDRESSES', 'TPU_PROCESS_PORT', 'TPU_VISIBLE_CHIPS', 'TPU_CHIPS_PER_PROCESS_BOUNDS',
                  'TPU_PROCESS_BOUNDS'):
            if k in os.environ:
                log(f'[dfp] unset inherited {k}={os.environ.pop(k)}')
        try:
            torch_xla.launch(worker, args=(cfg,), debug_single_process=cfg['nprocs'] == 1)
        except Exception as e:
            if cfg['nprocs'] == 1 or os.path.exists(os.path.join(cfg['out_dir'], f"{cfg['name']}.pt")):
                raise       # training finished (final checkpoint saved): never retrain over its checkpoints
            log('[dfp] multiprocess TPU launch failed -> single process, one chip:', repr(e)[:400])
            torch_xla.launch(worker, args=(dict(cfg, nprocs=1),), debug_single_process=True)
    elif cfg['device'] == 'cuda':
        import torch
        n = cfg['nprocs'] or torch.cuda.device_count()
        cfg['_world'] = n
        if n > 1:
            torch.multiprocessing.spawn(worker, args=(cfg,), nprocs=n, join=True)
        else:
            worker(0, cfg)
    else:
        worker(0, cfg)


if __name__ == '__main__':
    main()
