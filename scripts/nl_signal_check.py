# D-2026-11-29-07: aglycone-ion signal for the P126NL neutral-loss term on Enveda training spectra (precursor > 350).
# usage (main checkout root, .venv with RDKit): python scripts/nl_signal_check.py train  -> per-molecule hit rates by class
import pyarrow.dataset as ds, numpy as np, pandas as pd, time, sys
from rdkit import Chem, RDLogger; RDLogger.DisableLog('rdApp.*')
t=time.time()
HEX=Chem.MolFromSmarts('[#6;!$([#6]1[#8][#6][#6][#6][#6]1)]-[OX2]-[CH1;R1]1-[OX2;R1]-[CH1;R1](-[CH2]-[OH1])-[CH1;R1](-[OH1])-[CH1;R1](-[OH1])-[CH1;R1]-1-[OH1]')
SUG=Chem.MolFromSmarts('[CH1;R1]1-[OX2;R1]-[CH1,CH2;R1]-[CH1;R1](-[OX2])-[CH1;R1](-[OX2])-[CH1;R1]-1')
def lab(s):
    m=Chem.MolFromSmiles(s)
    if m is None: return 'bad'
    return 'hex' if m.HasSubstructMatch(HEX) else ('sugar_other' if m.HasSubstructMatch(SUG) else 'none')
L=162.052824
def hit(mz,it,p):
    mz=np.asarray(mz,float); it=np.asarray(it,float)
    if len(mz)==0 or len(mz)!=len(it) or not np.isfinite(it).any() or np.nanmax(it)<=0: return np.nan
    mz=mz[np.nan_to_num(it)>=0.01*np.nanmax(it)]
    return float(np.any(np.abs(mz-(p-L))<=max(0.005,15e-6*p)))
if sys.argv[1]=='train':
    d=ds.dataset('data/raw/train.parquet')
    cols=['ingest_lib','normalized_smiles','inchikey14','ionization_mode','precursor_mz','ms2_mzs','ms2_normalized_intensities']
    f=(ds.field('ingest_lib').isin(['enveda-np-examples','enveda-180'])) & (ds.field('precursor_mz')>350)
    df=d.to_table(columns=cols,filter=f).to_pandas(); print('rows',len(df),round(time.time()-t))
    lb={s:lab(s) for s in df.normalized_smiles.unique()}; df['lab']=df.normalized_smiles.map(lb)
    df['h']=[hit(a,b,p) for a,b,p in zip(df.ms2_mzs,df.ms2_normalized_intensities,df.precursor_mz)]
    print('hits done',round(time.time()-t))
    for lib in ['enveda-np-examples','enveda-180']:
        s=df[df.ingest_lib==lib]; print('==',lib,'spectra',len(s),'mols',s.inchikey14.nunique())
        for mode in ['positive','negative']:
            q=s[s.ionization_mode==mode]
            if not len(q): continue
            g=q.groupby(['inchikey14','lab']).h.max().reset_index()
            print(' ',mode,'per-molecule any-spectrum hit (n, rate):',{k:(int((g.lab==k).sum()),round(g[g.lab==k].h.mean(),3)) for k in ['hex','sugar_other','none']},
                  ' per-spectrum:',q.groupby('lab').h.mean().round(3).to_dict())
else:
    tr=pd.read_parquet('tmp/dummy_truth.parquet'); print(tr.columns.tolist(),len(tr))
    te=pd.read_parquet('data/raw/test.parquet',columns=['molecule_id','precursor_mz'])
    order=list(dict.fromkeys(te.molecule_id)); pm=te.groupby('molecule_id').precursor_mz.first()
    print('visible precursor m/z',pm.describe().round(1).to_dict())
    sc=[c for c in tr.columns if 'smiles' in c.lower()][0]; ic=[c for c in tr.columns if 'molecule' in c.lower()][0]
    tr['lab']=[lab(s) for s in tr[sc]]
    print(tr.lab.value_counts().to_dict())
    h=tr[tr.lab=='hex']; print('hexoside ids',h[ic].tolist()[:20]); print('m/z',[round(pm.get(i,0),1) for i in h[ic]][:20]); print('order pos',[order.index(i) for i in h[ic] if i in order][:20])
    print('first 12 test ids',order[:12])
