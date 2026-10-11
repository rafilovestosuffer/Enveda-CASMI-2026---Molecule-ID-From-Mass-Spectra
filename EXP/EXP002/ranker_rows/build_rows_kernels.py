"""Build the fold-safe engine-1 ranker-row dump kernels (CPU, one per shard) from the val_fold0np_nospec_fs notebook.

    python EXP/EXP002/ranker_rows/build_rows_kernels.py NSHARD VAL_N [smoke]

Per shard: queries = fold-safe 'hold' structures (never seen by fpnet_fold0) of that crc32 shard, minus the 244
fold0_np validation molecules; query spectra from enveda-180 (timsTOF, like the hidden test) when the structure has
them, else its largest library; only that library's rows are removed (other libraries stay searchable).
Engine 1 runs with the fold-safe FPNet bank AND fold-safe fe_v4 model views (fe_A / fe_B -> fpnet_fold0); engine 2,
PubChem, ICEBERG, GLACIER and the PubChem join are off. After the public ranker scores a molecule, its top-200
candidates plus every truth row are written with all 252 features to /kaggle/working/rank_rows_s<shard>_p*.parquet.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from scripts.embed_tools import patch_cell  # noqa: E402

BASE = ROOT / "EXP/EXP002/kernels/val_fold0np_nospec_fs"
LABELS = ROOT / "reports/val_fold0np/stage_cache/val_labels.csv"
FE_OLD = "V = v1engine.V1FE(E, [os.path.join(V4MOD, m['file']) for m in MAN['fe_models']], MAN['families'], device=dev)"
FE_NEW = ("_FE = [find('casmi26-fold-safe-fpnet/**/fpnet_fold0.pt') if m['file'] in ('fe_A.pt', 'fe_B.pt') else "
          "os.path.join(V4MOD, m['file']) for m in MAN['fe_models']]   # ours: fold-safe model views\n"
          "log('fe_v4 models', _FE)\n"
          "V = v1engine.V1FE(E, _FE, MAN['families'], device=dev)")
SC_OLD = "                score = rank_score(np.concatenate([X, F], 1), list(FEATURES) + list(names))\n"
SC_NEW = SC_OLD + "                _rows_add(mid, C, X, F, names, score, lib_max)   # ours: ranker rows\n"
CALL_OLD = ("build_validation(COMP, os.path.join(WORK, 'val_comp'), None, CFG['VAL_N'], CFG['VAL_SEED'],\n"
            "                                    CFG['VAL_MAX_SPEC'], 'all', only=fold0_np_keys())")
CALL_NEW = ("build_validation_rows(COMP, os.path.join(WORK, 'val_comp'), CFG['VAL_N'], CFG['VAL_SEED'], "
            "CFG['VAL_MAX_SPEC'], only=fold_hold_keys(), shard=ROWS_SHARD, nshard=ROWS_NSHARD)")


def main(nshard: int, val_n: int, smoke: bool):
    excl = sorted(set(pd.read_csv(LABELS).inchikey14.astype(str)))
    helpers = ((HERE / "build_validation_rows.py").read_text(encoding="utf-8")
               + (HERE / "rows_capture.py").read_text(encoding="utf-8")).replace("\r\n", "\n")
    meta0 = json.loads((BASE / "kernel-metadata.json").read_text(encoding="utf-8"))
    for shard in range(1 if smoke else nshard):
        nb = json.loads((BASE / meta0["code_file"]).read_text(encoding="utf-8"))
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                c.update(outputs=[], execution_count=None)
        # config: replace the validation CFG.update line
        cfg_cell = next(c for c in nb["cells"] if c["cell_type"] == "code" and "CFG.update({'VALIDATION': True" in "".join(c["source"]))
        src = "".join(cfg_cell["source"])
        src = re.sub(r"CFG\.update\(\{'VALIDATION': True.*\n?",
                     "CFG.update({'VALIDATION': True, 'VAL_SET': 'fold0_np', 'VAL_PURGE': 'lib', 'FP_BANK': 'fold0', "
                     f"'VAL_N': {val_n}, 'VAL_MAX_SPEC': 6, 'PC_JOIN_N': 0, 'PC_JOIN_MAX_LIB': None, 'USE_ENG': False, "
                     "'USE_PC': False, 'USE_ICE': False, 'USE_GL': False, 'DUMP_STAGES': True, "
                     f"'VERSION': 'exp002-ranker-rows-s{shard}of{nshard}'}})   # ours: ranker-row dump\n"
                     f"ROWS_SHARD, ROWS_NSHARD = {shard}, {nshard}\nEXCLUDE_IK14 = {excl!r}\n", src, count=1)
        cfg_cell["source"] = [src]
        anchor = "if CFG['VALIDATION'] and not IS_RERUN:"
        patch_cell(nb, anchor, helpers + anchor)
        patch_cell(nb, CALL_OLD, CALL_NEW)
        patch_cell(nb, FE_OLD, FE_NEW)
        patch_cell(nb, SC_OLD, SC_NEW)
        patch_cell(nb, "dump('base', BASE)", "dump('base', BASE)\n_rows_flush()   # ours")
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                compile("".join(c["source"]), "rows", "exec")
        tag = "smoke" if smoke else f"s{shard}"
        slug = f"enveda-exp002-rankrows-{tag}"
        out = HERE / f"kernel_{tag}"
        out.mkdir(exist_ok=True)
        (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        meta = dict(meta0)
        meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                    enable_gpu=False, enable_internet=False, is_private=True)
        meta.pop("machine_shape", None)
        (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print("built", out.name, "| excluded", len(excl))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), "smoke" in sys.argv)
