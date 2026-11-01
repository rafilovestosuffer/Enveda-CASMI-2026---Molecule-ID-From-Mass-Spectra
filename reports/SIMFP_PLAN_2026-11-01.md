# expA188 SIM-FP: fingerprint model trained on real plus E1-simulated spectra (plan, 1 Nov 2026)

Source: reports/Isomer ranking methods for CASMI26.md, rank 1. Evidence: in the MassSpecGym in the Wild audit
(arXiv 2606.19624), MIST trained with 4M GLACIER-simulated spectra reaches 40.31 % formula-track hit@1 and 73.02 % hit@20,
against 9.57 % / 41.12 % without them, leak-free. Target here: (b) the PubChem window's fingerprint ranking. On the NP
panel only 51 % of shortlisted truths (1,185 / 2,304) reach f.z top 25.

Expected size: small. 183k real structures already exist, so simulation adds 3-5x structures, not 140x. The simulator
ceiling is about GLACIER's own isomer level, and E1 itself read flat on public. Prior about 15-20 % for a pass.

## Stages (all rules fixed now, before any number)

S0 (k4 CPU): structure selection.
- From the pool (work/pool_meta.parquet): COCONUT entries without training spectra (not in work/train_structs keys),
  not in a holdout category (cat != 1), monoisotopic mass 150-1000 Da, E1-canonicalisable (gl_runner canon / smiles_ok).
- Excluded, asserted: every enveda-np-examples InChIKey14 (the 250 NPX truths) and every pool entry with Tanimoto >= 0.7
  (pool fingerprint bits) to any of them; every HOLD-180 and novel-holdout key.
- Sample 60,000 (seed 188). Write sim_structs.parquet with key, smiles, formula, and the exclusion counts.

S1 (GPU): simulation with E1 (GLACIER fine-tuned on enveda-180, external/ds_glacier_ft).
- E1 covers positive mode only: [M+H]+ for every structure; [M+Na]+ for a 20 % random subset.
- CE drawn from the enveda-180 [M+H]+ / [M+Na]+ collision_energy_ev distribution (seed 188), bucketed as gl_runner
  does; instrument token = what gl_runner assigns to timsTOF test spectra.
- Peaks = gl_runner post() (top 100, max 1). Output in the trainer's CSR format, lib id 99 (simulated), fold 'train'.
- Abort rule: if fewer than 90 % of the structures get a prediction, stop and log. That is not a reading.

S2 (GPU / TPU): train SIM = the r2b recipe exactly (same cfg, seed, steps, holdouts), with the S1 spectra appended to the
training store. Same evaluator.

## Reading (one shot, no retune)

R1, the predictive panel. NPX PubChem-window replay (dfp_pcwin_eval.py, 250 enveda-np-examples, panel README mrr25):
z_E with SIM as z_O minus z_E with r2b as z_O. Paired per molecule, 10,000 bootstrap (seed 188).
PASS iff mean d > 0 and CI90 low > 0.

R2, guard. Frozen evaluator, mean over the four clean sets: (A+B+SIM) - (A+B+r2b) >= -0.005, and nplib single not
below r2b by more than 0.005.

PASS (R1 and R2) leads to a child on the Pick B base: SIM added to the PubChem channel's f.z exactly as r2b / D2 entered
child-054. Strict smoke, full-size timing gate <= 27,000 s, one public reading vs Pick B. A loss of 0.008 or more
kills it; otherwise it is a portfolio candidate.

FAIL: no child, no retune, and no more own-model lines (the report's stop rule).

Budget: S1 + S2 <= 25 GPU-h in total, on the gpu tool / Kaggle accounts by quota. A stop at the budget is not a reading.
