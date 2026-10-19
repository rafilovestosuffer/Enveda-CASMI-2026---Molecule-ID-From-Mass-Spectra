"""child-056 = <base> + Ertl NP-likeness in the PubChem-only list ORDER (D-2026-10-19-05): the list is ordered by
z(f.z) + 0.25 pop + 0.25 NPL (RDKit Contrib NP_Score, raw score) instead of z(f.z) + 0.25 pop; every gate quantity
(fz_top -> rel, S, top_pop, best_pool_fz) keeps its exact v17 value. Same window, depths, f.z bank, fusion, overlays.

    .venv/Scripts/python.exe EXP/EXP002/children/child-056/build.py [--base-dir EXP/EXP002/kernels/c053_c027_pcl] [--lam 0.25]

The PubChem worker's probe_one is child-054's generalised version (probe_one_v054.py, exactness-tested by
child-054/test_probe_one.py: with no zE and NPL 0 it is the v17 probe; NPL path checked against an independent
recomputation); NPL enters through CASMI_NPL_LAM, set in the PubChem cell before the runner starts.
A child-054 folder can be the base (stack: DreamsFP ordering + NPL), since both use the same worker.
Outputs: EXP/EXP002/kernels/c056_<base>/ (Rafi id) and tmp/c056_<base>_rhrh/.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
C54 = ROOT / "EXP/EXP002/children/child-054"
spec = importlib.util.spec_from_file_location("c054_build", C54 / "build.py")
B54 = importlib.util.module_from_spec(spec); spec.loader.exec_module(B54)
ANCHOR = "PC = {}\ntry:\n    rr = subprocess.run([sys.executable, '/kaggle/working/pc_runner.py'"


def build(base_dir: Path, lam: float):
    src_nb = next(base_dir.glob("*.ipynb"))
    before = json.loads(src_nb.read_text(encoding="utf-8"))
    nb = json.loads(src_nb.read_text(encoding="utf-8"))
    k = B54.pc_cell(nb)
    s = "".join(nb["cells"][k]["source"])
    if "child-054" not in s:                      # plain base: install the generalised worker first
        def v17(v):
            i = v.index("def probe_one(task):")
            return v[:i] + (C54 / "probe_one_v054.py").read_text(encoding="utf-8")
        s = B54._replace_literal(s, "V17_PATCH", v17)
    if "top1_changed=d.get('top1_changed')" not in s:   # runner diagnostic: how many PubChem heads the NPL order moved
        def runner(v):
            for old, new in ((B54.OLD_RES, B54.NEW_RES), (B54.OLD_DONE, B54.NEW_DONE.replace('child-054', 'child-056'))):
                assert v.count(old) == 1, old[:60]
                v = v.replace(old, new)
            compile(v, "runner", "exec")
            return v
        s = B54._replace_literal(s, "RUNNER", runner)
    assert s.count(ANCHOR) == 1 and "CASMI_NPL_LAM" not in s.split("V17_PATCH = ")[0]
    s = s.replace(ANCHOR, f"os.environ['CASMI_NPL_LAM'] = '{lam}'   # child-056: NP-likeness in the PubChem list order\n" + ANCHOR)
    nb["cells"][k]["source"] = s.splitlines(keepends=True)
    nb["cells"][0]["source"] = (f"child-056: + Ertl NP-likeness ({lam}) in the PubChem-only list order; gates unchanged. "
                                f"Base: {base_dir.name}.\n\n" + "".join(nb["cells"][0]["source"])).splitlines(keepends=True)
    changed = [j for j, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert changed == sorted({0, k}), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in "".join(c["source"]).splitlines() if not l.lstrip().startswith(("!", "%"))),
                    "cell", "exec")
    meta = json.loads((base_dir / "kernel-metadata.json").read_text(encoding="utf-8"))
    tag = base_dir.name.replace("_rhrh", "")
    outs = []
    for owner, out in (("rafiurrahman01", ROOT / "EXP/EXP002/kernels" / f"c056_{tag}"),
                       ("rhrhrhrhrh", ROOT / "tmp" / f"c056_{tag}_rhrh")):
        m = dict(meta)
        if any(ks.split("/")[0] != owner for ks in m.get("kernel_sources", [])):
            continue                              # a kernel-output checkpoint lives on one account only
        slug = f"enveda-exp002-c056-{tag.replace('_', '-')}"[:50].rstrip("-")
        m["id"] = f"{owner}/{slug}"; m["title"] = slug.replace("-", " "); m["code_file"] = f"{slug}.ipynb"
        out.mkdir(parents=True, exist_ok=True)
        (out / m["code_file"]).write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
        (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(out)
    print("built", [str(o) for o in outs], "changed cells", changed)
    return outs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-dir", default=str(ROOT / "EXP/EXP002/kernels/c053_c027_pcl"))
    ap.add_argument("--lam", type=float, default=0.25)
    a = ap.parse_args()
    build(Path(a.base_dir), a.lam)
