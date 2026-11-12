import pandas as pd, numpy as np
from rdkit import Chem, RDLogger; from rdkit.Chem import Descriptors
RDLogger.DisableLog('rdApp.*')
cols=['ingest_lib','normalized_smiles','inchikey14','instrument_type','adduct','precursor_mz','precursor_error_ppm']
d=pd.read_parquet('data/raw/train.parquet',columns=cols)
d=d[d.ingest_lib.str.contains('enveda',case=False,na=False)]
print(d.groupby(['ingest_lib','instrument_type']).size())
ADD={'[M+H]+':1.007276,'[M-H]-':-1.007276,'[M+Na]+':22.989218,'[M+NH4]+':18.033823,'[M+K]+':38.963158,'[M+CH2O2-H]-':44.998201,'[M+Cl]-':34.969402}
d['nm']=d.precursor_mz-d.adduct.map(ADD)
g=d.dropna(subset=['nm']).groupby(['ingest_lib','inchikey14']).agg(nm=('nm','median'),smi=('normalized_smiles','first'),n=('nm','size')).reset_index()
g['ex']=[Descriptors.ExactMolWt(Chem.MolFromSmiles(s)) if Chem.MolFromSmiles(s) else np.nan for s in g.smi]
g['ppm']=(g.ex-g.nm)/g.nm*1e6
for lib,x in g.groupby('ingest_lib'):
    p=x.ppm.dropna(); dd=(p+1.5).abs()
    print(lib,len(p),'median %.2f'%p.median(),'q05 %.2f q95 %.2f'%(p.quantile(.05),p.quantile(.95)),'>3 from -1.5: %.3f'%(dd>3).mean(),'>5: %.3f'%(dd>5).mean(), '>8: %.3f'%(dd>8).mean())
print(d.adduct.value_counts().head(10))
