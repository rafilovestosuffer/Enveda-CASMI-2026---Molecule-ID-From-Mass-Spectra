"""child-003: v18 fork (parent c001, public 0.433) with one lever: the PubChem join.

    python EXP/EXP002/children/child-003/build.py

The PubChem-only channel lists 50 structures instead of 25. The first 50 enter the v1 engine as extra candidates and the
public ranker places them like any other candidate (vendor/fork_src/pc_join.py, the v4n-0.421 lineage wiring of the
validation notebook val_fold0np_nospec_fs). Settings: PC_JOIN_N 50, PC_JOIN_MAX_LIB 0.7 (no injection when the engine's
lib_max >= 0.7), order 'first'. The 25-long PubChem list that v18's ICEBERG step and gated merge read is the first 25
of the deep list, i.e. exactly v18's list.

Fallback on the scoring rerun: join setup fails -> v18 engine; record building fails -> no injection for that molecule;
joined engine run fails -> the molecule is re-run without injection. Commit runs (smoke, 12 library-hit molecules) join
every molecule ungated and raise on any join error, so a bug fails the commit before a submit.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v18_child import ROOT, build  # noqa: E402

PC_JOIN_SRC = (ROOT / "vendor" / "fork_src" / "pc_join.py").read_text(encoding="utf-8").replace("\r\n", "\n")

# cell 03: the knobs, next to v18's other constants
P_KNOBS = (
    "LIB_TAU, REL_TH = 0.9, 600.0",
    "LIB_TAU, REL_TH = 0.9, 600.0\n"
    "PC_JOIN_N, PC_JOIN_MAX_LIB, PC_JOIN_ORDER = 50, 0.7, 'first'   # child-003: PubChem join (v4n-0.421 lineage)",
)

# cell 09: the PubChem channel lists max(25, PC_JOIN_N) structures. probe_core2 hard-codes K = 25; the popularity probe of
# V17_PATCH reads the same module-level K, and both walk the same order and stop at K, so the first 25 of the deep list
# equal v18's list.
P_DEPTH = (
    "open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)",
    r"""_K_OLD, _K_NEW = '\nK = 25\n', f'\nK = {max(25, PC_JOIN_N)}   # child-003: deep list for the PubChem join\n'
if CORE.count(_K_OLD) == 1:
    _CORE_RUN = CORE.replace(_K_OLD, _K_NEW)
else:                                          # child-003: cannot deepen the list -> no join, v18 channel
    print('child-003: K line of probe_core2 not found -> PC join off'); PC_JOIN_N = 0; _CORE_RUN = CORE
open('/kaggle/working/probe_core2.py', 'w').write(_CORE_RUN + V17_PATCH)""",
)

# cell 09: keep the deep list for the join, cut PC back to v18's 25 for ICEBERG and the gated merge
P_DEEP = (
    "print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')",
    """PC_DEEP = {}                                   # child-003: the join reads the deep list ...
if PC_JOIN_N > 0:
    try:
        for _m, _p in PC.items():
            PC_DEEP[_m] = dict(pc=list(_p['pc']), pc_fz=list(_p['pc_fz']), pc_keys=list(_p['pc_keys']), best_pool_fz=_p.get('best_pool_fz'))
    except Exception as e:
        print('PC DEEP LISTS FAILED -> no join:', repr(e)); PC_DEEP = {}
for _p in PC.values():                         # ... ICEBERG and the gated merge see the first 25, as in v18
    for _k in ('pc', 'pc_fz', 'pc_keys'):
        if isinstance(_p.get(_k), list):
            _p[_k] = _p[_k][:25]
print('pubchem lists', len(PC), f'{time.time()-T0:.0f}s')
print('child-003: deep lists for the join', len(PC_DEEP), '| depth', max([len(v['pc']) for v in PC_DEEP.values()] or [0]))""",
)

# cell 12: write pc_join.py, import it, wrap the engine
P_INSTALL = (
    "print('engine ready; ranker features', len(RK_FEATS), 'boosters', len(RK_B), f'{time.time()-T0:.0f}s')",
    "print('engine ready; ranker features', len(RK_FEATS), 'boosters', len(RK_B), f'{time.time()-T0:.0f}s')\n"
    "PC_JOIN_SRC = " + repr(PC_JOIN_SRC) + "   # child-003: vendor/fork_src/pc_join.py\n"
    """PC_JOIN_OK = False
if PC_JOIN_N > 0:
    try:
        os.makedirs('/kaggle/working/ours', exist_ok=True)
        open('/kaggle/working/ours/pc_join.py', 'w').write(PC_JOIN_SRC)
        if '/kaggle/working/ours' not in sys.path:
            sys.path.append('/kaggle/working/ours')
        import pc_join
        from casmi import frag as fragmod
        pc_join.install(E, V, PC_JOIN_ORDER)
        PC_JOIN_OK = True
        print('PubChem join: N', PC_JOIN_N, 'order', PC_JOIN_ORDER, 'max lib', PC_JOIN_MAX_LIB, 'from', pc_join.__file__)
    except Exception as e:
        if not IS_RERUN:                       # commit: a broken join must fail the commit
            raise
        print('PC JOIN SETUP FAILED -> v18 engine:', repr(e)); PC_JOIN_OK = False""",
)

# cell 14: counters
P_COUNT = (
    "BASE, n_err = {}, 0",
    "BASE, n_err = {}, 0\nn_join, n_join_mol, n_join_err = 0, 0, 0   # child-003",
)

# cell 14: inject before the engine run, map injected rows back to their PubChem SMILES after it
P_RUN = (
    """        try:
            C, X, F, names, info = V.run(spectra, target)
            lib_max = float(info.get('lib_max', 0.0))
""",
    """        try:
            recs, _out = [], {}                    # child-003: PubChem join
            if PC_JOIN_OK:
                try:
                    _p = PC_DEEP.get(mid) or PC_DEEP.get(str(mid))
                    _gate = PC_JOIN_MAX_LIB if IS_RERUN else None   # commit: the smoke molecules are library hits; join them all
                    if _p and (_gate is None or pc_join.library_max(E, spectra, target) < _gate):
                        _ix = pc_join.select_injection(_p, PC_JOIN_N)
                        recs = pc_join.build_records([_p['pc'][i] for i in _ix], [_p['pc_keys'][i] for i in _ix], chem, fragmod,
                                                     P.bits, fz=[_p['pc_fz'][i] for i in _ix])
                        recs = [r for r in recs if abs(r['mass'] - target) <= target * 30e-6]   # never the 'CCO' fallback
                except Exception as e:
                    if not IS_RERUN:
                        raise
                    print('PC JOIN FAILED -> no injection', mid, repr(e)); recs = []; n_join_err += 1
                pc_join.set_injection(E, recs)
            try:
                C, X, F, names, info = V.run(spectra, target)
            except Exception as e:
                if not recs or not IS_RERUN:
                    raise
                print('JOINED RUN FAILED -> run without injection', mid, repr(e)); n_join_err += 1
                pc_join.set_injection(E, []); C, X, F, names, info = V.run(spectra, target)
            lib_max = float(info.get('lib_max', 0.0))
            if PC_JOIN_OK:
                try:
                    _ji = pc_join.injected_info(E)
                    n_join += len(_ji); n_join_mol += int(len(_ji) > 0)
                    _out = {len(C.pid) - len(_ji) + t: d['pc_smiles'] for t, d in enumerate(_ji)}   # injected rows keep the PubChem SMILES
                    if (gi + 1) % 50 == 0:         # per-SMILES caches of pid < 0 rows grow ~33 MB per joined molecule
                        for _fm, _c in (('fragnet', '_GEN'), ('frag2', '_GF'), ('frag2', '_GC')):
                            if _fm in V.mods and hasattr(V.mods[_fm], _c):
                                getattr(V.mods[_fm], _c).clear()
                except Exception as e:
                    if not IS_RERUN:
                        raise
                    print('PC JOIN BOOKKEEPING FAILED', mid, repr(e)); _out = {}; n_join_err += 1
""",
)

P_SMILES = ("smis.append(C.smiles[i])", "smis.append(_out.get(int(i), C.smiles[i]))")

P_REPORT = (
    "print('errors', n_err, '| popularity re-ranked lists', n_pp)",
    """print('errors', n_err, '| popularity re-ranked lists', n_pp)
print('child-003 PC join: on', PC_JOIN_OK, '| injected rows', n_join, 'in', n_join_mol, 'molecules | failures', n_join_err, f'{time.time()-T0:.0f}s')
assert IS_RERUN or not PC_JOIN_OK or n_err == 0, 'child-003: base-list errors with the PC join on: fix before submitting'""",
)

patches = [P_KNOBS, P_DEPTH, P_DEEP, P_INSTALL, P_COUNT, P_RUN, P_SMILES, P_REPORT]
print("built", build("enveda-exp002-c003-pcjoin", patches))
