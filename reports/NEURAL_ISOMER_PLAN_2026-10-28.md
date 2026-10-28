# Neural isomer ranker: build plan (expA184), 28 Oct 2026

Status: this is a plan only. Nothing was edited, committed, pushed or submitted. The main agent saves this text as `reports/NEURAL_ISOMER_PLAN_2026-10-28.md`. The rule in section 7 must go into DECISION_LOG before any kernel runs.

## 1. Decision

**Build FRAGX as expA184.** It is a fragment-annotated cross-attention isomer ranker, with three changes taken from the runner-up designs and the judges' reviews:

- **Decoy mix.** Half the decoys come from train structures and half from structures that are not in train (from SFFT). A dev provenance-shift test kills the run if the model learns "train-like beats non-train".
- **Information test.** The model's score must add information beyond fz, ICE, GL and neural in a learned fusion (from OOFP's own finding that fusing the existing scores without popularity adds about 0).
- **Smaller scope** where the judges said the build would slip (section 3.4).

Why FRAGX and not the other two:

- **SFFT is not built.** It keeps the Morgan-fingerprint input. Its "orthogonal signal" is 59.9% against a 50% chance baseline. The ceiling it aims for (+0.014) was measured with popularity in the fusion; without popularity it is about +0.006, not significant (D-2026-10-27-01). Fixed-weight ELONG already failed (D-2026-10-25-07). As a falsifier it is cheap, but a pass would be worth under 0.5 molecule.
- **OOFP-Fuse is not built.** By its own diagnostics, fusion without popularity or E1 gives +0.0008 over the composite (`tmp/nis/angleC/popfree_fusion.json`). It also needs a 12-18 day builder port and about 42 GPU-h.
- **FRAGX is the only design that adds a new kind of evidence:** a learned alignment between peaks and 1-2-cut fragments, trained to tell same-formula isomers apart. Hand features of the same kind (expA181) saturated at +0.02 over MFL. A learned version is the one mechanism class reported by the top teams (Heliosli; discussion 748524) that we have not tested.

**Honest prior:** P(passes the offline rule) about 25%. P(at least +1 public molecule if it passes) about 35%. Overall about 9-10%. Expected about +0.2 public molecule. The judges scored it 0.09 and 0.2 molecule. It is worth one build because it is cheap on k4 and has early kill points. It is not a gold plan by itself.

**Numbers corrected in this pass.** On `reports/val/mfl/hold_feats.parquet` (1,200 molecules, truth in the list for 823), MRR on the 25-lists:

| Score | MRR (tie-optimistic / tie-pessimistic) |
|---|---|
| composite | 0.581 |
| E1 | 0.605 |
| GL | 0.530 / 0.493 |
| ICE | 0.516 / 0.479 |
| MFL | 0.433 / 0.399 |
| fz | 0.389 |
| neural (E16) | 0.341 |

FRAGX's 0.477 / 0.492 are the tie-pessimistic values. Use 0.516 / 0.530.

## 2. Gate before anything is built: SWAP12 / R2 / R3P (D-2026-10-27-02)

- The probes were still PENDING in the CLI at the time of this pass (refs 57729596 / 57729617 / 57729642).
- How to read them, with S = 0.465 (child-064b r3):
  - n2 = 127·R2
  - T = R3P
  - n1 = 127(S − T) − n2/2
  - Consistency check: n2 − n1 = 254(SWAP12 − S), within 1 molecule.
- Reservoir: R = n2/2 + 127·T, in molecule-equivalents.
- The generated allowance (6.5, corrected from 3.5 in the CLASSMIX skeptic pass) applies only to the in-list lower bound L = n1 + n2 + 3·127·T − 6.5. It is used for the class-mix update and does not change R.

**Outcomes that cancel expA184:**

1. **R ≤ 3.** Rule (b) of D-2026-10-27-02: every re-order of ranks 2-25 is capped below gold value. expA184 is cancelled at whatever stage it has reached. No more GPU, no child. Since R ≤ 3 implies n2 ≤ 6, the rank-1/rank-2 arbiter branch (n2 ≥ 10) cannot be open either.
2. **SWAP12 disagrees by more than 1 molecule.** Nothing proceeds past S1 until the probes are re-read against the S implied by SWAP12. If that re-read gives R ≤ 3, cancel.
3. **R > 3 but n2 ≤ 4 and 127·T ≤ 3.** The rank-2 arbiter is closed and the tail is small. expA184 continues only if L − (n1 + n2) ≥ 6, meaning at least 6 database truths are guaranteed below rank 2 once the 6.5 generated hits are allowed for. Otherwise cancel.

Any other outcome: proceed. If n2 ≥ 10, expA184 is the main project (it is a rank-1/2 arbiter as well as a re-ranker).

S0 (CPU) and the code may start before the probes score, because they cost no GPU. The first GPU push (S1) waits for the probe reading.

## 3. Chosen design: expA184 FRAGX-PB (provenance-balanced)

### 3.1 Model (about 3M parameters, random init, no pretrained or NIST weights)

1. **Spectrum encoder.**
   - Peak featurization is taken from `EXP/EXP002/nrr/sanpier_src/model.py` `encode_spectra`: the 44-d peak input, 10-frequency sin/cos of m/z and of (precursor − m/z), sqrt and log intensity. The fingerprint head and the contrastive projection are removed.
   - Top 64 peaks.
   - CLS token = adduct embedding + meta (precursor, collision energy, polarity). **No instrument token** (instrument-conditioning trap).
   - Transformer: 3 layers, d = 192, 6 heads, pre-norm.
   - Random init. No ELONG warm start: ELONG trained on the dev molecules, which would contaminate the dev gates.
2. **Candidate graph: GINE, 4 layers, d = 128.**
   - Plain-torch scatter ops, no torch_geometric, so the scoring kernel needs no pip install.
   - Atom features: element, degree, total H, aromatic, ring, charge.
   - Bond features: order, ring, conjugated.
   - No Morgan branch.
3. **Fragment tokens (at most 256 per candidate).**
   - Order: all k ≤ 1 cuts, then k = 2 cuts by size.
   - Each token = level embedding + heavy-atom fraction + Fourier(mass) + mean GNN state over the fragment's atoms + mean GNN state of the cut-bond endpoints.
   - A learned NULL token.
4. **Peak-to-fragment cross-attention, 2 layers.**
   - Logit = q·k/√d + B(δ).
   - δ = min over dh ∈ {−2..+3} and over the adduct's carriers of |mz − (m_f + dh·H + carrier)|.
   - B is a learned bias per bin (0-2, 2-5, 5-10, 10-20 mDa) and −inf beyond 20 mDa, except for NULL.
   - The matched dh and the carrier id are added to the value vector.
   - A neutral-loss channel matches (precursor − mz) against fragment masses. It is masked for [2M+X] spectra.
5. **Candidate logit** = MLP over [importance-weighted pooled peak states, CLS, pooled graph, MFL share from frag_v7c as a residual input].
6. **Spectra per molecule.**
   - Training: 2 spectra are sampled per molecule per step, and their logits are averaged.
   - Inference: the mean over up to 8 spectra.

### 3.2 Training data

- **Population.** enveda-180 spectra only (timsTOF, the test instrument).
- **Positives.** About 127k molecules with at least 7 same-formula decoys after the exclusions below. The exact count is reported by S0.
- **Exclusions.** `EXP/EXP002/rrf/build_train.py:excluded_keys()` is reused unchanged and imported, not copied. It excludes every HOLD-180 truth and candidate (key, taut_key, ik14), every HOLD mols ik14, and all 250 enveda-np-examples ik14, both as positives and as decoys. Additional exclusions:
  - the frozen-CV `novel_holdout_inchikey14` set as positives;
  - NPX truths (`reports/val/npx_contract/val_labels.csv` metric_key) as positives and decoys;
  - dedup by ik14 before any split.
- **Decoys (graft from SFFT).** 24 per query, resampled every epoch, from same-formula structures in `data/external/v2pool/pool_meta.parquet` after the exclusions:
  - 12 from train identities: 6 Morgan-nearest to the truth + 6 random;
  - 12 from non-train pool structures: 6 nearest + 6 random;
  - if one class is short, the other fills the gap.
  - Reason: test final-list groups are about 50% train structures (ROOT_CAUSE Cause 2). A positive-is-always-train, decoy-is-mostly-COCONUT design would teach the provenance bias.
  - Every sampled decoy key is logged per epoch, because the FREEZE classes need it.
- **Dev.** 5% of positives, grouped by Murcko scaffold, seed 184. Dev lists are fixed (seed 184, not resampled). Dev is used only for early stopping, the S1/S2 gates and the shift tests. HOLD-180 and NPX are never used for training or tuning.
- **Packed arrays (built in S0, so the 4-vCPU loader is not the bottleneck):**
  - spectra: top 64 peaks, float16;
  - graphs: CSR;
  - fragment tokens: CSR of atom-index lists plus cut-bond endpoints.
  - Covered structures: every pool structure in a formula group that holds at least one positive.
- **Adducts.** All adducts are used, including 2M. S0 counts the adduct strings. Every adduct with at least 0.5% of training spectra, or present in the visible test, must have an explicit carrier entry in the new module. Explicit entries are added for [2M+H]+, [2M+Na]+, [2M+NH4]+, [2M+K]+ and [2M-H]-. Unknown adducts fall back to the sign rule in `frag_v7c._carriers`.

### 3.3 Objective

- **Loss.** Listwise softmax cross-entropy over truth + 24 decoys. Temperature is learned and clamped to [0.05, 1].
- **Optimiser.** AdamW, lr 3e-4, cosine schedule, fp16 autocast, gradient clip 1.0.
- **Schedule.** At most 12 epochs. Early stop on dev top-1 with patience 2. A hard cap of 3.0 GPU-h per seed; at the cap, the best dev epoch so far is kept.
- **Seeds.** 0, 1, 2.
- **Not used.** No focal loss, no reweighting, no EMA, no inference-time correction, no auxiliary fingerprint loss.

### 3.4 Scope cuts from the judges' reviews

- The NL channel is masked for 2M spectra. The carrier table is limited to explicit entries plus the sign fallback.
- 2 spectra per molecule per training step, not 8.
- No standalone ablations before S3. Post-hoc numbers are reported only after the decision.

## 4. Code: location and reuse

New folder `EXP/EXP002/nis/`. Existing files are imported, never edited.

| File | Role | Reuses |
|---|---|---|
| `frag_atoms.py` | Sibling of frag_v7c. Same numba enumerator, plus the atom set of the cheapest-cut representative of each unique neutral mass, plus cut-bond endpoints. Asserts its unique-mass set equals `frag_v7c.fragment_levels` on 300 pool SMILES. | `mfl/frag_v7c.py` (mol_graph, AMU, CARRIERS, _enumerate logic) |
| `build_nis.py` | S0 builder: manifest, dev split, provenance-balanced decoy pools, packed arrays, assertions, counts json. Resumable chunks. | `rrf/build_train.py` excluded_keys() and sampling recipe |
| `panels_nis.py` | Dumps H / N_lib / N_dbdrop inputs (spectra, candidate SMILES, keys, forms, truth, base order). Asserts keys, forms and truth equal `reports/val/mfl/cache.pkl` exactly. | `nrr/eval_nrr.py` loaders, `mfl/eval_mfl.py` spec_dicts / formula |
| `model_fragx.py` | Spectrum encoder, GINE, fragment tokens, delta-biased cross-attention, head | sanpier `encode_spectra` peak featurization |
| `train_fragx.py` | Listwise trainer; dev gates; memorization and provenance shift tests; writes `freeze.json`, `seen_pos.parquet`, `seen_dec.parquet` and a sha256 manifest | none |
| `eval_nis.py` | H / N blend with the freeze; bootstrap; information test (B); refuses to run without the training kernel's `freeze.json` (hash-checked) | `rrf/eval_rrf.py` order_within, `mfl/eval_mfl.py` z / rr, `nrr/eval_nrr.py` ci (called with B = 10000, seed 184), `mfl/learned_fusion.py` (expA179 LightGBM setup) |
| `cell_nis.py` | Deploy cell for the child. Embeds the scorer, strict flag, health sidecar and 3-molecule self-test. | same order_within logic |

## 5. Kaggle kernels and datasets

Account use follows D-2026-10-28-04 (Rafi: "Keep using them"). k4 trains and evaluates. Submits come only from rafiurrahman01 or rhrh.

| # | Kernel (account) | CPU / GPU | Inputs | Output / purpose |
|---|---|---|---|---|
| D1 | dataset `shahedtheboss/enveda-nis-inputs` (k4-owned, private, uploaded with `scripts/kg_k4.sh`) | — | pool_meta.parquet (37 MB), HOLD-180 cands/mols parquet, NPX list files + val_labels.csv, excluded / holdout ik14 lists, hold_feats.parquet, `EXP/EXP002/nis` + imported modules | k4 cannot read Rafi or rhrh outputs, so inputs go in as k4's own dataset |
| K1 | `shahedtheboss/enveda-exp184-s0-build` | CPU | competition data + D1 | Training manifest, packed arrays, fragment cache, panel inputs, `s0_counts.json`, assertion log (about 2-3 h) |
| K2 | `shahedtheboss/enveda-exp184-cpusmoke` | CPU | K1 output | 500 molecules, 50 steps: forward/backward, loss falls, deterministic fragment tokens, no NaN |
| K3 | `shahedtheboss/enveda-exp184-s1-pilot` | GPU T4 | K1 | Seed 0, 2 epochs, dev gate S1 (≤ 0.5 GPU-h) |
| K4a/b/c | `shahedtheboss/enveda-exp184-train-s0/s1/s2` | GPU T4 | K1 | Weights, dev metrics, `freeze.json`, seen sets. s0 and s1 run concurrently (2 sessions); s2 runs after s0. |
| K5 | `shahedtheboss/enveda-exp184-eval` | GPU (CPU fallback) | K1 + K4x | `eval_expA184.json`: H, N_dbdrop, N_lib, (B). Seed 0 is read first. |
| P1 | dataset `rhrhrhrhrh/enveda-nis-isomer-ranker` (public, **PASS only**) | — | k4 weights (downloaded with kg_k4.sh, re-uploaded with kg_rhrh.sh), all `nis/` code, builder, exclusion lists, data date, sha256 | Required by 750612 / 751373: training code and the code that writes intermediate tables. pool_meta's source and licence are checked first; if it is third-party, the dataset links it and ships the regenerating builder. |
| K6 | `rhrhrhrhrh/enveda-exp002-c0NN-c078ba-nis` (**PASS only**) | GPU | c078b-a sources + P1 | Child = c078b-a + `cell_nis` after cell 57. Strict smoke. |
| K7 | `shahedtheboss/...-c0NN-full-k4` | GPU | same as K6 | Full-size timing dry run, never queued |

**GPU budget.** S1 0.5 + S2 3 × ≤ 3.0 + eval 0.5 is about 10 GPU-h on k4. The line cap is 12 GPU-h. rhrh spends only the K6 smoke (about 0.3 h). rafiurrahman01 spends no GPU.

**Runtime.** In-kernel fragments and graphs for about 10k candidates take 1-2 min CPU. Scoring takes under 1 min on GPU and at most 10 min on CPU. That adds at most 600 s to today's 9.5-12.9k s runs; the limit is 32.4k s.

## 6. Validation panels and leak checks

**Panels.** These are the same lists as expA178 and expA181, so results are comparable.

- **H** = HOLD-180 `eval_mfl` lists: 1,200 molecules, base composite order, truth listed for 823.
- **N_dbdrop / N_lib** = NPX final lists, 250 each. N_lib is reported only, because the panel cache has no engine-1 library max and deploy skips lists with lib ≥ 0.9 (same treatment as expA181).

**Blend, fixed (expA178/181, a = 1).**

- Inside each same-formula group of size ≥ 2, order by z(−log rank) + z(model), keeping the group's slots.
- FREEZE candidates stay in place.
- Lists with lib ≥ 0.9 are skipped at deploy.

**Leak checks.** All are asserted in code. Any failure stops the run.

1. No positive or decoy key, taut_key or ik14 is in the HOLD-180 truths/candidates, HOLD mols, enveda-np-examples ik14 or NPX metric_key.
2. No positive is in the novel_holdout set.
3. ik14 dedup happens before the dev split. Dev and train are disjoint by ik14 and by Murcko scaffold.
4. In `eval_nis`: no H candidate key is in the seen sets, so 0 H candidates are frozen. This is asserted, as in eval_rrf.
5. `panels_nis` parity with `mfl/cache.pkl` is exact.
6. Model inputs contain no popularity, PubChem counts, E1, instrument, pool membership or source flag. The feature list is asserted.
7. Spectra: enveda-180 only.
8. **Memorization shift (dev).** Mean within-list z of the model score for decoys seen in training as positives, and separately for decoys seen only as decoys, minus the mean for never-seen decoys.
9. **Provenance shift (dev, graft from SFFT).** Among never-seen decoys only: mean z of train identities minus mean z of non-train pool structures.
10. **Self-test.** The deploy cell reproduces offline scores on 3 molecules with Pearson r ≥ 0.999.

**Calibration caveat.** No meter has met D-2026-10-09-04. H has no NP molecules (is_np 0/1200) and no train-structure candidates; N is fame-biased. A pass means "worth a slot", and every offline gain is booked with a 0.25-0.3 shrinkage factor.

## 7. PRE-REGISTERED rule (paste into DECISION_LOG as one row, id expA184)

**expA184 pre-registered: FRAGX-PB, a trained peak-to-fragment cross-attention isomer ranker (random init, about 3M parameters, no pretrained / NIST / instrument / popularity / E1 inputs; code `EXP/EXP002/nis/`; plan `reports/NEURAL_ISOMER_PLAN_2026-10-28.md`); rule fixed before any number, no retuning on H or N after any reading.**

**Probe gate (D-2026-10-27-02).** With R = n2/2 + 127·T from R2 / R3P (S = 0.465):
- R ≤ 3 cancels the line at any stage.
- A SWAP12 disagreement of more than 1 molecule blocks GPU past S1 until the probes are re-read.
- If n2 ≤ 4 and 127·T ≤ 3, the line continues only if L − (n1 + n2) ≥ 6, with L = n1 + n2 + 3·127·T − 6.5.

**S0 (k4 CPU).**
- Data: enveda-180 positives with at least 7 same-formula decoys.
- Exclusions, as positive and as decoy: `rrf/build_train.py` excluded_keys(), NPX metric_key. The novel_holdout set is excluded as positive. ik14 dedup comes before a Murcko-scaffold 5% dev split (seed 184).
- Decoys: 24 per query, resampled each epoch. 12 from train identities and 12 from non-train pool structures, each half Morgan-nearest and half random, the other class filling any shortfall.
- Every adduct with at least 0.5% of training spectra, or present in the visible test, has an explicit carrier entry.
- `frag_atoms` mass-set parity with frag_v7c on 300 SMILES.
- All asserts must pass, else STOP.

**S1 (k4, seed 0, 2 epochs, ≤ 0.5 GPU-h).** KILL if dev top-1 < dev MFL top-1 + 0.02 on the same fixed dev lists.

**S2 (k4, seeds 0/1/2).**
- Schedule: at most 12 epochs, patience 2 on dev top-1, cap 3.0 GPU-h per seed.
- Dev gates, read before H is opened:
  - (i) KILL if seed-0 dev top-1 < dev MFL top-1 + 0.06.
  - (ii) Memorization shift: a seen class (seen-as-positive, seen-as-decoy-only) joins FREEZE if |shift| > 0.15 SD, or if it has fewer than 500 dev instances. FREEZE is written to `freeze.json` before any H or N read.
  - (iii) Provenance shift among never-seen decoys (train identity vs non-train pool): KILL if |shift| > 0.20 SD.

**S3 PASS iff all of:**
- (A) For EACH seed, the fixed blend on H gives d ≥ +0.010 with CI90 low > 0 (paired bootstrap by molecule, 10,000 resamples, seed 184), and top-1 wins/losses ≥ 1.3.
- (B) The expA179 5-fold-by-molecule LightGBM lambdarank (fixed defaults) on fz, ice, gl, neural, base rank and group size (no popularity, no E1) gains d ≥ +0.015 with CI90 low > 0 on H when the seed-mean model score is added.
- (C) Seed-mean N_dbdrop d ≥ −0.002.

**Reported, deciding nothing:** N_lib; standalone H MRR vs ICE 0.516 / GL 0.530; within-group Spearman with ICE and GL; pure-model permutation; per-polarity and per-adduct results; share of N_dbdrop candidates frozen.

**Kill lines:**
- Seed-0 H blend d < 0: STOP; seeds 1-2 are not read.
- 12 GPU-h without a complete 3-seed reading: STOP.
- Any FAIL: no child, and no retuning of architecture, data, decoy mix, blend weight or FREEZE.

**PASS leads to:**
- Model, training code, builder and exclusion lists published as a public rhrh dataset.
- Child = child-078b-a + overlay (rhrh). The smoke must show at least 95% of eligible lists scored, self-test r ≥ 0.999 and strict mode on, with total runtime ≤ 25,000 s on the k4 full-size dry run.
- One public slot. The reading vs c078b-a (0.466, N = 127):
  - d ≥ +0.008: candidate base, needing a second independent non-negative reading (the seed-1 model child) to adopt;
  - −0.016 < d < +0.008: portfolio candidate only;
  - d ≤ −0.016: killed.
- It is never a final pick on one reading. It is a final pick only as the independent-mechanism pick next to a clump-parity pick.

## 8. Schedule

Wed 28 Oct is D0. The rhrh quota resets on Sat 31 Oct, 00:00 UTC.

| Day | Work | Reads / gates |
|---|---|---|
| D0 Wed 28 Oct | Log the expA184 rule. Write `frag_atoms.py` + parity test (light local, 300 SMILES), `build_nis.py`, `panels_nis.py`. Upload D1 to k4. | Read SWAP12 / R2 / R3P if scored (section 2) |
| D1 Thu 29 Oct | Push K1 (S0, k4 CPU). Write `model_fragx.py` and `train_fragx.py`. Push K2 CPU smoke. | S0 asserts and counts; adduct coverage; probe gate final |
| D2 Fri 30 Oct | K3 S1 pilot (≤ 0.5 GPU-h). If it passes, launch K4 s0 and s1 concurrently. | S1 kill |
| D3 Sat 31 Oct | Seed-0 dev gates: FREEZE fixed, provenance kill. K5 seed-0 H/N eval. Launch s2. | S2(i)-(iii); seed-0 H < 0 kill |
| D4 Sun 1 Nov | K5 seeds 1-2 and test (B). Log the S3 decision in DECISION_LOG and EXP_SUMMARY. | PASS / FAIL |
| D5 Mon 2 Nov | PASS only: P1 public dataset; K6 child smoke (strict); self-test; health sidecar | Smoke kill |
| D6 Tue 3 Nov | K7 full-size timing on k4 (dry run, never queued). Queue one rhrh slot. | Runtime kill |
| D7 Wed 4 Nov | Public reading under the S4 ladder. If ≥ +0.008, build the seed-1 child for the second reading (D8-D9). | Public kill or adopt path |

D8-D10 are slack (judge 2 estimated a 6-8 day build). If S3 has not been read by D7, the line is reviewed and not extended by default.

## 9. Kill points, in order

1. Probe gate (section 2).
2. S0 asserts, adduct carrier coverage, or fragment parity fails.
3. K2 CPU smoke fails: NaN, loss not falling, or non-deterministic tokens.
4. S1: dev top-1 < MFL + 0.02.
5. S2(i): dev top-1 < MFL + 0.06.
6. S2(iii): provenance shift > 0.20 SD.
7. Seed-0 H blend d < 0.
8. 12 GPU-h line cap.
9. S3 FAIL on (A), (B) or (C).
10. Child smoke: < 95% of eligible lists scored, self-test r < 0.999, any exception in strict mode, or runtime > 25,000 s.
11. Public d ≤ −0.016.

After any kill: no retuning and no SFFT or OOFP fallback in this line. The fail is logged, and the effort goes back to the GOLD_PLAN queue.

## 10. Risks that remain

1. **H cannot see train-structure candidates or NP chemistry.** FREEZE and the dev shift tests cover this only partly. If FREEZE has to cover seen-as-decoy, most engine-pool candidates freeze and only PubChem-only candidates can move.
2. **Real-test history.** Final-list reranks with forward-model evidence lost rank-1 molecules (c028 −3; ICE b420 0.402 vs 0.417).
3. **The hidden adduct mix is unknown.** S0 only checks coverage, not the mix.
4. **Silent fallback on the hidden rerun cannot be verified.** The sidecar shows it on the smoke only.
5. **Compliance.** k4 for compute rests on Rafi's ruling D-2026-10-28-04. Weights and code must be public before deploy. The licence of pool_meta's sources is not yet checked.
6. **Expected value is about 10%.** Gold needs 26-50% of the in-list reservoir (CLASSMIX), and no single overlay has shown that.

## 11. Checked in this pass (read-only, light local)

- Probes still pending in the official CLI submissions list (28 Oct).
- H MRRs above, recomputed from `hold_feats.parquet`.
- `reports/val/mfl/cache.pkl` has keys, forms, mfl, pol and truth only: no SMILES, spectra or library max. That is why `panels_nis.py` exists and why N_lib is report-only.
- `rrf/eval_rrf.order_within` and `nrr/eval_nrr.ci` signatures (ci defaults to B = 2000, seed 0; the rule calls it with 10,000 and seed 184).
- frag_v7c's CARRIERS table has no 2M entries; the sign fallback covers [2M+H]+ / [2M-H]- only.
- ELONG checkpoint present (11.9 MB).
- expA182 and expA183 are taken (FIORA-OS / PC_N1; deferred), so expA184 is free.

Files: C:\Users\Rafi\Desktop\ENVEDA-CASMI\reports\val\mfl\hold_feats.parquet, C:\Users\Rafi\Desktop\ENVEDA-CASMI\EXP\EXP002\rrf\build_train.py, C:\Users\Rafi\Desktop\ENVEDA-CASMI\EXP\EXP002\rrf\eval_rrf.py, C:\Users\Rafi\Desktop\ENVEDA-CASMI\EXP\EXP002\mfl\frag_v7c.py, C:\Users\Rafi\Desktop\ENVEDA-CASMI\EXP\EXP002\nrr\sanpier_src\model.py, C:\Users\Rafi\Desktop\ENVEDA-CASMI\tmp\nis\angleC\popfree_fusion.json