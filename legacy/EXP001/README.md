# EXP001 — library ranking family

Pipeline family for **library-style ranking** (solid path): retrieve candidate SMILES from a spectral/structure library, rank for MRR@25.

Child configs live in `config/child-NN.yaml`. Each child should write `result.json` when it is actually run (`oof.csv` is gitignored).

- `child-001` — **solid** library ranker (`expA00_library_precursor_nn`): precursor m/z **index**, H01 formula, and MS2 modified cosine when peak lists exist. Run: `python EXP/EXP001/run_child_001.py`.
- `child-002` — **solid** fusion-weight sweep (`expA06_ranking_fusion_oof`) on public GNPS leave-InChIKey14-out. Run: `python EXP/EXP001/run_child_002.py`. Writes `result_child_002.json`. Public-library OOF, not LB.
- `child-003` — **solid** halogen formula enum (`expA07_halogen_formula_enum`) on the same 400-query GNPS OOF. Keep. MRR@25 **0.241**.
- `child-004` — **explosive** ChEBI all-star lite isomer-index expansion (`expA08_chebi_lite_allstar_index`). Same 400-query protocol. Keep. MRR@25 **0.263**. Run: `python EXP/EXP001/run_child_004.py`. Writes `result_child_004.json`. Public-library OOF, not LB.
- Explosive **H02 fingerprint fill + formula-isomer DB** is `expA05` / `expA08` (`src/structure_index.py`). Untried on competition parquet.
- Internet stays off in the scoring notebook. Attach DBs as datasets. Build the library index **once** per notebook run.

Real-train metrics stay empty until rules are accepted and parquet is local.
