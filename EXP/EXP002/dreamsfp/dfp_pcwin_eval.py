"""PubChem-window replay of child-054's change on the 250 organizer NPs (dmitriigluzdov/casmi26-natural-product-panel-benchmark).

For each NPX molecule: z_AB = FPNet A + B logits and z_O = DreamsFP-v2 logits, both with the PubChem channel's own
molecule recipe (probe_core2.molecule_logits: 0.5 * (mean per-spectrum + mean per-mode merged logits), timsTOF lib-9
spectra of the structure), z_E = (2 z_AB + z_O) / 3. Every row of the molecule's +-10 ppm PubChem window
(pubchem_candidates.parquet, SMILES from ahmedberatozer/casmi26-pubchem-tier by tier_row) is fingerprinted with
casmi.chem.raw_fingerprint[fp_bits] and scored. Protocol = the panel README's mrr25 (rows with ~in_pool | is_truth, one
guess per scored identity, MRR@25 over all 250): fingerprint only, and z(f.z) + 0.25 * (log substances + log PubMed).
Protocol check: the recomputed A+B f.z is compared with the table's stored fpnet_score.
usage: python dfp_pcwin_eval.py --cfg cfg.json   (keys: tc, sc, pool, panel, pctier, v3mod, ckpt, out_dir, workers)
"""
import os, sys, json, time, math, glob, argparse, importlib.util
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); A = ap.parse_args()
C = json.load(open(A.cfg))
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)
sys.path.insert(0, C['tc'])
try:
    import rdkit                                    # noqa: F401
except ImportError:                                 # CPU image without RDKit: the metric's pinned version (internet on)
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3'], check=True)
import rdkit                                        # noqa: E402
log('rdkit', rdkit.__version__)
from casmi import chem, fpnet                      # noqa: E402
from casmi.spectra import merge_spectra             # noqa: E402
import torch                                        # noqa: E402
os.makedirs(C['out_dir'], exist_ok=True)

# ---- models (exact-phase DreamsFP loader, as child-054) ----
sp = importlib.util.spec_from_file_location('dreams_model', os.path.join(C['tc'], 'dreams_ft', 'dreams_model.py'))
dm = importlib.util.module_from_spec(sp); sys.modules['dreams_model'] = dm; sp.loader.exec_module(dm)
def _ff(self, x):
    with torch.autocast(device_type=x.device.type, enabled=False):
        t = dm._hi(x) * self.b; r = t - torch.round(t); a = (2 * math.pi) * r
        return torch.cat((torch.cos(a), torch.sin(a)), dim=-1)
if C.get('fourier', 'exact') == 'exact':
    dm.FourierFeatures.forward = _ff
class DFPI(dm.DreamsFP):
    def __init__(self, fcfg, bcfg):
        super().__init__(fcfg, bcfg); self.instr_emb = torch.nn.Embedding(6, self.backbone.d_model)
    def forward_spec(self, spec, ad, ce, ce_known, merged, mode, return_emb=False):
        cond, tok = self.condition(ad, ce, ce_known, merged, mode)
        cond = cond + self.instr_emb.weight[0].to(cond.dtype)
        x = self.backbone(spec, prec_add=cond, tok_add=tok)
        real = spec[..., 0] != 0; real = torch.cat([torch.zeros_like(real[:, :1]), real[:, 1:]], 1)
        mm = real.unsqueeze(-1).to(x.dtype)
        emb = torch.cat([x[:, 0], (x * mm).sum(1) / mm.sum(1).clamp(min=1.0)], -1)
        return self.head(emb), self.elem_head(emb)
_orig = fpnet.load_model
def _load(path, device='cpu'):
    ck = torch.load(path, map_location='cpu', weights_only=False)
    if isinstance(ck, dict) and ck.get('arch') in ('dreams_fp', 'dreams_fp_instr'):
        bc = dict(ck['bcfg']); bc['ssl_heads'] = False
        m = (DFPI if ck['arch'] == 'dreams_fp_instr' else dm.DreamsFP)(dm.FPCfg(**ck['fcfg']), dm.BackboneCfg(**bc))
        m.load_state_dict(ck['model']); return m.to(device).eval()
    return _orig(path, device)
fpnet.load_model = _load
torch.set_num_threads(os.cpu_count() or 4)
bank_AB = fpnet.ModelBank(sorted(glob.glob(os.path.join(C['v3mod'], 'fpnet_*.pt'))), device='cpu')
bank_O = fpnet.ModelBank([C['ckpt']], device='cpu')
log('models', [type(m).__name__ for m in bank_AB.models + bank_O.models])


def molecule_logits(bank, spectra):                # = the PubChem channel's probe_core2.molecule_logits
    items_s = []
    for s in spectra:
        pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        items_s.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                            ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                            n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    items_m = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        adducts = [s['adduct'] for s in grp]; ad = max(adducts, key=adducts.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    zs, _ = bank.logits_el(items_s); zm, _ = bank.logits_el(items_m)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


# ---- NPX spectra from the spectrum cache (enveda-np-examples = lib 9) ----
panel = pd.read_parquet(os.path.join(C['panel'], 'panel.parquet'))
meta = pd.read_parquet(os.path.join(C['sc'], 'spec_meta.parquet'), columns=['sid', 'lib', 'mode', 'precursor_mz', 'adduct', 'ce_mean', 'ce_n'])
st = pd.read_parquet(os.path.join(C['pool'], 'train_structs.parquet'), columns=['sid', 'inchikey14'])
off = np.load(os.path.join(C['sc'], 'spec_off.npy')); smz = np.load(os.path.join(C['sc'], 'spec_mz.npy'), mmap_mode='r')
sit = np.load(os.path.join(C['sc'], 'spec_it.npy'), mmap_mode='r')
ik2sid = dict(zip(st.inchikey14.values, st.sid.values))
meta['i'] = np.arange(len(meta))
npm = meta[meta.lib == 9]
Z = {}
for mol in panel.molecule.values:
    sid = ik2sid.get(mol)
    rows = npm[npm.sid == sid] if sid is not None else npm.iloc[:0]
    spectra = [dict(mz=np.asarray(smz[off[i]:off[i + 1]], np.float64), it=np.asarray(sit[off[i]:off[i + 1]], np.float64),
                    mode=int(r.mode), adduct=r.adduct, prec=float(r.precursor_mz), ce=float(r.ce_mean),
                    ce_n=max(1, int(r.ce_n))) for i, r in zip(rows.i.values, rows.itertuples())][:16]
    if not spectra:
        continue
    zab = molecule_logits(bank_AB, spectra); zo = molecule_logits(bank_O, spectra)
    Z[mol] = (zab, zo)
log('z for', len(Z), 'of', len(panel), 'molecules')
del bank_AB, bank_O
_mols = sorted(Z)
np.savez_compressed(os.path.join(C['out_dir'], 'npx_z.npz'), molecules=np.array(_mols),
                    z_ab=np.stack([Z[m][0] for m in _mols]).astype(np.float16), z_o=np.stack([Z[m][1] for m in _mols]).astype(np.float16))

# ---- candidate fingerprints and scores ----
bits = np.load(os.path.join(C['pool'], 'fp_bits.npy'))
cand = pd.read_parquet(os.path.join(C['panel'], 'pubchem_candidates.parquet'))
cand = cand[cand.molecule.astype(str).isin(set(Z))].reset_index(drop=True)
POFF = np.load(os.path.join(C['pctier'], 'pc_off.npy'), mmap_mode='r'); PBUF = np.load(os.path.join(C['pctier'], 'pc_smiles.npy'), mmap_mode='r')


_NPS = {}


def npl(smi):
    if not _NPS:
        from rdkit import Chem, RDLogger
        from rdkit.Chem import RDConfig
        RDLogger.DisableLog('rdApp.*')
        sys.path.append(os.path.join(RDConfig.RDContribDir, 'NP_Score'))
        import npscorer
        _NPS['m'] = npscorer.readNPModel(); _NPS['f'] = npscorer.scoreMol; _NPS['C'] = Chem
    try:
        mol = _NPS['C'].MolFromSmiles(smi)
        return float(_NPS['f'](mol, _NPS['m'])) if mol is not None else np.nan
    except Exception:
        return np.nan


def score_chunk(args):
    rows, zab, zo = args
    out = np.full((len(rows), 3), np.nan, np.float32)
    for k, r in enumerate(rows):
        s = bytes(PBUF[int(POFF[r]):int(POFF[r + 1])]).decode('ascii')
        fp = chem.raw_fingerprint(s)
        if fp is None:
            continue
        f = fp[bits].astype(np.float32)
        out[k, 0] = f @ zab; out[k, 1] = f @ zo; out[k, 2] = npl(s)
    return out


import multiprocessing as mp  # noqa: E402
tasks, idx = [], []
for mol, g in cand.groupby(cand.molecule.astype(str), sort=False):
    zab, zo = Z[mol]
    r = g.tier_row.values
    for c0 in range(0, len(r), 4000):
        tasks.append((r[c0:c0 + 4000], zab, zo)); idx.append(g.index.values[c0:c0 + 4000])
log('candidates', len(cand), 'chunks', len(tasks))
res = np.full((len(cand), 3), np.nan, np.float32)
with mp.get_context('fork').Pool(C.get('workers', os.cpu_count() or 4)) as P:
    for n, (ix, o) in enumerate(zip(idx, P.imap(score_chunk, tasks, chunksize=1))):
        res[ix] = o
        if (n + 1) % 50 == 0:
            log(f'chunks {n + 1}/{len(tasks)}')
cand['fz_ab'] = res[:, 0]; cand['fz_o'] = res[:, 1]; cand['fz_e'] = (2 * res[:, 0] + res[:, 1]) / 3
cand['npl'] = res[:, 2]
ok = np.isfinite(cand.fz_ab) & np.isfinite(cand.fpnet_score)
check = dict(n=int(ok.sum()), corr_fz_ab_vs_table=float(np.corrcoef(cand.fz_ab[ok], cand.fpnet_score[ok])[0, 1]),
             mean_abs_diff=float(np.mean(np.abs(cand.fz_ab[ok] - cand.fpnet_score[ok]))))
log('protocol check (recomputed A+B f.z vs stored fpnet_score):', check)


def mrr25(c, col, pop_lam, npl_lam=0.0):
    out = {}
    for mol, g in c.groupby(c.molecule.astype(str), sort=False):
        g = g[np.isfinite(g[col])]
        if pop_lam or npl_lam:
            z = (g[col] - g[col].mean()) / (g[col].std() + 1e-9)
            s = z + pop_lam * (g.log_substances + g.log_pubmed) + npl_lam * g.npl.fillna(g.npl.median())
        else:
            s = g[col]
        g = g.assign(s=s)
        g = g[~g.in_pool | g.is_truth].sort_values('s', ascending=False, kind='stable')
        ident = np.where(g.scorer_key != '', g.scorer_key, g.connectivity)
        first = ~pd.Series(ident).duplicated().values
        rank = np.flatnonzero(g.is_truth.values[first])
        out[mol] = 1.0 / (rank[0] + 1) if len(rank) and rank[0] < 25 else 0.0
    return out


rows, per = [], {}
for name, col in (('A+B', 'fz_ab'), ('ours', 'fz_o'), ('A+B+ours', 'fz_e')):
    for tag, lam, nl in (('fp_only', 0.0, 0.0), ('fp+pop0.25', 0.25, 0.0), ('fp+npl0.25', 0.0, 0.25), ('fp+npl0.5', 0.0, 0.5),
                         ('fp+pop0.25+npl0.25', 0.25, 0.25), ('fp+pop0.25+npl0.5', 0.25, 0.5)):
        rr = mrr25(cand, col, lam, nl); per[f'{name}|{tag}'] = rr
        v = np.array([rr.get(m, 0.0) for m in panel.molecule.values])
        rows.append(dict(model=name, score=tag, mrr25=float(v.mean()), top1=float((v == 1).mean()), n=len(v)))
summ = pd.DataFrame(rows)
log('\n' + summ.to_string())
rng = np.random.default_rng(1); boot = {}
pairs = [(f'A+B|{t}', f'A+B+ours|{t}') for t in ('fp_only', 'fp+pop0.25')] +         [('A+B|fp_only', 'A+B|fp+npl0.25'), ('A+B|fp_only', 'A+B|fp+npl0.5'),
         ('A+B|fp+pop0.25', 'A+B|fp+pop0.25+npl0.25'), ('A+B|fp+pop0.25', 'A+B|fp+pop0.25+npl0.5')]
for ka, kb in pairs:
    tag = kb + ' - ' + ka
    a = np.array([per[ka].get(m, 0.0) for m in panel.molecule.values])
    b = np.array([per[kb].get(m, 0.0) for m in panel.molecule.values])
    d = b - a; bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
    boot[tag] = dict(diff=float(d.mean()), ci90=[float(np.quantile(bs, .05)), float(np.quantile(bs, .95))],
                     wins=int((d > 0).sum()), losses=int((d < 0).sum()))
log('paired:', json.dumps(boot, indent=1))
json.dump(dict(check=check, summary=rows, paired=boot, n_z=len(Z)), open(os.path.join(C['out_dir'], 'pcwin_eval.json'), 'w'), indent=1)
pd.DataFrame({k: pd.Series(v) for k, v in per.items()}).to_csv(os.path.join(C['out_dir'], 'pcwin_per_molecule.csv'))
cand[['molecule', 'tier_row', 'is_truth', 'in_pool', 'fpnet_score', 'fz_ab', 'fz_o', 'npl']].to_parquet(os.path.join(C['out_dir'], 'pcwin_scores.parquet'), index=False)
# top-5 candidates per molecule (README protocol order) for error analysis: SMILES from the tier
def top5(c, col, pop_lam=0.0):
    out = {}
    for mol, g in c.groupby(c.molecule.astype(str), sort=False):
        g = g[np.isfinite(g[col])]
        if pop_lam:
            zz = (g[col] - g[col].mean()) / (g[col].std() + 1e-9)
            g = g.assign(s=zz + pop_lam * (g.log_substances + g.log_pubmed))
        else:
            g = g.assign(s=g[col])
        g = g[~g.in_pool | g.is_truth].sort_values('s', ascending=False, kind='stable')
        ident = np.where(g.scorer_key != '', g.scorer_key, g.connectivity)
        g = g[~pd.Series(ident).duplicated().values].head(5)
        tr = c[(c.molecule.astype(str) == mol) & c.is_truth].tier_row.values[:1]
        sm = lambda r: bytes(PBUF[int(POFF[r]):int(POFF[r + 1])]).decode('ascii')
        out[mol] = dict(truth=sm(tr[0]) if len(tr) else None,
                        top=[(sm(r), float(v), bool(t)) for r, v, t in zip(g.tier_row.values, g.s.values, g.is_truth.values)])
    return out
tops = {'A+B|fp_only': top5(cand, 'fz_ab'), 'A+B+ours|fp_only': top5(cand, 'fz_e'),
        'A+B|fp+pop0.25': top5(cand, 'fz_ab', 0.25), 'A+B+ours|fp+pop0.25': top5(cand, 'fz_e', 0.25)}
json.dump(tops, open(os.path.join(C['out_dir'], 'pcwin_top5.json'), 'w'))
log('ALL_DONE')
