"""Engine-2 RRF must not steal rank 1 from the retrieval list at low alpha."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "external" / "fork_src"))
import fusion_core as fc  # noqa: E402


def _top(alpha):
    smis, _, _ = fc.fuse_rrf(
        ["keep", "decoy", "other"],
        ["decoy", "other"],
        ["decoy", "other"],
        lambda s: s,
        alpha,
        3.0,
        40,
    )
    return smis[0]


def test_alpha_0_2_keeps_retrieval_rank1():
    assert _top(0.2) == "keep"


def test_alpha_0_6_promotes_engine_favorite():
    assert _top(0.6) == "decoy"
