"""child-057 = c053-c027 + DreamsFP D2 f.z as the forward-model GAP re-rank (D-2026-10-19-08 / D-2026-10-20-03: the
dfpgap replay passed with D2: lib +0.0027, dbdrop +0.0093, nospece2 -0.0020, pooled +0.0033, no panel CI below 0).

    .venv/Scripts/python.exe EXP/EXP002/children/child-057/build.py

Changes vs c053-c027 (asserted; every other cell byte-identical):
  (1) ICE/GL stage cell, before the base-list loop (ICEBERG / GLACIER have finished): D2 molecule logits (the PubChem
      channel's recipe: 0.5 * (mean per-spectrum + mean per-mode merged logits), test.parquet spectra) and f.z for every
      BASE (top 60) U PubChem U engine-2 candidate -> E1_SCORES = {molecule: {smiles: f.z}}. Any failure -> E1_SCORES = {}
      -> c053-c027 behaviour.
  (2) metric-fusion and consensus cells: child-028's e1gap edit verbatim (c027_stack_study E1_DEF / E1_BRANCH, the cells
      the replay ran): a gap molecule (no GLACIER, no finite ICEBERG) with D2 scores is reranked by D2 (weight 1) instead
      of FragGap; FragGap stays the fallback. No lock, no D2 next to GLACIER / ICEBERG.
  (3) kernel metadata: + ahmedberatozer/casmi26-dreamsfp-d2.
Outputs: EXP/EXP002/kernels/c057_c053_c027_d2gap (Rafi id) and tmp/c057_c053_c027_d2gap_rhrh.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import c027_stack_study as S  # noqa: E402

CFG = S.VARIANTS["e1gap"]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
D2_DS = "ahmedberatozer/casmi26-dreamsfp-d2"
LOOP = "for m in list(BASE):\n"
FRAG_ELIF = "        elif (not _gl and FRAG_GAP.get(_mid)\n"
D2_BLOCK = r'''# ---- child-057: DreamsFP D2 f.z for the forward-model gap re-rank (D-2026-10-19-08 / D-2026-10-20-03)
E1_SCORES = {}
try:
    _t57 = time.time()
    _d2p = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))
    assert _d2p, 'dreamsfp_d2.pt not attached'
    sys.path.insert(0, os.path.dirname(_d2p[0]))
    import dreams_model as _dm57
    _dm57.patch_fpnet_load_model()
    from casmi.spectra import merge_spectra as _mg57
    _bank57 = fpnet.ModelBank([_d2p[0]], device=dev)
    def _z57(spectra):
        its = []
        for s in spectra:
            pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
            ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
            its.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                            ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                            n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
        itm = []
        for md in (1, -1):
            grp = [s for s in spectra if s['mode'] == md]
            if not grp:
                continue
            mm, ii = _mg57([(s['mz'], s['it']) for s in grp])
            prec = float(np.median([s['prec'] for s in grp]))
            pm, pi = fpnet.prep_peaks(mm, ii, prec)
            ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
            ads = [s['adduct'] for s in grp]; ad = max(ads, key=ads.count)
            itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
        zs, _ = _bank57.logits_el(its); zm, _ = _bank57.logits_el(itm)
        return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)
    _fpc57 = {}
    for _m57, _sub57 in te.groupby('molecule_id', sort=False):
        _sp57 = []
        for r in _sub57.itertuples():
            ce = r.collision_energy_ev
            ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
            _sp57.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                              mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct, prec=float(r.precursor_mz),
                              ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
        if not _sp57:
            continue
        _zz57 = _z57(_sp57[:16])
        _b57 = BASE.get(_m57) or BASE.get(str(_m57))
        _p57 = (PC.get(_m57) or PC.get(str(_m57)) or {}) if isinstance(PC, dict) else {}
        _e57 = (ENG.get(_m57) or ENG.get(str(_m57)) or {}) if isinstance(ENG, dict) else {}
        _c57 = [s for s in dict.fromkeys(list(_b57[0] if _b57 else []) + list(_p57.get('pc') or []) + list(_e57.get('smiles') or []))
                if isinstance(s, str) and s and s != 'CCO']
        _sc57 = {}
        for s in _c57:
            if s not in _fpc57:
                f = chem.raw_fingerprint(s)
                _fpc57[s] = None if f is None else f[P.bits].astype(np.float32)
            f = _fpc57[s]
            _sc57[s] = None if f is None else float(f @ _zz57)
        E1_SCORES[str(_m57)] = _sc57
    del _bank57
    gc.collect(); torch.cuda.empty_cache()
    print('child-057 D2 molecules scored', len(E1_SCORES), f'{time.time() - _t57:.0f}s', flush=True)
except Exception as _x57:
    E1_SCORES = {}
    print('child-057 D2 FAILED -> c053-c027 behaviour:', repr(_x57), flush=True)
# ---- end child-057 D2
'''

src = lambda c: "".join(c["source"])
nb = json.loads(SRC.read_text(encoding="utf-8"))
before = json.loads(SRC.read_text(encoding="utf-8"))
code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
stage = [i for i in code if "def gl_of(m):" in src(nb["cells"][i])]
ov = [i for i in code if "def metric_fusion(" in src(nb["cells"][i])]
co = [i for i in code if "def consensus_backfill(" in src(nb["cells"][i])]
assert len(stage) == len(ov) == len(co) == 1
s = src(nb["cells"][stage[0]])
assert s.count(LOOP) == 1 and "E1_SCORES" not in s
nb["cells"][stage[0]]["source"] = s.replace(LOOP, D2_BLOCK + LOOP).splitlines(keepends=True)
head = (f"USE_E1 = True\nE1_LOCK = {CFG.get('lock', False)}\nE1_FRAG = {CFG.get('e1frag', False)}\n"
        f"E1_ALL = {CFG.get('e1all', False)}   # child-057 (D2 gap, e1gap cells)\n")
for i in (ov[0], co[0]):
    t = src(nb["cells"][i])
    assert t.count(S.GL_DEF) == 1 and t.count(FRAG_ELIF) == 1 and t.count(S.GL_CALL) == 1
    t = t.replace(S.GL_DEF, S.E1_DEF).replace(FRAG_ELIF, S.E1_BRANCH + FRAG_ELIF)
    nb["cells"][i]["source"] = (head + t).splitlines(keepends=True)
nb["cells"][0]["source"] = ("child-057: c053-c027 + DreamsFP D2 f.z as the forward-model gap re-rank (dfpgap, "
                            "D-2026-10-20-03). Everything else is c053-c027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert len(nb["cells"]) == len(before["cells"]) and changed == sorted([0, stage[0], ov[0], co[0]]), changed
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in "".join(c["source"]).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))),
                "cell", "exec")
meta0 = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
assert D2_DS not in meta0["dataset_sources"]
for owner, out in (("rafiurrahman01", ROOT / "EXP/EXP002/kernels/c057_c053_c027_d2gap"),
                   ("rhrhrhrhrh", ROOT / "tmp/c057_c053_c027_d2gap_rhrh")):
    slug = "enveda-exp002-c057-c053-c027-d2gap"
    m = dict(meta0, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=list(meta0["dataset_sources"]) + [D2_DS])
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out, "| changed cells", changed)
