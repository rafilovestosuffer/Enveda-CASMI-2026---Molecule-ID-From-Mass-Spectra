# Next cycle — structure-index expansion (after first submit)

Human action plan only. Another agent owns frozen OOF, kernel push, and the one official submit. This file does **not** authorize a second submit.

## Measured hole (child-004 / expA08 — public-GNPS OOF, not LB)

- Protocol: leave-InChIKey14-out, stratified **400** queries (seed 17). Source: `EXP_SUMMARY.md` / `reports/oof_error_analysis.md`.
- KEEP: fusion MRR@25 **0.263** (was 0.241 child-003). Hits **203 / 400**.
- Index after child-004: **39,958** compounds / **20,654** formulas (ChEBI all-star lite ∪ 3-star, CC BY 4.0).
- **Hole:** formula-OK true SMILES missing from the isomer index — **11.0%** of 400 (44 exclusive misses; **22.3%** of 197 misses). Child-003 was **17.2%** of 400 on the same protocol.
- Child-004 all-star lite parse was **time-capped at 240 s** (34,135 unique from the lite SDF prefix), then unioned with 3-star. Coverage was left on the table by the cap, not by a wrong license.
- Not the next move: neural de novo, focal loss, class reweight, inference-time correction, EMA, same-retriever ensembles, NIST.

## One concrete expansion (explosive path)

| | |
| --- | --- |
| **Source** | ChEBI **all-star lite** SDF (`chebi_lite.sdf.gz`), same CC BY 4.0 path already used in expA05/A08 |
| **License** | ChEBI structure snapshot **CC BY 4.0** (H02 + EXP_SUMMARY; prior_art §5–6 equal-access / ChEBI explosive path — **not NIST**) |
| **Change** | Rebuild with an **uncapped** lite parse (remove / raise the 240 s cap), keep 3-star union first so coverage cannot regress |
| **Command sketch** | `python scripts/build_structure_index.py --source lite` (no time-cap; kill switch ~30 min) |
| **File updated** | `data/external/formula_isomers.parquet` (+ `STRUCTURE_SOURCE.json` metadata) |
| **Attach later** | Same parquet as internet-off Kaggle dataset |

Escalate only if uncapped lite still leaves a large formula-OK-not-in-index bucket: `--source full` (`chebi.sdf.gz`, same CC BY 4.0). Do **not** jump to COCONUT or a 30B generator first.

## Re-measure before any second submit

1. Rebuild the parquet only (no fusion / enum knobs).
2. Re-run the **same** public-GNPS leave-InChIKey14-out OOF (400 queries, seed 17).
3. Log frozen-protocol **MRR@25** + formula-OK-not-in-index % in `EXP_SUMMARY.md` (keep/kill).
4. If `splits/FROZEN` exists and real train is in play: also re-score OOF on the **frozen** split before considering a second gated submit.
5. Second submit only after that re-OOF improves (or is at least non-worse) and `submit_gate.py` passes — still human-owned.

## Do not

- **NIST** (prior_art default: no)
- Submit the **fixture** `submissions/submission.csv`
- Change **`splits/FROZEN`** after it exists (agent must not; human freezes once)
- **Second submit** before re-measured OOF MRR@25 on the expanded index
- Focal loss / class reweight / inference-time correction / EMA
- Ensemble copies of the same retriever
- Neural de novo / 30B SMILES generator as the fill for this hole
- Put competition spectra, SMILES, or raw rows in chat or plan files
