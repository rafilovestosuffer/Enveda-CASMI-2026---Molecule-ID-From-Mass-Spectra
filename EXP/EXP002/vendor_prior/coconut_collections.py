"""expA217 step 0: COCONUT (Nov 2026 CSV, CC0) -> per-collection InChIKey14 membership, and enrichment of each
collection among train source libraries (which collections did Enveda buy its natural-product standards from?).

Reads the zipped COCONUT CSV in chunks; writes
  <out>/coconut_collections_k14.parquet  (key14, collection) long table
  <out>/collection_enrichment.csv        per collection: share of each train ingest_lib's molecules in it
No test data, no labels beyond train.parquet's own structures.

Usage: python coconut_collections.py <coconut_csv.zip> <train_lib_k14.parquet> <out_dir>
"""
import sys, zipfile, io, os
import pandas as pd

zp, tk, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
z = zipfile.ZipFile(zp)
name = [n for n in z.namelist() if n.lower().endswith('.csv')][0]
print('csv', name, flush=True)
with z.open(name) as f:
    head = pd.read_csv(f, nrows=3)
print(head.columns.tolist(), flush=True)
print(head.T.head(60).to_string()[:4000], flush=True)

kcol = next(c for c in head.columns if c.lower() in ('standard_inchi_key', 'inchikey', 'standard_inchikey', 'inchi_key'))
ccol = next(c for c in head.columns if 'collection' in c.lower())
print('key col', kcol, '| collection col', ccol, flush=True)

rows = []
with z.open(name) as f:
    for ch in pd.read_csv(f, usecols=[kcol, ccol], chunksize=100_000, dtype=str):
        ch = ch.dropna()
        ch['key14'] = ch[kcol].str[:14]
        for k, cs in zip(ch.key14, ch[ccol]):
            for c in str(cs).split('|'):
                c = c.strip()
                if c:
                    rows.append((k, c))
long = pd.DataFrame(rows, columns=['key14', 'collection']).drop_duplicates()
long.to_parquet(os.path.join(out, 'coconut_collections_k14.parquet'), index=False)
print('membership rows', len(long), 'keys', long.key14.nunique(), 'collections', long.collection.nunique(), flush=True)

tr = pd.read_parquet(tk)
libs = tr.groupby('ingest_lib').inchikey14.apply(set).to_dict()
coll = long.groupby('collection').key14.apply(set).to_dict()
allk = set(long.key14)
res = []
for c, ks in coll.items():
    r = dict(collection=c, n=len(ks))
    for lib, s in libs.items():
        r[lib] = len(s & ks) / max(1, len(s))
    res.append(r)
res = pd.DataFrame(res)
r0 = dict(collection='ANY_COCONUT', n=len(allk))
for lib, s in libs.items():
    r0[lib] = len(s & allk) / max(1, len(s))
res = pd.concat([pd.DataFrame([r0]), res]).sort_values('enveda-np-examples', ascending=False)
res.to_csv(os.path.join(out, 'collection_enrichment.csv'), index=False)
pd.set_option('display.width', 250)
cols = ['collection', 'n', 'enveda-np-examples', 'enveda-180', 'riken', 'gnps', 'massbank', 'pluskal_ms2', 'mona']
print(res[cols].head(40).to_string(float_format=lambda x: f'{x:.3f}'))
