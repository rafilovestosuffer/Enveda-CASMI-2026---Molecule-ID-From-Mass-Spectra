"""child-028 = child-027 + GLACIER-E1 (our timsTOF fine-tune) in the final-list rerank (expA72).

    .venv/Scripts/python.exe EXP/EXP002/children/child-028/build.py <variant>     variant: e1gap | e1gap_lock | e1all_lock

Changes vs child-027 (asserted; every other cell byte-identical):
  (1) ICE/GL stage cell: child-020's E1 inference block (all adducts, candidates = the ICE input `cands`, 1800 s
      budget), inserted before the base-list loop; relabelled child-028. No E1 in the PubChem reorder (c015/c020 stay
      out of this lineage). E1 failure -> E1_SCORES = {} -> child-027 behaviour.
  (2) metric-fusion and consensus cells, the same edit as harness/c027_stack_study.cells_for:
      e1gap       a forward-model gap molecule (no GLACIER, no finite ICEBERG) with finite E1 scores is reranked by E1
                  (weight 1) instead of FragGap; FragGap stays the fallback where E1 is missing
      e1gap_lock  e1gap, no E1 when pre-fusion top-1 = engine-2 top-1 = fused top-1 (expA66 agree-lock)
      e1all_lock  E1 next to GLACIER (and ICEBERG) in every branch plus the gap, agree-locked
  (3) kernel metadata: + rafiurrahman01/enveda-glacier-ft (E1 checkpoint and runner).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import c027_stack_study as S  # noqa: E402

VARIANT = sys.argv[1] if len(sys.argv) > 1 else "e1gap"
CFG = S.VARIANTS[VARIANT]
assert VARIANT in ("e1gap", "e1gap_lock", "e1all_lock"), VARIANT
SRC_DIR = ROOT / "EXP/EXP002/kernels/c027_c026_fraggap"
SRC = SRC_DIR / "enveda-exp002-c027-c026-fraggap.ipynb"
C20 = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc/enveda-exp002-c020-c015-e1pc.ipynb"
SLUG = f"enveda-exp002-c028-c027-{VARIANT.replace('_', '')}"
DST_DIR = ROOT / f"EXP/EXP002/kernels/c028_c027_{VARIANT}"
DST = DST_DIR / f"{SLUG}.ipynb"
E1_DS = "rafiurrahman01/enveda-glacier-ft"
LOOP = "for m in list(BASE):\n"
FRAG_ELIF = "        elif (not _gl and FRAG_GAP.get(_mid)\n"

src = lambda c: "".join(c["source"])
c20 = [src(c) for c in json.loads(C20.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
stage20 = [s for s in c20 if "def gl_of(m):" in s]
assert len(stage20) == 1
e1 = stage20[0][stage20[0].index("# ---- child-020:"):stage20[0].index("# ---- child-015:")]
assert e1.count("E1_SCORES = gl_fuse.run_gl(E1_PKG") == 1 and "C20_W_E1, E1_SCORES = 1.0, {}\n" in e1
e1 = (e1.replace("# ---- child-020: GLACIER-E1 (timsTOF fine-tune) on every adduct, for the PubChem reorder only",
                 "# ---- child-028: GLACIER-E1 (timsTOF fine-tune) on every adduct, for the final-list rerank (expA72)")
        .replace("C20_W_E1, E1_SCORES = 1.0, {}\n", "E1_SCORES = {}\n")
        .replace("'child-020 E1 input molecules'", "'child-028 E1 input molecules'")
        .replace("'child-020 E1 molecules scored'", "'child-028 E1 molecules scored'")
        .replace("'child-020 E1 FAILED -> child-015 behaviour:'", "'child-028 E1 FAILED -> child-027 behaviour:'")
      + "# ---- end child-028 E1\n")
assert "child-020" not in e1 and "C20_W_E1" not in e1

nb = json.loads(SRC.read_text(encoding="utf-8"))
before = json.loads(SRC.read_text(encoding="utf-8"))
code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
stage = [i for i in code if "def gl_of(m):" in src(nb["cells"][i])]
ov = [i for i in code if "def metric_fusion(" in src(nb["cells"][i])]
co = [i for i in code if "def consensus_backfill(" in src(nb["cells"][i])]
assert len(stage) == len(ov) == len(co) == 1
s = src(nb["cells"][stage[0]])
assert s.count(LOOP) == 1 and "E1_SCORES" not in s
nb["cells"][stage[0]]["source"] = s.replace(LOOP, e1 + LOOP).splitlines(keepends=True)

head = (f"USE_E1 = True\nE1_LOCK = {CFG.get('lock', False)}\nE1_FRAG = {CFG.get('e1frag', False)}\n"
        f"E1_ALL = {CFG.get('e1all', False)}   # child-028 ({VARIANT}, expA72)\n")
for i in (ov[0], co[0]):
    t = src(nb["cells"][i])
    assert t.count(S.GL_DEF) == 1 and t.count(FRAG_ELIF) == 1 and t.count(S.GL_CALL) == 1
    t = t.replace(S.GL_DEF, S.E1_DEF).replace(FRAG_ELIF, S.E1_BRANCH + FRAG_ELIF)
    if CFG.get("e1all"):
        assert t.count(S.OLD_ICE) == 1
        t = t.replace(S.GL_CALL, "[{}, _gl, _e1x], [ICE_LAM, GL_LAM, 1.0], top_n=len(_candidates))")
        t = t.replace(S.OLD_ICE, S.NEW_ICE)
    nb["cells"][i]["source"] = (head + t).splitlines(keepends=True)
nb["cells"][0]["source"] = (f"child-028 ({VARIANT}): child-027 + GLACIER-E1 (timsTOF fine-tune) in the final-list "
                            "rerank (expA72). Everything else is child-027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert len(nb["cells"]) == len(before["cells"]) and changed == sorted([0, stage[0], ov[0], co[0]]), changed
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
assert E1_DS not in meta["dataset_sources"]
meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=DST.name,
            dataset_sources=meta["dataset_sources"] + [E1_DS])
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("child-028", VARIANT, "built ->", DST.relative_to(ROOT), "| changed cells", changed)
