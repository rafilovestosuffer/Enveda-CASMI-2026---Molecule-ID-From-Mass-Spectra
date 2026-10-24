"""Lean CPU probes ALLR / ALLRM (D-2026-10-24-25; NOT submission candidates): does adding MS2DeepScore parents to engine 1's
class-3 generator put more true structures at the top of the generated list on the real test?

Both probes = lean-gensub (engine 1 only, kept cells of c053-c027 byte-identical, generator config D) + the SWAP cell
(D-2026-10-20-07) + one stash cell that records EVERY generated product of every molecule (derive and SWAP, before engine
1's ranker cuts the base list to 60) and ranks them by our r2b f.z (DSWAPR's r2b loader). The submission = each molecule's
25 best generated products in r2b order ('CCO' when none). ALLRM adds, before the stash cell, a second generator pass from
six MS2DeepScore parents per molecule (the library structures within +-200 Da whose representative spectra have the highest
cosine to any query spectrum; plain-torch export of the public dual-mode model, kernel rafiurrahman01/enveda-exp002-ms2ds-export,
alignment with this kernel's spectrum cache asserted). ALLR is the paired control: everything else identical.
    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_lean_all.py ALLR|ALLRM
Output: EXP/EXP002/kernels/probe_lean_allr/ or probe_lean_allrm/ (Rafi account: r2b is a Rafi kernel output).
"""
import ast
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CFG = sys.argv[1] if len(sys.argv) > 1 else "ALLR"
assert CFG in ("ALLR", "ALLRM"), CFG
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
_s = importlib.util.spec_from_file_location("gen_patch_all", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_s); _s.loader.exec_module(GP)
_s2 = importlib.util.spec_from_file_location("swap_patch_all", ROOT / "EXP/EXP002/patches/swap_patch.py")
SWP = importlib.util.module_from_spec(_s2); _s2.loader.exec_module(SWP)
KEEP = ("'''CASMI26 v4n = v4i", "'''SMOKE switch:", "'''v1 engine code (the 0.358 model's engine)",
        "'''v1 engine exactly as in v3.6", "'''all molecules -> base lists")
# r2b loader = child-054's NEW_BANK code with the bank named _RB (verbatim from build_lean.py's DSWAPR path)
_t54 = ast.parse((ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8"))
_nb54 = [ast.literal_eval(n.value) for n in _t54.body if isinstance(n, ast.Assign)
         and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
_ld = textwrap.dedent(_nb54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", "dfp_v2_r2b_s18000.pt"))
_ld = (_ld.replace("bank_O = fpnet.ModelBank([_dfp[0]], device=dev)", "_RB = fpnet.ModelBank([_dfp[0]], device=dev)")
          .replace("print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)",
                   "print('ALL r2b ranker:', _dfp[0], type(_RB.models[0]).__name__, flush=True)")
          .replace("n_zE = 0\n", ""))
assert "_RB = fpnet.ModelBank([_dfp[0]]" in _ld and "bank_O" not in _ld

MS2_CELL = r'''# ---- lean probe ALLRM (D-2026-10-24-25): six extra generator parents per molecule from MS2DeepScore (public dual-mode model,
# Zenodo 17826815, CC BY 4.0; plain-torch export): the library structures within +-200 Da whose representative spectra have
# the highest cosine to any query spectrum (query spectra cleaned exactly as the spectrum cache). Their derive + SWAP
# products come from a second pass of the (SWAP-wrapped) generator with the same filters.
import torch
from casmi.spectra import clean_peaks as _mcl
_mfound = sorted(glob.glob('/kaggle/input/**/ms2ds_plain/encoder_plain.pt', recursive=True), key=len)
assert _mfound, 'ms2ds_plain export (kernel rafiurrahman01/enveda-exp002-ms2ds-export) not attached'
_msd = os.path.dirname(_mfound[0])
_MCFG = json.load(open(os.path.join(_msd, 'ms2ds_plain.json')))
_MW = torch.load(os.path.join(_msd, 'encoder_plain.pt'), map_location='cpu')
_MREP = np.load(os.path.join(_msd, 'rep_idx.npy')); _MRSID = np.load(os.path.join(_msd, 'rep_sid.npy'))
_MREMB = np.load(os.path.join(_msd, 'rep_emb.npy'))
_ri = np.asarray(E.rep['idx'], np.int64)
_rp = np.clip(np.searchsorted(_MREP, _ri), 0, len(_MREP) - 1)
_rok = (_MREP[_rp] == _ri) & (_MRSID[_rp] == np.asarray(L.sid, np.int64)[_ri])
print('MS2 parents: representatives with an aligned embedding', int(_rok.sum()), 'of', len(_ri), flush=True)
assert _rok.mean() > 0.999, 'MS2DeepScore export does not match this spectrum cache'
_MR_SID = np.asarray(E.rep['sid'], np.int64); _MR_M = np.asarray(E.rep['mass'], np.float64)
_MR_EMB = _MREMB[_rp]
_MNB = int(_MCFG['nbin']); _MLO, _MHI, _MBW, _MSC = _MCFG['min_mz'], _MCFG['max_mz'], _MCFG['mz_bin_width'], _MCFG['intensity_scaling']
def _ms2_embed(spectra):
    X = np.zeros((len(spectra), _MNB), np.float32); M = np.zeros((len(spectra), 2), np.float32)
    for k, s in enumerate(spectra):
        m, x = _mcl(np.asarray(s['mz'], np.float64), np.asarray(s['it'], np.float64), float(s['prec']), 0.001, 512, 2.0)
        m = np.asarray(m, np.float64); x = np.asarray(x, np.float64)
        sel = (m >= _MLO) & (m < _MHI) & (x > 0)
        m, x = m[sel], x[sel]
        if len(m):
            np.maximum.at(X[k], ((m - _MLO) / _MBW).astype(np.int64), (x / x.max()) ** _MSC)
        M[k, 0] = 1.0 if s['mode'] > 0 else 0.0
        M[k, 1] = float(s['prec']) / 1000.0
    with torch.no_grad():
        h = torch.relu(torch.cat([torch.from_numpy(M), torch.from_numpy(X)], 1) @ _MW['W1'].T + _MW['b1'])
        z = torch.tanh(h @ _MW['W2'].T + _MW['b2'])
        return torch.nn.functional.normalize(z, dim=1).numpy()
MS2_K = 6
_MS2P = dict(sids=[])
_MS2_STATS = dict(queries=0, with_parents=0, parents=0, extra=0, failed=0)
def _ms2_parent_sids(spectra, target, k=MS2_K, chunk=40000):
    if not spectra:
        return []
    qe = _ms2_embed(spectra)
    lo = np.searchsorted(_MR_M, target - 200.0, 'left'); hi = np.searchsorted(_MR_M, target + 200.0, 'right')
    if hi <= lo:
        return []
    best = np.empty(hi - lo, np.float32)
    for a in range(lo, hi, chunk):
        b = min(hi, a + chunk)
        best[a - lo:b - lo] = (_MR_EMB[a:b].astype(np.float32) @ qe.T).max(1)
    s_ = _MR_SID[lo:hi]; out = []
    for j in np.argsort(-best, kind='stable'):
        v = int(s_[j])
        if v not in out:
            out.append(v)
            if len(out) >= k:
                break
    return out
_MRUN0, _MGEN0 = E.run, E.generate
def _ms2_run(spectra, target, *a, **kw):
    try:
        _MS2P['sids'] = _ms2_parent_sids(spectra[:E.cfg.max_query_spectra], target)
    except Exception as _me:
        _MS2_STATS['failed'] += 1; _MS2P['sids'] = []
    return _MRUN0(spectra, target, *a, **kw)
def _ms2_generate(analogs, target, exclude_keys):
    out = _MGEN0(analogs, target, exclude_keys)
    cfg = E.cfg
    _MS2_STATS['queries'] += 1
    used = {int(a[0]) for a in [a for a in analogs if a[1] >= cfg.gen_min_sim][:cfg.gen_n_analog]}
    sids = [s for s in _MS2P['sids'] if s not in used]
    if not sids:
        return out
    asim = {}
    for a in analogs:
        asim.setdefault(int(a[0]), float(a[1]))
    an2 = [(s, asim.get(s, 0.0), float(target - L.struct_mass[s]), False) for s in sids]
    saved = (cfg.gen_n_analog, cfg.gen_min_sim, cfg.gen_max_total)
    cfg.gen_n_analog, cfg.gen_min_sim, cfg.gen_max_total = len(an2), -1.0, cfg.gen_max_per_parent * len(an2)
    try:
        out2 = _MGEN0(an2, target, set(exclude_keys) | {g['key'] for g in out})
    finally:
        cfg.gen_n_analog, cfg.gen_min_sim, cfg.gen_max_total = saved
    _MS2_STATS['with_parents'] += 1; _MS2_STATS['parents'] += len(an2); _MS2_STATS['extra'] += len(out2)
    return out + out2
E.run, E.generate = _ms2_run, _ms2_generate
print('MS2 parent pass installed: k', MS2_K, flush=True)
'''
STASH_HEAD = "# ---- lean probes ALLR / ALLRM (D-2026-10-24-25): every generated product of every molecule, scored by our r2b f.z\n"
STASH_TAIL = r'''GEN_ALL, _AZ = {}, dict(z=None)
_ARUN0, _AGEN0 = E.run, E.generate
def _all_run(spectra, target, *a, **kw):
    try:
        its, itm = _sw_items(spectra[:E.cfg.max_query_spectra])
        zs, _ = _RB.logits_el(its); zm, _ = _RB.logits_el(itm)
        _AZ['z'] = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32) if (its and itm) else None
    except Exception as _ae:
        _AZ['z'] = None
    return _ARUN0(spectra, target, *a, **kw)
def _all_generate(analogs, target, exclude_keys):
    out = _AGEN0(analogs, target, exclude_keys)
    z = _AZ['z']
    if z is not None:
        lst = GEN_ALL.setdefault(round(float(target), 5), [])
        for g in out:
            lst.append((g['smiles'], g['key'], float(np.asarray(g['fp'], np.float32) @ z)))
    return out
E.run, E.generate = _all_run, _all_generate
print('ALL stash installed (r2b order of every generated product)', flush=True)
'''
PROBE = r'''# ---- LEAN PROBE __CFG__ (D-2026-10-24-25): every generated product, r2b order. NOT a submission candidate.
_lss = pd.read_csv(os.path.join(COMP, 'sample_submission.csv'), dtype=str, keep_default_na=False)
_lrows, _ln, _nall = [], 0, 0
for _lm in _lss.molecule_id:
    _ls = te[te.molecule_id.astype(str) == str(_lm)].nm.values
    _ls = _ls[np.isfinite(_ls)]
    _cand = GEN_ALL.get(round(float(np.median(_ls)), 5), []) if len(_ls) else []
    _nall += len(_cand)
    _seen, _out = set(), []
    for _s, _k, _f in sorted(_cand, key=lambda t: -t[2]):
        if _k is not None and _k not in _seen:
            _seen.add(_k); _out.append(_s)
        if len(_out) == 25:
            break
    _ln += int(bool(_out))
    _lrows.append((_lm, ';'.join(_out) if _out else 'CCO'))
_lr = pd.DataFrame(_lrows, columns=['molecule_id', 'smiles'])
assert _lr.molecule_id.is_unique and _lr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25).all()
_lr.to_csv('submission.csv', index=False)
_ms2s = globals().get('_MS2_STATS')
print('LEAN_PROBE_APPLIED', json.dumps(dict(cfg='__CFG__', molecules=len(_lr), with_generated=_ln, products=_nall, ms2=_ms2s)), flush=True)
'''
MSG = {"ALLR": "exp002 PROBE lean-ALLR: every generated product (config D derive + SWAP from engine 1's spectral parents), r2b order, no pool candidates; paired control for lean-ALLRM (D-2026-10-24-25). Not a final pick.",
       "ALLRM": "exp002 PROBE lean-ALLRM: lean-ALLR + six MS2DeepScore parents per molecule (derive + SWAP), r2b order; ALLRM - ALLR = the real-test effect of MS2DeepScore parents (D-2026-10-24-25). Not a final pick."}

src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
nb = json.loads(SRC.read_text(encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
kept = [c for c in code if any(src(c).startswith(k) for k in KEEP)]
assert [sum(src(c).startswith(k) for c in kept) for k in KEEP] == [1] * len(KEEP), "a needed cell is missing or duplicated"
lean = dict(nb, cells=[dict(cell_type="markdown", metadata={}, source=[f"**LEAN PROBE {CFG}** (D-2026-10-24-25): {MSG[CFG]} "
                                                                     "Built from c053-c027 by EXP/EXP002/children/probes/build_lean_all.py."])]
            + [dict(c, outputs=[], execution_count=None) for c in kept])
assert GP.apply(lean, "D") == 0
eng = [i for i, c in enumerate(lean["cells"]) if "# generator config D (expA84/86/89)" in src(c)]
assert len(eng) == 1
cells = [mk(SWP.SWAP_CELL)] + ([mk(MS2_CELL)] if CFG == "ALLRM" else []) + [mk(STASH_HEAD + _ld + STASH_TAIL)]
for j, c in enumerate(cells):
    lean["cells"].insert(eng[0] + 1 + j, c)
lean["cells"].append(mk(PROBE.replace("__CFG__", CFG)))
for c in lean["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in src(c).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
slug = f"enveda-exp002-probe-lean-{CFG.lower()}"
meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
meta.pop("machine_shape", None)
meta["dataset_sources"] = list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-dreamsfp-d2",
                                                                             "ahmedberatozer/casmi26-training-code",
                                                                             "rafiurrahman01/enveda-swaplib"]))
meta["kernel_sources"] = list(dict.fromkeys(list(meta.get("kernel_sources") or []) + ["rafiurrahman01/enveda-exp002-dfp-v2-r2b"]
                                            + (["rafiurrahman01/enveda-exp002-ms2ds-export"] if CFG == "ALLRM" else [])))
out = ROOT / "EXP/EXP002/kernels" / f"probe_lean_{CFG.lower()}"
out.mkdir(parents=True, exist_ok=True)
(out / f"{slug}.ipynb").write_text(json.dumps(lean, indent=1, ensure_ascii=False), encoding="utf-8")
(out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
(out / "message.txt").write_text(MSG[CFG], encoding="utf-8")
print("built", out.relative_to(ROOT), meta["id"], "cells", len(lean["cells"]), "| kernel_sources", meta["kernel_sources"])
