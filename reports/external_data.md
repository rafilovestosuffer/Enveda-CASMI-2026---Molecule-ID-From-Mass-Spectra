# External public spectral data

**Not competition train/test.** Used only if freely public and equally accessible
to every team. Internet stays **off** in the 9h scoring notebook; attach a snapshot
as a Kaggle dataset.

## This slice (loop-sized, 1k–10k target)

Native GNPS catalog libraries with `type=GNPS` (not IMPORT). GNPS-native
contributions default to **CC0**. Fetcher skips NIST, IMPORT, `GNPS-LIBRARY`
(142 MB MGF, opt-in later), and `ALL_GNPS` (millions — do not start a
multi-hour mirror).

| field | value |
| --- | --- |
| Source | GNPS public libraries (catalog type **GNPS**) |
| Default slices | `MMV_POSITIVE`, `MMV_NEGATIVE`, NIH clinical collections, pesticide collections, `BILELIB19`, `GNPS-FAULKNERLEGACY`, NIH small-molecule pharmacologically active, `GNPS-COLLECTIONS-MISC` |
| Fallback slices | `GNPS-MSMLS`, `PSU-MSMLS`, `LDB_*`, `GNPS-NIH-NATURALPRODUCTSLIBRARY` — only if the first slices stay well under 1k spectra |
| URL pattern | https://external.gnps2.org/gnpslibrary/{library}.mgf |
| Catalog | https://external.gnps2.org/gnpslibrary.json |
| Docs | https://ccms-ucsd.github.io/GNPSDocumentation/downloadlibraries/ |
| License | GNPS-native contributions default to **CC0**. Third-party **IMPORT** libraries are **not** in the default fetcher. NIST bar: `GNPS-NIST14-MATCHES` is skipped. |
| Equal access | Same URLs for every team. Freely public. Not NIST. |
| Local path | `data/external/` (gitignored blobs) |
| Table | `public_library.parquet` / `.csv` with `smiles`, `precursor_mz`, `adduct`, optional `peaks` |
| This fetch | **4004** spectra, **22,421,087** parquet bytes (13 type=GNPS slices, ~88 s). BILELIB19 / NIH-pharma / LDB_POSITIVE MGFs truncated at the per-file cap. |
| Kill switch | `--max-bytes` per file (default 12 MB), `--max-total-bytes` (40 MB), `--max-spectra` (8000), `--time-budget-sec` (900). Caps the slice if a dump would exceed ~15–20 minutes. |

Exact spectrum count / parquet bytes after a fetch: `data/external/SOURCE.json` (`n_rows`, `parquet_bytes`, `libraries`). Do not commit those blobs.

Fetch / convert:

```
python scripts/fetch_public_library.py
```

Re-download: `--force`. **Larger dump later** (after the m/z index exists; still not ALL_GNPS):

```
python scripts/fetch_public_library.py --library GNPS-LIBRARY --max-bytes 200000000 --max-spectra 50000 --time-budget-sec 900
```

Do **not** fetch `ALL_GNPS` in the 30-minute loop.

## m/z index (9h feasibility)

`src/library_index.py` buckets the library by precursor m/z (1 Da buckets) and
adduct. Each query MS2-ranks only a Da/ppm window (`max_candidates` default 256),
not O(n) cosine vs the full table.

**RAM assumption (peaks stored once, float64):**

- 10k spectra × 256 peaks ≈ ~40 MB peaks + a few MB metadata
- 100k spectra ≈ ~0.4 GB — memory-OK; full-library cosine is **not** time-OK
- `LibraryRanker.fit` builds the index **once** and does not keep a second copy of the source peak lists

Swap a larger parquet later; rebuild the index once at notebook start. Do not
hold giant peak lists on both a DataFrame and the index during `predict`.

## Formula → isomer structure index (not spectra)

Fingerprint fill can only rank SMILES that appear in the candidate list.
The spectral library does not contain every isomer of a predicted formula.
This snapshot is a **public structure database**, keyed by canonical
CHNOPS+F/Cl/Br formula, so a molecule missing from GNPS can still enter
the 25-list.

| field | value |
| --- | --- |
| Source | ChEBI SDF LITE, **all-star** unioned with the child-003 **3-star** snapshot |
| URL | https://ftp.ebi.ac.uk/pub/databases/chebi/SDF/chebi_lite.sdf.gz (plus local 3-star `chebi_lite_3_stars.sdf.gz` already on disk) |
| Docs | https://www.ebi.ac.uk/chebi/downloads |
| FTP index | https://ftp.ebi.ac.uk/pub/databases/chebi/SDF/ |
| License | **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/) |
| FTP LICENSE | https://ftp.ebi.ac.uk/pub/databases/chebi/SDF/LICENSE |
| Equal access | Same FTP URL for every team. Freely public. **Not NIST.** |
| Why this file | gzipped **~64 MB** (2026-09-09 listing). 3-star lite is **~15 MB**. Full `chebi.sdf.gz` is **~139 MB**. All-star lite parse was **time-capped at 240 s** this turn (kill switch); unioned with 3-star so the prefix could not drop 3-star coverage. No COCONUT dump. |
| Local path | `data/external/formula_isomers.parquet` (gitignored) |
| Columns | `formula`, `smiles` (one unique isomer per row; InChIKey14-deduped) |
| Cap | 64 SMILES per formula; all-star parse capped by `--time-budget-sec 240` (120k compound cap not hit) |
| Parser | RDKit 2026.3.3 / 2026.03.3; largest fragment; skip I/B/metals; keep F/Cl/Br |
| This build | **39,958** unique CHNOPS+F/Cl/Br compounds, **20,654** formulas, **1,250,370** parquet bytes. `chebi_lite.sdf.gz` **67,490,905** bytes (~6 min fetch). Capped parse 44,041 parents / 34,135 unique in **242 s**, then union with child-003 3-star (27,461 / 15,007). 64/formula cap. |

Build / convert:

```
python scripts/build_structure_index.py --source lite --max-bytes 80000000 --max-compounds 120000 --time-budget-sec 240
```

Default (no flags) is still 3-star lite. Kill switch: gzip must be **complete** (no truncated `.gz`), `--max-bytes` default 20 MB (fits the 15 MB 3-star file; raise for all-star lite), `--max-compounds` 50000 on the default slice, `--time-budget-sec` 900. Re-download: `--force`.

**Swap the full ChEBI SDF later** (after the slice is wired; still not COCONUT):

```
python scripts/build_structure_index.py --source full --max-bytes 200000000 --max-compounds 200000 --time-budget-sec 900
```

Exact compound / formula / parquet-byte counts after a build are in `STRUCTURE_SOURCE.json`. This rebuild: **39,958** compounds, **20,654** formulas, **1,250,370** bytes (expA08; all-star lite ∪ 3-star). Prior child-003 snapshot was 27,461 / 15,007 / 859,240.

Tests use `tests/fixtures/structure_index/` public chemistry (caffeine, glucose, chrysin, cresols). Not a ChEBI extract and not competition data.

## Tests (no Kaggle bytes)

`tests/fixtures/public_library/demo_gnps_like.json` is a **GNPS-shaped** fixture
authored from public chemistry (caffeine, glucose, chrysin, acetone). It is not
a GNPS dump extract and not competition data.

## Attach for the 9h offline notebook

1. Create a Kaggle dataset from `data/external/public_library.parquet` (and the
   MGFs if you want the raw slices) **and** `data/external/formula_isomers.parquet`.
2. Attach those datasets **and** the competition data to the scoring notebook.
3. Keep **internet off**. `notebooks/submission_baseline.py` searches
   `/kaggle/input/**` for `*library*`, `*gnps*`, `*massbank*`, `*mona*`
   parquet/csv (skips `train.parquet` / `test.parquet` / `sample_submission`),
   builds the m/z index **once**, then predicts test `molecule_id`s.
   If `formula_isomers.parquet` is attached (or under `data/external`), it
   loads the formula→isomer index; **missing index does not crash**.
4. Disclose the spectral dataset + CC0/GNPS URLs **and** ChEBI CC BY 4.0 in the writeup.

If only competition files are attached, the notebook still writes
`submission.csv` (train as library). If the library is empty, it still writes
≤25 guesses per `molecule_id` and does not crash.

## What we will not ingest

- NIST (not freely public / not equal-access; default **no**).
- GNPS **IMPORT** mirrors until a record-level license pass.
- Competition `train.parquet` / `test.parquet` via this script.
- Uncapped `ALL_GNPS` mirrors.
- Full COCONUT dumps (out of the 15–20 minute loop).
- NIST-proprietary structure files.
