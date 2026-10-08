# Join Enveda CASMI 2026 (human action)

**Rules URL (accept in the browser):**  
https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules

The agent will **not** accept rules and will **not** run any join/submit API.

## 24 Sep 2026 — CLI confirmed

`kaggle competitions list -s CASMI -v` on 24 Sep 2026:

| field | value |
| --- | --- |
| deadline | 2026-12-14 23:59:00 |
| category | Featured |
| reward | 50,000 Usd |
| teamCount | 1338 (field size, not a rank) |
| **userHasEntered** | **True** |
| CLI username | `rafiurrahman01` |

Public LB (official download, 1340 rows): we have **no scored submission** yet. Gold cutoff ≈ rank 13 at public MRR@25 **0.366**. See `reports/leaderboard_snapshot.md`.

## 17 Sep 2026 — human claim vs CLI (historical)

Rafi said he **joined** Enveda CASMI 2026 on **17 Sep 2026**. Last on-disk CLI that day was **False**. Superseded by the 24 Sep confirmation above.

## Leaderboard (this slug only, 17 Sep 2026)

Rafi explicitly allowed official CLI leaderboard for **this contest**:

```
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -s
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -v
kaggle competitions leaderboard -c enveda-CASMI26-molecule-id-mass-spectra -d -p reports
python scripts/kaggle_ops.py leaderboard
```

Use for CV↔LB calibration / gold-cutoff math, not ranking-chasing. **DATATHON still forbidden.** No HTML scrape. **Unpaused 24 Sep 2026.** Policy: `reports/leaderboard_policy.md`.

## Entry check (2026-09-17, tenth re-check) — last CLI snapshot

Command (this is **not** the leaderboard):

```
kaggle competitions list -s CASMI -v
```

Result for `enveda-CASMI26-molecule-id-mass-spectra` at that snapshot:

| field | value |
| --- | --- |
| deadline | 2026-12-14 23:59:00 |
| category | Featured |
| reward | 50,000 Usd |
| teamCount | 268 (field size from `competitions list`, not ranks) |
| **userHasEntered** | **False** |

That snapshot is **stale relative to Rafi’s later “I joined” message**. Train/test parquet were **not** on disk. Public GNPS slices (non-competition, currently ~4k spectra in `data/external/public_library.parquet`) are **not** a substitute for accepting rules.

## Data access check (same tenth re-check)

```
kaggle competitions files enveda-CASMI26-molecule-id-mass-spectra
```

File listing **succeeded** (names and sizes only; no spectra were pulled):

| name | size |
| --- | --- |
| sample_submission.csv | 43619 |
| test.parquet | 4848729 |
| train.parquet | 3033286496 |

```
kaggle competitions download -c enveda-CASMI26-molecule-id-mass-spectra -f sample_submission.csv
```

returned **403 Forbidden** (terminal 325056, prior session). Single-file download is blocked until rules are accepted. Join session 17 Sep started **no** download; `data/raw/` remained empty.

Column names for the real files are documented from the official Data page in `reports/dataset_schema.md` (**unverified until download**). Do not treat that as a local schema audit.

This Kaggle CLI (2.2.2) has **no `--unzip` flag**. After a successful download, `scripts/kaggle_ops.py download` unzips locally.

## After you accept (resume; not during pause)

1. Re-run `kaggle competitions list -s CASMI -v` and confirm `userHasEntered` is True.
2. If authorized: Enveda-only leaderboard (calibration / cutoff math).
3. `python scripts/kaggle_ops.py download`
4. `python scripts/inspect_schema.py` (column names, dtypes, row counts only — no spectra).
5. Re-run `python scripts/freeze_cv.py` on real train, then audit `reports/cv_freeze.md`.
6. Do **not** run `python scripts/freeze_cv.py --confirm` until that audit is actually done.
