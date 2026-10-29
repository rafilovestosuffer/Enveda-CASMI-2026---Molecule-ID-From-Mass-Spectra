"""Build the expA182 (proposed, NOT logged, NOT pushed) PC_N1 CPU kernels from EXP/EXP002/pc_ranker/pc_dump.py.

    python tmp/classmix/kernel_pcn1/build_pcn1.py

Panels: H = HOLD-180 (the 1,200 molecules of reports/val/enveda-exp002-fwd-hold-h180/mols.parquet),
        N = NP hold panel (pc_dump_all molecules with n_window > 5,000; the rest cannot change by construction).
Two shards per panel -> k_H0, k_H1, k_N0, k_N1. The exclusion list (fold0_np validation keys) is inlined, not printed.
"""
import glob, json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
LABELS = ROOT / 'reports' / 'val_fold0np' / 'stage_cache' / 'val_labels.csv'
DATASETS = ["ahmedberatozer/casmi26-v3-models", "ahmedberatozer/casmi26-v2-pool", "ahmedberatozer/casmi26-pubchem-tier",
            "dmitriigluzdov/casmi26-pubchem-popularity-prior", "dmitriigluzdov/casmi26-fold-safe-fpnet",
            "metric/rdkit-2026-3-3-wheel"]


def body_src():
    src = (ROOT / 'EXP/EXP002/pc_ranker/pc_dump.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    arms = (HERE / 'probe_arms.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    a, b = src.index('def probe(task):'), src.index('def prep(t):')
    src = src[:a] + arms + '\n\n' + src[b:]
    old = "    mols = list(q.groupby('inchikey14', sort=True))\n"
    assert src.count(old) == 1
    src = src.replace(old, old + "    mols = [m for m in mols if m[0] in set(ONLY_IK14)]   # expA182 panel filter\n")
    old = "mp.get_context(os.environ.get('PC_DUMP_MP', 'fork')).Pool(CFG['WORKERS'], initializer=init,"
    assert src.count(old) == 1
    src = src.replace(old, old.replace('initializer=init,', 'initializer=init2,'))
    old = "        target = float(np.median(nm))\n"
    assert src.count(old) == 1
    src = src.replace(old, "        target = float(TARGET_REF.get(ik, np.median(nm)))   # Gate 0 fix (29 Oct): reference window\n")
    old = "int(M.truth_in_short.sum())"           # the arms' meta names it par_in_short (v1 crashed here after writing)
    assert src.count(old) == 1
    src = src.replace(old, "int(M.par_in_short.sum())")
    return src


def main():
    excl = sorted(set(pd.read_csv(LABELS).inchikey14.astype(str)))
    probe = (ROOT / 'vendor/fork_src/pc/probe_core2.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    H = pd.read_parquet(ROOT / 'reports/val/enveda-exp002-fwd-hold-h180/mols.parquet', columns=['ik14'])
    N = pd.concat([pd.read_parquet(f, columns=['mid', 'n_window']) for f in glob.glob(str(ROOT / 'reports/val/pc_dump_all/*_meta.parquet'))])
    N = N.drop_duplicates('mid'); N = N[N.n_window > 5000]
    T = pd.concat([pd.read_parquet(f, columns=['mid', 'target']) for f in glob.glob(str(ROOT / 'reports/val/pc_dump_all/*_meta.parquet'))])
    nset = set(N.mid)   # N takes the stored reference target mass (Gate 0 fix, 29 Oct); H passed Gate 0 and keeps its own
    tref = {'H': {}, 'N': {m[2:]: float(t) for m, t in T.drop_duplicates('mid').itertuples(index=False) if m in nset}}
    panels = {'H': ('hold180', sorted(H.ik14.astype(str))), 'N': ('np', sorted(N.mid.str[2:]))}
    body = body_src()
    for p, (pop, only) in panels.items():
        for shard in range(2):
            out = HERE / f'k_{p}{shard}'; out.mkdir(exist_ok=True)
            head = (f"_SHARD = {shard}\n_NSHARD = 2\nPROBE_CORE2_SRC = {probe!r}\nEXCLUDE_IK14 = {excl!r}\n"
                    f"_POPULATION = {pop!r}\n_WORKERS = 4\n_BUDGET_H = 11.0\nONLY_IK14 = {only!r}\n"
                    f"TARGET_REF = {tref[p]!r}\n")
            full = head + body
            launcher = ''.join([
                "import os, subprocess, sys, glob\n",
                "tag = f'cp{sys.version_info.major}{sys.version_info.minor}'\n",
                "whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w], "
                "key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))\n",
                "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]], check=True)\n",
                f"SRC = {full!r}\n",
                "p = '/kaggle/working/pcn1_run.py'\nopen(p, 'w').write(SRC)\n",
                "r = subprocess.run([sys.executable, '-u', p])\n",
                "print('pcn1 subprocess exit', r.returncode, flush=True)\nassert r.returncode == 0\n"])
            (out / 'pcn1_kernel.py').write_text(launcher, encoding='utf-8')
            slug = f'enveda-exp002-pcn1-{p.lower()}{shard}of2'
            meta = dict(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file='pcn1_kernel.py',
                        language='python', kernel_type='script', is_private=True, enable_gpu=False, enable_tpu=False,
                        enable_internet=False, dataset_sources=DATASETS,
                        competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'], kernel_sources=[], model_sources=[])
            (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
            compile(full, 'pcn1_run.py', 'exec')
            print('built', out.name, '| panel molecules', len(only), '| excluded keys', len(excl))


if __name__ == '__main__':
    main()
