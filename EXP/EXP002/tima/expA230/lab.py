# expA230 (D-2026-12-01-04): taxonomically informed scoring (TIMA, Rutz et al. 2019) feasibility on enveda-np-examples.
# Kaggle CPU via gpu.cmd, internet on. Inputs: competition train.parquet (np-examples rows only) and the LOTUS frozen
# metadata export (Zenodo 19360665, 260413_frozen_metadata.csv.gz, CC BY 4.0, md5 b17048b3...). Writes $OUT_DIR/metrics.json.
# No fitting: fixed scores, leave-one-out consensus. Labels are the np-examples' own structures (host-provided examples).
import os, glob, json, time, hashlib, urllib.request, math
import numpy as np, pandas as pd
import pyarrow.dataset as ds
t0 = time.time()
OUT = os.environ.get('OUT_DIR', 'outputs'); os.makedirs(OUT, exist_ok=True)
log = lambda *a: print(f'[{time.time() - t0:6.0f}s]', *a, flush=True)
URL = 'https://zenodo.org/records/19360665/files/260413_frozen_metadata.csv.gz?download=1'
MD5 = 'b17048b3b77daae9ab1e480b6591aabd'
gz = '/kaggle/working/lotus_meta.csv.gz' if os.path.isdir('/kaggle/working') else 'lotus_meta.csv.gz'
if not os.path.exists(gz):
    urllib.request.urlretrieve(URL, gz)
md5 = hashlib.md5(open(gz, 'rb').read()).hexdigest()
log('lotus md5', md5, 'ok' if md5 == MD5 else 'MISMATCH')
L = pd.read_csv(gz, low_memory=False)
open(os.path.join(OUT, 'lotus_cols.txt'), 'w').write('\n'.join(f'{c}\t{L[c].dropna().astype(str).head(3).tolist()}' for c in L.columns))
log('lotus rows', len(L), 'cols', len(L.columns))
col = lambda *names: next(c for c in L.columns for n in names if c == n)
c_ik = col('structure_inchikey')
c_f = col('structure_molecular_formula')
c_org = col('organism_name', 'organism_wikidata')
c_fam = col('organism_taxonomy_06family')
c_gen = col('organism_taxonomy_08genus')
c_kin = next((c for c in L.columns if c in ('organism_taxonomy_02kingdom',)), None)
c_dom = next((c for c in L.columns if c in ('organism_taxonomy_01domain',)), None)
L = L[L[c_ik].notna() & L[c_f].notna()].copy()
L['ik14'] = L[c_ik].astype(str).str[:14]
for c in (c_fam, c_gen, c_org):
    L[c] = L[c].astype(str).where(L[c].notna(), None)
plantish = lambda r: any(isinstance(v, str) and v in ('Archaeplastida', 'Plantae', 'Viridiplantae', 'Streptophyta', 'Tracheophyta')
                         for v in r)
kcols = [c for c in (c_dom, c_kin, 'organism_taxonomy_03phylum') if c and c in L.columns]
L['plant'] = L[kcols].apply(lambda r: plantish(r.values), axis=1) if kcols else False
log('kingdom values', L[c_kin].value_counts().head(8).to_dict() if c_kin else None)
S = L.groupby('ik14').agg(formula=(c_f, 'first'), n_org=(c_org, 'nunique'), plant=('plant', 'max'),
                         fams=(c_fam, lambda s: set(x for x in s if x)), gens=(c_gen, lambda s: set(x for x in s if x)))
log('lotus structures', len(S))

tr = sorted(glob.glob('/kaggle/input/**/train.parquet', recursive=True), key=len)[0]
np_ex = ds.dataset(tr).to_table(columns=['inchikey14'], filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas()
K = sorted(set(np_ex.inchikey14.astype(str)))
cov = [k for k in K if k in S.index]
log('np-examples', len(K), 'in LOTUS', len(cov))
m = {'n_np': len(K), 'n_lotus': len(cov), 'n_plant': int(sum(bool(S.at[k, 'plant']) for k in cov))}
fam_cnt = {}; gen_cnt = {}
for k in cov:
    for f in S.at[k, 'fams']: fam_cnt[f] = fam_cnt.get(f, 0) + 1
    for g in S.at[k, 'gens']: gen_cnt[g] = gen_cnt.get(g, 0) + 1
top_f = sorted(fam_cnt.items(), key=lambda x: -x[1])[:15]
m['top_families'] = top_f; m['top_genera'] = sorted(gen_cnt.items(), key=lambda x: -x[1])[:15]
top10 = {f for f, _ in top_f[:10]}
m['top10_family_share'] = float(np.mean([bool(S.at[k, 'fams'] & top10) for k in cov])) if cov else 0.0
m['n_families'] = len(fam_cnt); m['n_genera'] = len(gen_cnt)

by_f = S.groupby('formula').groups
def tax(fams, gens, fc, gc):
    a = max((math.log1p(fc.get(f, 0)) for f in fams), default=0.0)
    b = max((math.log1p(gc.get(g, 0)) for g in gens), default=0.0)
    return a + b
rows = []
for k in cov:
    F = S.at[k, 'formula']; C = list(by_f[F])
    if len(C) < 2:
        continue
    fc = dict(fam_cnt); gc = dict(gen_cnt)           # leave-one-out: remove the truth's own contribution
    for f in S.at[k, 'fams']: fc[f] -= 1
    for g in S.at[k, 'gens']: gc[g] -= 1
    sub = S.loc[C]
    fame = np.log1p(sub.n_org.values.astype(float))
    tx = np.array([tax(a, b, fc, gc) for a, b in zip(sub.fams, sub.gens)])
    pl = sub.plant.values.astype(float)
    ti = C.index(k)
    def rr(s):   # reciprocal rank of the truth, ties broken pessimistically (truth after equal scores)
        r = 1 + int(np.sum(s > s[ti])) + int(np.sum(s == s[ti])) - 1
        return 1.0 / r if r <= 25 else 0.0
    rows.append({'ik14': k, 'n_cand': len(C), 'n_org': int(S.at[k, 'n_org']), 'rr_fame': rr(fame), 'rr_tax': rr(tx),
                 'rr_tax_fame': rr(tx + fame), 'rr_plant_fame': rr(pl + fame), 'rr_rand': float(np.mean([1.0 / r for r in range(1, min(len(C), 25) + 1)]) * min(len(C), 25) / len(C))})
R = pd.DataFrame(rows); R.to_csv(os.path.join(OUT, 'tima_rows.csv'), index=False)
def boot(d, n=2000, seed=0):
    rng = np.random.default_rng(seed); d = np.asarray(d)
    if len(d) == 0: return [0.0, 0.0, 0.0]
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return [float(d.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
m['n_loo'] = len(R)
for c in ('rr_rand', 'rr_fame', 'rr_tax', 'rr_tax_fame', 'rr_plant_fame'):
    m['mrr_' + c[3:]] = float(R[c].mean()) if len(R) else 0.0
m['delta_tax_fame_vs_fame'] = boot(R.rr_tax_fame - R.rr_fame)
low = R[R.n_org <= 2]
m['n_low'] = len(low); m['delta_low'] = boot(low.rr_tax_fame - low.rr_fame)
m['wins_losses'] = [int((R.rr_tax_fame > R.rr_fame).sum()), int((R.rr_tax_fame < R.rr_fame).sum())]
plant_share = m['n_plant'] / max(1, m['n_np'])
m['verdict'] = ('PASS' if plant_share >= 0.6 and m['delta_tax_fame_vs_fame'][0] >= 0.05 and m['delta_tax_fame_vs_fame'][1] > 0
                and m['delta_low'][0] > 0 else 'FAIL')
m['runtime_s'] = round(time.time() - t0)
json.dump(m, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1, default=str)
log(json.dumps({k: v for k, v in m.items() if k not in ('top_families', 'top_genera')}, default=str))
log('top families', top_f[:10])
