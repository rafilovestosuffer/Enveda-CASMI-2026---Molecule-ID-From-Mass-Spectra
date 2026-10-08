# Enveda CASMI 2026 harness

Local operating repo for [Enveda CASMI 2026 – Molecule ID From Mass Spectra](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra). Featured code competition, medals, $50k. Metric: **MRR@25** with RDKit tautomer canonicalization then **InChIKey14**.

Gold is a rank target, not a promise. This is not a port of the DATATHON fraud LightGBM pipeline.

## Layout (9 Oct 2026)

| path | what |
| --- | --- |
| `HANDOFF.md`, `CLAUDE.md`, `AGENTS.md` | resume state + operating rules (read first) |
| `docs/STRATEGY.md` | locked strategy v2. `DECISION_LOG.md` = locked decisions, `GLOSSARY.md` = terms |
| `EXP_SUMMARY.md` | every experiment, keep/kill, scores |
| `EXP/EXP002/` | live pipeline work: kernels, children, variants, patches (index in its README) |
| `vendor/` | tracked copy of the forked pipeline code (fusion_core, pc_join, ICE/GLACIER runners) |
| `scripts/` | harness (`npx_harness.py`), kernel tools, `submit_gate.py`, `kaggle_ops.py`, `score_mrr.py`, `freeze_cv.py` |
| `src/` | core shared code: `metric.py`, `io_utils.py`, `cv.py` |
| `reports/` | leaderboard snapshots, license audit, calibration, validation dumps (`reports/val/<kernel>/`) |
| `splits/` | frozen CV (`FROZEN` exists; never edit) |
| `legacy/` | the closed in-house retrieval stack (public 0.057): modules, EXP001, old kernel bundle, its tests |
| `external/`, `data/` | gitignored: pulled public notebooks, competition data, external DBs |

The sections below describe the legacy setup and are kept for history; legacy commands now live under `legacy/`.

## Setup (Windows, Python 3.11)

```powershell
cd C:\Users\Rafi\Desktop\ENVEDA-CASMI
C:\Users\Rafi\AppData\Roaming\uv\python\cpython-3.11.15-windows-x86_64-none\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

RDKit is pinned to `rdkit==2026.3.3` (PyPI spelling of the competition pin **2026.03.3**).

## Join (human)

1. Open https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules
2. Accept the rules in the browser. The agent will not do this.
3. See `JOIN.md`.

## Download

```powershell
.\.venv\Scripts\python.exe scripts\kaggle_ops.py download
.\.venv\Scripts\python.exe scripts\kaggle_ops.py files
```

This CLI version has no `--unzip` flag; `kaggle_ops.py` downloads then unzips locally. Download is **403** until rules are accepted.

Public GNPS slices (not competition data; default is a few small type=GNPS libraries, not ALL_GNPS):

```powershell
.\.venv\Scripts\python.exe scripts\fetch_public_library.py
```

See `reports/external_data.md`. Do not fetch `ALL_GNPS` in the 30-minute loop.

Public formula → isomer snapshot (ChEBI 3-star SDF, CC BY 4.0; not NIST):

```powershell
.\.venv\Scripts\python.exe scripts\build_structure_index.py
```

## Score (local MRR@25, synthetic labels or your labels)

```powershell
.\.venv\Scripts\python.exe scripts\score_mrr.py --pred submissions\submission.csv --labels tests\fixtures\synthetic_labels.csv
```

## Freeze CV (proposed until you audit)

```powershell
.\.venv\Scripts\python.exe scripts\freeze_cv.py
```

That writes `splits/cv_v1.json` and `reports/cv_freeze.md` as **PROPOSED FREEZE**. After you audit:

```powershell
.\.venv\Scripts\python.exe scripts\freeze_cv.py --confirm
```

which writes `splits/FROZEN`. The agent must not change the split after that.

## Schema only (no cell values)

```powershell
.\.venv\Scripts\python.exe scripts\inspect_schema.py
```

## First 9h notebook (local smoke)

```powershell
.\.venv\Scripts\python.exe notebooks\submission_baseline.py
```

Writes `submissions/submission.csv` (and `submission.csv` in cwd). Uses `LibraryRanker` with a precursor m/z (+ adduct) **index** built once; MS2 modified cosine on the shortlist when peak columns exist. Internet-off; attach DBs as datasets on Kaggle. Without an accepted-rules download this smoke hits `tests/fixtures/casmi_like/` only.

## Prepare submit (prints only)

```powershell
.\.venv\Scripts\python.exe scripts\submit_gate.py --file submissions\submission.csv --message "baseline"
.\.venv\Scripts\python.exe scripts\kaggle_ops.py prepare-submit --file submissions\submission.csv --message "baseline"
```

Neither command submits. Rafi runs the printed `kaggle competitions submit ...` if the gate passes.

Own public scores only:

```powershell
.\.venv\Scripts\python.exe scripts\kaggle_ops.py own-submissions
```

Enveda-only leaderboard (Rafi 17 Sep 2026; calibration / gold-cutoff math, not ranking-chase). DATATHON still forbidden. See `HANDOFF.md` and `reports/leaderboard_policy.md`:

```powershell
.\.venv\Scripts\python.exe scripts\kaggle_ops.py leaderboard
```

Do not run that while work is paused. Never HTML-scrape the leaderboard page.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Layout

See `CLAUDE.md` / `AGENTS.md`. Ideas: `docs/Idea_Research/`. Reports: `reports/`. Schema (Data page, unverified until download): `reports/dataset_schema.md`. Public library: `reports/external_data.md`.
