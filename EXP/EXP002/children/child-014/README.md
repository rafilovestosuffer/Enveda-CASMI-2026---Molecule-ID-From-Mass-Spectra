# child-014

Parent: child-009 (nursrijan metric-fusion + consensus backfill, measured 0.435, plus fuse window 80 and ICE-only where GLACIER has no score).

One added change: a final cell, after those overlays rewrite `submission.csv`. If `lib_max < 0.5`, promote a same-formula isomer from the top 5 only when both ICEBERG and GLACIER beat rank 1 by more than 0.02.

The harness delta (lib 0, dbdrop +0.024) was measured on v18 lists. This kernel is the same rule on the child-009 lists. Pushed as `rafiurrahman01/enveda-exp002-c014-c009-iso` v1 for a commit smoke. Not a leaderboard submit.
