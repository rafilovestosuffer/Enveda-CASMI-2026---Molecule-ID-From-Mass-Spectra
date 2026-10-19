"""child-031 = child-029 + generator config: only the header and the EngineCfg line change (plus the fp cell for F/G);
the generator values equal the CPU kernels'; the inserted fp cell is the CPU kernels' FPGEN_PATCH."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


@pytest.mark.parametrize("cfg", ["B", "D", "F"])
def test_child031_changes_only_the_generator(cfg, tmp_path):
    B = _load("c031_build", ROOT / "EXP/EXP002/children/child-031/build.py")
    outs, changed, inserted = B.build(cfg, out_root=tmp_path)
    nb = json.loads(next(outs[0].glob("*.ipynb")).read_text(encoding="utf-8"))
    src = ["".join(c["source"]) for c in nb["cells"]]
    eng = [s for s in src if "E = Engine(L, P, tfp, EngineCfg(generate=True," in s]
    assert len(eng) == 1
    for k, v in B.GP.engine_kwargs(cfg).items():
        assert f"{k}={v!r}" in eng[0]
    assert inserted == (cfg == "F")
    if inserted:
        fp = [s for s in src if s.startswith("# ---- expA89")]
        assert len(fp) == 1 and fp[0].startswith(B.GP.FP_PATCH) and "FP_K, FP_MAX = 6, 150" in fp[0]
    m_rafi = json.loads((outs[0] / "kernel-metadata.json").read_text())
    m_rhrh = json.loads((outs[1] / "kernel-metadata.json").read_text())
    assert m_rafi["id"].startswith("rafiurrahman01/") and m_rhrh["id"].startswith("rhrhrhrhrh/")
    assert set(m_rafi["dataset_sources"]) - set(m_rhrh["dataset_sources"]) == {"rafiurrahman01/enveda-glacier-ft"}
    assert m_rafi["enable_internet"] is False


def test_gen_patch_values_match_cpu_kernels():
    GP = _load("gen_patch_t", ROOT / "EXP/EXP002/patches/gen_patch.py")
    assert GP.CONFIGS["D"] == dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600)
    assert GP.engine_kwargs("F") == GP.CONFIGS["B"]
