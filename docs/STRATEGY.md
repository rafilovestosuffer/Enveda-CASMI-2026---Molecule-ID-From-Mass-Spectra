# Enveda CASMI 2026 — STRATEGY v2 (locked spec, 9 Oct 2026)

Locked by Rafi's approval of plan v2 on 9 Oct 2026 (see `DECISION_LOG.md` D-2026-10-09-*). Supersedes the strategy sections of the Cursor plan `C:\Users\Rafi\.cursor\plans\enveda_casmi_medal_plan_5432bc3f.plan.md` (not edited). The 8 Oct hard stops in `CLAUDE.md` still apply. Changes to this file need a `DECISION_LOG.md` entry.

## Context

Rafi asked for a final, researched gold/silver strategy, a reorganised project folder, and to start running experiments on Kaggle GPU.

**Where we are, measured with the official CLI today:**
- Own public score is **0.433**, rank 76. Refs 56947135 and 56953707 both scored 0.433, so the v18 fork is deterministic.
- Gold line is rank 16 at **0.440**. Silver is about 0.427 and bronze about 0.425. The top score is 0.481.
- The field is about 2,790 teams. A copy cluster of 161 teams sits at 0.425.

**Where the points are:**
- **Fusion setting.** The submitted v18 kernel runs engine-2 fusion at `ALPHA=0.6`. On the fold-safe fold0_np slice (244 molecules, structure in pool, no reference spectra), fusion off scores **0.765** against **0.538**: +0.228, 95% CI +0.195 to +0.262 (expA24).
  - This was measured with empty forward-model scores, so it is not yet a public estimate.
  - It is the largest measured lever we have.
- **Pool-absent molecules.** The public lineage says about **40%** of test answers are absent from the train+COCONUT pool (gnshx repo). They are answerable only through the 105M PubChem tier.
  - Our dbdrop panel scores (0.50 to 0.97) use `fpnet-full1`, which was trained on the np-examples spectra, so they are **leaky**.
  - The real dbdrop score with fold-safe models is unmeasured.
- **Domain data nobody uses.** Train holds **1,153,785 timsTOF spectra / 182,941 structures** in `enveda-180`, the same instrument as the test set (measured today).
  - The `enveda-np-examples` structures share **0 of 250** InChIKey14s with `enveda-180`.
  - The public ICEBERG and GLACIER weights are MassSpecGym checkpoints, which are not timsTOF.
  - A forward or retrieval model adapted to `enveda-180` timsTOF spectra is the differentiator the forks do not have.
- **Forward-model adduct gap.** `ice_runner` scores only [M+H]+ and [M+Na]+, and GLACIER only [M+H]+.
  - Test adducts: [M+H]+ 959/1213, [M-H]- 193, [M+CH2O2-H]- 31, [M+Na]+ 22, other 8.
  - So about 19% of test spectra get no forward-model evidence.
  - `enveda-180` has 184,747 [M-H]- and 24,556 [M+CH2O2-H]- timsTOF spectra to train on.
- **Validation.** It is not yet calibrated: `EXP/EXP002/harness/calibration_pairs.json` shows 0 pairs.
  - Public LB SE is about ±0.02 on 400 molecules, so LB-tuned knobs are a shake-up risk.

Goal: the private LB inside gold (rank ≤ 10 + 0.2% of the field). Silver is the floor. The goal stays **OPEN** until the private result.

## Strategy in one line

Keep the fork as the base and make every decision on a **calibrated, leak-free 3-class harness** weighted by an **estimated test class mix**. Win the points in this order:
1. Fusion and gating fixes (cheap, measured).
2. A learned PubChem-tier ranker for pool-absent molecules.
3. A timsTOF-adapted forward model (GLACIER fine-tune on `enveda-180`).
4. The own contrastive retrieval channel (only if time allows).

## Phase A — validation that predicts the private LB (9 to 14 Oct)

1. **Leak-free harness v2:** extend `scripts/npx_harness.py`.
   - Every model used in validation is fold-safe: `dmitriigluzdov/casmi26-fold-safe-fpnet`, never `fpnet-full1`.
   - The panel tables must be regenerated from a fold-safe kernel run. Mark the existing panel results "leaky" in EXP_SUMMARY.
   - Three classes, each with paired bootstrap CIs:
     - `lib`: own spectra hidden, other libraries visible.
     - `nospec`: no reference spectra, structure stays in the pool. This is the fold0_np stage dump.
     - `dbdrop`: structure removed from the pool, answer only reachable through PubChem.
   - Two populations per class:
     - NPX: the 250 `enveda-np-examples` structures, which are domain-matched.
     - FS: the fold-safe held-out identities (about 12k, mixed libraries), for statistical power. Weight the FS rows by timsTOF and NP flags.
2. **Test class-mix estimate. Revised 9 Oct (D-2026-10-09-09).**
   - The visible test is a placeholder made of `enveda-180` train rows, so the mix is fitted from own-submit calibration pairs instead: Δpublic ≈ s·Σ w_k Δharness_k.
   - Choose submit knobs whose per-class deltas differ, for example fusion α (moves nospec) and PubChem promote (moves dbdrop).
   - `scripts/test_mix.py` (the label-free estimator below) is parked.
   Original plan, kept for reference:
   - Compute per-molecule features on the visible test set and on each harness class: `lib_max`, top pool ranker score, top PubChem score, pool window size, and adduct.
   - Fit the mixture weights by NNLS or EM on the binned feature histograms.
   - Report the weights with bootstrap CIs in `reports/test_mix.md`. They replace the guessed `DEFAULT_MIX = 0.3/0.3/0.4`.
   - No labels are touched, and only aggregate histograms are written.
3. **Calibration** in `scripts/lb_calibration.py`, writing `reports/calibration.md`:
   - Pair each own public submit with the harness score of the exact same kernel.
   - The anchors come from one-knob variants of v18 (fusion α, ICE on/off), with paired public deltas.
   - Gate: at least 5 pairs, and the sign of the harness delta agrees with the public delta on at least 80% of pairs where |Δpublic| > 0.01. A Spearman ρ ≥ 0.8 gate on a ±0.02-noise board is not achievable with 5 points, so the gate is sign agreement plus a mix-weighted slope near 1.

## Phase B — cheap measured wins (10 to 17 Oct, first GPU week)

Order of the first GPU runs. The quota refreshes **10 Oct 00:00 UTC**:

1. **`val_fold0np_fwd`: pushed as v1 on 9 Oct ~03:10 UTC+6 by a concurrent session, RUNNING at 03:39.** It runs the fold0_np slice with ICEBERG and GLACIER installed, via the preseeded cp313 RDKit wheel, at α=0.6.
   - Measures what forward models add.
   - Then replay α ∈ {0, 0.2, 0.6} locally from its stage dumps. This is CPU only, through `npx_harness.py stages`.
2. **Gated submit #1: v18 with fusion off, or the best α from step 1.** Everything else stays identical.
   - This is a harness improvement and a one-knob calibration pair against 0.433.
   - If the public score moves up, it is a likely gold-line move. If it drops, the class mix is mostly `lib`, and we learn that.
3. **Fold-safe dbdrop + lib kernel:** the same validation notebook, with the structure removed from the pool, and with the own spectra hidden but other libraries kept.
   - It produces the stage dumps for the other two classes.
   - It completes harness v2 and gives the first honest dbdrop number.
4. **Free fixes inside the fork,** each one a separate child that is replayed on the harness:
   - Fill all 25 slots: never pad, append the PubChem tail and then pool neighbours.
   - Fix the DreaMS tail, which never ran in v18 because `Path` is undefined, and measure it.
   - Per-`molecule_id` multi-spectrum pooling (about 3 spectra per molecule), if the fork does not already pool.
   - Gate the fusion α on `lib_max` instead of a constant.

## Phase C — differentiators (17 Oct to 14 Nov)

One change per child in `EXP/EXP002/children/child-NNN/` (config + README + result json). Each is kept or killed on harness v2 using the mix-weighted MRR, with all three class scores reported. Each cycle pairs one solid and one explosive lever (CYCLE.md).

**Solid:**
- **S1 PubChem-tier ranker (dbdrop class).**
  - A LightGBM lambdarank over PubChem candidates per molecule. Features:
    - fold-safe FPNet score
    - popularity counts (substances, PubMed, patents)
    - NP-catalogue bit
    - formula plausibility (adduct-consistent neutral mass, element counts)
    - forward-model cosine
    - scaffold overlap with the pool top hits
  - Trained on simulated dbdrop groups from the FS held-out identities: remove the structure from the pool, then retrieve from PubChem. This gives thousands of groups, not 250.
  - It also learns the promote and slot decision. expA19 showed the decision matters, but it was measured on the leaky panel.
- **S2 Same-formula isomer resolver:** re-sort within formula groups using forward-model and FP agreement. expA26 gave +0.008 without forward models; this version adds GLACIER and ICEBERG.
- **S3 Recall for the true misses:** 21/244 have no correct formula in any list and 15/244 are isomer holes (expA25).
  - Try a deeper PubChem pre-screen ranked by FPNet (N1 > 5000).
  - Try on-the-fly regioisomer and analogue generation around the top hits, scored only by forward models (gnshx: regioisomers without forward scoring hurt).

**Explosive (Kaggle GPU):**
- **E1 timsTOF GLACIER fine-tune.**
  - Starts from the MIT ms-pred GLACIER MassSpecGym checkpoint.
  - Fine-tuned on `enveda-180` timsTOF spectra. It covers the test adducts [M+H]+ and [M-H]-, plus [M+Na]+, [M+NH4]+, [M+CH2O2-H]- and [M+Cl]-.
  - Fold-safe: exclude NPX and FS-held-out structures.
  - Priority 1 is a negative-mode [M-H]- and [M+CH2O2-H]- head, which closes the 19% no-forward gap. Priority 2 is a timsTOF [M+H]+ fine-tune.
  - Budget probe first: one epoch on 100k spectra. Kill if a useful run exceeds about 15 GPU-h.
  - Measured as a drop-in replacement of the GLACIER score on all three classes.
- **E2 Own contrastive spectrum↔molecule retrieval (JESTR/MVP style).**
  - Trained on all train data with mass-window negatives and a listwise loss. De Waele 2026 shows FP accuracy and retrieval trade off.
  - A new ranker feature, not a replacement.
  - It starts only after E1 has a verdict, because GPU is the bottleneck: about 30 h/week, roughly 270 h left.

**Guardrails:**
- No focal loss, class reweighting, inference-time correction or EMA.
- No same-model ensembles.
- No NIST weights.
- No hidden-ID or "locked top-1" tricks.
- No competition data in LLM APIs.

## Phase D — integrate, harden, select (14 Nov to 14 Dec)

- **One integrated kernel.**
  - Test runtime ≤ 5 h, against the 9 h cap.
  - Per-channel try/except: if a channel fails, fall back to the fork's base list.
  - SMOKE path kept.
- **Recalibrate** with own gated submits, at most 2 per day. Spend the submits only on one-knob pairs.
- **7 Dec:** Rafi decides on any team merge.
- **Final two picks:**
  - Pick A is the best mix-weighted harness score, with frozen-fold OOF agreeing.
  - Pick B is structurally different and has no LB-tuned knobs.
  - No new ideas in the last 3 days.

## Folder organisation (Rafi 9 Oct: move legacy, local commits only on branch `medal-v2`, never push)

- Create branch `medal-v2`. Commit the current untracked EXP002 work first as-is, so it is checkpointed before any move.
- `git mv` the legacy stack into `legacy/`:
  - `src/` → `legacy/src/`
  - `EXP/EXP001/` → `legacy/EXP001/`
  - legacy-only scripts (fetch_public_library, build_structure_index, freeze_cv helpers that import `src`) → `legacy/scripts/`, but only if nothing in EXP002 imports them
  - legacy tests → `legacy/tests/`
  - Fix imports and `pytest.ini` so the legacy tests still pass from `legacy/`.
  - `scripts/freeze_cv.py`, `submit_gate.py`, `score_mrr.py` and `kaggle_ops.py` stay in `scripts/`. They are still in use, so their `src` imports are repointed.
  - Root `submission.csv` and `tmp/` are listed for Rafi and not moved or deleted until he looks at them.
- Nothing is deleted. `splits/FROZEN` and `splits/cv_v1.json` are not touched.
- Target layout:
  - `docs/`: STRATEGY, Idea_Research
  - `vendor/`: fork_src, iceberg
  - `scripts/`
  - `EXP/EXP002/`: kernels, children, harness, variants, patches, pc_ranker, glacier_ft
  - `reports/`, `splits/`, `data/`, `external/` (pulled notebooks), `legacy/`, `tests/`

- New root `DECISION_LOG.md`: the dated locked decisions, starting with this plan's decisions. `reports/decision_log.md` stays as the history and is linked from it.
- New root `GLOSSARY.md`: lib / nospec / dbdrop, NPX, FS, `lib_max`, POP_MU, NP_BONUS, FUSE_ALPHA, PC_JOIN_N, promote/slots, InChIKey14 tautomer key.
- New `docs/STRATEGY.md`: this plan as the locked spec. The Cursor plan file stays unedited and is referenced.
- New `EXP/EXP002/README.md`: an index of kernels, children, patches, harness outputs and variants, with one line each.
- New `EXP/EXP002/children/`: from now on, one folder per child.
- Update `HANDOFF.md` with a new "9 Oct status" block, and update `EXP_SUMMARY.md`:
  - Mark the expA17–A19 panel numbers as leaky (full1 FPNet).
  - Add the `enveda-180` domain fact.
- Update `docs/Idea_Research/CYCLE.md` to cycle 2: solid S1, explosive E1.
- **Version the live pipeline code.** `external/fork_src/` (fusion_core, pc_join, frag_rescore, ranker_infer, eng/, pc/) and `external/iceberg/ice_runner.py` are gitignored today.
  - Copy them into a tracked `vendor/fork_src/` and `vendor/iceberg/` with the Apache-2.0 header and a NOTICE entry.
  - Point `npx_harness.py --fork-src`, the `fork_kernel.py` EMBED source and `tests/test_npx_stages.py` at `vendor/`.
  - `external/public_nb/` stays ignored as the pulled reference copies.
- Fix `scripts/pull_val_and_score.py`: the default `--out` must be per-kernel (`reports/val/<kernel-slug>/`), so the fwd run cannot overwrite or mix with the join50 dump in `reports/val_fold0np/`.
- Mark the stale legacy sections in `config.yaml` with a "legacy src/ stack" comment, with no value changes.

## Critical files

- `scripts/npx_harness.py`: add fold-safe class sources, FS population and mix weights from `reports/test_mix.md`.
- `scripts/lb_calibration.py`, `EXP/EXP002/harness/calibration_pairs.json`: the calibration pairs.
- `EXP/EXP002/kernels/val_fold0np_fwd/`: first GPU push. Then add `val_dbdrop_fs/` and `val_lib_fs/`.
- `EXP/EXP002/kernels/c001_v18_fork/`: the base for the fusion-off submit child.
- New: `scripts/test_mix.py`, `EXP/EXP002/pc_ranker/` (S1), `EXP/EXP002/glacier_ft/` (E1 training kernel, internet on).
- Reuse: `fusion_core.popularity_reorder` (NP_BONUS), `ice_runner.install_site` preseed, `scripts/submit_gate.py`, `scripts/kaggle_ops.py`.

## Verification

- `pytest` is green after each script change. Existing tests: `tests/test_npx_stages.py`, `test_fuse_alpha.py`, `test_lb_calibration.py`, `test_np_bonus.py`, `test_hard_window.py`. Add tests for `test_mix.py` and the S1 group builder.
- Each kernel run is pulled with `scripts/pull_val_and_score.py`. The kernel log's `VALIDATION MRR@25` must equal the local replay, as with 0.5375.
- Every submit passes `python scripts/submit_gate.py --file ... --message ...` first, then gets a calibration row and an EXP_SUMMARY row.
- The experiment-integrity skill runs before any number is written into the final picks.

## Immediate next actions after approval (in order)

1. Create branch `medal-v2` and make the checkpoint commit. Then do the legacy move, vendor the fork code, run `pytest` green and commit. Then write the organisation docs (DECISION_LOG, GLOSSARY, STRATEGY, EXP002 README, HANDOFF and EXP_SUMMARY updates) and commit.
2. After 10 Oct 00:00 UTC (06:00 Dhaka), push `val_fold0np_fwd` (GPU) and monitor it with `kernel-status`.
3. While it runs, write `scripts/test_mix.py` and the dbdrop/lib fold-safe validation kernels.
4. Replay α from the forward-model dumps, build the fusion-off v18 child, gate it, then make submit #1.
