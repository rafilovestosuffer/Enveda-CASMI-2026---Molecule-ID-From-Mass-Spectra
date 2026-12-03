"""Build the expA239 Kaggle CPU kernel folder: expa239_kernel.py with the five channel files and queries_pos.csv embedded.

usage: python build_kernel.py <smoke|full> <n_queries>
Channel files are read from tmp/nb1203/koz520_files/ (decoded from koz520 code cell 30) and must match these sha256.
"""
import base64
import hashlib
import json
import lzma
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(ROOT, "tmp", "nb1203", "koz520_files")
SLUG = {"smoke": "enveda-expa239-analog-feats", "full": "enveda-expa239-analog-feats-full", "stress": "enveda-expa239-stress"}
OUT = None
SHA = {  # koz520 code cell 30 (V66AG public Output files)
    "analog_core.py": "ea75f345732cf410375297706ce54bf1206b7472360af5e9f42347bf02a52f0c",
    "analog_fpnet.py": "113f310d7c9e85258eaab6ae92515de664792decb7b0d730f8d43bdcf5d4b420",
    "analog_gen.py": "32b323a033f12aec7dff5c04e05927077efa261d617b3ff066e264b6791385d9",
    "frag_rescore.py": "eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7",
    "analog_ranker3.txt": "83ee5eab12497add3d8c1e31761c5a2c5d704729331f32d5f171bcaf6ce87ee0",
}


def main(mode, n):
    out = os.path.join(HERE, "..", "kernels", SLUG[mode])
    cell30 = os.path.join(os.environ.get("CELL30", ""))
    embed = {}
    for name in SHA:
        data = open(os.path.join(SRC, name), "rb").read()
        h = hashlib.sha256(data).hexdigest()
        assert h == SHA[name], name
        if cell30 and os.path.isfile(cell30):
            assert h in open(cell30, encoding="utf-8").read(), name + " hash not in cell 30"
        embed[name] = (h, base64.b85encode(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)).decode("ascii"))
    src = open(os.path.join(HERE, "expa239_kernel.py"), encoding="utf-8").read()
    src = re.sub(r'^MODE = "smoke".*$', f'MODE = "{mode}"', src, count=1, flags=re.M)
    src = re.sub(r"^N_QUERIES = 30.*$", f"N_QUERIES = {n}", src, count=1, flags=re.M)
    src = src.replace("EMBED = {}                     # name -> (sha256, b85(lzma(bytes))), filled by build_kernel.py",
                      "EMBED = " + json.dumps(embed), 1)
    qb = open(os.path.join(HERE, "queries_pos.csv"), "rb").read()
    src = src.replace('EMBED_QUERIES = ""             # b85(lzma(queries_pos.csv)), filled by build_kernel.py',
                      "EMBED_QUERIES = " + json.dumps(base64.b85encode(lzma.compress(qb, preset=9)).decode("ascii")), 1)
    assert "EMBED = {}" not in src and 'EMBED_QUERIES = ""' not in src
    print("queries_pos.csv sha256", hashlib.sha256(qb).hexdigest()[:16])
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "expa239_kernel.py"), "w", encoding="utf-8", newline="\n").write(src)
    meta = {
        "id": "rafiurrahman01/" + SLUG[mode],
        "title": SLUG[mode],
        "code_file": "expa239_kernel.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": False,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": ["dmitriigluzdov/casmi26-fold-safe-fpnet",
                            "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets",
                            "metric/rdkit-2026-3-3-wheel"],
        "competition_sources": ["enveda-CASMI26-molecule-id-mass-spectra"],
        "kernel_sources": [],
        "model_sources": [],
    }
    json.dump(meta, open(os.path.join(out, "kernel-metadata.json"), "w"), indent=2)
    # the CLI uploads json.dumps(source) (ASCII-escaped); keep it under 1 MiB
    size = len(json.dumps(src))
    print("mode", mode, "n", n, "push size (json-escaped)", size, "bytes; sha256",
          hashlib.sha256(src.encode()).hexdigest()[:16])
    assert size < 1024 * 1024 - 20000, size


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
