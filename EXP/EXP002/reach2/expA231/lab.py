"""expA231 (D-2026-12-01-07): how many enveda-np-examples structures are one-step vs two-step derivatives of the
candidate pool (the pool minus the structure itself = a database-removal / class-3 simulation)?

Uses the public pipeline's derive.py transforms that vt0 was built with (vt_tf_names.json) and the 710,701-structure pool
(ahmedberatozer/casmi26-v2-pool). Exact formula bookkeeping: a parent for path (a) has formula F_T - d_a, for path (a, b)
F_T - d_a - d_b. A truth counts as reached when a product's non-isomeric canonical SMILES equals the truth's (tautomer
variants count as misses at both depths). W1 / W2 = distinct products with the truth's formula (the window the tier would
have to rank). No fitting. Writes outputs/rows.csv and outputs/metrics.json (partial results every 10 molecules).
"""
import glob, json, os, subprocess, sys, time, random, re
from collections import Counter, defaultdict
import numpy as np

T0 = time.time()
OUT = os.environ.get('OUT_DIR', 'outputs')
os.makedirs(OUT, exist_ok=True)
INP = os.environ.get('LAB_INPUT', '/kaggle/input')   # LAB_INPUT: local smoke test only
LIMIT_S = 10.3 * 3600


def find(pat):
    return sorted(glob.glob(os.path.join(INP, '**', pat), recursive=True))


_cp = f'cp{sys.version_info.major}{sys.version_info.minor}'
whl = [w for w in find('rdkit*.whl') if f'-{_cp}-' in os.path.basename(w)]
if whl:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', whl[0]], check=False)
import rdkit  # noqa: E402
from rdkit import Chem, RDLogger  # noqa: E402
from rdkit.Chem.rdMolDescriptors import CalcMolFormula  # noqa: E402
RDLogger.DisableLog('rdApp.*')
import pandas as pd  # noqa: E402
import pyarrow.dataset as ds  # noqa: E402

info = dict(rdkit=rdkit.__version__)
names = json.load(open(find('vt_tf_names.json')[0]))
cands = []
for p in find('derive.py'):
    src = open(p, encoding='utf-8').read()
    ns = {}
    try:
        exec(compile(src.replace('from . import chem', 'chem = None'), p, 'exec'), ns)
    except Exception:
        continue
    if all(n in ns.get('_TRANSFORMS', {}) for n in names):
        cands.append((p, ns))
assert cands, 'no derive.py covers vt_tf_names.json'
D = cands[0][1]
TF = D['_TRANSFORMS']
apply = D['apply_transform']
info['derive_used'] = cands[0][0]
info['n_transforms'] = len(names)


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


def fcount(f):
    if not isinstance(f, str) or '+' in f or '-' in f or '.' in f:
        return None
    c = Counter()
    for el, n in re.findall(r'([A-Z][a-z]?)(\d*)', f):
        c[el] += int(n) if n else 1
    return c


def fkey(c):
    return tuple(sorted((k, v) for k, v in c.items() if v))


def minus(c, d):
    if c is None:
        return None
    r = Counter(c)
    for k, v in d.items():
        r[k] -= v
    if any(v < 0 for v in r.values()):
        return None
    return r


def noniso(m):
    try:
        return Chem.MolToSmiles(m, isomericSmiles=False)
    except Exception:
        return None


# ---- pool: formula index ----
pool = pd.read_parquet(find('pool_meta.parquet')[0], columns=['smiles'])
SMI = pool.smiles.astype(str).values


def pool_formulas(chunk):
    out = []
    for i in chunk:
        m = Chem.MolFromSmiles(SMI[i])
        out.append((int(i), CalcMolFormula(m) if m is not None else None))
    return out


from multiprocessing import Pool  # noqa: E402


class _Serial:   # LAB_SERIAL=1: local smoke test on Windows (no fork); Kaggle uses the process pool
    def __init__(self, *a):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def imap_unordered(self, fn, items, chunksize=1):
        return map(fn, items)

    def terminate(self):
        pass


if os.environ.get('LAB_SERIAL') == '1':
    Pool = _Serial  # noqa: F811
IDX = defaultdict(list)
with Pool(os.cpu_count()) as P:
    for res in P.imap_unordered(pool_formulas, np.array_split(np.arange(len(SMI)), 200)):
        for i, f in res:
            c = fcount(f)
            if c is not None:
                IDX[fkey(c)].append(i)
info['pool_rows'] = int(len(SMI))
info['pool_formulas'] = len(IDX)
log('pool indexed', len(SMI), 'formulas', len(IDX))

# ---- truths: enveda-np-examples ----
tr = sorted(glob.glob(os.path.join(INP, '**', 'train.parquet'), recursive=True), key=len)[0]
t = ds.dataset(tr).to_table(columns=['inchikey14', 'normalized_smiles'],
                            filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas()
t = t.groupby('inchikey14').normalized_smiles.first().reset_index()
order = list(range(len(t)))
random.Random(0).shuffle(order)
t = t.iloc[order].reset_index(drop=True)
log('truths', len(t))
DELTA = {n: TF[n][1] for n in names}


def run_truth(row):
    k14, smi = row
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    tgt = noniso(m)
    FT = fcount(CalcMolFormula(m))
    if FT is None or tgt is None:
        return None
    kT = fkey(FT)

    def is_self(i):
        mm = Chem.MolFromSmiles(SMI[i])
        if mm is None:
            return True
        if noniso(mm) == tgt:
            return True
        try:
            return Chem.MolToInchiKey(mm)[:14] == k14
        except Exception:
            return False

    # one step: parent formula F_T - d_a
    W1, r1, path1, np1 = set(), False, None, 0
    for a in names:
        fp = minus(FT, DELTA[a])
        if fp is None:
            continue
        kp = fkey(fp)
        for i in IDX.get(kp, []):
            if kp == kT and is_self(i):
                continue
            pm = Chem.MolFromSmiles(SMI[i])
            np1 += 1
            if pm is None:
                continue
            for pr in apply(pm, a, max_products=32):
                s = noniso(pr)
                if s:
                    W1.add(s)
                    if s == tgt and not r1:
                        r1, path1 = True, a
    # two steps (ordered pairs a then b): parent formula F_T - d_b - d_a
    W2, r2, path2, np2, budget = set(), r1, None, 0, 200000
    for a in names:
        if budget <= 0:
            break
        for b in names:
            if budget <= 0:
                break
            fp = minus(minus(FT, DELTA[b]), DELTA[a])
            if fp is None:
                continue
            kp = fkey(fp)
            for i in IDX.get(kp, []):
                if kp == kT and is_self(i):
                    continue
                pm = Chem.MolFromSmiles(SMI[i])
                np2 += 1
                if pm is None:
                    continue
                for im in apply(pm, a, max_products=16):
                    for pr in apply(im, b, max_products=16):
                        budget -= 1
                        s = noniso(pr)
                        if s:
                            W2.add(s)
                            if s == tgt and not r2:
                                r2, path2 = True, (a, b)
                if budget <= 0:
                    break
    W2 |= W1
    return dict(ik14=k14, r1=r1, r2=r2, path1=path1, path2='>'.join(path2) if path2 else None,
                W1=len(W1), W2=len(W2), np1=np1, np2=np2, capped=budget <= 0)


rows = []


def dump(final=False):
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, 'rows.csv'), index=False)
    m = dict(info, n=len(R), seconds=round(time.time() - T0), final=final)
    if len(R):
        new = R.r2 & ~R.r1
        m.update(R1=float(R.r1.mean()), R2=float(R.r2.mean()), R2new=float(new.mean()),
                 W1_med=float(R.W1.median()), W2_med=float(R.W2.median()),
                 W1_med_reached=float(R[R.r1].W1.median()) if R.r1.any() else None,
                 W2_med_new=float(R[new].W2.median()) if new.any() else None,
                 capped=int(R.capped.sum()), path1_top=R.path1.value_counts().head(10).to_dict(),
                 path2_top=R.path2.value_counts().head(15).to_dict())
        ratio = (m['W2_med'] / m['W1_med']) if m['W1_med'] else None
        m['W_ratio'] = ratio
        if len(R) >= 100:
            ok = m['R2new'] >= 0.5 * m['R1'] and m['R2new'] >= 0.10 and ratio is not None and ratio <= 30
            m['verdict'] = 'PASS' if ok else 'FAIL'
        else:
            m['verdict'] = 'INCOMPLETE'
    json.dump(m, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1, default=str)
    return m


with Pool(os.cpu_count()) as P:
    for res in P.imap_unordered(run_truth, list(zip(t.inchikey14, t.normalized_smiles)), chunksize=1):
        if res is not None:
            rows.append(res)
            if len(rows) % 10 == 0:
                m = dump()
                log(len(rows), {k: m.get(k) for k in ('R1', 'R2', 'R2new', 'W1_med', 'W2_med', 'capped')})
        if time.time() - T0 > LIMIT_S:
            P.terminate()
            break
m = dump(final=True)
log(json.dumps(m, default=str))
