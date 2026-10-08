# Enveda CASMI 2026 leaderboard snapshot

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
