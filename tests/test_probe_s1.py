"""probe_core2.probe_one_s1 on a mocked PubChem window: kept set, pool exclusion, S1 order, score re-assignment."""

import importlib
import sys
from pathlib import Path

import numpy as np
import pytest

PC = Path(__file__).resolve().parents[1] / "vendor" / "fork_src" / "pc"


class FakeMol:
    def __init__(self, s):
        self.s = s


class FakeChem:
    @staticmethod
    def MolFromSmiles(s):
        return FakeMol(s)


class FakeGen:
    def GetFingerprintAsNumPy(self, m):
        v = np.zeros(4096, np.float32)
        v[int(m.s[1:]) % 4096] = 1.0
        return v


class FakeCasmiChem:
    @staticmethod
    def raw_fingerprint(s):
        v = np.zeros(8, np.float32)
        v[int(s[1:]) % 8] = 1.0
        return v

    @staticmethod
    def score_key(s):
        return "K" + str(int(s[1:]) // 2)          # two window rows per metric key (tautomer twins)


class RankByLsid:
    """Booster stand-in: scores = lsid, so S1 order = popularity order."""
    def feature_name(self):
        return ["lsid", "fz_z"]

    def predict(self, X):
        return X["lsid"].to_numpy()


@pytest.fixture()
def core(monkeypatch):
    monkeypatch.setenv("CASMI_POP_DIR", "x")
    monkeypatch.setenv("CASMI_POP_LAM", "0.25")
    monkeypatch.setenv("CASMI_S1_MODELS", "x")
    monkeypatch.setenv("CASMI_PC_K", "5")
    monkeypatch.setenv("CASMI_S1_K_FZ", "4")
    monkeypatch.setenv("CASMI_S1_K_POP", "2")
    sys.path.insert(0, str(PC))
    sys.modules.pop("probe_core2", None)
    pc = importlib.import_module("probe_core2")
    n = 20
    smis = [f"C{i}" for i in range(n)]
    pc._window = lambda target: smis
    pc._W.clear()
    pc._W.update(chem=FakeCasmiChem, Chem=FakeChem, ecfp4=FakeGen(), mass=np.full(n, 100.0),
                 raw_e=np.arange(8), sel_e=np.arange(8), bits=np.arange(8), pool_keys={"K0"},
                 ls=np.arange(n, dtype=np.float32)[::-1].copy(), lp=np.zeros(n, np.float32),
                 s1_lpatent=np.zeros(n), s1_np=np.zeros(n, np.int64), s1_cid=np.ones(n),
                 s1_models=[RankByLsid()], s1_feats=["lsid", "fz_z"])
    yield pc
    sys.path.remove(str(PC))
    sys.modules.pop("probe_core2", None)


def test_s1_order_and_pool_exclusion(core):
    z = np.arange(8, dtype=np.float32)               # f.z = value at index i % 8
    mid, out, out_s, out_k, diag = core.probe_one_s1(("m", 100.0, z, 1.0))
    assert diag["s1"] == 1
    assert "K0" not in out_k                          # in the pool
    assert len(out_k) == len(set(out_k)) <= 5
    # S1 = lsid, which falls with the row index: the lowest-index non-pool key comes first
    assert out_k[0] == "K1"
    assert out_s == sorted(out_s, reverse=True)       # original score distribution, descending in S1 order


def test_fallback_on_model_error(core):
    class Broken(RankByLsid):
        def predict(self, X):
            raise RuntimeError("boom")
    core._W["s1_models"] = [Broken()]
    mid, out, out_s, out_k, diag = core.probe_one_s1(("m", 100.0, np.arange(8, dtype=np.float32), 1.0))
    assert diag["s1"] == 0 and "boom" in diag["s1_error"] and out
