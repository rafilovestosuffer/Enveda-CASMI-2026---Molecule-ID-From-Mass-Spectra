# Harness calibration

Status: **not calibrated**. The gate needs at least 5 same-method pairs, the same sign on harness and public moves for at least 80% of comparisons whose public gap exceeds 0.01, and a positive slope. Usable pairs: **0**. Spearman is reported and is not the pass rule.

## Public anchor

| stack | public MRR@25 | harness | pair? |
| --- | --- | --- | --- |
| v18 fork, kernel v1, refs 56947135 and 56953707 | **0.433** | none | no |

Both refs are the same notebook. On the 8 Oct evening board that score was rank **76** of 2,786. Gold was rank 16 at **0.440**. Silver was rank 140 at **0.427**. Private score is empty.

## Not pairs

- Fold0 no-forward MRR **0.538** (expA22) is a different stack: fold-safe FPNet, ICEBERG and GLACIER empty.
- Panel mix scores are not public leaderboard scores.
- A second submit of kernel v1 is not a second method.

## Still required

Score the v18 stack on the harness before using 0.433 in the Spearman check. The next GPU run is `val_fold0np_fwd` when the quota returns (10 Oct 2026 00:00 UTC). That run stays at fusion weight 0.6 so the forward-model delta is not mixed with a fusion change.
