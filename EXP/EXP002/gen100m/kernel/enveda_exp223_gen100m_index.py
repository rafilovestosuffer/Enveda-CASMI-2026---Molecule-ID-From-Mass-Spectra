#!/usr/bin/env python3
# expA223 (reports/expA223_prereg_2026-11-21.md): generated natural-product space of Tay et al. 2023 (figshare
# collection 6482266, CC0). CPU kernel, internet on, rafiurrahman01. Builds an index of the 100 M raw RNN samples
# (unique structures + sampling count) and measures, on labelled train structures, whether the generated space contains
# natural-product truths the generator never saw, and how high sampling frequency ranks them among same-formula
# generated structures. No submission; the test file is not read.
import os, sys, time, json, glob, hashlib, subprocess, shutil

t0 = time.time()


def log(*a):
    print(f'[{time.time() - t0:7.0f}s]', *a, flush=True)


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'duckdb'], check=True)
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3'])
if r.returncode != 0:   # pin unavailable: latest wheel (version is logged and stored in containment.json)
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit'], check=True)
import rdkit
import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from multiprocessing import Pool
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors, rdMolHash

RDLogger.DisableLog('rdApp.*')
NCPU = os.cpu_count() or 4
W = '/kaggle/working'
T = '/tmp/gen'
os.makedirs(f'{T}/parts', exist_ok=True)
os.makedirs(f'{T}/duck_tmp', exist_ok=True)
log('rdkit', rdkit.__version__, 'duckdb', duckdb.__version__, 'cpus', NCPU,
    'free GB /tmp', round(shutil.disk_usage('/tmp').free / 1e9, 1), 'working', round(shutil.disk_usage(W).free / 1e9, 1))
REPORT = {'rdkit': rdkit.__version__, 'stages': {}}


def save_report():
    with open(f'{W}/containment.json', 'w') as f:
        json.dump(REPORT, f, indent=1, default=float)


FILES = {
    'g100m': ('https://ndownloader.figshare.com/files/39715792', '093b03a13ba853513dc588d8657c9375'),
    'held20': ('https://ndownloader.figshare.com/files/39713482', '0fc5fa1281bc46aa94d4911f6a965949'),
    'train80': ('https://ndownloader.figshare.com/files/39713431', 'a290468b184d161fd8d32521bd6ebe68'),
}


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def fetch(name):
    url, want = FILES[name]
    p = f'{T}/{name}'
    for i in range(6):
        r = subprocess.run(['curl', '-L', '--fail', '--retry', '5', '-s', '-o', p, url])
        if r.returncode == 0 and os.path.exists(p) and md5(p) == want:
            log('fetched', name, os.path.getsize(p))
            return p
        log('fetch failed', name, 'attempt', i, 'rc', r.returncode)
        time.sleep(30)
    raise SystemExit(f'download failed: {name}')


def canon_one(s):
    m = Chem.MolFromSmiles(s) if s else None
    if m is None:
        return None, None, None, None
    try:
        Chem.RemoveStereochemistry(m)
        c = Chem.MolToSmiles(m)
        f = rdMolDescriptors.CalcMolFormula(m)
        w = rdMolDescriptors.CalcExactMolWt(m)
        th = rdMolHash.MolHash(Chem.Mol(m), rdMolHash.HashFunction.HetAtomTautomer)
        return c, f, w, th
    except Exception:
        return None, None, None, None


def canon_chunk(smis):
    return [canon_one(s) for s in smis]


def first_token(line):
    line = (line or '').strip()
    return line.split()[0] if line else ''


# ---------------------------------------------------------------- 1. downloads
P100 = fetch('g100m')
PH = fetch('held20')
PT = fetch('train80')
with open(P100, 'r', errors='replace') as f:
    head = [next(f).rstrip('\n') for _ in range(5)]
log('first lines of the 100M file:', head)
REPORT['head_100m'] = head
REPORT['stages']['download_s'] = time.time() - t0
save_report()

# ---------------------------------------------------------------- 2. raw sample counts
con = duckdb.connect(f'{T}/db.duckdb')
con.execute("SET memory_limit='18GB'")
con.execute(f"SET temp_directory='{T}/duck_tmp'")
con.execute(f'SET threads={NCPU}')
con.execute(f"""CREATE TABLE raw AS
  SELECT regexp_extract(trim(line), '^[^ \\t]+') AS s, count(*)::BIGINT AS n
  FROM read_csv('{P100}', columns={{'line': 'VARCHAR'}}, header=false, delim='{chr(1)}', quote='', escape='',
                auto_detect=false)
  GROUP BY 1""")
tot, uniq = con.execute('SELECT sum(n), count(*) FROM raw').fetchone()
log('raw lines', tot, 'unique strings', uniq)
REPORT['raw_lines'] = int(tot)
REPORT['raw_unique_strings'] = int(uniq)
REPORT['stages']['raw_count_s'] = time.time() - t0
save_report()

# ---------------------------------------------------------------- 3. canonicalise unique strings (parallel)
pool = Pool(NCPU)
reader = con.execute('SELECT s, n FROM raw').fetch_record_batch(2_000_000)
k = 0
for rb in reader:
    s = rb.column(0).to_pylist()
    n = rb.column(1).to_numpy()
    chunks = [s[i:i + 10000] for i in range(0, len(s), 10000)]
    res = [r for part in pool.map(canon_chunk, chunks) for r in part]
    c, f, w, th = zip(*res)
    pq.write_table(pa.table({'canon': list(c), 'formula': list(f), 'mass': pa.array(w, pa.float64()),
                             'taut': list(th), 'n': n}), f'{T}/parts/p{k:04d}.parquet', compression='zstd')
    k += 1
    if k % 5 == 1:
        log('canon batch', k, 'rows', len(s))
log('canonicalised batches', k)
REPORT['stages']['canon_s'] = time.time() - t0
save_report()

con.execute(f"""CREATE TABLE gen AS
  SELECT canon, any_value(formula) AS formula, any_value(mass) AS mass, any_value(taut) AS taut, sum(n)::BIGINT AS n
  FROM read_parquet('{T}/parts/*.parquet') WHERE canon IS NOT NULL GROUP BY canon""")
con.execute("""CREATE TABLE gt AS
  SELECT taut, any_value(formula) AS formula, any_value(canon) AS canon, sum(n)::BIGINT AS n, count(*) AS n_canon
  FROM gen WHERE taut IS NOT NULL GROUP BY taut""")
nu, nsamp, nform = con.execute('SELECT count(*), sum(n), count(DISTINCT formula) FROM gen').fetchone()
ntu = con.execute('SELECT count(*) FROM gt').fetchone()[0]
invalid = con.execute(f"SELECT sum(n) FROM read_parquet('{T}/parts/*.parquet') WHERE canon IS NULL").fetchone()[0]
log('unique canonical', nu, 'unique tautomer hashes', ntu, 'valid samples', nsamp, 'invalid samples', invalid,
    'formulas', nform)
REPORT.update({'unique_canonical': int(nu), 'unique_taut': int(ntu), 'valid_samples': int(nsamp),
               'invalid_samples': int(invalid or 0), 'formulas': int(nform)})
REPORT['stages']['aggregate_s'] = time.time() - t0
save_report()

# ---------------------------------------------------------------- 4. reference structures
def canon_table(smis, tag):
    chunks = [smis[i:i + 5000] for i in range(0, len(smis), 5000)]
    res = [r for part in pool.map(canon_chunk, chunks) for r in part]
    df = pd.DataFrame(res, columns=['canon', 'formula', 'mass', 'taut'])
    log('canon', tag, len(smis), 'parsed', int(df['taut'].notna().sum()))
    return df


def read_smiles_file(p):
    with open(p, 'r', errors='replace') as f:
        return [t for t in (first_token(x) for x in f) if t and t.upper() != 'SMILES']


coco_tr = canon_table(read_smiles_file(PT), 'coconut train80')
coco_ho = canon_table(read_smiles_file(PH), 'coconut heldout20')
rnn_coconut = set(coco_tr['taut'].dropna()) | set(coco_ho['taut'].dropna())

tp = glob.glob('/kaggle/input/**/train.parquet', recursive=True)
log('train.parquet', tp)
tr = pq.read_table(tp[0], columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'molecular_formula']).to_pandas()
g = tr.groupby('inchikey14').agg(smiles=('normalized_smiles', 'first'), formula_train=('molecular_formula', 'first'),
                                 libs=('ingest_lib', lambda x: '|'.join(sorted(set(x)))))
g = g.reset_index()
del tr
ct = canon_table(g['smiles'].tolist(), 'train structures')
g = pd.concat([g, ct[['canon', 'taut', 'formula']]], axis=1)

# NP-likeness (Ertl) if the RDKit contrib scorer is available
np_ok = False
try:
    from rdkit import RDConfig
    sys.path.append(os.path.join(RDConfig.RDContribDir, 'NP_Score'))
    import npscorer
    _npm = npscorer.readNPModel()

    def nps(s):
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        return npscorer.scoreMol(m, _npm) if m is not None else np.nan

    g['np_score'] = [nps(s) for s in g['smiles']]
    np_ok = True
except Exception as e:
    log('NP-likeness scorer unavailable:', repr(e)[:200])
    g['np_score'] = np.nan
REPORT['np_score_available'] = np_ok

# ---------------------------------------------------------------- 5. containment + frequency rank
con.register('ref_t', pd.DataFrame({'taut': sorted(set(g['taut'].dropna()) | set(coco_ho['taut'].dropna())
                                                   | set(coco_tr['taut'].dropna()))}))
con.execute("""CREATE TABLE gtr AS
  SELECT g.taut, g.formula, g.n, g.n_canon,
         rank() OVER (PARTITION BY g.formula ORDER BY g.n DESC) AS rk,
         count(*) OVER (PARTITION BY g.formula) AS nf
  FROM gt g WHERE g.formula IN (SELECT DISTINCT x.formula FROM gt x JOIN ref_t r ON x.taut = r.taut)""")
hit = con.execute('SELECT g.taut, g.n, g.rk, g.nf FROM gtr g JOIN ref_t r ON g.taut = r.taut').fetchdf()
hit = hit.set_index('taut')
log('reference structures found in the generated space:', len(hit))


def panel(df, name):
    d = df[df['taut'].notna()].copy()
    h = d['taut'].map(hit['n'])
    d['in_gen'] = h.notna()
    d['rk'] = d['taut'].map(hit['rk'])
    d['nf'] = d['taut'].map(hit['nf'])
    c = d[d['in_gen']]
    out = {'n': int(len(d)), 'contained': int(len(c)),
           'containment': float(len(c) / len(d)) if len(d) else None,
           'rank1_of_contained': float((c['rk'] <= 1).mean()) if len(c) else None,
           'rank5_of_contained': float((c['rk'] <= 5).mean()) if len(c) else None,
           'rank25_of_contained': float((c['rk'] <= 25).mean()) if len(c) else None,
           'rank25_of_all': float((c['rk'] <= 25).sum() / len(d)) if len(d) else None,
           'median_isomers_per_formula_contained': float(c['nf'].median()) if len(c) else None}
    log(name, json.dumps(out))
    return out, d


P = {}
P['P1_coconut_heldout20'], _ = panel(coco_ho, 'P1')
P['P2_coconut_train80'], _ = panel(coco_tr, 'P2')
g['in_rnn_coconut'] = g['taut'].isin(rnn_coconut)
npx = g[g['libs'].str.contains('enveda-np-examples')]
P['P3_np_examples_all'], d3 = panel(npx, 'P3 all')
P['P3_np_examples_in_rnn_coconut'], _ = panel(npx[npx['in_rnn_coconut']], 'P3 in rnn coconut')
P['P3_np_examples_not_in_rnn_coconut'], _ = panel(npx[~npx['in_rnn_coconut']], 'P3 not in rnn coconut')
pub = g[~g['libs'].str.contains('enveda-180') & ~g['libs'].str.contains('enveda-np-examples') & ~g['in_rnn_coconut']]
P['P4_public_not_in_rnn_coconut'], d4 = panel(pub, 'P4 primary')
if np_ok:
    P['P4_np_like'], _ = panel(pub[pub['np_score'] > 0], 'P4 np-like')
    P['P4_not_np_like'], _ = panel(pub[pub['np_score'] <= 0], 'P4 not np-like')
for lib in sorted({x for s in pub['libs'] for x in s.split('|')}):
    P[f'P4_lib_{lib}'], _ = panel(pub[pub['libs'].str.contains(lib, regex=False)], f'P4 {lib}')
e180 = g[(g['libs'] == 'enveda-180') & ~g['in_rnn_coconut']]
P['P5_enveda180_not_in_rnn_coconut'], _ = panel(e180, 'P5 control')
REPORT['panels'] = P
REPORT['stages']['analysis_s'] = time.time() - t0
save_report()

cols = ['inchikey14', 'libs', 'formula_train', 'np_score', 'in_rnn_coconut', 'taut']
out = g[cols].copy()
out['gen_n'] = out['taut'].map(hit['n'])
out['gen_rank_in_formula'] = out['taut'].map(hit['rk'])
out['gen_isomers_in_formula'] = out['taut'].map(hit['nf'])
out.drop(columns=['taut']).to_csv(f'{W}/truths_gen.csv', index=False)

# ---------------------------------------------------------------- 6. index for later kernels
con.execute(f"""COPY (SELECT canon, formula, mass, taut, n FROM gen ORDER BY formula, n DESC)
  TO '{W}/gen_index.parquet' (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 1000000)""")
log('gen_index.parquet GB', round(os.path.getsize(f'{W}/gen_index.parquet') / 1e9, 2))
pool.close()
REPORT['stages']['total_s'] = time.time() - t0
save_report()
log('done')
