"""Build the expA195 PubChem mass-band CPU kernels (D-2026-11-08-04) from EXP/EXP002/pc_ranker/pc_dump.py, exactly as
expA182's tmp/classmix/kernel_pcn1/build_pcn1.py did, with probe_arms_mband.py in place of probe_arms.py.

    python EXP/EXP002/pc_ranker/expA195/build_mband.py

Panel: H = HOLD-180 only (the 1,200 molecules of reports/val/enveda-exp002-fwd-hold-h180/mols.parquet: enveda-180,
timsTOF, the test instruments). The N panel is not used: its spectra come from other instruments, whose mass offset is not
the test's -1.5 ppm. Two shards -> k_H0, k_H1 (Kaggle CPU, internet off, 0 GPU-h). Untracked inputs (panel list, exclusion
keys) are read from the main checkout (MAIN)."""
import json, os
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
MAIN = Path(os.environ.get('MAIN', 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'))
HERE = Path(__file__).resolve().parent
LABELS = MAIN / 'reports' / 'val_fold0np' / 'stage_cache' / 'val_labels.csv'
DATASETS = ["ahmedberatozer/casmi26-v3-models", "ahmedberatozer/casmi26-v2-pool", "ahmedberatozer/casmi26-pubchem-tier",
            "dmitriigluzdov/casmi26-pubchem-popularity-prior", "dmitriigluzdov/casmi26-fold-safe-fpnet",
            "metric/rdkit-2026-3-3-wheel"]


def body_src():
    src = (ROOT / 'EXP/EXP002/pc_ranker/pc_dump.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    arms = (HERE / 'probe_arms_mband.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    a, b = src.index('def probe(task):'), src.index('def prep(t):')
    src = src[:a] + arms + '\n\n' + src[b:]
    old = "    mols = list(q.groupby('inchikey14', sort=True))\n"
    assert src.count(old) == 1
    src = src.replace(old, old + "    mols = [m for m in mols if m[0] in set(ONLY_IK14)]   # expA195 panel filter\n")
    old = "mp.get_context(os.environ.get('PC_DUMP_MP', 'fork')).Pool(CFG['WORKERS'], initializer=init,"
    assert src.count(old) == 1
    src = src.replace(old, old.replace('initializer=init,', 'initializer=init2,'))
    old = "        target = float(np.median(nm))\n"
    assert src.count(old) == 1
    src = src.replace(old, "        target = float(TARGET_REF.get(ik, np.median(nm)))   # as expA182 (H: own median)\n")
    old = "int(M.truth_in_short.sum())"
    assert src.count(old) == 1
    src = src.replace(old, "int(M.par_in_short.sum())")
    return src


def main():
    excl = sorted(set(pd.read_csv(LABELS).inchikey14.astype(str)))
    probe = (ROOT / 'vendor/fork_src/pc/probe_core2.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    H = pd.read_parquet(MAIN / 'reports/val/enveda-exp002-fwd-hold-h180/mols.parquet', columns=['ik14'])
    only = sorted(H.ik14.astype(str))
    assert len(only) == 1200, len(only)
    body = body_src()
    for shard in range(2):
        out = HERE / f'k_H{shard}'; out.mkdir(exist_ok=True)
        head = (f"_SHARD = {shard}\n_NSHARD = 2\nPROBE_CORE2_SRC = {probe!r}\nEXCLUDE_IK14 = {excl!r}\n"
                f"_POPULATION = 'hold180'\n_WORKERS = 4\n_BUDGET_H = 11.0\nONLY_IK14 = {only!r}\nTARGET_REF = {{}}\n")
        full = head + body
        launcher = ''.join([
            "import os, subprocess, sys, glob\n",
            "tag = f'cp{sys.version_info.major}{sys.version_info.minor}'\n",
            "whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w], "
            "key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))\n",
            "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]], check=True)\n",
            f"SRC = {full!r}\n",
            "p = '/kaggle/working/mband_run.py'\nopen(p, 'w').write(SRC)\n",
            "r = subprocess.run([sys.executable, '-u', p])\n",
            "print('mband subprocess exit', r.returncode, flush=True)\nassert r.returncode == 0\n"])
        (out / 'mband_kernel.py').write_text(launcher, encoding='utf-8')
        slug = f'enveda-exp195-mband-h{shard}of2'
        meta = dict(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file='mband_kernel.py',
                    language='python', kernel_type='script', is_private=True, enable_gpu=False, enable_tpu=False,
                    enable_internet=False, dataset_sources=DATASETS,
                    competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'], kernel_sources=[], model_sources=[])
        (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        compile(full, 'mband_run.py', 'exec')
        print('built', out.name, '| panel molecules', len(only), '| excluded keys', len(excl))


if __name__ == '__main__':
    main()
