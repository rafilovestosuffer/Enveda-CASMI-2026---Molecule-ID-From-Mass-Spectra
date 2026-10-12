"""Build the S1 dump kernels (CPU, one per shard) from pc_dump.py.

    python EXP/EXP002/pc_ranker/build_kernels.py [NSHARD]
    python EXP/EXP002/pc_ranker/build_kernels.py tpu [smoke]   # one big-host kernel on the TPU VM (224 CPUs)

Each kernel script = constants (shard, inlined vendor probe_core2.py source, fold0_np exclusion InChIKey14 list read
from the local validation labels) + pc_dump.py. The exclusion list is written straight into the kernel file and is not
printed.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
LABELS = ROOT / "reports" / "val_fold0np" / "stage_cache" / "val_labels.csv"
DATASETS = ["ahmedberatozer/casmi26-v3-models", "ahmedberatozer/casmi26-v2-pool", "ahmedberatozer/casmi26-pubchem-tier",
            "dmitriigluzdov/casmi26-pubchem-popularity-prior", "dmitriigluzdov/casmi26-fold-safe-fpnet",
            "metric/rdkit-2026-3-3-wheel"]


def main(nshard: int, tpu: str = "", hold_first: int = 0) -> None:
    excl = sorted(set(pd.read_csv(LABELS).inchikey14.astype(str)))
    probe = (ROOT / "vendor" / "fork_src" / "pc" / "probe_core2.py").read_text(encoding="utf-8").replace("\r\n", "\n")
    body = (HERE / "pc_dump.py").read_text(encoding="utf-8").replace("\r\n", "\n")
    for shard in range(hold_first or nshard):
        out = HERE / (f"kernel_{tpu}" if tpu else (f"kernel_hold{shard}" if hold_first else f"kernel_shard{shard}"))
        out.mkdir(exist_ok=True)
        head = (f"_SHARD = {shard}\n_NSHARD = {nshard}\nPROBE_CORE2_SRC = {probe!r}\nEXCLUDE_IK14 = {excl!r}\n")
        code = f"pc-dump-s{shard}"
        if hold_first:   # every hold structure, NP flag kept as a column, part files, CPU budget
            head += "_POPULATION = 'hold'\n_WORKERS = 4\n_FLUSH = 100\n_BUDGET_H = 11.0\n"
            code = f"pc-dump-hold{shard}of{nshard}"
        if tpu:   # every hold structure (NP flag kept as a column), all CPUs, part files; smoke = 432 molecules
            head += ("_POPULATION = 'hold'\n_WORKERS = 0\n_FLUSH = 216\n_BUDGET_H = 8.3\n"
                     + ("_MAX_MOLS = 432\n" if tpu == "tpu_smoke" else ""))
            code = tpu.replace("_", "-") + "-pc-dump"
        full = head + body
        # Kaggle runs script kernels inside a Jupyter kernel (papermill); forking a worker Pool from there can
        # deadlock on ipykernel's threads. Like production pc_runner, run the dump as a plain-Python subprocess.
        launcher = "".join([
            "import os, subprocess, sys\n",
            "import glob\n",
            "tag = f'cp{sys.version_info.major}{sys.version_info.minor}'\n",
            "whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w], "
            "key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))\n",
            "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]], check=True)\n",
            f"SRC = {full!r}\n",
            "p = '/kaggle/working/pc_dump_run.py'\n",
            "open(p, 'w').write(SRC)\n",
            "r = subprocess.run([sys.executable, '-u', p])\n",
            "print('pc_dump subprocess exit', r.returncode, flush=True)\n",
            "assert r.returncode == 0\n",
        ])
        (out / "pc_dump_kernel.py").write_text(launcher, encoding="utf-8")
        meta = dict(id=f"rafiurrahman01/enveda-exp002-{code}", title=f"enveda exp002 {code.replace('-', ' ')}",
                    code_file="pc_dump_kernel.py", language="python", kernel_type="script", is_private=True,
                    enable_gpu=False, enable_tpu=bool(tpu), enable_internet=False, dataset_sources=DATASETS,
                    competition_sources=["enveda-CASMI26-molecule-id-mass-spectra"], kernel_sources=[], model_sources=[])
        (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print("built", out.name, "| excluded", len(excl))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "cpuhold":   # cpuhold NSHARD K: shards 0..K-1 of NSHARD, all hold structures
        main(int(sys.argv[2]), "", hold_first=int(sys.argv[3]))
    elif len(sys.argv) > 1 and sys.argv[1] == "tpu":
        main(1, "tpu_smoke" if "smoke" in sys.argv else "tpu")
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
