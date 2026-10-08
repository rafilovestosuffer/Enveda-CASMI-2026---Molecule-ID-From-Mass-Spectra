# Dataset schema (Enveda CASMI 2026)

**Status:** train, test, and sample **verified** 24 Sep 2026 via `python scripts/inspect_schema.py` (names, dtypes, row counts only). `userHasEntered=True`.

Do not treat this note as a license to dump spectra, SMILES, or parquet samples into chat.

## Files (CLI listing, 2026-09-17)

| name | size (bytes) | role |
| --- | --- | --- |
| `train.parquet` | 3,033,286,496 | labeled library (~2.5e6 spectra / ~275k structures on the Data page) |
| `test.parquet` | 4,848,729 | spectra to identify; **replaced by a hidden test of similar size on re-run** |
| `sample_submission.csv` | 43,619 | valid submission shape |

One row per **spectrum**. Predictions are per **`molecule_id`**, not per `spectrum_id`. Verified public test: **1213** spectra. Sample submission: **400** `molecule_id` rows (so ~3 spectra / molecule on the public test). Hidden re-run test is similar size.

## Submission CSV (Evaluation page)

Header and constraints (official Evaluation page):

```
molecule_id,smiles
```

- Every test `molecule_id` exactly once.
- Up to **25** SMILES, best first, semicolon-separated in one cell.
- Fewer than 25 is allowed.
- Rejected if missing those columns, empty, nulls, repeated `molecule_id`, or more than 25 guesses in a cell.

Local writer: `src/io_utils.py` `write_submission` / `validate_submission_frame`.

## test.parquet — 12 columns (Data page)

| column | meaning (page text, condensed) |
| --- | --- |
| `molecule_id` | anonymous compound id; **prediction key** |
| `spectrum_id` | unique spectrum id |
| `ms2_mzs` | fragment m/z array |
| `ms2_normalized_intensities` | aligned intensities; base peak = 1.0 |
| `base_peak_intensity` | raw base-peak intensity before normalisation |
| `adduct` | precursor adduct |
| `ionization_mode` | `positive` or `negative` |
| `instrument_type` | `timsTOF` on test |
| `precursor_mz` | measured precursor m/z |
| `collision_energy_ev` | collision energy in eV, stored as a **list** |
| `collision_energy_orig` | as recorded by the source |
| `collision_energy_orig_units` | `eV` on test |

Test adducts listed on the Data page: `[M+H]+`, `[M+NH4]+`, `[M-H2O+H]+`, `[M-2H2O+H]+`, `[M+Na]+`, `[M+K]+`, `[M-H]-`, `[M-H2O-H]-`, `[M+CH2O2-H]-`, `[M+Cl]-`. (The page also says “one of the seven above”; treat the **ten** listed strings as the list and verify after download.)

## train.parquet — verified 24 Sep 2026

**2,539,608** rows, **18** columns, 3,033,286,496 bytes. **No `molecule_id` or `spectrum_id`.** Split unit is `inchikey14`. Label is `normalized_smiles`.

| column | dtype |
| --- | --- |
| `ingest_lib` | string |
| `normalized_smiles` | string |
| `inchikey` | string |
| `inchikey14` | string |
| `molecular_formula` | string |
| `ionization_mode` | string |
| `instrument_type` | string |
| `adduct` | string |
| `adduct_orig` | string |
| `precursor_mz` | double |
| `precursor_error_ppm` | double |
| `ms2_mzs` | list of double |
| `ms2_normalized_intensities` | list of double |
| `num_peaks` | int64 |
| `base_peak_intensity` | double |
| `collision_energy_ev` | list of double |
| `collision_energy_orig` | string |
| `collision_energy_orig_units` | string |

## What the baseline actually reads

`read_ranking_table(..., role="library"|"query")` loads ranking columns (id, SMILES on train, precursor m/z, adduct, optional collision energy / inchikey14) **and** MS2 peak columns when those headers exist (`ms2_mzs`, `ms2_normalized_intensities`, `peaks`). Query tables still drop label columns so inference cannot use test SMILES. If peak columns are absent or empty, `LibraryRanker` falls back to precursor + formula and does not crash.

Synthetic stand-in (not competition data): `tests/fixtures/casmi_like/`.

## Verified 24 Sep 2026 (schema only)

**test.parquet** (4,848,729 bytes, 1213 rows, 12 columns):

- `molecule_id`, `spectrum_id`: large_string
- `ms2_mzs`, `ms2_normalized_intensities`, `collision_energy_ev`: list of double
- `base_peak_intensity`, `precursor_mz`: double
- `adduct`, `ionization_mode`, `instrument_type`, `collision_energy_orig`, `collision_energy_orig_units`: large_string

**sample_submission.csv** (43,619 bytes): 400 rows, columns `molecule_id`, `smiles`. Cell values omitted.

## Still not logged

- `sample_submission.csv` dummy cell contents (must not be logged)
- Unique `inchikey14` count (computed at freeze, not printed as structures)
