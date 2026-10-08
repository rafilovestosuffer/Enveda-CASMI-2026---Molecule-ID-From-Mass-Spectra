# CV freeze (cv_v1)

**Status:** FROZEN

The agent must not change this split. Gold-hunt eval is human-owned.

## What was written

- Source: `real_train:C:/Users/Rafi/Desktop/ENVEDA-CASMI/data/raw/train.parquet`
- Split unit: `InChIKey14` (never by row)
- Rows: 2539608  Molecules (InChIKey14): 275810
- Folds: 5  Seed: 17
- Novel-molecule holdout InChIKey14 count: 41372
- human_audited flag in JSON: `True`

## Fold sizes

| fold | train ids | val ids | train keys | val keys |
| --- | --- | --- | --- | --- |
| 0 | 187550 | 46888 | 187550 | 46888 |
| 1 | 187550 | 46888 | 187550 | 46888 |
| 2 | 187550 | 46888 | 187550 | 46888 |
| 3 | 187551 | 46887 | 187551 | 46887 |
| 4 | 187551 | 46887 | 187551 | 46887 |

## Rafi audit checklist (required before --confirm)

- [x] Same InChIKey14 never appears on both train and val of a fold (`assert_no_key_leak` pass, 24 Sep 2026)
- [x] Duplicate rows of one molecule stay in one split unit (grouped by InChIKey14; 2,539,608 rows → 275,810 keys)
- [x] Novel holdout structures are absent from the library / train side (41,372 keys disjoint from all fold keys)
- [x] This is not a random row split (InChIKey14 / scaffold, seed 17)
- [x] Source is `real_train` (not `synthetic_fixture`)

## Confirm

After the checklist is actually done:

```
python scripts/freeze_cv.py --confirm
```

That writes `splits/FROZEN`. `submit_gate.py` refuses submits until that marker exists.
Do not ask the agent to treat a proposed split as frozen.

