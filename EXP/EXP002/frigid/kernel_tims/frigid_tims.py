"""expA97 step 3 (D-2026-10-17-08): FRIGID (base, known formula) on 60 OBSCURE timsTOF molecules (internet ON, T4).
Population: the first 60 identities (Codex's fixed selection-hash order) with [M+H]+ spectra of the timsTOF class-3
contract (reports/val/codex_class3_tims_contract): only enveda-180 spectra exist for them (no public library), so MIST
(NPLIB1) and MassSpecGym never saw them. Same protocol as the NPX pilot otherwise. Original step-2 header follows.
expA97 step 2: FRIGID (base, known formula) on the organizer enveda-np-examples [M+H]+ spectra (internet ON, T4).

Upper-bound feasibility on OUR spectra: the truth formula is given (FRIGID's own benchmark protocol), so this measures
whether MIST + the FRIGID decoder can produce the right structure from timsTOF natural-product spectra at all, and how
long it takes per molecule on a T4. Caveats (reported, not corrected): the decoder was pretrained on ~230M structures
and MIST on NPLIB1, so famous NPX compounds may be memorised (optimistic); deployable use needs a predicted formula.
Steps (FRIGID-STEP markers; a failure is logged and the summary still written):
  1 restore the repo + checkpoints from the step-1 kernel output (kernel source), else clone / download again
  2 Python 3.10 env with uv (Kaggle's venv lacks ensurepip), env/requirements.txt, rdkit, ms-pred and FRIGID (-e, no deps)
  3 dataset in CANOPUS format from competition train.parquet rows with ingest_lib == enveda-np-examples and adduct
    [M+H]+: one entry per structure (all its [M+H]+ spectra, each max-normalised, pooled), labels.tsv / spec_files/*.ms /
    split file (all test); peak subformulae with ms-pred's own get_output_dict (10 ppm, 50 formulae) into
    subformulae/default_subformulae/<spec>.json + split.tsv (the layout benchmark_spec2mol.py reads with --data-dir)
  4 scripts/benchmark_spec2mol.py (canopus config, mist_canopus + frigid_base, test split, all entries)
Outputs: frigid_npx_status.json, bench_npx/{aggregate_statistics.json, detailed_results.csv, predictions.csv}.
predictions.csv holds candidate and truth SMILES (private output; the log prints aggregates only).
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

T0 = time.time()
W = Path("/kaggle/working")
TMP = Path("/kaggle/tmp")
TMP.mkdir(parents=True, exist_ok=True)
REPO = TMP / "FRIGID"
VENV = TMP / "fenv"
PY = VENV / "bin" / "python"
DS = TMP / "npx_canopus"
STATUS = {}
MAX_SPECTRA = 60      # all 60 obscure identities
MAX_ATTEMPTS = 30     # of FRIGID's 100 default: CPU v4 timing (13 s / attempt on CPU) -> bounded T4 time; a lower bound
COMMIT = "d242a2c06d671e0fb6fbc1a5b31f0e19e24b456d"


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def sh(cmd, cwd=None, timeout=5400, tail=40, env=None):
    log("$", cmd if isinstance(cmd, str) else " ".join(map(str, cmd)))
    p = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout,
                       env=env)
    out = (p.stdout or "") + (p.stderr or "")
    for l in out.strip().splitlines()[-tail:]:
        print("   ", l[:300], flush=True)
    return p.returncode, out


def step(name, fn):
    log(f"FRIGID-STEP {name} START")
    try:
        r = fn()
        STATUS[name] = dict(ok=True, info=r)
        log(f"FRIGID-STEP {name} OK", json.dumps(r)[:600] if r is not None else "")
    except Exception as e:
        STATUS[name] = dict(ok=False, error=repr(e)[:600])
        log(f"FRIGID-STEP {name} FAILED", repr(e)[:600])
    json.dump(STATUS, open(W / "frigid_npx_status.json", "w"), indent=1)


def restore():
    src = sorted(glob.glob("/kaggle/input/**/frigid_bundle", recursive=True))
    info = dict(bundle=src[:1])
    # A fresh clone first (internet ON): the step-1 bundle was tarred with --exclude=data --exclude=.git, which dropped
    # the python package src/mist/data (benchmark_spec2mol imports it) and ms-pred/.git (env/patch_ms_pred.sh needs it).
    sh(f"git clone --recurse-submodules https://github.com/coleygroup/FRIGID {REPO}", timeout=1800)
    if (REPO / "README.md").exists():
        sh(f"git checkout {COMMIT}", cwd=REPO)
        sh("git submodule update --init --recursive", cwd=REPO, timeout=1800)
        _, head = sh("git rev-parse HEAD", cwd=REPO)
        info["repo"] = "clone" if COMMIT in head else "clone-wrong-commit"
    elif src and (Path(src[0]) / "frigid_repo.tar.gz").exists():
        rc, _ = sh(f"tar -xzf {Path(src[0]) / 'frigid_repo.tar.gz'} -C {TMP}")
        info["repo"] = "bundle" if rc == 0 and (REPO / "README.md").exists() else "bundle-failed"
    assert (REPO / "src" / "mist" / "data" / "__init__.py").exists(), f"src/mist/data missing (repo={info.get('repo')})"
    ck = REPO / "checkpoints"
    ck.mkdir(exist_ok=True)
    if src and (Path(src[0]) / "checkpoints").exists():
        for p in (Path(src[0]) / "checkpoints").rglob("*"):
            if p.is_file():
                d = ck / p.relative_to(Path(src[0]) / "checkpoints")
                d.parent.mkdir(parents=True, exist_ok=True)
                if not d.exists():
                    os.symlink(p, d)
        info["checkpoints"] = "bundle"
    if not (list(ck.rglob("frigid_base*")) or list(ck.rglob("DLM*"))):   # the bundle names the decoder DLM.ckpt (the old check re-downloaded ~17 min from Zenodo)
        arc = TMP / "ck.tar.gz"
        sh(f"wget -q -O {arc} 'https://zenodo.org/api/records/19685145/files/frigid_pretrained_checkpoints.tar.gz/content'",
           timeout=7200)
        sh(f"tar -xzf {arc} -C {ck}", timeout=3600)
        arc.unlink(missing_ok=True)
        info["checkpoints"] = "zenodo"
    info["ckpt_files"] = sorted(str(p.relative_to(ck)) for p in ck.rglob("*") if p.is_file())[:12]
    return info


def env():
    rc, _ = sh(f"{sys.executable} -m pip install -q uv")
    assert rc == 0, "uv install failed"
    rc, _ = sh(f"uv venv {VENV} --python 3.10", timeout=1800)
    assert rc == 0 and PY.exists(), "uv venv failed"
    rc, out = sh(f"uv pip install --python {PY} -r {REPO}/env/requirements.txt", timeout=5400)
    assert rc == 0, "requirements failed"
    sh(f"uv pip install --python {PY} rdkit h5py tqdm")
    sh(f"uv pip install --python {PY} torch_scatter -f https://data.pyg.org/whl/torch-2.6.0+cu124.html", timeout=1800)
    sh(f"bash env/patch_ms_pred.sh", cwd=REPO)
    sh(f"uv pip install --python {PY} --no-deps -e ./ms-pred", cwd=REPO)
    rc, _ = sh(f"uv pip install --python {PY} --no-deps -e .", cwd=REPO)
    assert rc == 0, "pip -e . failed"
    sh(f"bash env/fix_safe_imports.sh", cwd=REPO, env=dict(os.environ, CONDA_PREFIX=str(VENV)))
    _, v = sh(f"{PY} -c \"import torch, sys, safe, rdkit; print(sys.version.split()[0], torch.__version__, torch.cuda.is_available())\"")
    _, fr = sh(f"uv pip freeze --python {PY}", tail=3)
    (W / "frigid_npx_freeze.txt").write_text(fr)
    return dict(versions=v.strip()[-80:])


BUILD_DS = r"""
import glob, json, sys, importlib.util
from pathlib import Path
import numpy as np, pandas as pd
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
REPO, DS = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(REPO / "ms-pred" / "src"))
import types, importlib.abc, importlib.machinery
class _StubMeta(type):
    # class-level attribute access on a stub class returns another stub class (e.g. `from torch import nn; nn.Module`)
    def __getattr__(cls, n):
        if n.startswith("__") and n.endswith("__"):
            raise AttributeError(n)
        return type(n, (_StubObj,), {})
class _StubObj(metaclass=_StubMeta):
    # what a stub attribute is: a class (ms_pred subclasses ray's TuneCallback at import time) whose instances absorb
    # calls, attribute access, indexing and arithmetic; none of it runs in the subformula / MIST / DLM code paths
    def __init__(self, *a, **k):
        pass
    def __call__(self, *a, **k):
        return _StubObj()
    def __getattr__(self, n):
        if n.startswith("__") and n.endswith("__"):
            raise AttributeError(n)
        return _StubObj()
    def __getitem__(self, k):
        return _StubObj()
    def __setitem__(self, k, v):
        pass
    def __iter__(self):
        return iter(())
    def __len__(self):
        return 0
    def __bool__(self):
        return False
    def _op(self, *a):
        return _StubObj()
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = __or__ = __ror__ = _op
    __and__ = __rand__ = __neg__ = __invert__ = __matmul__ = __rmatmul__ = _op
class _StubFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    # stub packages (any submodule depth) for optional deep-learning deps of ms_pred that the code paths used here never
    # call (dgl has no wheel for torch 2.6; ray / torch_sparse are not in FRIGID's pip requirements)
    def __init__(self, roots):
        self.roots = set(roots)
    def find_spec(self, fullname, path, target=None):
        if fullname.split(".")[0] in self.roots:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None
    def create_module(self, spec):
        m = types.ModuleType(spec.name)
        m.__path__ = []
        m.__file__ = "<stub " + spec.name + ">"
        m.__version__ = "0.0.0"
        def _ga(name):
            if name.startswith("__") and name.endswith("__"):
                raise AttributeError(name)
            return type(name, (_StubObj,), {})
        m.__getattr__ = _ga
        return m
    def exec_module(self, module):
        pass
_missing = []
for _mn in ("torch_scatter", "dgl", "torch_geometric"):
    try:
        __import__(_mn)
    except Exception:
        _missing.append(_mn)
if _missing:
    sys.meta_path.insert(0, _StubFinder(_missing))
    print("STUBBED", _missing)
class _LastResort(_StubFinder):
    # appended LAST and only while ms-pred imports: a module of the ALLOW list that no real finder resolves becomes a
    # stub package (real installed packages still load normally). Only heavy optional ML deps of ms_pred are allowed:
    # probing imports such as Cython must keep raising ImportError (scipy breaks on a stubbed Cython).
    # Only roots that are NOT installed at all: for an installed root (pytorch_lightning 2.6.6 in the kernel) a missing
    # submodule must keep raising ImportError, or version-compat `try: from x import OldName / except ImportError`
    # blocks (ms_pred misc_utils: LightningLoggerBase) take a stub module instead of the real fallback.
    CANDIDATES = ("dgl", "torch_geometric", "torch_sparse", "torch_cluster", "torch_scatter", "ray", "optuna",
                  "hyperopt", "pytorch_lightning", "wandb", "tensorboard", "tensorboardX", "pygmtools", "pygm")
    ALLOW = set()
    def find_spec(self, fullname, path, target=None):
        if fullname.split(".")[0] in self.ALLOW:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None
_LastResort.ALLOW = {r for r in _LastResort.CANDIDATES if r in _missing or importlib.util.find_spec(r) is None}
print("LAST-RESORT stub roots (absent):", sorted(_LastResort.ALLOW))
_lr = _LastResort([])
sys.meta_path.append(_lr)
spec = importlib.util.spec_from_file_location("assign_sub", REPO / "ms-pred/data_scripts/forms/01_assign_subformulae.py")
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
sys.meta_path.remove(_lr)
print("STUBBED at ms-pred import:", sorted({n.split(".")[0] for n, m in list(sys.modules.items())
                                             if str(getattr(m, "__file__", "")).startswith("<stub")}))
comp = sorted(glob.glob("/kaggle/input/**/train.parquet", recursive=True))
assert comp, "competition train.parquet not attached"
cols = ["ingest_lib", "inchikey14", "normalized_smiles", "adduct", "ms2_mzs", "ms2_normalized_intensities", "precursor_mz"]
tr = pd.read_parquet(comp[0], columns=cols)
TIMS_IK = ["WRUYSVOODWJQFL", "XXFYNNHTZTUGCS", "DXLNSUVSEQAXOG", "NFYCKXVAVSWMMR", "SLGYIJISOJEHIS", "ZQMRMIRLOFCRHU", "KBHJLAKPAHRYEY", "GCNXFFICMQWBEB", "UJWKXZIRPIILBR", "BEXQPIQQDMZBLA", "TZRWDWKXDUAVKB", "ISAGUPGIYABCGK", "VDTYYNBIYDHPJU", "JJYUGTWBQRYSTQ", "QHEBYNVJQWSAMH", "WECRDHAIJNGHKS", "QTLUKRQCHPEODC", "OOXNKOMWIBSABS", "IXISRCMTPDUGPV", "XFHLOYCLMCTXAR", "OCUJYKCNUPTBED", "JJNWMUDJEBPGGA", "CDRAUTFEAMIHOP", "UDJJWPYGVHKKGP", "FJVWREVOEHRTQC", "NRMQYECIASCFOF", "YCZADYYNPXGUMN", "FJLVCLLRILIBDX", "XNRUZXGMJCDIMO", "SJOITMBJIDECBL", "SHHGSFYJIIZIPW", "NGJDEPCIGMCLHI", "JAZPQKOTGZBLBX", "AJJHFYCIKKXFMP", "ZHNTUSLZHIKDBL", "NJYCZSXALFACQO", "KWSNXJFXKWHLPQ", "LSPOEQPYTCLGSL", "WLMNUGAWPNKUOC", "YOADJBZELNKETG", "SKBXYAQDOZLMBB", "IXUGFSJBPYFUIX", "CSFAMZXLZFXFPJ", "QJHRRNHSPKUUPS", "YWDDUVAQEVZDJT", "RBOVJHHEGYWUIT", "KYRLYCHVOPHITP", "AHHFJJPQVWXEEH", "ZUZZPPAJBKGYIV", "ITRBNPPOBCPGRW", "GYOBWJOLNXEMFV", "JQOZNGFBHDQMGW", "ICSBEFFGMPQACA", "FISDUVXBTLFBQM", "DNCSKGQBOUTZLJ", "XWXYNPSFFGWJCY", "JLGIEVWKTIDYMA", "DDEBQJGUOXHCEG", "VEUOAZDKGYGPOI", "BVTCVZFKKWAXPL"]
q = tr[tr.inchikey14.isin(TIMS_IK) & (tr.adduct == "[M+H]+") & (tr.ingest_lib == "enveda-180")]
assert q.inchikey14.nunique() == len(TIMS_IK), ("tims identities found", q.inchikey14.nunique())
(DS / "spec_files").mkdir(parents=True, exist_ok=True)
sub_dir = DS / "subformulae" / "default_subformulae"; sub_dir.mkdir(parents=True, exist_ok=True)   # the path benchmark_spec2mol uses with --data-dir
(DS / "splits").mkdir(exist_ok=True)
rows, n_null = [], 0
for i, (k, g) in enumerate(q.groupby("inchikey14", sort=True)):
    smi = g.normalized_smiles.iloc[0]
    m = Chem.MolFromSmiles(smi)
    if m is None:
        continue
    form = rdMolDescriptors.CalcMolFormula(m)
    peaks = []
    for mz, it in zip(g.ms2_mzs, g.ms2_normalized_intensities):
        mz, it = np.asarray(mz, float), np.asarray(it, float)
        if len(mz) and it.max() > 0:
            peaks.append(np.stack([mz, it / it.max()], 1))
    if not peaks:
        continue
    arr = np.concatenate(peaks, 0)
    name = f"npx{i:04d}"
    out = A.get_output_dict(name, arr, form, "ppm", 10.0, 0.001, "[M+H]+", max_formulae=50)
    n_null += int(out.get("output_tbl") is None)
    (sub_dir / f"{name}.json").write_text(json.dumps(out, indent=4))
    pm = float(np.median(g.precursor_mz))
    lines = [f">compound {name}", f">formula {form}", f">parentmass {pm}", ">ionization [M + H]+", ">InChi None",
             f">InChIKey {k}", "", ">ms2peaks"] + [f"{a:.6f} {b:.6f}" for a, b in arr]
    (DS / "spec_files" / f"{name}.ms").write_text(chr(10).join(lines) + chr(10))
    rows.append(dict(dataset="npx", spec=name, name=name, ionization="[M+H]+", formula=form, smiles=smi,
                     inchikey=k, instrument="Q-ToF (LCMS)"))
lab = pd.DataFrame(rows)
lab.to_csv(DS / "labels.tsv", sep=chr(9), index=False)
sp = pd.DataFrame(dict(name=lab.spec, split="test"))
sp.to_csv(DS / "split.tsv", sep=chr(9), index=False)   # --data-dir reads <dir>/split.tsv
sp.to_csv(DS / "splits" / "npx_all_test.tsv", sep=chr(9), index=False)
print("DATASET", json.dumps(dict(structures=len(lab), spectra_rows=int(len(q)), null_subformula=n_null)))
"""


def dataset():
    sc = TMP / "build_ds.py"
    sc.write_text(BUILD_DS)
    rc, out = sh(f"{PY} {sc} {REPO} {DS}", timeout=3600, tail=15)
    assert rc == 0, "dataset build failed"
    line = [l for l in out.splitlines() if l.startswith("DATASET ")]
    return json.loads(line[-1][8:]) if line else None


def bench():
    ck = REPO / "checkpoints"
    mist = sorted(ck.rglob("mist_canopus*"))[0]
    dlm = (sorted(ck.rglob("frigid_base*")) + sorted(ck.rglob("DLM*")))[0]   # the Zenodo archive names it DLM.ckpt
    cfg = REPO / "configs" / "spec2mol_benchmark_canopus.yaml"
    txt = cfg.read_text().replace("splits/canopus_hplus_100_0.tsv", "splits/npx_all_test.tsv")
    cfg2 = REPO / "configs" / "spec2mol_npx.yaml"
    cfg2.write_text(txt)
    out = W / "bench_tims"
    t = time.time()
    rc, txt = sh(f"{PY} scripts/benchmark_spec2mol.py --config {cfg2} --mist-checkpoint {mist} --dlm-checkpoint {dlm} "
                 f"--data-dir {DS} --split test --max-spectra {MAX_SPECTRA} --max-attempts {MAX_ATTEMPTS} --output-dir {out}", cwd=REPO, timeout=6 * 3600, tail=30)
    secs = time.time() - t
    agg = json.loads((out / "aggregate_statistics.json").read_text()) if (out / "aggregate_statistics.json").exists() else None
    return dict(rc=rc, seconds=round(secs), aggregate=agg)


step("1_restore", restore)
step("2_env", env)
if STATUS["2_env"]["ok"]:
    step("3_dataset", dataset)
if STATUS.get("3_dataset", {}).get("ok"):
    step("4_bench", bench)
log("FRIGID-NPX DONE", json.dumps({k: v.get("ok") for k, v in STATUS.items()}))
