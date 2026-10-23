"""child-068 = child-066 with SWAP products added only for molecules the class-3 gate flags (D-2026-10-23-08).

child-066 adds up to 100 SWAP products to engine 1's candidates for EVERY molecule; generated candidates added to every
molecule have cost class 1 / 2 before (config D in the full pipeline: child-042 -0.007 public). child-068 runs engine 1
twice for gated molecules only: pass 1 without SWAP; if engine 1's raw top-1 ranker score < 1.5 AND library match < 0.8
(child-059's gate, same score family: max of rank_score over the candidates, before the pool popularity re-rank) the
molecule is re-run with SWAP active and the SWAP run's lists are used. V1FE.run resets its recording hooks at every call
(hooks_v1.reset), so the second pass carries no state from the first. Nothing else changes; every existing cell of
child-066 is byte-identical (asserted); two cells are added: the gate wrapper right after the SWAP cell and a stats line
right after the base-list cell.

    .venv/Scripts/python.exe EXP/EXP002/children/child-068/build.py
Output: EXP/EXP002/kernels/c068_c060b_swapg_r2b/ (Rafi account: r2b is a Rafi kernel output).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c066_c060b_swap_r2b"
GATE = '''# ---- child-068 (D-2026-10-23-08): SWAP products only for molecules the class-3 gate flags (two-pass engine 1)
C68_TOP_TH, C68_LIB_TH = 1.5, 0.8                # child-059's gate
SW_ACTIVE = [False]
_C68_GEN_SWAP = E.generate                       # child-066's SWAP generator (engine 1's generator + SWAP products)
def _c68_generate(analogs, target, exclude_keys):
    if SW_ACTIVE[0]:
        return _C68_GEN_SWAP(analogs, target, exclude_keys)
    return _SGEN0(analogs, target, exclude_keys)     # engine 1's own generator only
E.generate = _c68_generate
_C68_V0 = V.run
C68_STATS = dict(molecules=0, gated=0, rerun_failed=0)
def _c68_v_run(spectra, target, *a, **kw):
    SW_ACTIVE[0] = False
    r = _C68_V0(spectra, target, *a, **kw)
    C68_STATS['molecules'] += 1
    try:
        C_, X_, F_, names_, info_ = r[:5]
        if len(C_.pid):
            top1 = float(np.max(rank_score(np.concatenate([X_, F_], 1), list(FEATURES) + list(names_))))
            if top1 < C68_TOP_TH and float(info_.get('lib_max', 0.0)) < C68_LIB_TH:
                SW_ACTIVE[0] = True
                try:
                    r = _C68_V0(spectra, target, *a, **kw)
                    C68_STATS['gated'] += 1
                except Exception as _e:
                    C68_STATS['rerun_failed'] += 1
                    print('child-068 SWAP re-run failed', repr(_e), flush=True)
                    SW_ACTIVE[0] = False
                    r = _C68_V0(spectra, target, *a, **kw)
                finally:
                    SW_ACTIVE[0] = False
    except Exception as _e:
        print('child-068 gate failed', repr(_e), flush=True)
    return r
V.run = _c68_v_run
print('child-068 gated SWAP: top1 <', C68_TOP_TH, 'and lib_max <', C68_LIB_TH, flush=True)
'''
STATS = "print('C068_GATE', json.dumps(dict(C68_STATS, swap=dict(_SW_STATS), swap_seconds=round(_SW_T['used']))), flush=True)\n"
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    sw = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and src(c).startswith("SW_N_PARENTS, SW_MIN_SIM, SW_BUDGET_S = 30")]
    bl = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and src(c).startswith("'''all molecules -> base lists")]
    assert len(sw) == 1 and len(bl) == 1 and sw[0] < bl[0], (sw, bl)
    assert "E.generate = _sw_generate" in src(nb["cells"][sw[0]]) and "_SGEN0" in src(nb["cells"][sw[0]])
    assert "V.run(spectra, target)" in src(nb["cells"][bl[0]])
    nb["cells"].insert(bl[0] + 1, mk(STATS))
    nb["cells"].insert(sw[0] + 1, mk(GATE))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-068:** child-066 with SWAP products added only for molecules engine 1's class-3 gate "
                                 "flags (raw top-1 < 1.5 AND library match < 0.8; two-pass engine 1); D-2026-10-23-08.\n\n"
                                 + src(nb["cells"][md])).splitlines(keepends=True)
    assert len(nb["cells"]) == len(before["cells"]) + 2
    old = [src(c) for c in before["cells"]]
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 1   # only the first markdown changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c068-c060b-swapg-r2b"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    out = ROOT / "EXP/EXP002/kernels/c068_c060b_swapg_r2b"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]))


def build_k4_forced():
    """k4 dry run (never submitted): child-068 with the gate forced open (every molecule re-run with SWAP) so the 12 smoke
    molecules exercise the two-pass path, and D2 standing in for r2b as the SWAP ranker (k4 cannot attach r2b)."""
    import importlib.util
    _s = importlib.util.spec_from_file_location("k4t", ROOT / "EXP/EXP002/children/k4_timing/build.py")
    K4 = importlib.util.module_from_spec(_s); _s.loader.exec_module(K4)
    src_dir = ROOT / "EXP/EXP002/kernels/c068_c060b_swapg_r2b"
    nb = json.loads(next(src_dir.glob("*.ipynb")).read_text(encoding="utf-8"))
    meta = json.loads((src_dir / "kernel-metadata.json").read_text(encoding="utf-8"))
    sw = [c for c in nb["cells"] if c["cell_type"] == "code" and src(c).startswith("SW_N_PARENTS, SW_MIN_SIM, SW_BUDGET_S = 30")]
    assert len(sw) == 1
    s = src(sw[0]); a = s.index("# child-054: DreamsFP-v2"); b = s.index("print('child-066 SWAP ranker r2b:'"); e = s.index("\n", b) + 1
    sw[0]["source"] = (s[:a] + K4.D2_BLOCK + s[e:]).splitlines(keepends=True)
    gt = [c for c in nb["cells"] if c["cell_type"] == "code" and src(c).startswith("# ---- child-068 (D-2026-10-23-08)")]
    assert len(gt) == 1 and src(gt[0]).count("C68_TOP_TH, C68_LIB_TH = 1.5, 0.8") == 1
    gt[0]["source"] = src(gt[0]).replace("C68_TOP_TH, C68_LIB_TH = 1.5, 0.8",
                                         "C68_TOP_TH, C68_LIB_TH = 99.0, 99.0   # k4 DRY RUN: gate forced open").splitlines(keepends=True)
    assert "r2b_s18000" not in json.dumps(nb)
    slug = "enveda-exp002-c068-forced-k4"
    ds = [d for d in meta["dataset_sources"] if d != "rafiurrahman01/enveda-swaplib"]
    m = dict(meta, id=f"shahedtheboss/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", kernel_sources=[],
             dataset_sources=ds + ["ahmedberatozer/casmi26-dreamsfp-d2", "shahedtheboss/enveda-swaplib"])
    out = ROOT / "tmp/k4_c068_forced"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug)


if __name__ == "__main__":
    import sys
    build_k4_forced() if (len(sys.argv) > 1 and sys.argv[1] == "k4forced") else build()
