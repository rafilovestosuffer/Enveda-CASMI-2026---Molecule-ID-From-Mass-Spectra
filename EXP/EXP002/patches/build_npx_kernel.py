"""Build the organizer-NPX validation kernels from the child-020 production notebook.

    .venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py            # SMOKE (10 molecules), all three masks
    .venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py --full     # all 250 molecules
    .venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py lib --full # one mask
    .venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py eng2bio    # engine-2 DB-route mask (expA68), SMOKE
    .venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py nospec --full --bio=ccby   # CC BY ChEBI/LMSD set
    .venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py dbdrop --full --gencfg=B   # expA84 generator config

eng2bio is never built by default; it needs reports/val/npx_contract/eng2bio_expect.json (npx_eng2bio.py expect_main) and
embeds npx_eng2bio.py. Its edits are applied only to the eng2bio notebook, so lib/nospec/dbdrop builds are unchanged.

Output: EXP/EXP002/kernels/npx_{lib,nospec,dbdrop}/, ids rafiurrahman01/enveda-exp002-npx-{mask}. GPU T4, internet off,
private. Not submission kernels; the builder never pushes.

Parent: EXP/EXP002/kernels/c020_c015_e1pc (child-020). The ranking cells (helpers, cross, within, merge, fuse, metric,
overlay, consensus) are not edited; the build asserts they equal the c020 segments production_replay.source_cells reads.
Additions, all gated on NPX_ON (= commit run, never the competition rerun):
  * a validation cell after the SMOKE switch: query set = organizer enveda-np-examples rows (manifest digest asserted),
    fold-safe check, mask purge of train.parquet (row counts asserted against kernel_expect.json), dbdrop pool drops;
  * engine 2 (dbdrop): build_pool wrapper drops metric-equivalents; subprocess timeouts 4 h -> 2 h each (runtime budget);
  * PubChem channel: fold-safe FPNet via CASMI_PC_MODELS; dbdrop rows treated as absent (env-gated runner/core patch);
  * engine 1: fold-safe FPNet bank; dbdrop window filter on the Pool;
  * stage dump of the ranking-cell inputs between the E1 run and the child-015 reorder;
  * final pass: four production asserts become logged soft failures (validation must report, not die); dbdrop also
    removes metric-equivalents from the DreaMS mass tail;
  * a last cell: key maps, in-kernel final lists for c009/c015/c020/c021 via production_replay.replay on the dump,
    list-by-list parity with the production c020 submission, scores and channel health (aggregates only).
"""
from __future__ import annotations

import copy
import importlib.util
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import npx_eng2bio as E2  # noqa: E402
import npx_nospece2 as N2  # noqa: E402
import npx_validation as NV  # noqa: E402
import production_replay as PR  # noqa: E402

PARENT = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc"
KDIR = ROOT / "EXP/EXP002/kernels"
EXPECT = ROOT / "reports/val/npx_contract/kernel_expect.json"
OWNER = "rafiurrahman01"
FOLDSAFE_DS = "dmitriigluzdov/casmi26-fold-safe-fpnet"

VAL_CELL = r'''"""npx validation (EXP002): organizer enveda-np-examples population, one mask per kernel. Commit runs only."""
NPX_MASK, NPX_SMOKE = __MASK__, __SMOKE__          # set by EXP/EXP002/patches/build_npx_kernel.py
NPX_EXPECT = __EXPECT__                            # aggregate expectations from the local data (no rows)
NPX_CODE_BLOBS = __BLOBS__                         # npx_validation.py, production_replay.py, ranking cells (zlib+b64)
NPX_BUILD = __BUILD__
import base64, zlib, shutil
import numpy as np
NPX_ON = not IS_RERUN
NPX_SUBPROC_TIMEOUT_S = 2 * 3600 if NPX_ON else 4 * 3600
NPX_FAIL, NPX_WINDOW_STATS, NPX_DROP_PIDS, NPX_TRUTH = {}, {}, None, None
NPX_OUT, NPX_SUMMARY, NPX_CODE = '/kaggle/working/npx', '/kaggle/working/npx_summary', '/kaggle/working/npx_code'
NPX_STAGE = NPX_OUT + '/stage_cache'

def NPX_soft(cond, name, detail=None):
    """Production assert in the rerun; in validation a recorded, counted failure (the run keeps going)."""
    if cond or not NPX_ON:
        return cond
    NPX_FAIL[name] = detail if isinstance(detail, (int, float, str, type(None))) else str(type(detail).__name__)
    print('npx soft failure:', name, flush=True)
    return True

if NPX_ON:
    _t0 = time.time()
    for _d in (NPX_STAGE, NPX_SUMMARY, NPX_CODE):
        os.makedirs(_d, exist_ok=True)
    for _n, _b in NPX_CODE_BLOBS.items():
        open(os.path.join(NPX_CODE, _n), 'w').write(zlib.decompress(base64.b64decode(_b)).decode('utf-8'))
    sys.path.insert(0, NPX_CODE)
    import npx_validation as NPX
    NPX_TEE = NPX.install_tee()
    _train = os.path.realpath(os.path.join(COMP, 'train.parquet'))
    _man, _lab_all, _lab, _test, _qsmi, _info = NPX.build_queries(_train, NPX.SMOKE_N if NPX_SMOKE else 0)
    assert _info['manifest_sha256'] == NPX_EXPECT['manifest_sha256'], 'query manifest differs from reports/val/npx_contract'
    _split = pd.read_parquet(find('casmi26-fold-safe-fpnet/**/split.parquet'))
    assert set(_man.inchikey14) <= set(_split.loc[_split.fold == 'np', 'inchikey14']), 'NPX not withheld by fpnet_fold0'
    NPX_TRUTH = NPX.TruthSets.from_smiles(_qsmi)          # all 250 identities, SMOKE included
    _drop, _tstats = NPX.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)
    assert _tstats['rows_dropped'] == NPX_EXPECT['train_rows_dropped'][NPX_MASK], 'train purge count differs from local'
    NPX_COMP = '/tmp/npx_comp'
    _kept = NPX.write_train(_train, os.path.join(NPX_COMP, 'train.parquet'), _drop)
    _test.to_parquet(os.path.join(NPX_COMP, 'test.parquet'), index=False)
    pd.DataFrame({'molecule_id': sorted(_lab.molecule_id), 'smiles': 'CCO'}).to_csv(
        os.path.join(NPX_COMP, 'sample_submission.csv'), index=False)
    _lab[['molecule_id', 'smiles', 'inchikey14']].to_csv(os.path.join(NPX_STAGE, 'val_labels.csv'), index=False)
    COMP = NPX_COMP
    ICE_BUDGET = 300 if NPX_SMOKE else 5400
    NPX_ENGINE1_FPNET = find('casmi26-fold-safe-fpnet/**/fpnet_fold0.pt')
    os.environ['CASMI_PC_MODELS'] = NPX_ENGINE1_FPNET
    _purge = dict(mask=NPX_MASK, smoke=NPX_SMOKE, query=_info, train=_tstats, train_rows_kept=_kept)
    if NPX_MASK == 'dbdrop':
        NPX_DROP_PIDS, _absent, _pstats = NPX.pool_drop(os.path.join(POOL_DIR, 'pool_meta.parquet'), NPX_TRUTH, workers=4)
        np.save('/tmp/npx_drop_pids.npy', NPX_DROP_PIDS)
        open('/tmp/npx_drop_keys.txt', 'w').write('\n'.join(_absent) + '\n')
        NPX_TRUTH.to_json('/tmp/npx_truth.json')
        os.environ.update(CASMI_DROP_PIDS='/tmp/npx_drop_pids.npy', CASMI_DROP_KEYS='/tmp/npx_drop_keys.txt',
                          NPX_TRUTH_JSON='/tmp/npx_truth.json', NPX_CODE=NPX_CODE,
                          NPX_ENG_AUDIT=os.path.join(NPX_SUMMARY, 'engine2_pool_drop.json'))
        _purge['engine1_pool'] = _pstats
    NPX.dump_json(os.path.join(NPX_SUMMARY, 'purge_audit.json'), _purge)
    print('npx', NPX_MASK, 'smoke' if NPX_SMOKE else 'full', '| molecules', _info['query_molecules'], '| spectra',
          _info['query_spectra'], '| train rows dropped', _tstats['rows_dropped'], f'| {time.time() - _t0:.0f}s', flush=True)
'''

DUMP_BLOCK = r'''# ---- npx validation: dump the ranking-cell inputs exactly as they are here (nothing below reads this block)
if NPX_ON:
    try:
        NPX.dump_stage(NPX_STAGE, base=BASE, pc=PC, eng=ENG, ice=ICE_SCORES, gl=GL_SCORES, e1=E1_SCORES)
        os.makedirs(NPX_OUT + '/fwd', exist_ok=True)
        shutil.copy2(ice_fuse.__file__, NPX_OUT + '/fwd/fuse.py')
        shutil.copy2(gl_fuse.__file__, NPX_OUT + '/fwd/gl_fuse.py')
        NPX.dump_json(NPX_STAGE + '/meta.json', dict(NPX_BUILD, mask=NPX_MASK, smoke=NPX_SMOKE, ICE_BUDGET=ICE_BUDGET,
            GL_BUDGET=GL_BUDGET, E1_BUDGET=1800, FUSE_N_expected=80, TOPN=TOPN, LIB_TAU=LIB_TAU, REL_TH=REL_TH,
            POP_LAM=POP_LAM, POP_UNION=POP_UNION, POOLPOP_MU=POOLPOP_MU, PC_JOIN_N=0, BASE_ICE=BASE_ICE,
            n_err=n_err, engine1_fpnet=os.path.basename(NPX_ENGINE1_FPNET),
            pc_models=os.path.basename(os.environ.get('CASMI_PC_MODELS', '')), window=NPX_WINDOW_STATS))
        print('npx stage dump written', flush=True)
    except Exception as _e:
        NPX_FAIL['stage_dump'] = NPX.safe_error(_e)
        print('npx stage dump FAILED', flush=True)
# ---- end npx dump
'''

FINAL_CELL = r'''"""npx validation: in-kernel final lists for every child from the dump (production_replay.replay), parity, scores."""
if NPX_ON:
    _cells = json.loads(zlib.decompress(base64.b64decode(NPX_CODE_BLOBS['ranking_cells.json'])).decode('utf-8'))
    import production_replay as NPX_PR
    NPX_RESULT, NPX_PARITY, NPX_HEALTH = NPX.finalize(
        out_dir=NPX_OUT, summary_dir=NPX_SUMMARY, mask=NPX_MASK, smoke=NPX_SMOKE, score_key=chem.score_key,
        metric_key=canonicalize_smiles_to_ik14, te=te, cells=_cells, replay_module=NPX_PR,
        production_csv='submission.csv', dm_paths=sorted(glob.glob('/kaggle/input/**/dreams_np_mass.npy', recursive=True)),
        truth=NPX_TRUTH, fail=NPX_FAIL, tee_counts=getattr(NPX_TEE, 'counts', None),
        extra_meta=dict(build=NPX_BUILD, runtime_total_s=round(time.time() - T0)), session_inputs=globals().get('In'))
    print(json.dumps(dict(healthy=NPX_RESULT['healthy'], parity=NPX_PARITY['c020'],
                          scores={k: v['mrr'] for k, v in NPX_RESULT['scores'].items()}), indent=1))
'''

# (anchor, replacement) applied exactly once each across code cells
PATCHES = [
    ("timeout=4 * 3600, cwd=ENG_DIR)", "timeout=NPX_SUBPROC_TIMEOUT_S, cwd=ENG_DIR)"),
    ("ENG = {}\ntry:", "if NPX_ON and NPX_MASK == 'dbdrop':   # npx: engine-2 pool drop (subprocess reads NPX_* env)\n"
                       "    NPX.patch_eng_runner_file(os.path.join(ENG_DIR, 'eng_runner.py'))\nENG = {}\ntry:"),
    ("capture_output=True, text=True, timeout=4 * 3600)", "capture_output=True, text=True, timeout=NPX_SUBPROC_TIMEOUT_S)"),
    ("open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)",
     "if NPX_ON:   # npx: env-gated fold-safe models / dbdrop pool rows\n"
     "    RUNNER = NPX.patch_pc_runner(RUNNER); CORE = NPX.patch_pc_core(CORE)\n"
     "open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)"),
    ("_FULL = glob.glob('/kaggle/input/**/casmi26-fpnet-full1/**/fpnet_full1.pt', recursive=True)   # v4m",
     "_FULL = [NPX_ENGINE1_FPNET] if NPX_ON else glob.glob('/kaggle/input/**/casmi26-fpnet-full1/**/fpnet_full1.pt', "
     "recursive=True)   # v4m; npx: fold-safe"),
    ("L = Library('work'); P = Pool('work')\n",
     "L = Library('work'); P = Pool('work')\n"
     "if NPX_ON and NPX_MASK == 'dbdrop':   # npx: dropped pool rows never enter a window\n"
     "    NPX.drop_pool_window(P, NPX_DROP_PIDS, NPX_TRUTH, NPX_WINDOW_STATS)\n"),
    ("# ---- child-015: cross-formula PubChem reorder", DUMP_BLOCK + "# ---- child-015: cross-formula PubChem reorder"),
    ("assert n_err == 0, f'Base inference errors: {n_err}'",
     "assert NPX_soft(n_err == 0, 'base_inference_errors', n_err), f'Base inference errors: {n_err}'"),
    ("assert _active <= set(map(str, ENG)), 'Engine 2 did not cover all active molecules'",
     "assert NPX_soft(_active <= set(map(str, ENG)), 'engine2_uncovered', len(_active - set(map(str, ENG)))), "
     "'Engine 2 did not cover all active molecules'"),
    ("assert _stage_meta['ice'].get('status') == 'ok', _stage_meta['ice']",
     "assert NPX_soft(_stage_meta['ice'].get('status') == 'ok', 'ice_status', _stage_meta['ice'].get('status')), "
     "_stage_meta['ice']"),
    ("    assert _stage_meta['glacier'].get('status') == 'ok', _stage_meta['glacier']",
     "    assert NPX_soft(_stage_meta['glacier'].get('status') == 'ok', 'glacier_status', "
     "_stage_meta['glacier'].get('status')), _stage_meta['glacier']"),
    ("        _mass_candidates = [s.decode() if isinstance(s, bytes) else str(s) for s in _dm_smiles[_ix]]\n",
     "        _mass_candidates = [s.decode() if isinstance(s, bytes) else str(s) for s in _dm_smiles[_ix]]\n"
     "        if NPX_ON and NPX_MASK == 'dbdrop':   # npx: metric-equivalents leave the DreaMS tail too\n"
     "            _mass_candidates = [s for s in _mass_candidates if not NPX_TRUTH.matches(s)]\n"),
]


E2_VAL = [   # (old, new) inside VAL_CELL for eng2bio
    ("    import npx_validation as NPX\n",
     "    import npx_validation as NPX\n    import npx_eng2bio as E2\n"),
    ("    _drop, _tstats = NPX.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)\n",
     "    if NPX_MASK == 'eng2bio':   # nospec train purge + dbdrop engine-1/PubChem drop; engine 2 audited only\n"
     "        _drop, NPX_DROP_PIDS, _e2 = E2.setup(train_path=_train, truth=NPX_TRUTH, pool_meta_path=os.path.join(\n"
     "            POOL_DIR, 'pool_meta.parquet'), expect=NPX_EXPECT['eng2bio'], summary_dir=NPX_SUMMARY, stage_dir=NPX_STAGE,\n"
     "            code_dir=NPX_CODE, workers=4)\n"
     "        _tstats = _e2['train']\n"
     "    else:\n"
     "        _drop, _tstats = NPX.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)\n"),
    ("    _purge = dict(mask=NPX_MASK, smoke=NPX_SMOKE, query=_info, train=_tstats, train_rows_kept=_kept)\n",
     "    _purge = dict(mask=NPX_MASK, smoke=NPX_SMOKE, query=_info, train=_tstats, train_rows_kept=_kept)\n"
     "    if NPX_MASK == 'eng2bio':\n"
     "        _purge['engine1_pool'] = _e2['engine1_pool']\n"),
]
E2_NB = [   # (old, new) in the patched notebook for eng2bio
    ("if NPX_ON and NPX_MASK == 'dbdrop':   # npx: engine-2 pool drop (subprocess reads NPX_* env)\n"
     "    NPX.patch_eng_runner_file(os.path.join(ENG_DIR, 'eng_runner.py'))\n",
     "if NPX_ON and NPX_MASK == 'eng2bio':   # npx eng2bio: engine-2 pool audited, not filtered\n"
     "    E2.patch_eng_runner_file(os.path.join(ENG_DIR, 'eng_runner.py'))\n"),
    ("if NPX_ON and NPX_MASK == 'dbdrop':   # npx: dropped pool rows never enter a window\n",
     "if NPX_ON and NPX_MASK == 'eng2bio':   # npx: dropped pool rows never enter a window (dbdrop code)\n"),
    ("        if NPX_ON and NPX_MASK == 'dbdrop':   # npx: metric-equivalents leave the DreaMS tail too\n",
     "        if NPX_ON and NPX_MASK == 'eng2bio':   # npx: metric-equivalents leave the DreaMS tail too (dbdrop code)\n"),
    ("    NPX_RESULT, NPX_PARITY, NPX_HEALTH = NPX.finalize(\n",
     "    NPX_RESULT, NPX_PARITY, NPX_HEALTH = E2.finalize(expect=NPX_EXPECT['eng2bio'],\n"),
    ("    print(json.dumps(dict(healthy=NPX_RESULT['healthy'], parity=NPX_PARITY['c020'],\n",
     "    print(json.dumps(dict(eng2db_molecules=NPX_RESULT['eng2db']['molecules'],\n"
     "                          eng2db={k: v['mrr'] for k, v in NPX_RESULT['eng2db']['scores'].items()}), indent=1))\n"
     "    print(json.dumps(dict(healthy=NPX_RESULT['healthy'], parity=NPX_PARITY['c020'],\n"),
]


N2_VAL = [   # (old, new) inside VAL_CELL for nospece2 (expA73)
    ("    import npx_validation as NPX\n",
     "    import npx_validation as NPX\n    import npx_nospece2 as N2\n"),
    ("    _drop, _tstats = NPX.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)\n",
     "    if NPX_MASK == 'nospece2':   # nospec train purge; held-out structures join the engine-2 pool (subprocess env)\n"
     "        _drop, _tstats = N2.setup(train_path=_train, truth=NPX_TRUTH, labels=_lab_all,\n"
     "            expect_rows_dropped=NPX_EXPECT['train_rows_dropped']['nospec'], summary_dir=NPX_SUMMARY,\n"
     "            code_dir=NPX_CODE, workers=4)\n"
     "    else:\n"
     "        _drop, _tstats = NPX.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)\n"),
]
N2_NB = [   # (old, new) in the patched notebook for nospece2
    ("if NPX_ON and NPX_MASK == 'dbdrop':   # npx: engine-2 pool drop (subprocess reads NPX_* env)\n"
     "    NPX.patch_eng_runner_file(os.path.join(ENG_DIR, 'eng_runner.py'))\n",
     "if NPX_ON and NPX_MASK == 'nospece2':   # npx nospece2: held-out structures join the engine-2 pool\n"
     "    N2.patch_eng_runner_file(os.path.join(ENG_DIR, 'eng_runner.py'))\n"),
    ("    NPX_RESULT, NPX_PARITY, NPX_HEALTH = NPX.finalize(\n",
     "    NPX_RESULT, NPX_PARITY, NPX_HEALTH = N2.finalize(\n"),
]


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"eng2bio anchor must occur exactly once, found {text.count(old)}: {old[:70]!r}")
    return text.replace(old, new)


def code_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


def apply_patch(nb, old, new):
    hits = [c for c in code_cells(nb) if old in "".join(c["source"])]
    total = sum("".join(c["source"]).count(old) for c in hits)
    if total != 1:
        raise ValueError(f"patch anchor must occur exactly once, found {total}: {old[:70]!r}")
    hits[0]["source"] = ["".join(hits[0]["source"]).replace(old, new)]


def segments(nb):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "nb.ipynb"
        p.write_text(json.dumps(nb), encoding="utf-8")
        return PR.source_cells(p)


BIO_DS = {"prvsiyan": "prvsiyan/chebi-lipidmaps-casmi26", "ccby": "sergiomalv/casmi-chebi-lmsd-structures"}


_gps = importlib.util.spec_from_file_location("gen_patch_npx", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_gps)
_gps.loader.exec_module(GP)
GENCFGS = GP.CONFIGS


def build(mask, smoke=True, bio="prvsiyan", gencfg=None):
    """bio='ccby' attaches the CC BY ChEBI/LMSD set (child-025) instead of prvsiyan's; code cells are unchanged, the
    kernel gets a '-ccby' slug and folder. Engine 2 then holds the train structures that are in ChEBI/LMSD.
    gencfg ('B'/'C'/'D'/'F'/'G', gen_patch.py: same values as the expA84/86/89 CPU kernels) changes ONLY engine 1's
    EngineCfg generator fields, plus for F/G one inserted cell after the v1 engine cell (fingerprint parents); the kernel
    gets a '-gen<X>' slug suffix. Ranking cells are unchanged."""
    if mask not in NV.MASKS + (E2.MASK, N2.MASK) or bio not in BIO_DS or (gencfg is not None and gencfg not in GENCFGS):
        raise ValueError((mask, bio, gencfg))
    sfx = ("" if bio == "prvsiyan" else f"-{bio}") + ("" if gencfg is None else f"-gen{gencfg}")
    meta = json.loads((PARENT / "kernel-metadata.json").read_text(encoding="utf-8"))
    parent_path = PARENT / meta["code_file"]
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    nb = copy.deepcopy(parent)
    for c in code_cells(nb):
        c.update(outputs=[], execution_count=None)
    exp = json.loads(EXPECT.read_text(encoding="utf-8"))
    expect = dict(manifest_sha256=exp["manifest_sha256"],
                  train_rows_dropped={m: exp["train"][m]["rows_dropped"] for m in NV.MASKS})
    if mask == N2.MASK:
        expect["train_rows_dropped"][N2.MASK] = expect["train_rows_dropped"][N2.TRAIN_MASK]
    if mask == E2.MASK:
        e2x = json.loads((EXPECT.parent / E2.expect_name(BIO_DS[bio])).read_text(encoding="utf-8"))
        assert e2x["manifest_sha256"] == expect["manifest_sha256"] and e2x["mask"] == E2.MASK
        assert e2x["bio_dataset"] == BIO_DS[bio], (e2x["bio_dataset"], bio)
        assert e2x["train_rows_dropped"] == expect["train_rows_dropped"][E2.TRAIN_MASK]
        expect["eng2bio"] = {k: e2x[k] for k in ("train_rows_dropped", "engine1_pool_dropped_rows", "engine1_absent_keys",
                                                 "engine2_db_identities")}
    cells = PR.source_cells(PR.NOTEBOOK)
    harness = ROOT / "EXP/EXP002/harness"
    names = (("npx_validation.py", "production_replay.py") + (("npx_eng2bio.py",) if mask == E2.MASK else ())
             + (("npx_nospece2.py",) if mask == N2.MASK else ()))
    srcs = {n: (harness / n).read_text(encoding="utf-8") for n in names}
    blobs = {n: NV.blob(t) for n, t in srcs.items()}
    blobs["ranking_cells.json"] = NV.blob(json.dumps(cells, sort_keys=True))
    build_info = dict(parent=str(parent_path.relative_to(ROOT)).replace("\\", "/"),
                      parent_sha256=hashlib.sha256(parent_path.read_bytes()).hexdigest(),
                      cells_sha256=hashlib.sha256(json.dumps(cells, sort_keys=True).encode()).hexdigest(),
                      **{f"{n}_sha256": hashlib.sha256(t.encode()).hexdigest() for n, t in srcs.items()},
                      kernel=f"{OWNER}/enveda-exp002-npx-{mask}{sfx}", **({} if bio == "prvsiyan" else dict(bio_dataset=BIO_DS[bio])),
                      **({} if gencfg is None else dict(gencfg=gencfg, gencfg_kwargs=GENCFGS[gencfg])))
    val = (VAL_CELL.replace("__MASK__", repr(mask)).replace("__SMOKE__", repr(bool(smoke)))
           .replace("__EXPECT__", repr(expect)).replace("__BLOBS__", repr(blobs)).replace("__BUILD__", repr(build_info)))
    if mask == E2.MASK:
        for old, new in E2_VAL:
            val = replace_once(val, old, new)
    if mask == N2.MASK:
        for old, new in N2_VAL:
            val = replace_once(val, old, new)
    for old, new in PATCHES:
        apply_patch(nb, old, new)
    if gencfg is not None:
        GP.apply(nb, gencfg)
    idx = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"
           and "".join(c["source"]).startswith("'''SMOKE switch:")]
    assert len(idx) == 1
    nb["cells"].insert(idx[0] + 1, dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=[val]))
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=[FINAL_CELL]))
    if mask == E2.MASK:
        for old, new in E2_NB:
            apply_patch(nb, old, new)
    if mask == N2.MASK:
        for old, new in N2_NB:
            apply_patch(nb, old, new)
    nb["cells"].insert(0, dict(cell_type="markdown", metadata={}, source=[
        f"**npx validation, mask `{mask}`{' (SMOKE: 10 molecules)' if smoke else ''}.** child-020 production pipeline "
        "on the organizer enveda-np-examples population. Not a submission kernel. See "
        "EXP/EXP002/kernels/NPX_README.md for masks, exposure table and the equality check."
        + (" eng2bio: truth kept only in engine-2 COCONUT/BIO and PubChem (expA68)." if mask == E2.MASK else "")
        + (" nospece2: nospec, truth structure in both engines' pools (expA73)." if mask == N2.MASK else "")
        + (f" Engine-2 ChEBI/LMSD set: {BIO_DS[bio]} (child-025)." if bio != "prvsiyan" else "")
        + (f" Engine-1 generator config {gencfg} {GENCFGS[gencfg]} (expA84)." if gencfg else "")]))
    for i, c in enumerate(code_cells(nb)):
        compile("".join(c["source"]), f"npx_{mask}_cell_{i}", "exec")
    assert segments(nb) == cells, "ranking cells differ from child-020"
    slug = f"enveda-exp002-npx-{mask}{sfx}"
    out = KDIR / f"npx_{mask}{sfx.replace('-', '_')}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    ds = list(dict.fromkeys(list(meta.get("dataset_sources", [])) + [FOLDSAFE_DS]))
    assert ds.count(BIO_DS["prvsiyan"]) == 1 and BIO_DS["ccby"] not in ds
    ds = [BIO_DS[bio] if d == BIO_DS["prvsiyan"] else d for d in ds]
    meta.update(id=f"{OWNER}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", is_private=True,
                enable_gpu=True, enable_tpu=False, enable_internet=False, machine_shape="NvidiaTeslaT4",
                dataset_sources=ds)
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    (out / "build_provenance.json").write_text(json.dumps(dict(build_info, mask=mask, smoke=bool(smoke), bio_dataset=BIO_DS[bio],
        gencfg=gencfg,
        status="BUILT_NOT_PUSHED"), indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    bio = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--bio=")), "prvsiyan")
    gencfg = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--gencfg=")), None)
    for m in args or NV.MASKS:
        print("built", build(m, smoke="--full" not in sys.argv, bio=bio, gencfg=gencfg))
