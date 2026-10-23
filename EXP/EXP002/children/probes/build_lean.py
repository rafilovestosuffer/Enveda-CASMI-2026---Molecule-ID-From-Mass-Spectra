"""Lean CPU 'gensub' probes (NOT submission candidates): engine 1 only, one generator config, the submission = engine 1's
generated base candidates in base order (as the gensub probes of D-2026-10-18-08), 'CCO' when none. Built from c053-c027.

    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_lean.py <cfg> [owner]
        cfg: A (production) | D | DF12 (D + 12 fingerprint parents from DreamsFP D2, <= 300 extra products)

Kept cells of c053-c027, byte-identical: setup, SMOKE switch, v1 engine code + spectrum cache, v1 engine (EngineCfg line
patched by EXP/EXP002/patches/gen_patch.py for D / DF12), base lists. For DF12 one cell after the engine cell =
gen_patch.FP_PATCH (the expA89 / expA95 fingerprint-parent wrapper) with the parent-search logits taken from D2 instead of
the engine bank (two literal replacements, asserted). Dropped: engine 2, PubChem channel, ICEBERG / GLACIER, merge, fusion,
overlays -- none of them changes engine 1's base list. CPU kernel (no GPU quota); a CPU notebook is a valid submission
(Code Requirements: CPU <= 9 h). Same molecule order as sample_submission.csv. A probe is never a final pick.
"""
import json
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CFG = sys.argv[1] if len(sys.argv) > 1 else "D"
OWNER = sys.argv[2] if len(sys.argv) > 2 else "rhrhrhrhrh"
assert CFG in ("A", "D", "DF12", "DSWAP", "DSWAPT", "SWAPSUB", "ISOSUB", "DSWAPR"), CFG
# 23 Oct (D-2026-10-23-06): DSWAPR = DSWAP's cells unchanged (D2 pre-selects SWAP products, engine 1 builds the base
# list) + one cell that re-orders each molecule's generated base candidates by our r2b f.z; Rafi account (r2b output).
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
_s = importlib.util.spec_from_file_location("gen_patch_lean", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_s); _s.loader.exec_module(GP)
_s2 = importlib.util.spec_from_file_location("swap_patch_lean", ROOT / "EXP/EXP002/patches/swap_patch.py")
SWP = importlib.util.module_from_spec(_s2); _s2.loader.exec_module(SWP)
_s3 = importlib.util.spec_from_file_location("iso_patch_lean", ROOT / "EXP/EXP002/patches/iso_patch.py")
ISP = importlib.util.module_from_spec(_s3); _s3.loader.exec_module(ISP)
KEEP = ("'''CASMI26 v4n = v4i", "'''SMOKE switch:", "'''v1 engine code (the 0.358 model's engine)",
        "'''v1 engine exactly as in v3.6", "'''all molecules -> base lists")
D2_HEAD = '''# ---- lean probe DF12: the fingerprint-parent search uses DreamsFP D2's molecule logits (not the engine bank)
_fpd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))
assert _fpd2, 'dreamsfp_d2.pt not attached'
sys.path.insert(0, os.path.dirname(_fpd2[0]))
import dreams_model as _fpdm
_fpdm.patch_fpnet_load_model()
_FPB = fpnet.ModelBank([_fpd2[0]], device=dev)
print('lean DF12: fingerprint parents from', _fpd2[0], type(_FPB.models[0]).__name__, flush=True)
'''
PROBE = '''# ---- LEAN PROBE (gensub, generator config __CFG__): engine 1's generated base candidates only. NOT a submission candidate.
_lss = pd.read_csv(os.path.join(COMP, 'sample_submission.csv'), dtype=str, keep_default_na=False)
_lrows, _ln = [], 0
for _lm in _lss.molecule_id:
    _v = BASE.get(_lm) or BASE.get(str(_lm))
    _lst = [s for s, t in zip(_v[0], _v[4]) if str(t).endswith('|gen')] if (_v and len(_v) > 4) else []
    if globals().get('ISO_SUBONLY'):           # ISOSUB: isomer-move products only (D2 order)
        _lst = list(ISO_BY_MID.get(str(_lm)) or [])
    if globals().get('SW_TIERED'):             # DSWAPT: SWAP products after D's generated candidates, in D2 order
        _ls = te[te.molecule_id.astype(str) == str(_lm)].nm.values
        _ls = _ls[np.isfinite(_ls)]
        if len(_ls):
            _sw = list(SW_BY_TARGET.get(round(float(np.median(_ls)), 5), []))
            _lst = _sw if globals().get('SW_SUBONLY') else _lst + _sw   # SWAPSUB: SWAP products only (D2 order)
        elif globals().get('SW_SUBONLY'):
            _lst = []
    _seen, _out = set(), []
    for _x in _lst:
        _k = chem.score_key(_x)
        if _k is not None and _k not in _seen:
            _seen.add(_k); _out.append(_x)
        if len(_out) == 25:
            break
    _ln += int(bool(_out))
    _lrows.append((_lm, ';'.join(_out) if _out else 'CCO'))
_lr = pd.DataFrame(_lrows, columns=['molecule_id', 'smiles'])
assert _lr.molecule_id.is_unique and _lr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25).all()
_lr.to_csv('submission.csv', index=False)
print('LEAN_PROBE_APPLIED', json.dumps(dict(cfg='__CFG__', molecules=len(_lr), with_generated=_ln)), flush=True)
'''

if CFG == "DSWAPR":   # r2b loader = child-054's (training-code dreams_model + exact-phase Fourier), bank named _RB
    import ast as _ast
    import textwrap as _tw
    _t54 = _ast.parse((ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8"))
    _nb54 = [_ast.literal_eval(n.value) for n in _t54.body if isinstance(n, _ast.Assign)
             and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
    _ld = _tw.dedent(_nb54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", "dfp_v2_r2b_s18000.pt"))
    _ld = (_ld.replace("bank_O = fpnet.ModelBank([_dfp[0]], device=dev)", "_RB = fpnet.ModelBank([_dfp[0]], device=dev)")
              .replace("print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)",
                       "print('DSWAPR r2b ranker:', _dfp[0], type(_RB.models[0]).__name__, flush=True)")
              .replace("n_zE = 0\n", ""))
    assert "_RB = fpnet.ModelBank([_dfp[0]]" in _ld and "bank_O" not in _ld
    RERANK = ("# ---- lean probe DSWAPR (D-2026-10-23-06): engine 1's generated base candidates re-ordered by our r2b f.z\n"
              + _ld + '''GEN_R2B, _rn, _rf = {}, 0, 0
for _mid, _sub in te.groupby('molecule_id', sort=False):
    _v = BASE.get(_mid)
    _gen = [s for s, t in zip(_v[0], _v[4]) if str(t).endswith('|gen')] if (_v and len(_v) > 4) else []
    if not _gen:
        continue
    _sp = []
    for r in _sub.itertuples():                  # spectra exactly as the base-list cell builds them
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        _sp.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                        mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct,
                        prec=float(r.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                        ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    try:                                         # molecule logits exactly as the SWAP cell's _sw_run builds them
        its, itm = _sw_items(_sp[:E.cfg.max_query_spectra])
        zs, _ = _RB.logits_el(its); zm, _ = _RB.logits_el(itm)
        z = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32) if (its and itm) else None
    except Exception as _e:
        print('DSWAPR logits failed', _mid, repr(_e), flush=True); z = None
    if z is None:
        _rf += 1
        continue
    sc = []
    for s in _gen:
        f = chem.raw_fingerprint(s)
        sc.append(float(f[E.pool.bits].astype(np.float32) @ z) if f is not None else -np.inf)
    GEN_R2B[str(_mid)] = [_gen[i] for i in np.argsort(-np.asarray(sc), kind='stable')]
    _rn += 1
print('DSWAPR_RERANK', json.dumps(dict(reordered=_rn, logits_failed=_rf)), flush=True)
''')
    PROBE_OLD = "    if globals().get('ISO_SUBONLY'):"
    assert PROBE.count(PROBE_OLD) == 1
    PROBE = PROBE.replace(PROBE_OLD, "    if str(_lm) in GEN_R2B:                    # DSWAPR: the same generated candidates in r2b order\n"
                                     "        _lst = list(GEN_R2B[str(_lm)])\n" + PROBE_OLD)

src = lambda c: "".join(c["source"])
nb = json.loads(SRC.read_text(encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
kept = [c for c in code if any(src(c).startswith(k) for k in KEEP)]
assert [sum(src(c).startswith(k) for c in kept) for k in KEEP] == [1] * len(KEEP), "a needed cell is missing or duplicated"
lean = dict(nb, cells=[dict(cell_type="markdown", metadata={}, source=[
    f"**LEAN PROBE gensub, generator config {CFG}** (engine 1 only, CPU). The submission lists engine 1's generated base "
    "candidates only. Not a submission candidate. Built from c053-c027 by EXP/EXP002/children/probes/build_lean.py."])]
            + [dict(c, outputs=[], execution_count=None) for c in kept])
if CFG in ("D", "DF12", "DSWAP", "DSWAPT", "SWAPSUB", "DSWAPR"):
    assert GP.apply(lean, "D") == 0
if CFG in ("DSWAP", "DSWAPT", "SWAPSUB", "DSWAPR"):
    eng = [i for i, c in enumerate(lean["cells"]) if "# generator config D (expA84/86/89)" in src(c)]
    assert len(eng) == 1
    lean["cells"].insert(eng[0] + 1, dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=[("SW_TIERED = True" + chr(10) if CFG in ("DSWAPT", "SWAPSUB") else "") + ("SW_SUBONLY = True" + chr(10) if CFG == "SWAPSUB" else "") + SWP.SWAP_CELL]))
if CFG == "DF12":
    eng = [i for i, c in enumerate(lean["cells"]) if "# generator config D (expA84/86/89)" in src(c)]
    assert len(eng) == 1
    patch = GP.FP_PATCH
    for old, new in (("    zs, _ = E.bank.logits_el(its)\n", "    zs, _ = _FPB.logits_el(its)\n"),
                     ("    zm, _ = E.bank.logits_el(itm)\n", "    zm, _ = _FPB.logits_el(itm)\n")):
        assert patch.count(old) == 1, old
        patch = patch.replace(old, new)
    cell = D2_HEAD + patch + "FP_K, FP_MAX = 12, 300\nprint('generator config DF12: fingerprint parents', FP_K, 'max extra', FP_MAX, flush=True)\n"
    lean["cells"].insert(eng[0] + 1, dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=[cell]))
if CFG == "ISOSUB":
    bl = [i for i, c in enumerate(lean["cells"]) if src(c).startswith("'''all molecules -> base lists")]
    assert len(bl) == 1
    lean["cells"].insert(bl[0] + 1, dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                                         source=["ISO_SUBONLY = True" + chr(10) + ISP.ISO_CELL]))
if CFG == "DSWAPR":
    lean["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                              source=RERANK.splitlines(keepends=True)))
lean["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                          source=PROBE.replace("__CFG__", CFG).splitlines(keepends=True)))
for c in lean["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in "".join(c["source"]).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))),
                "cell", "exec")
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
slug = f"enveda-exp002-probe-lean-gensub-{CFG.lower()}"
meta.update(id=f"{OWNER}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
meta.pop("machine_shape", None)
if CFG in ("DF12", "DSWAP", "DSWAPT", "SWAPSUB", "ISOSUB", "DSWAPR") and "ahmedberatozer/casmi26-dreamsfp-d2" not in meta["dataset_sources"]:
    meta["dataset_sources"] = list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-dreamsfp-d2"]
if CFG in ("DSWAP", "DSWAPT", "SWAPSUB", "ISOSUB"):
    assert OWNER == "rhrhrhrhrh", "swaplib is a rhrh kernel output"
    meta["kernel_sources"] = list(meta.get("kernel_sources") or []) + ["rhrhrhrhrh/enveda-exp002-swaplib"]
if CFG == "DSWAPR":   # Rafi: the same swaplib file as a private dataset (md5 1cfd926b), r2b checkpoint, training code
    assert OWNER == "rafiurrahman01", "r2b is a Rafi kernel output"
    meta["dataset_sources"] = list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code",
                                                                                 "rafiurrahman01/enveda-swaplib"]))
    meta["kernel_sources"] = list(dict.fromkeys(list(meta.get("kernel_sources") or []) + ["rafiurrahman01/enveda-exp002-dfp-v2-r2b"]))
out = (ROOT / "tmp" if OWNER == "rhrhrhrhrh" else ROOT / "EXP/EXP002/kernels") / f"probe_lean_gensub_{CFG.lower()}{'_rhrh' if OWNER == 'rhrhrhrhrh' else ''}"
out.mkdir(parents=True, exist_ok=True)
(out / f"{slug}.ipynb").write_text(json.dumps(lean, indent=1, ensure_ascii=False), encoding="utf-8")
(out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("built", out, "cells", len(lean["cells"]))
