"""child-069 = child-066 + engine 1's generated top-1 kept at final rank 1 (D-2026-10-23-09).

sim1x (engine 1's out-of-fold lists, 10,821 queries): engine 1's top-1 is a generated candidate for 25-31 % of class-3
queries and for only 0.4-0.8 % of class-1/2 queries; when it is, it is right 50 % of the time (59 % at raw ranker score
>= 1.0, 74 % at >= 2.0; class 1/2: 0 right of 30). In the v19 pipeline engine 1's list is fused with engine 2's by
weighted reciprocal rank (engine-1 side 1/(3+r), engine 2 0.6/(3+r)); a generated candidate only engine 1 holds (0.25 at
rank 1) loses to engine 1's rank-2 pool candidate whenever engine 2 holds it in its top 8, and to engine 2's top-1
whenever engine 1 holds it in its top 6, so a right generated top-1 can be pushed down. child-069 restores it: for
molecules whose engine-1 slot 0 is generated (BASE form tag '|gen'; generated keep their slots through the popularity
re-rank) and whose raw top-1 ranker score >= C69_TH = 1.0, that structure goes to final rank 1 (moved if present,
otherwise inserted, the list kept at 25). Cells: child-066's, byte-identical, plus child-059's RAW_TOP1 edit of the
base-list cell (taken verbatim from its builder) and one final cell right after the v18 receipt cell (V43_DATASET_SOURCES),
as child-063 places its insert. Rafi account (r2b).

    .venv/Scripts/python.exe EXP/EXP002/children/child-069/build.py [k4diag]
        k4diag: k4 full-size diagnostic copy (IS_RERUN forced, D2 standing in for r2b) -> tmp/k4_t_c069_d2_full
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c066_c060b_swap_r2b"

ON_C068 = "c068" in sys.argv[1:]   # D-2026-10-26-02: the same cells rebased on child-068 (after its reading)
if ON_C068:
    SRC_DIR = ROOT / "EXP/EXP002/kernels/c068_c060b_swapg_r2b"
_t = ast.parse((ROOT / "EXP/EXP002/children/child-059/build.py").read_text(encoding="utf-8"))
L59 = {t.id: ast.literal_eval(n.value) for n in _t.body if isinstance(n, ast.Assign) for t in n.targets
       if getattr(t, "id", None) in ("BASE_MARK", "BASE_INIT", "POOLPOP")}
RECEIPT_MARK = "V43_DATASET_SOURCES = "
LOCK = '''# ---- child-069 (D-2026-10-23-09): engine 1's generated top-1 kept at final rank 1 (raw ranker score >= C69_TH)
C69_TH = 1.0
_s69 = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
C69_STATS = dict(gen_top1=0, eligible=0, already_top=0, moved=0, inserted=0, moved_from=[])
_r69 = []
for _mid, _sm in zip(_s69.molecule_id, _s69.smiles):
    _lst = [x for x in str(_sm).split(';') if x and x != 'CCO']
    _g = GEN_TOP1.get(str(_mid))                 # engine 1's raw top-1 when generated (recorded in the base-list cell)
    if _g:
        C69_STATS['gen_top1'] += 1
        _raw = RAW_TOP1.get(str(_mid))
        if _raw is not None and _raw >= C69_TH:
            C69_STATS['eligible'] += 1
            _gk = chem.score_key(_g)
            _ks = [chem.score_key(x) for x in _lst]
            if _ks and _gk is not None and _ks[0] == _gk:
                C69_STATS['already_top'] += 1
            elif _gk is not None and _gk in _ks:
                _i = _ks.index(_gk); C69_STATS['moved_from'].append(_i + 1)
                _lst = [_lst[_i]] + _lst[:_i] + _lst[_i + 1:]; C69_STATS['moved'] += 1
            elif _gk is not None:
                _lst = [_g] + _lst[:24]; C69_STATS['inserted'] += 1
    _r69.append((_mid, ';'.join(_lst[:25]) if _lst else 'CCO'))
_f69 = pd.DataFrame(_r69, columns=['molecule_id', 'smiles'])
assert len(_f69) == len(_s69) and _f69.molecule_id.is_unique and _f69.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25).all()
_f69.to_csv('submission.csv', index=False)
print('C069_LOCK', json.dumps(C69_STATS), flush=True)
'''
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build_nb():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(RECEIPT_MARK)]
    assert len(base) == 1 and len(rec) == 1 and base[0] < rec[0], (base, rec)
    bs = src(nb["cells"][base[0]])
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n"
                    "GEN_TOP1 = {}   # child-069: engine 1's raw top-1 SMILES when it is a generated candidate (pid < 0)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n"
                    "    GEN_TOP1[str(mid)] = smis[0] if (pids_ and pids_[0] < 0) else None   # child-069 (BASE is rewritten later)\n"
                    + L59["POOLPOP"])
    assert "pids_.append(int(C.pid[i]))" in bs
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(rec[0] + 1, mk(LOCK))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-069:** child-066 + engine 1's generated top-1 kept at final rank 1 when its raw ranker "
                                 "score >= 1.0 (the fusion can push it down); D-2026-10-23-09.\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    old = [src(c) for c in before["cells"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 2   # markdown + base-list cell changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    return nb, json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))


def write(nb, m, out, slug):
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(dict(m, code_file=f"{slug}.ipynb"), indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]))


def build():
    nb, meta = build_nb()
    slug = "enveda-exp002-c069b-c068-gentop1-r2b" if ON_C068 else "enveda-exp002-c069-c066-gentop1-r2b"
    write(nb, dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " ")),
          ROOT / ("EXP/EXP002/kernels/c069b_c068_gentop1_r2b" if ON_C068 else "EXP/EXP002/kernels/c069_c066_gentop1_r2b"), slug)


def build_k4diag():
    """k4 full-size diagnostic (never submitted): IS_RERUN forced (whole visible test, rerun budgets) and D2 standing in
    for r2b as SWAP pre-selection, so C069_LOCK reports how often the fusion displaced engine 1's generated top-1."""
    _s = importlib.util.spec_from_file_location("k4t", ROOT / "EXP/EXP002/children/k4_timing/build.py")
    K4 = importlib.util.module_from_spec(_s); _s.loader.exec_module(K4)
    nb, meta = build_nb()
    sw = [c for c in nb["cells"] if c["cell_type"] == "code" and src(c).startswith("SW_N_PARENTS, SW_MIN_SIM, SW_BUDGET_S = 30")]
    assert len(sw) == 1
    s = src(sw[0]); a = s.index("# child-054: DreamsFP-v2"); b = s.index("print('child-066 SWAP ranker r2b:'"); e = s.index("\n", b) + 1
    sw[0]["source"] = (s[:a] + K4.D2_BLOCK + s[e:]).splitlines(keepends=True)
    K4.force_rerun(nb)
    assert "r2b_s18000" not in json.dumps(nb)
    slug = "enveda-exp002-t-c069-d2-full-k4"
    ds = [d for d in meta["dataset_sources"] if d != "rafiurrahman01/enveda-swaplib"]
    m = dict(meta, id=f"shahedtheboss/{slug}", title=slug.replace("-", " "), kernel_sources=[],
             dataset_sources=ds + ["ahmedberatozer/casmi26-dreamsfp-d2", "shahedtheboss/enveda-swaplib"])
    write(nb, m, ROOT / "tmp/k4_t_c069_d2_full", slug)


if __name__ == "__main__":
    build_k4diag() if "k4diag" in sys.argv[1:] else build()
