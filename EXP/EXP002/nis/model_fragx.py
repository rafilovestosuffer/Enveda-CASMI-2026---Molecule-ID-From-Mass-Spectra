"""expA184 FRAGX model + batch builder (D-2026-10-28-05; plan reports/NEURAL_ISOMER_PLAN_2026-10-28.md sec. 3.1).

What: a same-formula isomer ranker that scores (spectrum, candidate) pairs by aligning peaks with the candidate's
<= 2-cut fragments. Random init, ~3M parameters, plain torch (no torch_geometric, so a scoring kernel needs no pip).
- Spectrum encoder: sanpier encode_spectra peak featurization (44-d: m/z / 1000, sqrt and log intensity,
  (precursor - m/z) / 1000, 10-frequency sin / cos of m/z and of precursor - m/z), top 64 peaks; CLS = learned token +
  adduct embedding + meta MLP (precursor, collision energy, CE-known, polarity). No instrument token. Pre-norm
  transformer, 3 layers, d 192, 6 heads. Fingerprint head / contrastive projection removed.
- Candidate graph: GINE, 4 layers, d 128; atom = element, degree, total H, aromatic, ring, charge; bond = order, ring,
  conjugated (frag_atoms). No Morgan branch.
- Fragment tokens (<= 256): level embedding + heavy-atom fraction + Fourier(mass) + mean GNN state over the fragment's
  atoms + mean GNN state of the cut-bond endpoints that lie inside the fragment (zero for k = 0); learned NULL token.
- Peak -> fragment cross-attention, 2 layers, two channels per layer (summed): fragment ions, delta = min over
  dh in -2..+3 and the adduct's carriers of |mz - (m_f + dh H + carrier)|; neutral losses, delta = min over dh of
  |(precursor - mz) - (m_f + dh H)|, masked for [2M+X] spectra. Logit = q.k / sqrt(d) + B(bin of delta), bins 0-2, 2-5,
  5-10, 10-20 mDa, -inf beyond 20 mDa except for NULL; the matched dh (and carrier) embeddings are added to the value.
  Deltas are computed in float32 outside autocast. Implementation detail: each peak attends to its K_TOP = 8 smallest-
  delta tokens + NULL instead of all 256; this equals full attention whenever <= 8 tokens lie within 20 mDa (all others
  are -inf anyway) and cuts memory ~30x.
- Candidate logit = MLP[importance-pooled peak states (learned softmax weights over peaks), CLS, pooled graph, MFL]
  + w * MFL (MFL = frag_v7c default share of this spectrum's intensity explained, as a residual input).
- Per (molecule, candidate): mean of the logits over the molecule's spectra (2 sampled in training, <= 8 at inference).
Inputs are asserted (leak check 6): no popularity, PubChem counts, E1, instrument, pool membership or source flag.

    batch = make_batch(store, spec, items, n_cand)   items: [(spectrum ids, candidate struct ids (-1 = none)), ...]
    model = FragX(); scores = model(to_device(batch, dev))          # (n_items, n_cand), -inf where no score
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[3]
FA = sys.modules.get('frag_atoms')
if FA is None:
    _s = importlib.util.spec_from_file_location('frag_atoms', ROOT / 'EXP/EXP002/nis/frag_atoms.py')
    FA = importlib.util.module_from_spec(_s); sys.modules['frag_atoms'] = FA; _s.loader.exec_module(FA)
FR = FA.FR

H_MASS = FA.H
DH = np.arange(-2, 4)
K_TOP = 8
BIN_EDGES = (0.002, 0.005, 0.010)
MAX_DELTA = 0.020
BIG = 1e6
# leak check 6: the only inputs the model gets
BATCH_KEYS = {'ax', 'ei', 'ex', 'atom_u', 'n_u', 'tok_u', 'tok_pos', 'tok_mass', 'tok_lvl', 'tok_hf', 'mem_tok',
              'mem_atom', 'end_tok', 'end_atom', 'Tm', 'sp_mz', 'sp_it', 'sp_npk', 'sp_meta', 'sp_add', 'sp_car',
              'sp_nlok', 'p_s', 'p_u', 'p_slot', 'p_mfl', 'n_items', 'n_cand'}
FORBIDDEN = ('pop', 'sid', 'pmid', 'patent', 'pubchem', 'e1', 'instr', 'src', 'prov', 'pool', 'fz', 'ice', 'gl')

# per adduct id (0 = unknown, resolved by polarity): delta carriers (frag_atoms table) and MFL shifts (frag_v7c table)
_NAMES = [None] + FA.ADDUCTS


def _car_table(fn, width):
    t = np.full((len(_NAMES), 2, width), np.nan)
    for i, n in enumerate(_NAMES):
        for j, pol in enumerate((1, -1)):
            c = fn(n, pol)[:width]
            t[i, j, :len(c)] = c
    return t


CAR_DELTA = _car_table(FA.carriers, 2)                      # (n_add, polarity, 2)
_MFL_CAR = _car_table(FR._carriers, 2)
MFL_SHIFTS = (_MFL_CAR[:, :, :, None] + DH[None, None, None, :] * H_MASS).reshape(len(_NAMES), 2, -1)   # (n_add, pol, 12)
NL_OK = np.array([not (n or '').startswith('[2M') for n in _NAMES])
MFL_TOL, MFL_W = FR.DEFAULT_CFG['tol'], (1.0, FR.DEFAULT_CFG['w1'], FR.DEFAULT_CFG['w2'])


# ------------------------------------------------------------------------------------------------ numba helpers ----
def _ranges(off, ids):
    n = 0
    for i in ids:
        n += off[i + 1] - off[i]
    rows = np.empty(n, np.int64); own = np.empty(n, np.int64); k = 0
    for j in range(len(ids)):
        for r in range(off[ids[j]], off[ids[j] + 1]):
            rows[k] = r; own[k] = j; k += 1
    return rows, own


def _token_members(ua_off, ub_off, bab, ut_off, tcut):
    """Atoms of every token (flood fill from its root with its cut bonds removed) and its in-fragment cut endpoints."""
    U = len(ua_off) - 1
    cap = 0
    for u in range(U):
        cap += (ut_off[u + 1] - ut_off[u]) * (ua_off[u + 1] - ua_off[u])
    mt = np.empty(cap, np.int64); ma = np.empty(cap, np.int64); et = np.empty(4 * len(tcut), np.int64)
    ea = np.empty(4 * len(tcut), np.int64); nin = np.zeros(len(tcut), np.int64); k = 0; ke = 0
    for u in range(U):
        n = ua_off[u + 1] - ua_off[u]; b0, b1 = ub_off[u], ub_off[u + 1]
        deg = np.zeros(n + 1, np.int64)
        for b in range(b0, b1):
            deg[bab[b, 0] + 1] += 1; deg[bab[b, 1] + 1] += 1
        for i in range(n):
            deg[i + 1] += deg[i]
        nbr = np.empty(deg[n], np.int64); nbb = np.empty(deg[n], np.int64); fill = deg[:n].copy()
        for b in range(b0, b1):
            x, y = bab[b, 0], bab[b, 1]
            nbr[fill[x]] = y; nbb[fill[x]] = b - b0; fill[x] += 1
            nbr[fill[y]] = x; nbb[fill[y]] = b - b0; fill[y] += 1
        seen = np.zeros(n, np.bool_); stack = np.empty(n, np.int64)
        for t in range(ut_off[u], ut_off[u + 1]):
            c1, c2, r = tcut[t, 0], tcut[t, 1], tcut[t, 2]
            seen[:] = False
            if r < 0:
                seen[:] = True
            else:
                seen[r] = True; stack[0] = r; sp = 1
                while sp > 0:
                    sp -= 1; a = stack[sp]
                    for e in range(deg[a], deg[a + 1]):
                        if nbb[e] == c1 or nbb[e] == c2 or seen[nbr[e]]:
                            continue
                        seen[nbr[e]] = True; stack[sp] = nbr[e]; sp += 1
            for a in range(n):
                if seen[a]:
                    mt[k] = t; ma[k] = ua_off[u] + a; k += 1; nin[t] += 1
            for c in (c1, c2):
                if c >= 0:
                    for a in (bab[b0 + c, 0], bab[b0 + c, 1]):
                        if seen[a]:
                            et[ke] = t; ea[ke] = ua_off[u] + a; ke += 1
    return mt[:k], ma[:k], et[:ke], ea[:ke], nin


def _mfl_pairs(p_s, p_g, mz, it, npk, shifts, f_off, f_mass, f_lvl, tol, w0, w1, w2):
    """frag_v7c._score_spectrum (default cfg, linear intensity) per (spectrum, structure) pair from the stored masses."""
    out = np.zeros(len(p_s), np.float64)
    for p in range(len(p_s)):
        s, g = p_s[p], p_g[p]; n = npk[s]; a0, a1 = f_off[g], f_off[g + 1]
        tot = 0.0
        for i in range(n):
            tot += it[s, i]
        if tot <= 0 or a1 <= a0:
            continue
        acc = 0.0
        for i in range(n):
            best = 0.0
            for j in range(shifts.shape[1]):
                sh = shifts[s, j]
                if sh != sh:
                    continue
                q = mz[s, i] - sh
                lo, hi = a0, a1                                    # first index with f_mass >= q - tol
                while lo < hi:
                    md = (lo + hi) // 2
                    if f_mass[md] < q - tol:
                        lo = md + 1
                    else:
                        hi = md
                e = lo
                while e < a1 and f_mass[e] <= q + tol:
                    lv = f_lvl[e]; wt = w0 if lv == 0 else (w1 if lv == 1 else w2)
                    if wt > best:
                        best = wt
                    e += 1
            acc += it[s, i] * best
        out[p] = acc / tot
    return out


try:
    from numba import njit
    _ranges = njit(nogil=True)(_ranges)
    _token_members = njit(nogil=True)(_token_members)
    _mfl_pairs = njit(nogil=True)(_mfl_pairs)
except Exception:  # pragma: no cover
    pass


# ------------------------------------------------------------------------------------------------ batch ------------
def make_batch(st, sp, items, n_cand):
    """Numpy batch for FragX. st = structure store (build_nis store_*.npy), sp = packed spectra (spec_*.npy);
    items = [(spectrum ids, candidate struct ids)], candidate slot j of item i -> output [i, j]."""
    valid = np.asarray(st['valid'])
    cands = [np.asarray(c, np.int64) for _, c in items]
    allc = np.concatenate(cands) if cands else np.zeros(0, np.int64)
    uniq = np.unique(allc[(allc >= 0)])
    uniq = uniq[valid[uniq] > 0]
    a_rows, a_own = _ranges(np.asarray(st['a_off']), uniq)
    b_rows, b_own = _ranges(np.asarray(st['b_off']), uniq)
    t_rows, t_own = _ranges(np.asarray(st['t_off']), uniq)
    na = np.asarray(st['a_off'])[uniq + 1] - np.asarray(st['a_off'])[uniq]
    nb = np.asarray(st['b_off'])[uniq + 1] - np.asarray(st['b_off'])[uniq]
    nt = np.asarray(st['t_off'])[uniq + 1] - np.asarray(st['t_off'])[uniq]
    ua_off = np.r_[0, np.cumsum(na)]; ub_off = np.r_[0, np.cumsum(nb)]; ut_off = np.r_[0, np.cumsum(nt)]
    bab = np.asarray(st['bond_ab'])[b_rows].astype(np.int64)
    tcut = np.asarray(st['t_cut'])[t_rows].astype(np.int64)
    mt, ma, et, ea, nin = _token_members(ua_off, ub_off, bab, ut_off, tcut)
    ei = (bab + ua_off[b_own][:, None]).T
    tpos = np.arange(len(t_rows)) - ut_off[t_own]
    # spectra
    sids = [np.asarray(s, np.int64) for s, _ in items]
    sall = np.concatenate(sids) if sids else np.zeros(0, np.int64)
    pol = np.asarray(sp['pol'])[sall]; add = np.asarray(sp['add'])[sall].astype(np.int64); pj = (pol < 0).astype(np.int64)
    ce = np.asarray(sp['ce'])[sall].astype(np.float32)
    meta = np.stack([np.asarray(sp['prec'])[sall] / 1000.0, np.clip(ce, 0, 500) / 100.0, np.asarray(sp['cek'])[sall],
                     np.where(pol > 0, 1.0, -1.0)], 1).astype(np.float32)
    mz = np.asarray(sp['mz'])[sall].astype(np.float32); it = np.asarray(sp['it'])[sall].astype(np.float32)
    npk = np.asarray(sp['npk'])[sall].astype(np.int64)
    # pairs (spectrum, candidate) and their MFL
    u_of = {int(g): i for i, g in enumerate(uniq)}
    ps, pu, pg, slot, s0 = [], [], [], [], 0
    for i, (s, c) in enumerate(zip(sids, cands)):
        for j, g in enumerate(c):
            if g in u_of:
                ps.append(np.arange(s0, s0 + len(s))); pu += [u_of[g]] * len(s); pg += [g] * len(s); slot += [i * n_cand + j] * len(s)
        s0 += len(s)
    ps = np.concatenate(ps) if ps else np.zeros(0, np.int64)
    pg = np.asarray(pg, np.int64)
    mfl = _mfl_pairs(ps, pg, mz.astype(np.float64), it.astype(np.float64), npk, MFL_SHIFTS[add, pj],
                     np.asarray(st['f_off']), np.asarray(st['f_mass']), np.asarray(st['f_lvl']), MFL_TOL, *MFL_W)
    return dict(ax=np.asarray(st['atom_x'])[a_rows].astype(np.int64), ei=ei.astype(np.int64),
                ex=np.asarray(st['bond_x'])[b_rows].astype(np.int64), atom_u=a_own, n_u=len(uniq),
                tok_u=t_own, tok_pos=tpos, tok_mass=np.asarray(st['t_mass'])[t_rows].astype(np.float32),
                tok_lvl=np.asarray(st['t_lvl'])[t_rows].astype(np.int64),
                tok_hf=(nin / np.maximum(na[t_own], 1)).astype(np.float32), mem_tok=mt, mem_atom=ma, end_tok=et,
                end_atom=ea, Tm=int(nt.max()) if len(nt) else 1, sp_mz=mz, sp_it=it, sp_npk=npk, sp_meta=meta,
                sp_add=add, sp_car=CAR_DELTA[add, pj].astype(np.float32), sp_nlok=NL_OK[add],
                p_s=ps, p_u=np.asarray(pu, np.int64), p_slot=np.asarray(slot, np.int64), p_mfl=mfl.astype(np.float32),
                n_items=len(items), n_cand=int(n_cand))


def assert_inputs(b):
    assert set(b) == BATCH_KEYS, set(b) ^ BATCH_KEYS
    assert not [k for k in b for f in FORBIDDEN if f in k.split('_')], 'forbidden model input'


def to_device(b, dev):
    return {k: (torch.from_numpy(np.ascontiguousarray(v)).to(dev, non_blocking=True) if isinstance(v, np.ndarray) else v)
            for k, v in b.items()}


# ------------------------------------------------------------------------------------------------ model ------------
def scatter_mean(src, idx, n):
    out = torch.zeros(n, src.shape[-1], dtype=src.dtype, device=src.device).index_add_(0, idx, src)
    cnt = torch.bincount(idx, minlength=n).clamp(min=1).to(src.dtype)
    return out / cnt[:, None]


def fourier(x, nf=10):
    a = x[..., None] * (2.0 ** torch.arange(nf, device=x.device, dtype=x.dtype)) * math.pi
    return torch.cat([a.sin(), a.cos()], -1)


class GINE(nn.Module):
    def __init__(self, d=128, layers=4):
        super().__init__()
        self.atom = nn.ModuleList([nn.Embedding(n, d) for n in FA.ATOM_CARD])
        self.bond = nn.ModuleList([nn.ModuleList([nn.Embedding(n, d) for n in FA.BOND_CARD]) for _ in range(layers)])
        self.mlp = nn.ModuleList([nn.Sequential(nn.Linear(d, 2 * d), nn.GELU(), nn.Linear(2 * d, d)) for _ in range(layers)])
        self.norm = nn.ModuleList([nn.LayerNorm(d) for _ in range(layers)])
        self.eps = nn.Parameter(torch.zeros(layers))

    def forward(self, ax, ei, ex):
        h = sum(e(ax[:, i]) for i, e in enumerate(self.atom))
        src = torch.cat([ei[0], ei[1]]); dst = torch.cat([ei[1], ei[0]]); exx = torch.cat([ex, ex])
        for l, (mlp, nrm) in enumerate(zip(self.mlp, self.norm)):
            e = sum(b(exx[:, i]) for i, b in enumerate(self.bond[l]))
            msg = F.relu(h[src] + e)
            agg = torch.zeros_like(h).index_add_(0, dst, msg.to(h.dtype))
            h = h + mlp(nrm((1 + self.eps[l]) * h + agg)).to(h.dtype)
        return h


class Cross(nn.Module):
    """One channel of peak -> fragment attention over the K_TOP nearest-delta tokens + NULL."""

    def __init__(self, d, heads, n_car):
        super().__init__()
        self.h = heads; self.q, self.k, self.v, self.o = (nn.Linear(d, d) for _ in range(4))
        self.bias = nn.Parameter(torch.zeros(heads, len(BIN_EDGES) + 1))
        self.null_k = nn.Parameter(torch.randn(d) * 0.02); self.null_v = nn.Parameter(torch.zeros(d))
        self.dh = nn.Embedding(len(DH), d); self.car = nn.Embedding(n_car, d) if n_car else None

    def forward(self, x, tok, ctx):
        flat, binid, valid, dhid, carid = ctx
        P, Pk, d = x.shape; H = self.h; hd = d // H; K = flat.shape[-1]
        q = self.q(x).view(P, Pk, H, hd)
        k = self.k(tok)[flat].view(P, Pk, K, H, hd)
        v = self.v(tok)[flat] + self.dh(dhid)
        if self.car is not None:
            v = v + self.car(carid)
        v = v.view(P, Pk, K, H, hd)
        lg = torch.einsum('pihd,pikhd->pihk', q, k).float() / math.sqrt(hd) + self.bias[:, binid].permute(1, 2, 0, 3)
        lg = lg.masked_fill(~valid[:, :, None, :], float('-inf'))
        ln = (q * self.null_k.view(H, hd).to(q.dtype)).sum(-1, keepdim=True).float() / math.sqrt(hd)
        a = torch.softmax(torch.cat([ln, lg], -1), -1).to(v.dtype)
        o = torch.einsum('pihk,pikhd->pihd', a[..., 1:], v) + a[..., :1] * self.null_v.view(H, hd).to(v.dtype)
        return self.o(o.reshape(P, Pk, d))


class Block(nn.Module):
    def __init__(self, d, heads, drop):
        super().__init__()
        self.n1, self.n2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.ion, self.nl = Cross(d, heads, 2), Cross(d, heads, 0)
        self.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Dropout(drop), nn.Linear(4 * d, d))

    def forward(self, x, tok, ion_ctx, nl_ctx):
        h = self.n1(x)
        x = x + self.ion(h, tok, ion_ctx) + self.nl(h, tok, nl_ctx)
        return x + self.ff(self.n2(x))


@torch.no_grad()
def _match(mzq, m, shifts, valid_s, K):
    """min over shifts of |mzq - (m + shift)| for every (pair, peak, token) in float32; K smallest per peak."""
    diff = mzq[:, :, None] - m[:, None, :]                                    # (P, Pk, Tm)
    best = torch.full_like(diff, float('inf')); arg = torch.zeros_like(diff, dtype=torch.long)
    for j in range(shifts.shape[1]):
        d = (diff - shifts[:, j, None, None]).abs()
        d = torch.where(torch.isfinite(d), d, torch.full_like(d, float('inf')))
        upd = d < best; best = torch.where(upd, d, best); arg = torch.where(upd, torch.full_like(arg, j), arg)
    K = min(K, best.shape[-1])
    val, idx = torch.topk(best, K, dim=-1, largest=False)
    sel = torch.gather(arg, -1, idx)
    ok = (val <= MAX_DELTA) & valid_s[:, :, None]
    binid = torch.bucketize(val.clamp(max=MAX_DELTA), torch.tensor(BIN_EDGES, device=val.device, dtype=val.dtype))
    return idx, binid.clamp(max=len(BIN_EDGES)), ok, sel


class FragX(nn.Module):
    def __init__(self, d=192, heads=6, layers=3, g=128, g_layers=4, x_layers=2, drop=0.1):
        super().__init__()
        self.d = d
        self.register_buffer('dh_mass', torch.tensor(DH * H_MASS, dtype=torch.float32))
        self.peak = nn.Linear(44, d)
        self.meta = nn.Sequential(nn.Linear(4, d), nn.GELU(), nn.Linear(d, d))
        self.adduct = nn.Embedding(len(_NAMES), d); self.cls = nn.Parameter(torch.zeros(1, 1, d))
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, drop, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False); self.enc_norm = nn.LayerNorm(d)
        self.gnn = GINE(g, g_layers)
        self.lvl = nn.Embedding(3, g); self.hf = nn.Linear(1, g); self.mass = nn.Linear(20, g)
        self.tok_proj = nn.Sequential(nn.LayerNorm(g), nn.Linear(g, d))
        self.null = nn.Parameter(torch.zeros(d))
        self.blocks = nn.ModuleList([Block(d, heads, drop) for _ in range(x_layers)])
        self.x_norm = nn.LayerNorm(d); self.imp = nn.Linear(d, 1)
        self.head = nn.Sequential(nn.Linear(2 * d + g + 1, 256), nn.GELU(), nn.Dropout(drop), nn.Linear(256, 1))
        self.w_mfl = nn.Parameter(torch.zeros(1))
        self.tau_raw = nn.Parameter(torch.zeros(1))      # tau = 0.05 + 0.95 sigmoid(raw): a hard clamp at the init bound froze tau at 1

    def tau(self):
        return 0.05 + 0.95 * torch.sigmoid(self.tau_raw)

    def encode_spectra(self, b):
        mz, it, npk = b['sp_mz'], b['sp_it'], b['sp_npk']
        Pk = mz.shape[1]; mask = torch.arange(Pk, device=mz.device)[None] < npk[:, None]
        prec = b['sp_meta'][:, 0:1] * 1000.0
        x = torch.stack([mz / 1000, it.clamp(min=0).sqrt(), torch.log1p(100 * it.clamp(min=0)) / math.log(101),
                         (prec - mz) / 1000], -1)
        a = x[..., [0, 3]].unsqueeze(-1) * (2.0 ** torch.arange(10, device=mz.device)) * math.pi
        p = torch.cat([x, a.sin().flatten(2), a.cos().flatten(2)], -1)
        cls = self.cls.expand(len(mz), -1, -1) + self.meta(b['sp_meta'])[:, None] + self.adduct(b['sp_add'])[:, None]
        t = torch.cat([cls, self.peak(p)], 1)
        pad = torch.cat([torch.zeros(len(mz), 1, dtype=torch.bool, device=mz.device), ~mask], 1)
        h = self.enc(t, src_key_padding_mask=pad)
        return self.enc_norm(h[:, 0]), h[:, 1:], mask, prec[:, 0]

    def forward(self, b):
        dev = b['sp_mz'].device
        cls, hp, pmask, prec = self.encode_spectra(b)
        ha = self.gnn(b['ax'], b['ei'], b['ex'])
        U, Tm = b['n_u'], b['Tm']
        graph = scatter_mean(ha, b['atom_u'], U)
        nt = len(b['tok_u'])
        tin = (self.lvl(b['tok_lvl']) + self.hf(b['tok_hf'][:, None]) + self.mass(fourier(b['tok_mass'] / 1000.0))
               + scatter_mean(ha[b['mem_atom']], b['mem_tok'], nt).to(ha.dtype))
        if len(b['end_tok']):
            tin = tin + scatter_mean(ha[b['end_atom']], b['end_tok'], nt).to(tin.dtype)
        tok = torch.zeros(U * Tm, self.d, device=dev, dtype=tin.dtype)
        pos = b['tok_u'] * Tm + b['tok_pos']
        tp = self.tok_proj(tin)
        tok = tok.to(tp.dtype).index_copy(0, pos, tp)
        mass = torch.full((U * Tm,), BIG, device=dev, dtype=torch.float32).index_copy(0, pos, b['tok_mass'])
        ps, pu = b['p_s'], b['p_u']
        with torch.autocast(device_type=dev.type, enabled=False):
            m = mass.view(U, Tm)[pu]                                                    # (P, Tm)
            mzq = b['sp_mz'][ps].float()
            car = b['sp_car'][ps]                                                       # (P, 2), NaN = none
            ion_sh = (car[:, :, None] + self.dh_mass[None, None, :]).reshape(len(ps), -1)   # carrier-major, 12
            idx, binid, ok, sel = _match(mzq, m, ion_sh, pmask[ps], K_TOP)
            base = (pu * Tm)[:, None, None]
            ion = (base + idx, binid, ok, sel % len(DH), sel // len(DH))
            nlq = prec[ps][:, None] - mzq
            nl_sh = self.dh_mass[None, :].expand(len(ps), -1)
            idx2, bin2, ok2, sel2 = _match(nlq, m, nl_sh, pmask[ps] & b['sp_nlok'][ps][:, None] & (nlq > 1.0), K_TOP)
            nl = (base + idx2, bin2, ok2, sel2, None)
        x = hp[ps]
        for blk in self.blocks:
            x = blk(x, tok, ion, nl)
        x = self.x_norm(x)
        w = self.imp(x).squeeze(-1).float().masked_fill(~pmask[ps], float('-inf'))
        pooled = (torch.softmax(w, -1).to(x.dtype)[..., None] * x).sum(1)
        mfl = b['p_mfl'][:, None]
        z = torch.cat([pooled.float(), cls[ps].float(), graph[pu].float(), mfl], -1)
        logit = self.head(z).squeeze(-1).float() + self.w_mfl * b['p_mfl']
        n = b['n_items'] * b['n_cand']
        s = torch.zeros(n, device=dev).index_add_(0, b['p_slot'], logit)
        c = torch.zeros(n, device=dev).index_add_(0, b['p_slot'], torch.ones_like(logit))
        s = torch.where(c > 0, s / c.clamp(min=1), torch.full_like(s, float('-inf')))
        return s.view(b['n_items'], b['n_cand'])


def n_params(model):
    return sum(p.numel() for p in model.parameters())
