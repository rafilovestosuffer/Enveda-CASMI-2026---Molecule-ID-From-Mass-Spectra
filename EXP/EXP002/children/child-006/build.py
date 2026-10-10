"""child-006: v18 fork (parent c001, public 0.433) with the S1 lever: a learned PubChem-tier ranker re-orders the
PubChem-only list.

    python EXP/EXP002/children/child-006/build.py

One lever. The S1 section of vendor/fork_src/pc/probe_core2.py (init_worker_s1 / probe_one_s1) is appended to v18's
own embedded probe code (CORE + V17_PATCH), s1_feats.py is written next to it, and pc_runner passes best_pool_fz in
the task. Models: rafiurrahman01/enveda-s1-ranker (LightGBM lambdarank, 3 seeds, no NP-bit features, trained on 2,818
simulated dbdrop groups; expA37). The gate quantities (fz_top, S, top_pop) and the score scale handed to ICE/GLACIER
are unchanged; only the order of the PubChem list changes. On any feature/model error a molecule keeps the
production order.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v18_child import ROOT, build  # noqa: E402

PC = ROOT / "vendor" / "fork_src" / "pc"
core = (PC / "probe_core2.py").read_text(encoding="utf-8").replace("\r\n", "\n")
S1_PATCH = "\n\n" + core[core.index("# ==== ours (EXP002 S1)"):]
S1_FEATS = (PC / "s1_feats.py").read_text(encoding="utf-8").replace("\r\n", "\n")
TASK_OLD = "        tasks.append((mid, target, z))\n"
TASK_NEW = ("        tasks.append((mid, target, z, best) if os.environ.get('CASMI_S1_MODELS') else (mid, target, z))"
            "   # child-006: S1 needs best_pool_fz\n")

RES_OLD = "top_pop=d.get('top_pop', 0.0), **extra[mid])"
RES_NEW = "top_pop=d.get('top_pop', 0.0), s1=d.get('s1', 0), **extra[mid])"
DUMP_OLD = "    json.dump(res, open(OUT, 'w'))\n"
DUMP_NEW = ("    print('child-006 S1 ranker applied', sum(v.get('s1', 0) for v in res.values()), '/', len(res), flush=True)\n"
            + DUMP_OLD)

patches = [
    ("open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)",
     f"S1_PATCH = {S1_PATCH!r}\n"
     f"S1_FEATS = {S1_FEATS!r}\n"
     "open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH + S1_PATCH)   # child-006: S1 ranker\n"
     "open('/kaggle/working/s1_feats.py', 'w').write(S1_FEATS)\n"
     "os.environ['CASMI_S1_MODELS'] = os.path.join(os.path.dirname(find('enveda-s1-ranker/**/model_full_seed0.txt')), "
     "'model_full_seed*.txt')\n"
     "print('child-006 S1 models', sorted(glob.glob(os.environ['CASMI_S1_MODELS'])))"),
    ("open('/kaggle/working/pc_runner.py', 'w').write(RUNNER)",
     f"assert RUNNER.count({TASK_OLD!r}) == 1\n"
     f"RUNNER = RUNNER.replace({TASK_OLD!r}, {TASK_NEW!r})\n"
     f"assert RUNNER.count({RES_OLD!r}) == 1 and RUNNER.count({DUMP_OLD!r}) == 1\n"
     f"RUNNER = RUNNER.replace({RES_OLD!r}, {RES_NEW!r}).replace({DUMP_OLD!r}, {DUMP_NEW!r})\n"
     "open('/kaggle/working/pc_runner.py', 'w').write(RUNNER)"),
]
print("built", build("enveda-exp002-c006-s1", patches, ["rafiurrahman01/enveda-s1-ranker"]))
