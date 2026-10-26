"""child-080 (D-2026-10-26-05): keep the fused list (child-060b) and put engine 1's own top-3 GENERATED candidates from a
SWAP-enabled second pass at ranks 2-4 for the molecules the class-3 gate flags.

Diagnosis behind it (26 Oct, real-test probes): the score is ~top-1 accuracy (c027: top-1-only 0.417 vs full 0.454);
recall@25 is ~half; the only real-test source of the missing novel truths is engine 1's generated set with SWAP products
(lean-DSWAP 0.042 ~ 5.3 molecules, engine-1 order; r2b order halves it), and those truths are not at generated rank 1
(G1G 0.007, G1UD 0.000) while the fused top-1 is right on ~24 gated molecules (F1G 0.188). So: never touch rank 1; give
the generated set ranks 2-4, in engine 1's order. Every earlier try broke one of these (c066 rank-1 decoys -0.050;
c064b one product, r2b order, rank 3 +0.001; c077 / c079 top-1 locks closed).

Built from child-068's notebook (= child-066 cells + its two-pass gate). The gate cell is replaced: pass 1 (engine 1's own
generator) is RETURNED unchanged, so BASE and the fusion are child-060b's; for gated molecules (raw top-1 < 1.5 AND library
match < 0.8, child-059's gate) pass 2 runs with SWAP active and only records its generated candidates (pid < 0) in
rank_score order, keyed by target mass. One cell after the v18 receipt inserts up to C80_K = 3 of them (only structures whose
metric identity is not already in the list) at ranks 2, 3, 4; the list is cut to 25.
    .venv/Scripts/python.exe EXP/EXP002/children/child-080/build.py
Output: EXP/EXP002/kernels/c080_c068_gen3_r2/ (rhrh after children/to_rhrh.py).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c068_c060b_swapg_r2b"
RECEIPT_MARK = "V43_DATASET_SOURCES = "
GATE_OLD_HEAD = "# ---- child-068 (D-2026-10-23-08): SWAP products only for molecules the class-3 gate flags (two-pass engine 1)"
GATE = '''# ---- child-080 (D-2026-10-26-05): two-pass engine 1 for gated molecules; pass 1 is RETURNED (fusion = child-060b), pass 2
# (SWAP active) only records its generated candidates in engine 1's order for the rank 2-4 insert after the receipt.
C80_TOP_TH, C80_LIB_TH, C80_NREC = 1.5, 0.8, 10    # child-059's gate; generated candidates recorded per gated molecule
SW_ACTIVE = [False]
_C80_GEN_SWAP = E.generate                       # child-066's SWAP generator (engine 1's generator + SWAP products)
def _c80_generate(analogs, target, exclude_keys):
    if SW_ACTIVE[0]:
        return _C80_GEN_SWAP(analogs, target, exclude_keys)
    return _SGEN0(analogs, target, exclude_keys)     # engine 1's own generator only
E.generate = _c80_generate
_C80_V0 = V.run
C80_GEN = {}                                      # round(target, 5) -> [(smiles, key), ...] engine-1 order, generated only
C80_STATS = dict(molecules=0, gated=0, recorded=0, rerun_failed=0)
def _c80_v_run(spectra, target, *a, **kw):
    SW_ACTIVE[0] = False
    r = _C80_V0(spectra, target, *a, **kw)
    C80_STATS['molecules'] += 1
    try:
        C_, X_, F_, names_, info_ = r[:5]
        if len(C_.pid):
            top1 = float(np.max(rank_score(np.concatenate([X_, F_], 1), list(FEATURES) + list(names_))))
            if top1 < C80_TOP_TH and float(info_.get('lib_max', 0.0)) < C80_LIB_TH:
                C80_STATS['gated'] += 1
                SW_ACTIVE[0] = True
                try:
                    r2 = _C80_V0(spectra, target, *a, **kw)
                    C2, X2, F2, n2 = r2[0], r2[1], r2[2], r2[3]
                    if len(C2.pid):
                        s2 = rank_score(np.concatenate([X2, F2], 1), list(FEATURES) + list(n2))
                        got, seen = [], set()
                        for i in np.argsort(-s2, kind='stable'):
                            if int(C2.pid[i]) >= 0 or C2.key[i] in seen:
                                continue
                            seen.add(C2.key[i]); got.append((C2.smiles[i], C2.key[i]))
                            if len(got) >= C80_NREC:
                                break
                        if got:
                            C80_GEN[round(float(target), 5)] = got; C80_STATS['recorded'] += 1
                except Exception as _e:
                    C80_STATS['rerun_failed'] += 1
                    print('child-080 SWAP pass failed', repr(_e), flush=True)
                finally:
                    SW_ACTIVE[0] = False
    except Exception as _e:
        print('child-080 gate failed', repr(_e), flush=True)
    return r                                      # pass 1: BASE and the fusion stay child-060b's
V.run = _c80_v_run
print('child-080 gated SWAP record: top1 <', C80_TOP_TH, 'and lib_max <', C80_LIB_TH, flush=True)
'''
INSERT = '''# ---- child-080 (D-2026-10-26-05): engine 1's top generated (SWAP pass) candidates at ranks 2-4 for gated molecules. After the receipt.
C80_K, C80_FIRST = 3, 2
_c80_strict = not bool(globals().get('IS_RERUN', True))
_c80b = None
try:
    _c80b = open('submission.csv', 'rb').read()
    _c80s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _c80tg = {}
    for _cm, _cg in te.groupby('molecule_id', sort=False):
        _cn = _cg.nm.values[np.isfinite(_cg.nm.values)]
        if len(_cn):
            _c80tg[str(_cm)] = round(float(np.median(_cn)), 5)
    _c80rows, _c80m, _c80n = [], 0, 0
    for _cm, _cv in zip(_c80s.molecule_id, _c80s.smiles):
        _ct = _cv.split(';')
        _g = C80_GEN.get(_c80tg.get(str(_cm)))
        if _g:
            _have = {metric_identity(x) for x in _ct}
            _new = []
            for _s, _k in _g:
                _mk = metric_identity(_s)
                if _mk is not None and _mk not in _have:
                    _new.append(_s); _have.add(_mk)
                if len(_new) >= C80_K:
                    break
            if _new:
                _ct = (_ct[:C80_FIRST - 1] + _new + _ct[C80_FIRST - 1:])[:25]
                _c80m += 1; _c80n += len(_new)
        _c80rows.append((_cm, ';'.join(_ct)))
    _c80r = pd.DataFrame(_c80rows, columns=['molecule_id', 'smiles'])
    assert list(_c80r.molecule_id) == list(_c80s.molecule_id) and _c80r.molecule_id.is_unique
    assert _c80r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _c80r.to_csv('submission.csv', index=False)
    print('C80_GEN_APPLIED', json.dumps(dict(C80_STATS, molecules_inserted=_c80m, candidates_inserted=_c80n, k=C80_K)), flush=True)
except Exception as _c80x:
    if _c80_strict:
        raise
    if _c80b is not None:
        open('submission.csv', 'wb').write(_c80b)
    print('C80_GEN_FAILED -> child-060b file kept:', repr(_c80x), flush=True)
'''
MSG = ("exp002 child-080 = child-060b fused list + engine 1's top-3 generated candidates from a SWAP second pass at ranks 2-4 "
       "for class-3-gated molecules (rank 1 untouched, engine-1 order); D-2026-10-26-05")
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb = json.loads(next(SRC_DIR.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    g = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and src(c).startswith(GATE_OLD_HEAD)]
    rec = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and src(c).startswith(RECEIPT_MARK)]
    assert len(g) == 1 and len(rec) == 1 and g[0] < rec[0]
    cells[g[0]]["source"] = GATE.splitlines(keepends=True)
    cells.insert(rec[0] + 1, mk(INSERT))
    stats = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "C68_STATS" in src(c)]
    for i in stats:                                   # child-068's stats line refers to its own counters
        cells[i]["source"] = src(cells[i]).replace("C68_STATS", "C80_STATS").splitlines(keepends=True)
    for c in cells:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    assert not any("C68_" in src(c) for c in cells if c["cell_type"] == "code")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c080-c068-gen3-r2"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    out = ROOT / "EXP/EXP002/kernels/c080_c068_gen3_r2"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    (out / "message.txt").write_text(MSG, encoding="utf-8")
    print("built", out.relative_to(ROOT), m["id"], "| stats cells patched", len(stats))


if __name__ == "__main__":
    build()
