"""child-059 = c053-c027 + class-3 insert: the best new-generator candidate (SWAP and / or ISO, ranked by DreamsFP D2 f.z)
at final rank 2 for molecules that look like class 3 (engine 1's raw top-1 ranker score < 1.5 AND library match < 0.8).
D-2026-10-20-15. Team-account (rhrhrhrhrh) kernel only: SWAP / ISO read the substituent library from the rhrh kernel
output enveda-exp002-swaplib.

    .venv/Scripts/python.exe EXP/EXP002/children/child-059/build.py si|s|i
        si = SWAP + ISO, s = SWAP only, i = ISO only; optional 2nd arg = insert rank (default 2; 3 -> child-059b, slug suffix r3,
        D-2026-10-21-05)

Changes vs c053-c027 (asserted; every other cell byte-identical):
  (1) after the engine cell (s, si): EXP/EXP002/patches/swap_patch.py SWAP_CELL in tiered mode (products stashed per
      molecule, never ranked by engine 1), parents = 30 spectral analogs with sim >= 0.15 (the lab's), budget 5,400 s;
  (2) base-list cell: RAW_TOP1[molecule] = engine 1's raw top-1 ranker score, recorded before the pool popularity
      re-rank (the class-3 gate; same score family as sim1x scores50);
  (3) after the base-list cell (i, si): EXP/EXP002/patches/iso_patch.py ISO_CELL (isomer moves on engine 1's top-5 pool
      candidates), budget 2,400 s; then the D2 banks are freed before ICEBERG / GLACIER;
  (4) a final cell after E2R2: for gated molecules, the highest-D2 new-generator candidate not already in the list goes
      to rank 2 (list cut at 25). Any failure in a commit run raises; in the scoring rerun it keeps the E2R2 file.
Gate pass rates on sim1x (expA136): nplib c3 0.65 / c2 0.15 / c1 0.09; np c3 0.48 / c2 0.14 / c1 0.13.
Outputs: tmp/c059_c053_c027_c3<variant>_rhrh/.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
VAR = sys.argv[1] if len(sys.argv) > 1 else "si"
assert VAR in ("si", "s", "i"), VAR
RANK = int(sys.argv[2]) if len(sys.argv) > 2 else 2
assert RANK in (2, 3, 4), RANK
SFX = VAR if RANK == 2 else f"{VAR}r{RANK}"
USE_SWAP, USE_ISO = "s" in VAR, "i" in VAR
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
_a = importlib.util.spec_from_file_location("swp59", ROOT / "EXP/EXP002/patches/swap_patch.py")
SWP = importlib.util.module_from_spec(_a); _a.loader.exec_module(SWP)
_b = importlib.util.spec_from_file_location("isp59", ROOT / "EXP/EXP002/patches/iso_patch.py")
ISP = importlib.util.module_from_spec(_b); _b.loader.exec_module(ISP)
ENGINE_ANCHOR = "E = Engine(L, P, tfp, EngineCfg(generate=True), bank)"
BASE_MARK = "'''all molecules -> base lists"
BASE_INIT = "BASE, n_err = {}, 0\n"
POOLPOP = "    if POOLPOP_MU > 0 and len(scs) > 1:"
FINAL = r'''# ---- child-059 (D-2026-10-20-15): class-3 insert. Final cell, after E2R2.
USE_SWAP, USE_ISO = __USE_SWAP__, __USE_ISO__
C3_RANK, C3_TOP_TH, C3_LIB_TH = __C3_RANK__, 1.5, 0.8
_c3_strict = not bool(globals().get('IS_RERUN', True))
_c3b = None
try:
    _c3b = open('submission.csv', 'rb').read()
    _c3s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _c3tg = {}
    for _cm, _cg in te.groupby('molecule_id', sort=False):
        _cn = _cg.nm.values[np.isfinite(_cg.nm.values)]
        if len(_cn):
            _c3tg[str(_cm)] = round(float(np.median(_cn)), 5)
    _c3rows, _c3g, _c3i = [], 0, 0
    for _cm, _cv in zip(_c3s.molecule_id, _c3s.smiles):
        _ct = _cv.split(';')
        _raw = RAW_TOP1.get(str(_cm))
        _bv = BASE.get(_cm) or BASE.get(str(_cm))
        _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
        if _raw is not None and _lm is not None and _raw < C3_TOP_TH and _lm < C3_LIB_TH:
            _c3g += 1
            _cc = []
            if USE_SWAP and str(_cm) in _c3tg:
                _kk = _c3tg[str(_cm)]
                _cc += list(zip(SW_BY_TARGET.get(_kk, []), SW_FZ_BY_TARGET.get(_kk, [])))
            if USE_ISO:
                _cc += list(zip(ISO_BY_MID.get(str(_cm), []), ISO_FZ_BY_MID.get(str(_cm), [])))
            _have = {metric_identity(x) for x in _ct}
            _pick = None
            for _s, _f in sorted(_cc, key=lambda x: -x[1]):
                _mk = metric_identity(_s)
                if _mk is not None and _mk not in _have:
                    _pick = _s
                    break
            if _pick is not None:
                _ct = (_ct[:C3_RANK - 1] + [_pick] + _ct[C3_RANK - 1:])[:25]
                _c3i += 1
        _c3rows.append((_cm, ';'.join(_ct)))
    _c3r = pd.DataFrame(_c3rows, columns=['molecule_id', 'smiles'])
    assert list(_c3r.molecule_id) == list(_c3s.molecule_id) and _c3r.molecule_id.is_unique
    assert _c3r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _c3r.to_csv('submission.csv', index=False)
    print('C3_INSERT_APPLIED', json.dumps(dict(gated=_c3g, inserted=_c3i, molecules=len(_c3r), swap=USE_SWAP, iso=USE_ISO,
                                                raw_top1_median=float(np.median([v for v in RAW_TOP1.values() if v is not None]) if RAW_TOP1 else float('nan')))), flush=True)
except Exception as _c3x:
    if _c3_strict:
        raise
    if _c3b is not None:
        open('submission.csv', 'wb').write(_c3b)
    print('C3_INSERT_FAILED -> E2R2 file kept:', repr(_c3x), flush=True)
'''
FREE = ("import gc as _c3gc\nfor _n in ('_SWB', '_ISB'):\n    if _n in globals():\n        del globals()[_n]\n"
        "_c3gc.collect()\ntry:\n    torch.cuda.empty_cache()\nexcept Exception:\n    pass\nprint('child-059: D2 banks freed', flush=True)\n")

src = lambda c: "".join(c["source"])
before = json.loads(SRC.read_text(encoding="utf-8"))
nb = json.loads(SRC.read_text(encoding="utf-8"))
code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
eng = [i for i in code if ENGINE_ANCHOR in src(nb["cells"][i])]
base = [i for i in code if src(nb["cells"][i]).startswith(BASE_MARK)]
assert len(eng) == 1 and len(base) == 1 and eng[0] < base[0]
bs = src(nb["cells"][base[0]])
assert bs.count(BASE_INIT) == 1 and bs.count(POOLPOP) == 1
bs = bs.replace(BASE_INIT, BASE_INIT + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n")
bs = bs.replace(POOLPOP, "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n" + POOLPOP)
nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
ins_after_base = []
if USE_ISO:
    ins_after_base.append(mk("ISO_BUDGET_S = 2400\n" + ISP.ISO_CELL))
ins_after_base.append(mk(FREE))
for c in reversed(ins_after_base):
    nb["cells"].insert(base[0] + 1, c)
if USE_SWAP:
    nb["cells"].insert(eng[0] + 1, mk("SW_TIERED = True\nSW_N_PARENTS, SW_MIN_SIM, SW_BUDGET_S = 30, 0.15, 5400\n" + SWP.SWAP_CELL))
last = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"][-1]
assert "e2r2" in src(nb["cells"][last]).lower(), "the base's last code cell must be the E2R2 cell"
nb["cells"].append(mk(FINAL.replace("__C3_RANK__", str(RANK)).replace("__USE_SWAP__", str(USE_SWAP)).replace("__USE_ISO__", str(USE_ISO))))
nb["cells"][0]["source"] = (f"child-059 ({VAR}): c053-c027 + class-3 insert (best {'SWAP+ISO' if VAR == 'si' else 'SWAP' if VAR == 's' else 'ISO'} "
                            "candidate by D2 at rank 2 for molecules gated as class 3; D-2026-10-20-15). Everything else is c053-c027."
                            "\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
n_new = len(nb["cells"]) - len(before["cells"])
assert n_new == (1 if USE_SWAP else 0) + len(ins_after_base) + 1, n_new
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in "".join(c["source"]).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))),
                "cell", "exec")
old_src = [src(c) for c in before["cells"]]
kept = sum(1 for c in nb["cells"] if src(c) in old_src)
assert kept == len(before["cells"]) - 2, (kept, len(before["cells"]))     # header and base-list cell changed
meta0 = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
slug = f"enveda-exp002-c059-c053-c027-c3{SFX}"
m = dict(meta0, id=f"rhrhrhrhrh/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
         dataset_sources=list(dict.fromkeys(list(meta0["dataset_sources"]) + ["ahmedberatozer/casmi26-dreamsfp-d2"])),
         kernel_sources=list(dict.fromkeys(list(meta0.get("kernel_sources") or []) + ["rhrhrhrhrh/enveda-exp002-swaplib"])))
out = ROOT / "tmp" / f"c059_c053_c027_c3{SFX}_rhrh"
out.mkdir(parents=True, exist_ok=True)
(out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
(out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
print("built", out, "| new cells", n_new, "| base-list cell patched")
