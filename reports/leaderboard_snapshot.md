# Enveda CASMI 2026 leaderboard snapshot

## 9 Oct 2026 evening (official CLI `-d`, `reports/lb_2026-10-09/`)

| item | value |
| --- | --- |
| public LB rows | **2,903** |
| gold line | rank 16 → **0.442** |
| silver line | rank 146 → **0.433** (v18 copy cluster sits exactly on it) |
| bronze line | rank 291 → **0.425** |
| top | **0.484** |
| us | best **0.433** (rank about 68 on score; 189 teams at ≥ 0.433). Today's submits: 0.374 (α 0), 0.424 (E1 GLACIER-FT) |

Reading: v18 is public and copied widely, so 0.433 is now a silver-line cluster. Gold needs ≥ +0.009 public, and private
needs levers the copies lack (PubChem join, NP prior, S1 PubChem ranker).

## 8 Oct 2026 evening (official CLI `-d`, after ref 56947135 scored)

| item | value |
| --- | --- |
| public LB rows | **2,786** |
| gold line | rank `10 + ceil(0.002 × 2786)` = **16** → **0.440** |
| silver line | top 5% = rank **140** → **0.427** |
| bronze line | top 10% = rank **279** → **0.425** |
| top | **0.481** |
| us | **0.433**, rank **76** (ref 56947135). Inside public silver. Short of gold by about **0.007** |

## 8 Oct 2026 morning (official CLI `-d`, file `reports/lb_2026-10-08/leaderboard_full_2026-10-08.csv`)

| item | value |
| --- | --- |
| public LB rows | **2,769** (list teamCount 2,768) |
| gold line | rank `10 + ceil(0.002 × 2769)` = **16** → **0.440** |
| silver line | top 5% = rank **139** → **0.426** |
| bronze line | top 10% = rank **277** → **0.425** |
| top 5 | 0.481, 0.466, 0.459, 0.455, 0.449 |
| median | 0.329 |
| teams ≥ 0.420 / ≥ 0.400 | 404 / 817 |
| largest ties | **0.425 × 161**, 0.328 × 106, 0.411 × 67, 0.417 × 61, 0.413 × 50, 0.421 × 40 |
| us | best public 0.057 (rank ~2,592) |

Reading: bronze and silver sit on top of a public-notebook copy cluster (0.425 × 161). A pure fork of the 0.421 notebook
is about rank 350 — **no medal**. Copy clusters will share one private score, so anything that robustly beats the public
lineage on the hidden set moves past hundreds of teams at once. Gold needs about +0.02 public over the best public
notebook today, and the line will rise toward December.

**When:** 24 Sep 2026 (unpause first cycle)  
**Source:** official CLI only (`kaggle competitions list -s CASMI -v` + `python scripts/kaggle_ops.py leaderboard`). No HTML scrape.  
**Use:** CV ↔ own-public calibration and gold-cutoff / field-size math. Not ranking-chase.

## Entry

| field | value |
| --- | --- |
| slug | `enveda-CASMI26-molecule-id-mass-spectra` |
| CLI username | `rafiurrahman01` |
| userHasEntered | **True** |
| category | Featured |
| deadline | 2026-12-14 23:59:00 UTC |
| teamCount (list) | 1338 |
| public LB rows (download) | 1340 |
| our team on public LB | **absent** (no scored submission yet) |

## Gold-cutoff math (Featured, field ≥ 250)

Cutoff rank = `10 + ceil(0.002 × n)`. For n = 1340 that is **rank 13**.

| item | public MRR@25 |
| --- | --- |
| rank 1 | 0.417 |
| rank 10 | 0.373 |
| rank 13 (gold line) | 0.366 |
| teams with score > 0 | 1260 |

Local child-004 public-GNPS OOF 0.263 is **not** a competition score and is not comparable to these ranks until we have an own public score.

## Files

- `reports/leaderboard_2026-09-24_top.csv` — CLI `--show --csv` page
- `reports/enveda-CASMI26-molecule-id-mass-spectra.zip` — official LB zip
- `reports/leaderboard_full_2026-09-24.csv` — unzipped public LB (do not paste team names into chat)
