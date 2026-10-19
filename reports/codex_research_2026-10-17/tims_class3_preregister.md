# Instrument-matched class-3 confirmation preparation

Fixed 17 October 2026 before any generator outcome on this cohort.

Select 250 official identities from the existing 1,200-query HOLD180 second half by ascending SHA256 of `codex-class3-tims-20261017|<official identity>`. Selection reads only identity, structure and instrument/source metadata, never candidate ranks or scores. The parent population has already been used for E1/adduct studies; this is independent of generator selection, not an untouched general-purpose test set. Reject duplicate official identities, any non-HOLD stored key, and any official overlap with NPX or HOLD244. Do not replace failed identities after seeing outcomes.

Queries use the existing class3_validation source rule (enveda-180 timsTOF preferred, stable first six eligible spectra per identity). Require every selected spectrum to be enveda-180 timsTOF. Preserve complete query bytes with SHA256, in addition to the existing metadata manifest hash. Remove all truth equivalents from training/database routes using the existing official metric matcher; generated candidates stay legal. Frozen CV is unchanged.

Baseline A versus the single independently NPX-selected generator config on the same c029 ranking policy is the primary comparison. Full matched inference, identical model bytes/dataset versions, channel health, exact saved/current ranking parity, and zero truth in database routes are prerequisites. Require paired molecule-level MRR@25 bootstrap 95% lower bound > 0; use 10,000 replicates and seed 20261017. No sweep or choice between HOLD244 and timsTOF outcomes. Report disagreement between them explicitly. No library or nospece2 cost gate is waived. This preparation alone authorizes no production child or submission.

Execution remains behind Claude's already armed jobs and HOLD244 smoke. A future ten-query smoke must finish within the bounded iteration budget before full A/X runs. Stop scaling on runtime, leakage, parity or health failure. Do not alter pending HOLD244 packages to implement this new population.

## Executable preparation and evaluation

`harness/codex_tims_contract.py` writes the fixed contract and full query payload. `patches/build_codex_tims_kernel.py` verifies every contract file hash, frozen-split hash, and validation-module hash, then uses a temporary base build and writes only separate `codex_class3_tims_*` folders. It never pushes. Config D is accepted only while the independent NPX selector names D. Current packages test D; a later change of candidate requires a new preregistration, not a HOLD sweep.

```
.venv/Scripts/python.exe EXP/EXP002/patches/build_codex_tims_kernel.py
.venv/Scripts/python.exe EXP/EXP002/patches/build_codex_tims_kernel.py --full
.venv/Scripts/python.exe EXP/EXP002/patches/build_codex_tims_kernel.py --full --gencfg D
```

After healthy smoke and authorized matched full inference runs, download only required artifacts with official CLI `kernels output --file-pattern '^(npx/|npx_summary/)' --page-size 200`; downloading every dependency output is unnecessary. Verify immutable attached model versions/bytes separately, then run:

```
.venv/Scripts/python.exe EXP/EXP002/harness/codex_tims_confirm.py --reference BASELINE_FOLDER --panel CONFIG_D_FOLDER
```

Folders are single directory names under `reports/val`. This evaluator checks saved/current c020 parity, requires the exact 250 official identities and paired query hashes, computes the c029 reciprocal ranks using fresh forward scores in each dump, and applies the specified 10,000-replicate seed-20261017 bootstrap. There is no secondary endpoint capable of rescuing a failed primary and no queue/submit action.
