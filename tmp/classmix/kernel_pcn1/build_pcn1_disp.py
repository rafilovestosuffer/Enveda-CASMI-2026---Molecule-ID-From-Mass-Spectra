"""D-2026-10-31-03 displacement check for child-082: expA182's two N-panel CPU kernels with the truth KEPT in the pool.

    python tmp/classmix/kernel_pcn1/build_pcn1_disp.py      -> disp/n0, disp/n1 (gpu tool jobs, CPU, internet off)

Same source, panel, targets, spectra selection, seeds and gate quantities as build_pcn1.py (expA182 v2), with three
literal changes, each asserted to occur once:
  1. no dbdrop: the drop-key file is written empty, so the truth key stays in pool_keys and the channel skips it;
  2. best_pool_fz is taken over the whole pool window, truth included;
  3. arms A0 and A1 only.
Every A1 promotion that A0 does not make then moves a non-truth PubChem candidate above the base leader.
Read with eval_pcn1_disp.py.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('build_pcn1', HERE / 'build_pcn1.py')
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

PATCHES = [
    (r"""        fh.write('\n'.join(sorted(set(ik2key[k] for k, _ in mols))) + '\n')""",
     r"""        fh.write('\n')   # D-2026-10-31-03: truth kept in the pool (no dbdrop)"""),
    ("        keep = pkeys[a:b] != ik2key[ik]\n",
     "        keep = np.ones(b - a, bool)   # D-2026-10-31-03: best_pool_fz over the pool window, truth included\n"),
    ("    keep = pkeys[a:b] != key\n",
     "    keep = np.ones(b - a, bool)   # D-2026-10-31-03 (FLUSH path): truth included\n"),
    ("ARMS = [('A0', 5000, False), ('A1', 15000, False), ('A2', 0, False), ('A1c', 15000, True), ('A2c', 0, True)]",
     "ARMS = [('A0', 5000, False), ('A1', 15000, False)]   # D-2026-10-31-03: displacement check, A0 and A1 only"),
]
JOB = """project: enveda
name: pcn1-disp-n{shard}of2
entry: run_disp.py
code: .
gpu: false
hours: 4
internet: false
kaggle_datasets: [{datasets}]
competitions: [enveda-CASMI26-molecule-id-mass-spectra]
"""


def main():
    import glob
    import pandas as pd
    body = B.body_src()
    for old, new in PATCHES:
        assert body.count(old) == 1, old[:60]
        body = body.replace(old, new)
    excl = sorted(set(pd.read_csv(B.LABELS).inchikey14.astype(str)))
    probe = (B.ROOT / 'vendor/fork_src/pc/probe_core2.py').read_text(encoding='utf-8').replace('\r\n', '\n')
    N = pd.concat([pd.read_parquet(f, columns=['mid', 'n_window']) for f in glob.glob(str(B.ROOT / 'reports/val/pc_dump_all/*_meta.parquet'))])
    N = N.drop_duplicates('mid'); N = N[N.n_window > 5000]
    T = pd.concat([pd.read_parquet(f, columns=['mid', 'target']) for f in glob.glob(str(B.ROOT / 'reports/val/pc_dump_all/*_meta.parquet'))])
    nset = set(N.mid)
    tref = {m[2:]: float(t) for m, t in T.drop_duplicates('mid').itertuples(index=False) if m in nset}
    only = sorted(N.mid.str[2:])
    for shard in range(2):
        out = HERE / 'disp' / f'n{shard}'; out.mkdir(parents=True, exist_ok=True)
        head = (f"_SHARD = {shard}\n_NSHARD = 2\nPROBE_CORE2_SRC = {probe!r}\nEXCLUDE_IK14 = {excl!r}\n"
                f"_POPULATION = 'np'\n_WORKERS = 4\n_BUDGET_H = 11.0\nONLY_IK14 = {only!r}\nTARGET_REF = {tref!r}\n")
        full = head + body
        compile(full, 'pcn1_run.py', 'exec')
        entry = ''.join([
            "import glob, os, shutil, subprocess, sys\n",
            "tag = f'cp{sys.version_info.major}{sys.version_info.minor}'\n",
            "whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w], "
            "key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))\n",
            "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', whl[0]], check=True)\n",
            f"SRC = {full!r}\n",
            "p = '/kaggle/working/pcn1_run.py'\nopen(p, 'w').write(SRC)\n",
            "r = subprocess.run([sys.executable, '-u', p], cwd='/kaggle/working')\n",
            "print('pcn1 subprocess exit', r.returncode, flush=True)\n",
            "out = os.environ.get('OUT_DIR', 'outputs'); os.makedirs(out, exist_ok=True)\n",
            "for f in glob.glob('/kaggle/working/pc_groups_*.parquet') + glob.glob('/kaggle/working/drop_keys_*.txt'):\n",
            "    shutil.copy(f, out)\n",
            "assert r.returncode == 0\n"])
        (out / 'run_disp.py').write_text(entry, encoding='utf-8')
        (out / 'job.yaml').write_text(JOB.format(shard=shard, datasets=', '.join(B.DATASETS)), encoding='utf-8')
        compile(entry, 'run_disp.py', 'exec')
        print('built', out, '| panel molecules', len(only), '| excluded keys', len(excl), '| bytes', len(entry))


if __name__ == '__main__':
    main()
