"""child-027 = child-026 + v7c MetFrag-lite FragGap: molecules with no GLACIER and no finite ICEBERG score get their
fused list re-ranked with fragment-explanation scores (gl_fuse.rerank_multi, lambda 0.5), exactly as public v7c.

Changes: (1) the v7c FRAG cell (verbatim, ahmedberatozer casmi26-v7c-e006-fraggap via omerfarukmerey v1, Apache-2.0;
frag_rescore.py by Huseyin Emre Aksoy, Apache-2.0) inserted right before the metric-fusion cell; (2) in the metric-fusion
and consensus-backfill cells, one `elif` branch added before the ICE-only branch. Everything else is child-026 (asserted).
Public evidence: v7a 0.440 -> v7c 0.441. If the FRAG cell fails, FRAG_GAP = {} and behaviour equals child-026.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c026_c025_e2r2"
SRC = SRC_DIR / "enveda-exp002-c026-c025-e2r2.ipynb"
FRAG_CELL = Path(__file__).with_name("frag_cell.py")
DST_DIR = ROOT / "EXP/EXP002/kernels/c027_c026_fraggap"
SLUG = "enveda-exp002-c027-c026-fraggap"
DST = DST_DIR / f"{SLUG}.ipynb"

ANCHOR = "        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score\n"
BRANCH = ("        elif (not _gl and FRAG_GAP.get(_mid)\n"
          "              and not any(v is not None for v in (_ice or {}).values())):   # child-027: v7c FragGap\n"
          "            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],\n"
          "                                          [FRAG_GAP[_mid]], [0.5], top_n=len(_candidates))\n"
          "            _candidates = [_candidates[i] for i in _order]\n")

nb = json.loads(SRC.read_text(encoding="utf-8"))
before = json.loads(SRC.read_text(encoding="utf-8"))
src = lambda c: "".join(c["source"])
hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and ANCHOR in src(c)]
assert len(hits) == 2 and all(src(nb["cells"][i]).count(ANCHOR) == 1 for i in hits), hits
assert "EXPERIMENT = 'metric_identity_fusion'" in src(nb["cells"][hits[0]]) or "metric_fusion(" in src(nb["cells"][hits[0]])
assert "consensus_backfill" in src(nb["cells"][hits[1]])
for i in hits:
    nb["cells"][i]["source"] = src(nb["cells"][i]).replace(ANCHOR, BRANCH + ANCHOR).splitlines(keepends=True)
frag = FRAG_CELL.read_text(encoding="utf-8")
assert frag.startswith("# v7c: MetFrag-lite") and "FRAG_GAP = {}" in frag
nb["cells"].insert(hits[0], dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                                 source=frag.splitlines(keepends=True)))
nb["cells"][0]["source"] = ("child-027: child-026 + v7c MetFrag-lite FragGap (molecules without GLACIER/ICEBERG "
                            "evidence). Everything else is child-026.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
old = [src(c) for c in before["cells"]]
new = [src(c) for c in nb["cells"]]
assert len(new) == len(old) + 1 and new[hits[0]] == frag
rest = new[:hits[0]] + new[hits[0] + 1:]
diff = [k for k, (a, b) in enumerate(zip(old, rest)) if a != b]
assert diff == [0] + hits, diff
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=DST.name)
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print("child-027 built; frag cell at", hits[0], "patched cells", [h + 1 for h in hits])
