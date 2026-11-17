"""Build the vendor reference-standard catalogue used by child-103 (expA217).

Source: COCONUT 2.0 CSV export, November 2026 release (CC0), downloaded from
https://coconut.s3.uni-jena.de/prod/downloads/2026-11/coconut_csv-11-2026.zip
Rows whose `collections` field names "AnalytiCon Discovery NPs" or "PhytoLab phyproof(R) Reference Substances" are kept;
key14 = first 14 characters of COCONUT's standard_inchi_key.

Output: vendor_catalogue.parquet with columns key14, vendor ('analyticon' / 'phytolab'), coconut_id.

Usage: python build_catalogue.py <coconut_csv-11-2026.zip> <out_dir>
"""
import sys, os, zipfile
import pandas as pd

zp, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
z = zipfile.ZipFile(zp)
name = [n for n in z.namelist() if n.lower().endswith('.csv')][0]
rows = []
with z.open(name) as f:
    for ch in pd.read_csv(f, usecols=['identifier', 'standard_inchi_key', 'collections'], chunksize=100_000, dtype=str):
        ch = ch.dropna(subset=['standard_inchi_key', 'collections'])
        for cid, ik, cs in zip(ch.identifier, ch.standard_inchi_key, ch.collections):
            for c in str(cs).split('|'):
                c = c.strip()
                if c == 'AnalytiCon Discovery NPs':
                    rows.append((ik[:14], 'analyticon', cid))
                elif c.startswith('PhytoLab phyproof'):
                    rows.append((ik[:14], 'phytolab', cid))
d = pd.DataFrame(rows, columns=['key14', 'vendor', 'coconut_id']).drop_duplicates(['key14', 'vendor'])
d.to_parquet(os.path.join(out, 'vendor_catalogue.parquet'), index=False)
print(d.vendor.value_counts().to_dict(), 'unique key14', d.key14.nunique())
