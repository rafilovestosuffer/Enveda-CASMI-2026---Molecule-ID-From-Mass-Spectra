"""child-064 = child-063 with the SWAP products ranked by our DreamsFP-v2 r2b instead of DreamsFP D2 (D-2026-10-22-05:
built now, smoked only if the class-3 ranker lab v5 says r2b ranks the generated candidates better).

    .venv/Scripts/python.exe EXP/EXP002/children/child-064/build.py <2|3>

The only difference from child-063a r<rank>: inside the SWAP cell, the six D2 loading lines are replaced by child-054's
DreamsFP-v2 loader (training-code dreams_model.py + exact-phase Fourier, checkpoint dfp_v2_r2b_s18000.pt from the
output of rafiurrahman01/enveda-exp002-dfp-v2-r2b), building the same bank name _SWB. The SWAP library comes from the
private dataset rafiurrahman01/enveda-swaplib (same file as the rhrh swaplib output). Rafi account.
Outputs: EXP/EXP002/kernels/c064a_r<rank>/.
"""
from __future__ import annotations

import ast
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RANK = int(sys.argv[1]) if len(sys.argv) > 1 else 3
BASE = sys.argv[2] if len(sys.argv) > 2 else "a"          # "62a": child-065 = child-062a + this insert (bold stack)
assert RANK in (2, 3) and BASE in ("a", "b", "62a", "62b")
SRC_DIR = ROOT / f"tmp/c063{BASE}_r{RANK}_rhrh"
CKPT, KSRC = "dfp_v2_r2b_s18000.pt", "rafiurrahman01/enveda-exp002-dfp-v2-r2b"
D2_LINES = ("_swd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))\n"
            "assert _swd2, 'dreamsfp_d2.pt not attached'\n"
            "sys.path.insert(0, os.path.dirname(_swd2[0]))\n"
            "import dreams_model as _swdm\n"
            "_swdm.patch_fpnet_load_model()\n"
            "_SWB = fpnet.ModelBank([_swd2[0]], device=dev)\n")
_t = ast.parse((ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8"))
NEW_BANK54 = [ast.literal_eval(n.value) for n in _t.body if isinstance(n, ast.Assign)
              and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
LOADER = textwrap.dedent(NEW_BANK54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", CKPT))
LOADER = (LOADER.replace("# child-054: DreamsFP-v2 (DreaMS SSL backbone, CC BY 4.0, fine-tuned by us on train.parquet) orders the list",
                         "# child-064: SWAP products ranked by our DreamsFP-v2 r2b (DreaMS SSL backbone CC BY 4.0, fine-tuned by us)")
          .replace("bank_O = fpnet.ModelBank([_dfp[0]], device=dev)", "_SWB = fpnet.ModelBank([_dfp[0]], device=dev)")
          .replace("print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)",
                   "print('child-064 SWAP ranker r2b:', _dfp[0], type(_SWB.models[0]).__name__, flush=True)")
          .replace("n_zE = 0\n", ""))
assert "_SWB = fpnet.ModelBank([_dfp[0]]" in LOADER and "bank_O" not in LOADER
src = lambda c: "".join(c["source"])


def build():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    hit = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and D2_LINES in src(c)]
    assert len(hit) == 1, hit
    s = src(nb["cells"][hit[0]]).replace(D2_LINES, LOADER)
    nb["cells"][hit[0]]["source"] = s.splitlines(keepends=True)
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = src(nb["cells"][md]).replace("> **child-063:**", "> **child-064 (= child-063 with the r2b ranker):**", 1).splitlines(keepends=True)
    changed = [j for j, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if src(a) != src(b)]
    assert changed == sorted({md, hit[0]}), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c064{BASE}-c3sr{RANK}-r2b" if BASE in ("a", "b") else f"enveda-exp002-c065-c0{BASE}-c3sr{RANK}-r2b"
    ds = [d for d in meta["dataset_sources"] if d != "ahmedberatozer/casmi26-dreamsfp-d2"]
    ds = list(dict.fromkeys(ds + ["ahmedberatozer/casmi26-training-code", "rafiurrahman01/enveda-swaplib"]))
    ks = list(dict.fromkeys([k for k in (meta.get("kernel_sources") or []) if not k.startswith("rhrhrhrhrh/")] + [KSRC]))
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=ds, kernel_sources=ks)
    out = ROOT / (f"EXP/EXP002/kernels/c064{BASE}_r{RANK}" if BASE in ("a", "b") else f"EXP/EXP002/kernels/c065_c0{BASE}_r{RANK}")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| changed", changed, "| kernel_sources", ks)


if __name__ == "__main__":
    build()
