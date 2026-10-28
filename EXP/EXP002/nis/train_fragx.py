"""expA184 FRAGX trainer + dev gates (D-2026-10-28-05; plan reports/NEURAL_ISOMER_PLAN_2026-10-28.md sec. 3.3, 7).

What: listwise softmax cross-entropy over truth + 24 decoys (decoys resampled every epoch by build_nis.sample_decoys,
seed (seed, epoch); every sampled decoy is logged per epoch in decoys_eNN.npy), learned temperature clamped to [0.05, 1],
AdamW lr 3e-4, cosine schedule, fp16 autocast on CUDA, gradient clip 1.0, 2 spectra per molecule per step (logits
averaged). No focal loss, reweighting, EMA, inference-time correction or auxiliary loss. Early stop on dev top-1
(patience); hard wall-clock cap (= GPU-h of the session): training stops when the cap minus a measured reserve is reached
and the best dev reading so far is kept (if no epoch finished, the current weights are read once at the cap). The
reserve is 2 x the time of one full dev pass (timed on 20 batches before training, raised after each real dev read)
+ 2 min, which covers a cap read plus finish()'s dev pass. The clock starts at kernel start (env NIS_T0, set by the
kernel BOOT; else at import), so BOOT copy / wheel install / S0 load count against the cap; on resume the saved hours
plus --ckpt-min (upper bound of the work lost after the last checkpoint) are carried over.
Checkpoint every --ckpt-min minutes; --resume-dir continues an interrupted run (same epoch, same batch order).
s2 refuses to start unless --pilot holds the S1 verdict (stage s1, seed 0, PASS, sha256 equal to its manifest, same S0).
Dev top-1 = expected top-1 with random tie breaking on the fixed S0 dev lists (truth + <= 24 decoys, seed 184), the same
rule for the model and for the dev MFL baseline (frag_v7c default on the same packed spectra, from S0).
Gates (read on dev only, before any H / N read):
  s1: KILL if dev top-1 < dev MFL top-1 + 0.02.
  s2: seed 0 KILL if dev top-1 < dev MFL top-1 + 0.06. Every seed: memorization shift = mean within-list z (over the
      list's decoys; truth excluded) of decoys seen in training as positives, resp. seen only as decoys, minus that of
      never-seen decoys; a class joins FREEZE if |shift| > 0.15 SD or it has < 500 dev instances (freeze.json).
      Provenance shift = among never-seen decoys, mean z of train identities minus mean z of non-train pool
      structures; KILL if |shift| > 0.20 SD, and KILL (STOP) if it is undefined (no never-seen decoy of one side).
Outputs in --out: model.pt (best dev), metrics.json, verdict.json, freeze.json, seen_pos.parquet, seen_dec.parquet,
decoys_eNN.npy, manifest_sha256.json (sha256 of all of these + S0 s0_counts.json).
    python EXP/EXP002/nis/train_fragx.py --s0 DIR --out DIR --stage s1|s2|smoke --seed 0 [--epochs 12] [--max-hours 3]
        [--pilot S1_OUT_DIR (required for s2)]
CPU data parallel (D-2026-10-29-03, no GPU free on 29 Oct): under torchrun (WORLD_SIZE > 1, gloo) every global batch of
--batch is split across the ranks (the last partial batch of an epoch is dropped so every rank gets the same count), the
summed gradients are averaged, i.e. the same global-batch mean loss; dev scoring is sharded and gathered; only rank 0
logs and writes. Single-process runs are unchanged.
    torchrun --nproc_per_node 16 EXP/EXP002/nis/train_fragx.py ...      (NIS_THREADS = torch threads per rank)
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[3]


def _load(name, rel):
    m = sys.modules.get(name)
    if m is not None and Path(getattr(m, '__file__', '') or '.').resolve() == (ROOT / rel).resolve():
        return m
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s)
    sys.modules[name] = m; s.loader.exec_module(m)
    return m


BN = _load('build_nis', 'EXP/EXP002/nis/build_nis.py')
MF = _load('model_fragx', 'EXP/EXP002/nis/model_fragx.py')
GATE_S1, GATE_S2 = 0.02, 0.06
FREEZE_SD, FREEZE_MIN_N, PROV_SD = 0.15, 500, 0.20
T0 = time.time()
T_SESSION = float(os.environ.get('NIS_T0', T0))     # kernel start (BOOT) when run from a kernel
W = int(os.environ.get('WORLD_SIZE', 1)); R = int(os.environ.get('RANK', 0))   # torchrun ranks (CPU data parallel)
DIST = W > 1


def log(*a):
    if R == 0:
        print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


def allreduce_mean(t):
    if DIST:
        torch.distributed.all_reduce(t); t /= W
    return t


def allreduce_grads(model):
    """Average the gradients over the ranks (one flat buffer; parameters without a gradient count as zero)."""
    ps = list(model.parameters())
    flat = allreduce_mean(torch.cat([(p.grad if p.grad is not None else torch.zeros_like(p)).reshape(-1) for p in ps]))
    o = 0
    for p in ps:
        n = p.numel(); p.grad = flat[o:o + n].view_as(p).clone(); o += n


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def check_pilot(d, s0dir):
    """The S1 kill (D-2026-10-28-05): S2 / S3 run only after a PASSed S1 pilot (stage s1, seed 0) whose verdict.json
    matches its manifest_sha256.json and was trained on the same S0 (s0_counts.json sha256). Returns the verdict."""
    if not d:
        raise SystemExit('REFUSED: no S1 pilot output given (--pilot); the line is dead without a PASSed S1')
    d = Path(d)
    for f in ('verdict.json', 'manifest_sha256.json'):
        if not (d / f).exists():
            raise SystemExit(f'REFUSED: S1 pilot {d / f} missing')
    man = json.loads((d / 'manifest_sha256.json').read_text())
    if man.get('verdict.json') != sha256(d / 'verdict.json'):
        raise SystemExit(f'REFUSED: sha256 of {d / "verdict.json"} differs from the pilot manifest')
    if man.get('s0_counts.json') != sha256(Path(s0dir) / 's0_counts.json'):
        raise SystemExit('REFUSED: the S1 pilot was trained on another S0 (s0_counts.json sha256 differs)')
    V = json.loads((d / 'verdict.json').read_text())
    if V.get('stage') != 's1' or V.get('seed') != 0 or V.get('verdict') != 'PASS':
        raise SystemExit(f'REFUSED: S1 pilot is not a PASS (stage {V.get("stage")} seed {V.get("seed")} '
                         f'{V.get("verdict")} {V.get("kills")}): the line is dead at S1')
    return V


def dev_pass_hours(model, s0, items, dev, nb=20, bs=16):
    """Measured hours of one full dev scoring pass: 2 untimed warm-up batches, nb timed batches, extrapolated."""
    nb, k0 = nb * W, 2 * bs * W                        # under torchrun every rank scores its share of the probe
    score_all(model, s0, items[:k0], dev, bs)
    k = min(len(items), nb * bs); t = time.time(); score_all(model, s0, items[:k], dev, bs)
    return (time.time() - t) / 3600 * len(items) / max(k, 1)


class S0:
    def __init__(self, d):
        d = Path(d)
        self.dir = d
        self.st = BN.load_arrays(d, 'store_'); self.sp = BN.load_arrays(d, 'spec_')
        self.qoff = np.load(d / 'spec_q_off.npy')
        self.dec = BN.load_arrays(d, 'dec_')
        self.man = pd.read_parquet(d / 'manifest.parquet'); self.structs = pd.read_parquet(d / 'structs.parquet')
        self.dev_qid = np.load(d / 'dev_qid.npy'); self.dev_list = np.load(d / 'dev_list.npy'); self.dev_mfl = np.load(d / 'dev_mfl.npy')
        self.train_qid = self.man[self.man.keep & (self.man.split == 'train')].qid.values.astype(np.int64)
        self.sidx = self.man.sidx.values.astype(np.int64)

    def decoys(self, qids, seed, epoch):
        rng = np.random.default_rng([seed, epoch]); D = self.dec
        out = np.full((len(qids), BN.N_DEC), -1, np.int32)
        for i, q in enumerate(qids):
            d = BN.sample_decoys(rng, D['near_t'][q], D['near_n'][q], D['pt'][D['pt_off'][q]:D['pt_off'][q + 1]],
                                 D['pn'][D['pn_off'][q]:D['pn_off'][q + 1]])
            out[i, :len(d)] = d
        return out


class Items(torch.utils.data.Dataset):
    def __init__(self, s0, qids, dec, seed, epoch, n_spec):
        self.s0, self.qids, self.dec, self.seed, self.epoch, self.n_spec = s0, qids, dec, seed, epoch, n_spec

    def __len__(self):
        return len(self.qids)

    def __getitem__(self, i):
        q = int(self.qids[i]); a, b = self.s0.qoff[q], self.s0.qoff[q + 1]
        rng = np.random.default_rng([self.seed, self.epoch, q])
        sp = np.sort(rng.choice(np.arange(a, b), min(self.n_spec, b - a), replace=False))
        return sp, np.concatenate([[self.s0.sidx[q]], self.dec[i]])


class Collate:
    def __init__(self, s0):
        self.s0 = s0

    def __call__(self, items):
        return MF.make_batch(self.s0.st, self.s0.sp, items, BN.N_DEC + 1)


def listwise_loss(scores, tau):
    fin = torch.isfinite(scores)                # padded slots are -inf: keep them out of the division, else
    lg = (torch.where(fin, scores, torch.zeros_like(scores)) / tau).masked_fill(~fin, float('-inf'))  # d/dtau = 0*inf = NaN
    return torch.nn.functional.cross_entropy(lg, torch.zeros(len(lg), dtype=torch.long, device=lg.device))


@torch.no_grad()
def score_lists(model, s0, items, dev, bs=16):
    model.eval(); out = []
    for i in range(0, len(items), bs):
        b = MF.make_batch(s0.st, s0.sp, items[i:i + bs], items[0][1].shape[0])
        with torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=dev.type == 'cuda'):
            out.append(model(MF.to_device(b, dev)).float().cpu().numpy())
    model.train()
    return np.concatenate(out) if out else np.zeros((0, 0))


def score_all(model, s0, items, dev, bs=16):
    """score_lists over all items; under torchrun each rank scores items[R::W] and the rows are gathered in order."""
    if not DIST:
        return score_lists(model, s0, items, dev, bs)
    parts = [None] * W
    torch.distributed.all_gather_object(parts, score_lists(model, s0, items[R::W], dev, bs))
    S = np.zeros((len(items), items[0][1].shape[0]), np.float32)
    for r, p in enumerate(parts):
        if len(p):
            S[r::W] = p
    return S


def dev_items(s0):
    return [(np.arange(s0.qoff[q], s0.qoff[q + 1]), s0.dev_list[i]) for i, q in enumerate(s0.dev_qid)]


def top1(S, L):
    n = (L >= 0).sum(1)
    return float(np.mean([BN.top1_expected(S[i, :n[i]]) for i in range(len(S))])) if len(S) else float('nan')


def shift_tests(S, L, seen_pos, seen_dec, prov):
    """Memorization and provenance shifts on the dev lists (within-list z over each list's decoys)."""
    z_all, cls_all, prov_all = [], [], []
    for s, l in zip(S, L):
        k = l >= 0; k[0] = False
        v = s[k]; idx = l[k]
        if len(v) < 2 or not np.isfinite(v).all() or v.std() == 0:
            continue
        z_all.append((v - v.mean()) / v.std())
        cls_all.append(np.where(np.isin(idx, seen_pos), 1, np.where(np.isin(idx, seen_dec), 2, 0)))
        prov_all.append(prov[idx])
    z, c, p = np.concatenate(z_all), np.concatenate(cls_all), np.concatenate(prov_all)
    never = z[c == 0]
    res = dict(n_never=int(len(never)))
    for name, code in (('seen_pos', 1), ('seen_dec', 2)):
        v = z[c == code]
        sh = float(v.mean() - never.mean()) if len(v) and len(never) else float('nan')
        res[name] = dict(n=int(len(v)), shift=round(sh, 4) if np.isfinite(sh) else None,
                         frozen=bool(len(v) < FREEZE_MIN_N or not np.isfinite(sh) or abs(sh) > FREEZE_SD))
    a, b = z[(c == 0) & (p == 1)], z[(c == 0) & (p == 2)]
    ps = float(a.mean() - b.mean()) if len(a) and len(b) else float('nan')
    res['provenance'] = dict(n_train_identity=int(len(a)), n_nontrain=int(len(b)), shift=round(ps, 4) if np.isfinite(ps) else None,
                             kill=bool(np.isfinite(ps) and abs(ps) > PROV_SD), defined=bool(np.isfinite(ps)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s0', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--stage', choices=['s1', 's2', 'smoke'], required=True); ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--epochs', type=int, default=12); ap.add_argument('--patience', type=int, default=2)
    ap.add_argument('--max-hours', type=float, default=3.0); ap.add_argument('--batch', type=int, default=32)
    ap.add_argument('--n-spec', type=int, default=2); ap.add_argument('--lr', type=float, default=3e-4)
    ap.add_argument('--workers', type=int, default=3); ap.add_argument('--ckpt-min', type=float, default=20.0)
    ap.add_argument('--resume-dir', default=''); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--steps', type=int, default=0, help='smoke: number of steps')
    ap.add_argument('--pilot', default='', help='s2: the S1 pilot output folder (its verdict must PASS)')
    a = ap.parse_args()
    pilot = check_pilot(a.pilot, a.s0) if a.stage == 's2' else None     # before any GPU work
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if DIST:
        assert a.stage != 'smoke' and a.batch % W == 0, (a.stage, a.batch, W)
        torch.distributed.init_process_group('gloo'); torch.set_num_threads(int(os.environ.get('NIS_THREADS', 1)))
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    dev = torch.device('cuda' if torch.cuda.is_available() and a.stage != 'smoke' else 'cpu')
    s0 = S0(a.s0)
    qids = s0.train_qid if not a.limit else s0.train_qid[:a.limit]
    model = MF.FragX().to(dev)
    if DIST:                                            # same init on every rank (same seed), then rank-specific dropout
        for p in model.parameters():
            torch.distributed.broadcast(p.data, 0)
        torch.manual_seed(a.seed * 1000 + R + 1)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr)
    spe = len(qids) // a.batch if DIST else math.ceil(len(qids) / a.batch)
    total = a.steps if a.stage == 'smoke' else a.epochs * spe
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda t: 0.5 * (1 + math.cos(math.pi * min(t, total) / total)))
    scaler = torch.amp.GradScaler('cuda', enabled=dev.type == 'cuda')
    log(f'stage {a.stage} seed {a.seed} device {dev} params {MF.n_params(model)} train queries {len(qids)} '
        f'dev lists {len(s0.dev_qid)} steps/epoch {spe}')
    collate = Collate(s0)
    MF.assert_inputs(MF.make_batch(s0.st, s0.sp, dev_items(s0)[:2], BN.N_DEC + 1))   # leak check 6 + numba warm-up before forking
    if a.stage == 'smoke':
        return smoke(a, s0, qids, model, opt, sched, collate, dev, out)
    st = dict(epoch=0, step=0, best=-1.0, best_epoch=-1, bad=0, hist=[], hours=0.0, train_secs=0.0, n_timed=0)
    ck = out / 'ckpt.pt'
    src = Path(a.resume_dir) / 'ckpt.pt' if a.resume_dir else ck
    resumed = src.exists()
    if resumed:
        c = torch.load(src, map_location=dev, weights_only=False)
        model.load_state_dict(c['model']); opt.load_state_dict(c['opt']); sched.load_state_dict(c['sched'])
        scaler.load_state_dict(c['scaler']); st = c['state']
        if (Path(a.resume_dir) / 'best.pt').exists() and not (out / 'best.pt').exists():
            torch.save(torch.load(Path(a.resume_dir) / 'best.pt', map_location='cpu', weights_only=False), out / 'best.pt')
        for f in Path(a.resume_dir or out).glob('decoys_e*.npy'):
            if not (out / f.name).exists():
                np.save(out / f.name, np.load(f))
        st.setdefault('train_secs', 0.0); st.setdefault('n_timed', 0)
        log('resumed', {k: st[k] for k in ('epoch', 'step', 'best', 'hours')})
    # session clock from kernel start; a resumed run also carries --ckpt-min, the most work lost after the last checkpoint
    hours0 = st['hours'] + (a.ckpt_min / 60 if resumed else 0.0)
    hrs = lambda: hours0 + (time.time() - T_SESSION) / 3600
    items_dev = dev_items(s0)
    t_dev = dev_pass_hours(model, s0, items_dev, dev)
    eval_reserve = 2 * t_dev + 2 / 60          # cap read + finish() dev pass + 2 min of writes; raised after each real read
    log(f'dev pass ~{t_dev * 60:.1f} min (20-batch probe); reserve {eval_reserve * 60:.1f} min; clock {hrs():.3f} h')

    def save_ckpt():
        st['hours'] = hrs()
        if R:
            return
        torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), scaler=scaler.state_dict(),
                        state=st), str(ck) + '.tmp')
        Path(str(ck) + '.tmp').replace(ck)

    def evaluate(tag):
        t = time.time(); S = score_all(model, s0, items_dev, dev); v = top1(S, s0.dev_list)
        nonlocal eval_reserve
        eval_reserve = max(eval_reserve, 2 * (time.time() - t) / 3600 + 2 / 60)
        st['hist'].append(dict(tag=tag, dev_top1=round(v, 4), hours=round(hrs(), 3), step=st['step']))
        if v > st['best']:
            st['best'], st['best_epoch'], st['bad'] = v, tag, 0
            if R == 0:
                torch.save(dict(state_dict=model.state_dict(), tag=tag), out / 'best.pt')
            if DIST:
                torch.distributed.barrier()
        else:
            st['bad'] += 1
        log('dev', tag, round(v, 4), 'best', round(st['best'], 4), f'{hrs():.2f} h')
        save_ckpt()

    capped = False; last_ck = time.time()
    while st['epoch'] < a.epochs and not capped:
        e = st['epoch']
        dp = out / f'decoys_e{e:02d}.npy'
        dec = np.load(dp) if dp.exists() else s0.decoys(qids, a.seed, e)
        if R == 0:
            np.save(dp, dec)
        order = np.random.default_rng([a.seed, e, 7]).permutation(len(qids))
        batches = [order[i:i + a.batch] for i in range(0, len(order), a.batch)]
        if DIST:                                        # full batches only; this rank's share of each
            batches = [bt[R::W] for bt in batches if len(bt) == a.batch]
        batches = batches[st['step']:]
        dl = torch.utils.data.DataLoader(Items(s0, qids, dec, a.seed, e, a.n_spec), batch_sampler=batches,
                                         collate_fn=collate, num_workers=a.workers, pin_memory=dev.type == 'cuda',
                                         prefetch_factor=4 if a.workers else None, persistent_workers=False)
        model.train(); run = []; t_step = time.time()
        for b in dl:
            MF.assert_inputs(b) if st['step'] == 0 else None
            with torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=dev.type == 'cuda'):
                S = model(MF.to_device(b, dev))
            loss = listwise_loss(S.float(), model.tau())
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward(); scaler.unscale_(opt)
            if DIST:
                allreduce_grads(model)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt); scaler.update(); sched.step()
            # global mean loss, checkpoint-due and cap flags agreed by all ranks (each rank's clock differs slightly)
            sync = allreduce_mean(torch.tensor([loss.item(), float(time.time() - last_ck > a.ckpt_min * 60),
                                                float(hrs() > a.max_hours - eval_reserve)], dtype=torch.float64))
            st['step'] += 1; run.append(float(sync[0]))
            st['train_secs'] += time.time() - t_step; st['n_timed'] += 1; t_step = time.time()   # wall s/step incl. loading
            if not np.isfinite(run[-1]):
                raise SystemExit('non-finite loss: STOP')
            if st['step'] % 200 == 0:
                log(f'epoch {e} step {st["step"]}/{spe} loss {np.mean(run[-200:]):.4f} tau {float(model.tau()):.3f} {hrs():.2f} h')
            if sync[1] > 0:
                save_ckpt(); last_ck = time.time()
            if sync[2] > 0:
                capped = True; break
        if capped:
            log('GPU-hour cap reached in epoch', e)
            if st['best_epoch'] == -1:
                evaluate(f'cap_e{e}')
            break
        st['epoch'] += 1; st['step'] = 0
        evaluate(f'e{e}')
        if st['bad'] >= a.patience:
            log('early stop'); break
    finish(a, s0, model, st, out, dev, capped, hrs, dict(steps_per_epoch=spe, steps_planned=total, pilot=pilot))


def finish(a, s0, model, st, out, dev, capped, hrs, info):
    model.load_state_dict(torch.load(out / 'best.pt', map_location=dev, weights_only=False)['state_dict'])
    S = score_all(model, s0, dev_items(s0), dev)
    if R:                                               # rank 0 writes every output
        return
    t_model, t_mfl = top1(S, s0.dev_list), top1(s0.dev_mfl, s0.dev_list)
    train_pos = s0.sidx[s0.train_qid]
    sampled = np.unique(np.concatenate([np.load(p).ravel() for p in sorted(out.glob('decoys_e*.npy'))]))
    sampled = sampled[sampled >= 0]
    seen_dec = np.setdiff1d(sampled, train_pos)
    prov = s0.structs.prov.values
    sh = shift_tests(S, s0.dev_list, train_pos, seen_dec, prov)
    gate = GATE_S1 if a.stage == 's1' else GATE_S2
    kills = []
    if (a.stage == 's1' or a.seed == 0) and not t_model >= t_mfl + gate:
        kills.append(f'dev top-1 {t_model:.4f} < MFL {t_mfl:.4f} + {gate}')
    pv = sh['provenance']
    if a.stage == 's2' and pv['kill']:
        kills.append(f'provenance shift {pv["shift"]} > {PROV_SD} SD')
    if a.stage == 's2' and not pv['defined']:   # S2(iii) cannot be read: STOP rather than pass it unread
        kills.append(f'provenance shift undefined (never-seen train identity {pv["n_train_identity"]}, non-train {pv["n_nontrain"]})')
    frozen = [k for k in ('seen_pos', 'seen_dec') if sh[k]['frozen']]
    steps_done = st['epoch'] * info['steps_per_epoch'] + st['step']
    V = dict(rule='D-2026-10-28-05', stage=a.stage, seed=a.seed, dev_top1=round(t_model, 4), dev_mfl_top1=round(t_mfl, 4),
             gate=gate, gate_applies=bool(a.stage == 's1' or a.seed == 0), kills=kills, verdict='KILL' if kills else 'PASS',
             capped=capped, best=st['best_epoch'], n_dev=len(s0.dev_qid), world=W,
             provenance=dict(shift=pv['shift'], defined=pv['defined'], n_train_identity=pv['n_train_identity'],
                             n_nontrain=pv['n_nontrain']),
             steps_done=int(steps_done), steps_planned=int(info['steps_planned']), steps_per_epoch=int(info['steps_per_epoch']),
             epochs_done=round(steps_done / info['steps_per_epoch'], 3),
             secs_per_step=round(st['train_secs'] / max(st['n_timed'], 1), 3),
             pilot_verdict=(info['pilot'] or {}).get('verdict'), pilot_gpu_hours=(info['pilot'] or {}).get('gpu_hours'))
    sc = s0.structs
    pd.DataFrame(dict(key=sc.key.values[train_pos], ik14=sc.ik14.values[train_pos])).to_parquet(out / 'seen_pos.parquet')
    pd.DataFrame(dict(key=sc.key.values[seen_dec], ik14=sc.ik14.values[seen_dec])).to_parquet(out / 'seen_dec.parquet')
    if a.stage == 's2':   # freeze.json is written here, by the training kernel, which never reads H or N
        (out / 'freeze.json').write_text(json.dumps(dict(rule='D-2026-10-28-05', seed=a.seed, frozen_classes=frozen, tests=sh,
                                                         written_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), indent=1))
    V['gpu_hours'] = round(hrs(), 3)              # session hours from kernel start, finish()'s dev pass included
    (out / 'verdict.json').write_text(json.dumps(V, indent=1))
    (out / 'metrics.json').write_text(json.dumps(dict(hist=st['hist'], shifts=sh, n_params=MF.n_params(model),
                                                      n_train=len(s0.train_qid), args=vars(a)), indent=1))
    torch.save(dict(state_dict=model.state_dict(), cfg=dict(d=192, heads=6, layers=3, g=128, g_layers=4, x_layers=2),
                    best=st['best_epoch']), out / 'model.pt')
    names = ['model.pt', 'verdict.json', 'metrics.json', 'seen_pos.parquet', 'seen_dec.parquet'] + \
            (['freeze.json'] if a.stage == 's2' else []) + sorted(p.name for p in out.glob('decoys_e*.npy'))
    man = {n: sha256(out / n) for n in names}
    man['s0_counts.json'] = sha256(s0.dir / 's0_counts.json')
    (out / 'manifest_sha256.json').write_text(json.dumps(man, indent=1))
    log('VERDICT', json.dumps(V)); log('shifts', json.dumps(sh))


def smoke(a, s0, qids, model, opt, sched, collate, dev, out):
    """CPU smoke (K2 / local): fixed epoch-0 decoys, cycle over the first --limit queries for --steps steps.
    PASS iff every loss is finite, the mean of the last 5 losses < the mean of the first 5, two builds of the same batch
    are identical, and (when RDKit is present) re-featurizing 20 stored structures reproduces their tokens."""
    dec = s0.decoys(qids, a.seed, 0)
    ds = Items(s0, qids, dec, a.seed, 0, a.n_spec)
    idx = [np.arange(len(qids))[i:i + a.batch] for i in range(0, len(qids), a.batch)]
    b0 = collate([ds[i] for i in idx[0]]); b1 = collate([ds[i] for i in idx[0]])
    MF.assert_inputs(b0)
    same = all(np.array_equal(b0[k], b1[k], equal_nan=b0[k].dtype.kind == 'f') if isinstance(b0[k], np.ndarray) else b0[k] == b1[k]
               for k in b0)
    feat_ok = None
    try:
        import rdkit  # noqa: F401
        sc = s0.structs; ids = np.unique(dec[dec >= 0])[:20]; feat_ok = True
        for g in ids:
            f = MF.FA.fragments(sc.smiles.values[g]); t0, t1 = s0.st['t_off'][g], s0.st['t_off'][g + 1]
            feat_ok &= bool(np.array_equal(f['t_mass'].astype(np.float32), s0.st['t_mass'][t0:t1])
                            and np.array_equal(f['t_cut'], s0.st['t_cut'][t0:t1]))
    except ImportError:
        pass
    losses, t = [], time.time()
    model.train()
    for step in range(a.steps):
        b = collate([ds[i] for i in idx[step % len(idx)]])
        S = model(MF.to_device(b, dev)); loss = listwise_loss(S, model.tau())
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step()
        losses.append(loss.item()); log(f'smoke step {step} loss {losses[-1]:.4f}')
    fin = bool(np.isfinite(losses).all()); falls = bool(np.mean(losses[-5:]) < np.mean(losses[:5]))
    nan_grad = any(p.grad is not None and not torch.isfinite(p.grad).all() for p in model.parameters())
    r = dict(stage='smoke', n_queries=len(qids), steps=a.steps, batch=a.batch, losses=[round(x, 4) for x in losses],
             finite=fin, falls=falls, nan_grad=nan_grad, batch_deterministic=same, tokens_reproduced=feat_ok,
             secs_per_step=round((time.time() - t) / max(a.steps, 1), 2), n_params=MF.n_params(model))
    r['verdict'] = 'PASS' if fin and falls and same and not nan_grad and feat_ok is not False else 'FAIL'
    (out / 'smoke.json').write_text(json.dumps(r, indent=1))
    log('SMOKE', r['verdict'], {k: r[k] for k in ('finite', 'falls', 'batch_deterministic', 'tokens_reproduced', 'secs_per_step')})
    log('first 5 / last 5 loss', np.round(losses[:5], 4).tolist(), np.round(losses[-5:], 4).tolist())


if __name__ == '__main__':
    main()
