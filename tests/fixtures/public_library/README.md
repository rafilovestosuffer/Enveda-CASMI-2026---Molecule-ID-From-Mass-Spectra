# Public-docs library fixture

GNPS-**shaped** JSON authored from public chemistry (caffeine, glucose, chrysin,
acetone). Field names follow the GNPS library docs (`SMILES`, `Precursor_MZ`,
`Adduct`, `peaks_json`). Peak m/z values are well-known teaching fragments, not
copied from a GNPS/MassBank dump and **not** from the competition parquet.

Used by `tests/test_public_library.py`. The real tiny GNPS slice (if fetched)
lives in `data/external/` and is gitignored.
