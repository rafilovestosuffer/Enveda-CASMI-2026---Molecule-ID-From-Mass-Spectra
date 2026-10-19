"""child-058 = c053-c027 + engine-1 generator config D + engine 1's generated top-1 at final rank 2 (genr2), no arbiter:
the public calibration pre-registered in D-2026-10-18-08 (b) ("gensub-c036 - gensub-c027 >= +0.016 -> build c027 + D +
genr2 (no arbiter)"), on today's base c053-c027 (= c027 + PubChemLite, D-2026-10-19-01). Built ahead of the reading;
pushed only if that reading holds.

    .venv/Scripts/python.exe EXP/EXP002/children/child-058/build.py

Changes vs c053-c027 (asserted; every other cell byte-identical):
  (1) the engine cell's EngineCfg line -> config D (EXP/EXP002/patches/gen_patch.py, the values of every D run);
  (2) the base-list cell: child-029's GEN_LINE after BASE_TAIL_CANDIDATES (records engine 1's generated base top-1);
  (3) a final cell after E2R2: child-029's GEN_CELL with mode r2 (generated top-1 -> final rank 2 when it is the
      pre-fusion top-1 and not already rank 1).
child-029's strings are read statically from its build.py (that script writes files when imported).
Outputs: EXP/EXP002/kernels/c058_c053_c027_gendr2 (Rafi id) and tmp/c058_c053_c027_gendr2_rhrh.
"""
import ast
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
_s = importlib.util.spec_from_file_location("gen_patch_c058", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_s); _s.loader.exec_module(GP)


def c029_strings():
    out = {}
    for node in ast.parse((ROOT / "EXP/EXP002/children/child-029/build.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in ("TAIL", "GEN_LINE", "GEN_CELL"):
            out[node.targets[0].id] = eval(compile(ast.Expression(node.value), "c029", "eval"), {"__builtins__": {}})
    assert set(out) == {"TAIL", "GEN_LINE", "GEN_CELL"}, sorted(out)
    return out


S29 = c029_strings()
src = lambda c: "".join(c["source"])
before = json.loads(SRC.read_text(encoding="utf-8"))
nb = json.loads(SRC.read_text(encoding="utf-8"))
assert GP.apply(nb, "D") == 0
eng = [i for i, c in enumerate(before["cells"]) if GP.ANCHOR in src(c)]
assert len(eng) == 1 and "# generator config D (expA84/86/89)" in src(nb["cells"][eng[0]])
code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
base_i = [i for i in code if S29["TAIL"] in src(nb["cells"][i])]
assert len(base_i) == 1 and src(nb["cells"][base_i[0]]).count(S29["TAIL"]) == 1
nb["cells"][base_i[0]]["source"] = src(nb["cells"][base_i[0]]).replace(S29["TAIL"], S29["TAIL"] + S29["GEN_LINE"]).splitlines(keepends=True)
last = code[-1]
assert "e2r2" in src(nb["cells"][last]).lower(), "the base's last code cell must be the E2R2 cell"
nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                        source=S29["GEN_CELL"].format(num="058", rank=2, mode="r2").splitlines(keepends=True)))
nb["cells"][0]["source"] = ("child-058: c053-c027 + engine-1 generator config D + generated top-1 at final rank 2 "
                            "(D-2026-10-18-08 b). Everything else is c053-c027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == sorted({0, eng[0], base_i[0]}), changed
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in "".join(c["source"]).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))),
                "cell", "exec")
meta0 = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
slug = "enveda-exp002-c058-c053-c027-gendr2"
for owner, out in (("rafiurrahman01", ROOT / "EXP/EXP002/kernels/c058_c053_c027_gendr2"),
                   ("rhrhrhrhrh", ROOT / "tmp/c058_c053_c027_gendr2_rhrh")):
    m = dict(meta0, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out, "| changed cells", changed, "+ final GEN cell")
