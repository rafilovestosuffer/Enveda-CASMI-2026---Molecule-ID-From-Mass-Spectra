# First cycle submit (24 Sep 2026)

Official CLI only. No HTML scrape. Goal still OPEN.

## Numbers (no spectra / SMILES)

| metric | value |
| --- | --- |
| Frozen OOF (child-005) | MRR@25 **0.004** — 400 stratified novel-holdout queries; library 15k one-per-key; holdout keys excluded |
| Own public (kernel v1) | **0.000** COMPLETE |
| Kernel | `rafiurrahman01/enveda-casmi-baseline` v1 — internet **off** |
| Public DBs dataset | `rafiurrahman01/enveda-casmi-public-dbs` |
| Kernel log summary | `library_fit n=19004`; `structure_index=present` compounds=39958 formulas=20654; wrote 400-row `submission.csv` |
| Downloaded kernel CSV | 400 rows, 0 nulls, 0 dup ids, mean cell length ~1046, 24 `;` per row, **not** pad-only |

## Gate

`submit_gate.py` PASS (`splits/FROZEN` present; no CV↑/own-LB↓ pair yet).

Submit command used:

```
kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra -k rafiurrahman01/enveda-casmi-baseline -f submission.csv -v 1 -m "expA09 ..."
```

## Next single improvement (before 2nd submit)

1. Expand licensed ChEBI structure index (uncapped all-star lite / `--source full`, CC BY 4.0) — closes child-004 formula-OK-not-in-index **11%** hole.
2. Re-OOF on frozen split (child-006).
3. Diagnose public **0.000** vs non-pad CSV (RDKit pin on Kaggle, ID alignment, whether train spectra in the kernel library help or hurt public test).
4. Do **not** burn another daily slot until (1)–(3) move local OOF and the kernel is re-checked.
