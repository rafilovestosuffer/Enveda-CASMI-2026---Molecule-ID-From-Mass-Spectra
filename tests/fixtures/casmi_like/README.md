# Synthetic CASMI-like tables

Public teaching-lab molecules only. **Not** competition spectra or labels.

Column names follow the official Data page (`normalized_smiles`, `precursor_mz`,
`adduct`, `collision_energy_ev`, `molecule_id`, …). Peak arrays are dummy
numbers so parquet dtypes exist. Rebuild with:

```
python tests/fixtures/casmi_like/build.py
```
