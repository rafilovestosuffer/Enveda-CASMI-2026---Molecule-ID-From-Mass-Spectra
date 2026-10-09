"""Build a fold-safe validation kernel for one harness class from the val_fold0np_fwd notebook.

    python EXP/EXP002/patches/build_val_kernel.py dbdrop      # -> EXP/EXP002/kernels/val_fold0np_dbdrop/
    python EXP/EXP002/patches/build_val_kernel.py nospec_fs   # -> EXP/EXP002/kernels/val_fold0np_nospec_fs/
    python EXP/EXP002/patches/build_val_kernel.py lib         # -> EXP/EXP002/kernels/val_fold0np_lib/

Both modes:
  * sync pc/pc_runner.py and pc/probe_core2.py into EMBED from vendor/fork_src (env-gated changes, inert when unset)
  * PubChem channel runs on the fold-safe FPNet checkpoint (CASMI_PC_MODELS) instead of public A+B, which saw almost
    every training structure (leak found 9 Oct 2026, D-2026-10-09-02)
dbdrop only:
  * build_validation writes the held-out metric keys to WORK/val_drop_keys.txt
  * the PubChem channel treats those keys as absent from the pool (CASMI_DROP_KEYS): the truth can come back from
    PubChem, and best_pool_fz ignores it
  * engine 1 / engine 2 still see the structure; `npx_harness.py stages --drop-truth` removes it from those lists
    in replay, which is the pool-absent (dbdrop) class
Everything else (fold0_np slice, seed, VAL_MAX_SPEC 6, join 50, ICE/GL preseed, alpha 0.6) is unchanged, so the three
classes are paired on the same 244 molecules. Not a submission kernel.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.embed_tools import patch_cell, read_embed, write_embed  # noqa: E402

BASE = ROOT / "EXP" / "EXP002" / "kernels" / "val_fold0np_fwd"
VENDOR = ROOT / "vendor" / "fork_src"
SYNC = ["pc/pc_runner.py", "pc/probe_core2.py"]
OLD_UPDATE = ("'VAL_PURGE': 'all', 'FP_BANK': 'fold0', 'PC_JOIN_N': 50, 'PC_JOIN_MAX_LIB': 0.7 if 50 else None, "
              "'VAL_MAX_SPEC': 6, 'DUMP_STAGES': True, 'VERSION': 'exp002-val-fold0_np-all-fold0-join50-icefix'")
PC_ENV = "_pc_env = dict(os.environ, CASMI_PC_N1=str(CFG['PC_N1']), CASMI_PC_K=str(max(25, CFG['PC_JOIN_N'])))"
PC_ENV_NEW = PC_ENV + """
if CFG['VALIDATION'] and CFG.get('PC_FOLDSAFE') and not IS_RERUN:   # ours: leak-free PubChem channel in validation
    _pc_env['CASMI_PC_MODELS'] = find('casmi26-fold-safe-fpnet/**/fpnet_fold0.pt')
    log('PubChem channel on the fold-safe checkpoint', _pc_env['CASMI_PC_MODELS'])
if CFG['VALIDATION'] and CFG['VAL_PURGE'] == 'dbdrop' and not IS_RERUN:   # ours: held-out keys absent from the pool
    _pc_env['CASMI_DROP_KEYS'] = os.path.join(WORK, 'val_drop_keys.txt')
    log('dbdrop keys', sum(1 for _ in open(_pc_env['CASMI_DROP_KEYS'])))"""
RET = "    return len(lab), len(q)"
RET_NEW = """    with open(os.path.join(WORK, 'val_drop_keys.txt'), 'w') as _fh:   # ours: metric keys of the held-out set
        _fh.write('\\n'.join(sorted(seen)) + '\\n')
    return len(lab), len(q)"""
CALL = "CFG['VAL_MAX_SPEC'], CFG['VAL_PURGE'])"
CALL_NEW = "CFG['VAL_MAX_SPEC'], 'all' if CFG['VAL_PURGE'] == 'dbdrop' else CFG['VAL_PURGE'])"

CALL_FOLD0 = ("build_validation(COMP, os.path.join(WORK, 'val_comp'), None, CFG['VAL_N'], CFG['VAL_SEED'],\n"
              "                                    CFG['VAL_MAX_SPEC'], 'all', only=fold0_np_keys())")
CALL_FOLD0_LIB = ("build_validation(COMP, os.path.join(WORK, 'val_comp'), 'enveda-np-examples', CFG['VAL_N'], "
                  "CFG['VAL_SEED'],\n"
                  "                                    CFG['VAL_MAX_SPEC'], 'lib', only=fold0_np_keys())")

MODES = {
    "dbdrop": ("'VAL_PURGE': 'dbdrop'", "exp002-val-fold0_np-dbdrop-pcfs-fold0-join50"),
    "nospec_fs": ("'VAL_PURGE': 'all'", "exp002-val-fold0_np-all-pcfs-fold0-join50"),
    "lib": ("'VAL_PURGE': 'lib'", "exp002-val-fold0_np-lib-pcfs-fold0-join50"),
}


GL_OLD = "GL_PKG = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))"
GL_NEW = ("GL_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))   "
          "# ours: E1 timsTOF fine-tune, all test adducts")
GL_DATASET = "rafiurrahman01/enveda-glacier-ft"


WHL_OLD = "whl = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w]"
WHL_NEW = ("whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w], "
           "key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))   # ours: the metric pin first")


def build(mode: str, glft: bool = False) -> Path:
    purge, version = MODES[mode]
    if glft:
        version += "-glft"
    meta = json.loads((BASE / "kernel-metadata.json").read_text(encoding="utf-8"))
    nb = json.loads((BASE / meta["code_file"]).read_text(encoding="utf-8"))
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            cell.update(outputs=[], execution_count=None)
    emb = read_embed(nb)
    for f in SYNC:
        emb[f] = (VENDOR / f).read_text(encoding="utf-8").replace("\r\n", "\n")
    write_embed(nb, emb)
    new_update = (purge + ", 'PC_FOLDSAFE': True, 'FP_BANK': 'fold0', 'PC_JOIN_N': 50, 'PC_JOIN_MAX_LIB': 0.7 if 50 "
                  f"else None, 'VAL_MAX_SPEC': 6, 'DUMP_STAGES': True, 'VERSION': '{version}'")
    patch_cell(nb, OLD_UPDATE, new_update)
    patch_cell(nb, WHL_OLD, WHL_NEW)                # metric RDKit wheel chosen by name, not glob order
    patch_cell(nb, PC_ENV, PC_ENV_NEW)
    patch_cell(nb, RET, RET_NEW)
    patch_cell(nb, CALL, CALL_NEW)
    if mode == "lib":
        # 9 Oct fix: the earlier lib patch asked for enveda-np-examples spectra of fold0_np structures (two disjoint
        # sets). build_validation_lib holds out multi-library fold0_np structures, queries one library per structure
        # (enveda-180 timsTOF when present), and keeps the other libraries' spectra searchable.
        bvl = (Path(__file__).resolve().parent / "build_validation_lib.py").read_text(encoding="utf-8")
        bvl = bvl.replace(chr(13) + chr(10), chr(10))
        anchor = "if CFG['VALIDATION'] and not IS_RERUN:"
        patch_cell(nb, anchor, bvl + anchor)
        patch_cell(nb, CALL_FOLD0, "build_validation_lib(COMP, os.path.join(WORK, 'val_comp'), CFG['VAL_N'], "
                                   "CFG['VAL_SEED'], CFG['VAL_MAX_SPEC'], only=fold0_np_keys())")
    if glft:                                      # E1: fine-tuned GLACIER package (patched runner + ckpt)
        patch_cell(nb, GL_OLD, GL_NEW)
        # ICE's build_ice_input keeps only positive [M+H]+/[M+Na]+ spectra; the fine-tuned runner covers every test
        # adduct, so GLACIER gets the full spectra (candidates unchanged). Found 9 Oct (expA35 was positive-only).
        gi = "gl_items = items if CFG['GL_SURROGATE'] else items_native    # surrogate spectra are untested with GLACIER"
        patch_cell(nb, gi, gi + "\n"
                   "        _all_sp = {it['mid']: it['spectra'] for it in "
                   "ice_fuse.build_ice_input(te, {m: [] for m in cands}, covered_only=False)}\n"
                   "        gl_items = [dict(it, spectra=_all_sp.get(it['mid'], it['spectra'])) for it in gl_items]"
                   "   # ours: all adducts")
        mode = mode + "_glft"
        meta["dataset_sources"] = list(dict.fromkeys(list(meta.get("dataset_sources", [])) + [GL_DATASET]))
    slug = f"enveda-exp002-val-fold0np-{mode.replace('_', '-')}"
    out = ROOT / "EXP" / "EXP002" / "kernels" / f"val_fold0np_{mode}"
    out.mkdir(parents=True, exist_ok=True)
    code_file = f"{slug}.ipynb"
    (out / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=code_file,
                enable_internet=False, is_private=True)
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--glft"]
    if len(args) != 1 or args[0] not in MODES:
        raise SystemExit(f"usage: build_val_kernel.py {{{'|'.join(MODES)}}} [--glft]")
    print("built", build(args[0], glft="--glft" in sys.argv))
