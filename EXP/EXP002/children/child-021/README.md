# child-021: keep E1's PubChem order

Parent: child-020. One change: skip the later within-formula PubChem rerank when E1 supplied at least two finite candidate scores. That later pass had no E1 term and overwrote its isomer decisions. Main-list fusion, promotion and consensus are unchanged. No learned child-016 gate.

Built and pushed as **v1**, commit smoke only:
`rafiurrahman01/enveda-e1-single-pass-diagnostic`.
Kaggle resolved the human title to this slug. Metadata and `build.py` now use the actual ID.
Not queued or submitted. Status is recorded in `run_status.json`.

HOLD-180, production top-25 selection with raw-f.z rerank, PubChem-list MRR vs c020:

- shards 0–3, 1,200: **+0.02626 [0.01994, 0.03314]**;
- shards 4–7, 1,200: **+0.02870 [0.02171, 0.03587]**.

These are candidate-list diagnostics, not predicted public gains. The depth-dump check is not an independent third replication. Full-list replay and all coverage limitations are in `reports/val/production_replay_gm.json`; research, validation problems and next actions are in `reports/GM_REVIEW_2026-10-13.md`.

Completed conditional final-list replay vs c020: nospec **+0.00052 [−0.00041, +0.00202]**; dbdrop **+0.000004 [−0.000110, +0.000121]**. The lib cache still lacked E1 in this run. Thus **HOLD for leaderboard submission**: no material incremental full-list gain is established. Preserve the useful integration correction and require production-matched evidence before using a public slot.

Tests: 23 passed in the focused suite. The synthetic regression demonstrates the overwrite. Missing E1 (including non-finite values or only one scored candidate) keeps parent behavior. A source-diff test checks that only the intended ranking cell changes. All notebook cells compile.

Do not queue on HOLD-180 candidate-list gain alone. Need successful smoke, completed E1-lib evidence, qualifying production-matched validation, and `submit_gate.py` passing with the live daily count. Keep `reports/submit_queue.txt` unchanged until these hold.
