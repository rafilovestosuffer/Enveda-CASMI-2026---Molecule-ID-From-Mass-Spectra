"""Writes EXP/EXP002/dreamsfp/ms2ds_finetune_rank.py (expA175, D-2026-10-24-28) from ms2ds_finetune.py (expA173): same data,
exclusions, held-out split, tensoriser, evaluation and outputs; the pairwise MSE training step is replaced by a LISTWISE
retrieval step (each anchor ranks 16 candidate structures: 8 of its 64 nearest daylight neighbours + 8 random training
structures within +-200 Da; KL from the Tanimoto-softmax target to the cosine-softmax, plus the MSE term for calibration)."""
from pathlib import Path

src = Path('EXP/EXP002/dreamsfp/ms2ds_finetune.py').read_text(encoding='utf-8')
a = src.index("opt = torch.optim.Adam(enc.parameters(), lr=A.lr)")
b = src.index("# ---- fine-tuned embeddings of the stage-1 spectrum set")
old_loop = src[a:b]
assert 'sample_pairs(A.bs, rt, S_TR)' in old_loop and 'mse_loss(pred' in old_loop
NEW = r'''M_LIST, K_NB_LIST, TAU_S, TAU_T, LAM_MSE = 16, 8, 0.05, 0.05, 1.0
_tro = np.argsort(SMASS[S_TR], kind='stable'); TR_SORTED = S_TR[_tro]; TR_SM = SMASS[TR_SORTED]


def sample_lists(n, r):
    """n anchors; per anchor 8 of its 64 nearest daylight neighbours + 8 random training structures within +-200 Da;
    exact daylight Tanimoto of every (anchor, candidate) pair."""
    an = S_TR[r.integers(len(S_TR), size=n)]
    cd = np.empty((n, M_LIST), np.int64)
    for i, s in enumerate(an):
        p = TR_POS[s]
        nb = NB_I[p, r.choice(K_NB, K_NB_LIST, replace=False)]
        lo = np.searchsorted(TR_SM, SMASS[s] - 200.0, 'left'); hi = np.searchsorted(TR_SM, SMASS[s] + 200.0, 'right')
        w = TR_SORTED[lo + r.integers(0, hi - lo, size=M_LIST - K_NB_LIST)] if hi > lo else S_TR[r.integers(len(S_TR), size=M_LIST - K_NB_LIST)]
        c = np.concatenate([nb, w])
        c[c == s] = nb[0] if nb[0] != s else S_TR[(TR_POS[s] + 1) % len(S_TR)]
        cd[i] = c
    T = tanimoto_pairs(np.repeat(an, M_LIST), cd.reshape(-1)).reshape(n, M_LIST)
    return an, cd, T


opt = torch.optim.Adam(enc.parameters(), lr=A.lr)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / A.warm) * (0.5 * (1 + math.cos(math.pi * min(1.0, s / A.steps)))))
scaler = torch.amp.GradScaler('cuda', enabled=dev.type == 'cuda')
rt = np.random.default_rng(2)
t1 = time.time(); run = 0.0
for step in range(1, A.steps + 1):
    enc.train()
    an, cd, T = sample_lists(A.bs, rt)
    ia = np.array([rand_spec(s, rt) for s in an]); ic = np.array([rand_spec(s, rt) for s in cd.reshape(-1)])
    Xa, Ma = tensorize(ia, rt); Xc, Mc = tensorize(ic, rt)
    with torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=dev.type == 'cuda'):
        ea = enc(Xa, Ma); ec = enc(Xc, Mc)
    ea = torch.nn.functional.normalize(ea.float(), dim=1)
    ec = torch.nn.functional.normalize(ec.float(), dim=1).view(len(an), M_LIST, -1)
    s_ = torch.einsum('bd,bmd->bm', ea, ec)
    Tt = torch.from_numpy(T).to(dev)
    pt = torch.softmax(Tt / TAU_T, dim=1)
    loss = -(pt * torch.log_softmax(s_ / TAU_S, dim=1)).sum(1).mean() + LAM_MSE * torch.nn.functional.mse_loss(s_, Tt)
    opt.zero_grad(set_to_none=True)
    scaler.scale(loss).backward()
    scaler.step(opt); scaler.update(); sched.step()
    run = 0.98 * run + 0.02 * float(loss) if step > 1 else float(loss)
    if step % 500 == 0 or step == 1:
        log(f'step {step}/{A.steps} loss {run:.5f} lr {sched.get_last_lr()[0]:.2e} {(time.time() - t1) / step:.3f}s/step')
    if step % A.eval_every == 0 or step == A.steps:
        hist.append(evaluate(f'step{step}'))
        torch.save(model.state_dict(), f'{OUT}/model_ft.pt')
'''
code = src[:a] + NEW + src[b:]
# defaults and docstring for this run
for x, y in (("ap.add_argument('--steps', type=int, default=30000)", "ap.add_argument('--steps', type=int, default=20000)"),
             ("ap.add_argument('--bs', type=int, default=128)", "ap.add_argument('--bs', type=int, default=64)"),
             ("ap.add_argument('--lr', type=float, default=5e-5)", "ap.add_argument('--lr', type=float, default=1e-4)"),
             ("ap.add_argument('--eval_every', type=int, default=5000)", "ap.add_argument('--eval_every', type=int, default=4000)")):
    assert code.count(x) == 1, x
    code = code.replace(x, y)
head = ('"""expA175 (D-2026-10-24-28): MS2DeepScore fine-tune with a LISTWISE retrieval objective. Everything as expA173 '
        '(ms2ds_finetune.py: data, NP-example exclusion, 3 % held-out structures, tensoriser, evaluation, outputs) except the training '
        'step: 64 anchors x 16 candidates (8 of 64 nearest daylight neighbours + 8 random training structures within +-200 Da), loss = '
        'cross-entropy from softmax(Tanimoto / 0.05) to softmax(cosine / 0.05) + MSE(cosine, Tanimoto); lr 1e-4, 20,000 steps.\n'
        'expA173 (pairwise MSE) plateaued at retrieval best-of-6 0.384 (pretrained 0.367).\n"""\n')
code = head + code
Path('EXP/EXP002/dreamsfp/ms2ds_finetune_rank.py').write_text(code, encoding='utf-8')
compile(code, 'ms2ds_finetune_rank.py', 'exec')
print('written', len(code))
