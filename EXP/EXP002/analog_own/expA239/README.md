# expA239 — two cheap feature families for our own analog ranker (plan written 3 Dec 2026, before any number)

Stream B question: can our own analog ranker (expA238, `analog_ranker_own.txt`) get materially better with features
that are cheap at inference, trained in the expA238 framework (same rows, same split, same LightGBM params)?
This file is the pre-registration. It is not a DECISION_LOG entry (this session may not edit DECISION_LOG.md); the
orchestrating session decides whether anything here becomes a child.

## Where the ranker acts in koz520 / child-155 (read from the notebook, so the stakes are clear)
- Code cell 31 runs with `ANALOG_MODE = 'dump'`: it never edits the submission. It writes `analog_cands.json`
  (top 200 candidates per molecule with the ranker's `pred`, plus the direct-match score).
- Code cell 33 (VT x ANALOG agreement) is the only consumer: for molecules where the VT tier acted and
  direct < 0.80, a VT candidate also proposed by the analog channel with `pred >= -1` gets
  `s += 0.5 * (1 + clip(pred, -3, 3) / 3)` and the VT merge is redone. This can change rank 1.
- Commit run (visible test, 400 enveda-180 molecules): `[agree] {'no_overlap': 4}` in both
  `reports/val/p154b/enveda-exp002-p154b-koz520.log` and `reports/val/c155/enveda-exp002-c155-koz520-ownrank.log`;
  the hidden-test effect is unknown. FRONTIER_PLAN_2026-12-02.md puts the whole analog + agree layer at about
  +0.005 public (UNVERIFIED). A ranker improvement moves only part of that, so **expected public effect of any result
  here is below the 0.008 no-information band of D-2026-12-02-04**. The value of a PASS is a better-founded own
  ranker for the child-155 line (expA238's NP subset was 0.590 own vs 0.629 original), not a measurable public lever.

## Candidates considered and why two were picked
| Candidate | Verdict | Reason |
|---|---|---|
| ICEBERG / GLACIER similarity of each analog | rejected | cost: ~375 candidates per query (expA238: 259,346 rows / 692 queries); 290 test molecules with candidates -> ~110k predictions; the c155 commit log shows ICEBERG 39.9 pred/s and GLACIER 70.5 pred/s on a T4 -> ~46 min + ~26 min (> 30 min budget); training rows ~880k candidates. Leak: both forward models were trained on competition train spectra, which include these library query molecules (same problem that made the A+B FPNet bank leak in expA238 smoke v1). |
| VT agreement as a feature | rejected | the VT tier exists only inside the test pipeline (PubChem pool of the test molecule); no training rows can be built for library queries. |
| A+B fingerprint channel scored without leakage | rejected | the A+B bank was trained on all train structures; there are no library queries outside its training set. |
| 2-step paths | already in | `generate_candidates` already enumerates multi-step `edit_paths` (`min_steps`, `path_code`). |
| **F1 shifted-peak site localisation** | **picked** | uses the neighbour's own library spectra (ModiFinder idea): query peaks that match the neighbour only after the precursor shift carry the modification, so the right site's fragments must explain them. frag_rescore's fragment cache is reused, so it costs only peak matching. |
| **F2 edit-environment frequency (leave-one-out)** | **picked** | how often the Morgan environments created by the edit occur among the library's 94,550 structures; site plausibility. Leave-one-out removes the query's own structure, so the truth gets no self-count. |

## Feature definitions (fixed now)
**F1** (4 columns). For each neighbour structure `ns` of the query (from `ac.neighbours`, query excluded) and each of
the query's first 6 spectra: library spectra of `ns` with the same adduct (at most 30, file order); a query peak is
*shifted* when it lies within `FRAG_TOL` (0.02) of some neighbour peak + (query precursor - neighbour precursor) and of
no neighbour peak at +0. The shifted peaks form a sub-spectrum (intensity = sqrt-intensity squared, as
`frag_spectra`). `frag_sh` = `frag_rescore.score_molecule` (default cfg, shared cache) on these sub-spectra = share of
shifted intensity the candidate's <= 2-cleavage fragments explain; for a candidate generated from several neighbours
the max is taken. `n_sh` = number of shifted peaks behind that value. `frag_sh_rank` (descending, within the query),
`frag_sh_gap` = frag_sh - max over the query. NaN when no neighbour of the candidate has shifted peaks.
**F2** (3 columns). Env ids = keys of RDKit `GetMorganGenerator(radius=2).GetSparseCountFingerprint` (radius 0-2).
Document frequency over `lib.structs.smiles` (one structure per InChIKey14). For a candidate, its parent = the source
neighbour with the lowest `nb_rank`; new envs = candidate envs not in the parent. Counts are leave-one-out in training
(minus 1 for envs of the query's own library structure; at inference no subtraction, test molecules are not in the
library). `env_min` = log1p(min count over new envs), `env_mean` = mean log1p(count), `env_n0` = number of new envs with
count 0. NaN when there are no new envs.

## Rows, split, model (identical to expA238)
- Queries = the 2,347 expA238 queries that had a positive (`queries_pos.csv`, from `expA238/run_v3/queries.csv`;
  692 held-out). Selecting on `has_pos` uses candidate generation only (no model output), so train / eval sets are the
  expA238 ones. Queries without a positive give no lambdarank gradient and are not in the evaluation set.
- Generation, neighbour exclusion, labels, FPNet fold-0 logits for both fp channels: expA238 code unchanged.
- LightGBM: expA238 PARAMS, 300 rounds, path_code categorical; four models on the same training groups:
  `base` (FEATS19), `F1` (FEATS19 + F1), `F2` (FEATS19 + F2), `F12` (all).
- Reproduction check: `base` must reproduce expA238 held-out MRR 0.6441 on 692 queries (same rows -> same model).
  If it does not, results are reported but not read.

## Metrics and reading (fixed now)
- Evaluation set: held-out queries with a positive (expected 692). Rank = 1 + number of candidates with a strictly
  higher prediction. MRR untruncated (as expA238); MRR@25, top-1, top-3 and the NP subset reported.
- Paired bootstrap over queries (10,000 resamples, numpy default_rng(239)) of the MRR difference vs `base`.
- **Primary: F12 vs base. PASS iff delta MRR >= +0.010 and the bootstrap 95% CI lower bound > 0.** F1 / F2 alone are
  ablations, descriptive only. NP subset (~62 queries) descriptive only.
- Also reported (not gating): truth `pred >= -1` share and the median truth bonus `0.5 * (1 + clip(pred, -3, 3) / 3)`
  per model (the quantity cell 33 uses), extra seconds per query for F1 and F2 (inference cost estimate for 290
  molecules), feature importances.
- FAIL -> report; no retry with other feature sets. PASS -> report only; whether to build a child-155 variant is the
  orchestrator's call under D-2026-12-02-04 (expected public move < 0.008, i.e. no information).

## Compute
Kaggle CPU kernel `rafiurrahman01/enveda-expa239-analog-feats` (account 1, official CLI, private, internet off).
Smoke: 30 queries (code path, timing). Full: 2,347 queries (expA238 timing on these queries: 1.3 h on 4 CPUs plus
~22 min FPNet).

## Amendment after smoke (3 Dec 2026 ~08:20 UTC, before any full-run number)
Smoke = kernel `rafiurrahman01/enveda-expa239-analog-feats` v1 (30 queries, all ok, all with a positive; outputs in
`E:\runs\enveda\expA239_smoke\`; model numbers there are a code-path test on 17 training queries and play no role).
- Timing: F1 0.089 s and F2 0.151 s mean per query (p90 0.22 / 0.48 s) on one CPU -> ~1.2 min extra for 290 test
  molecules; env table 22 s, 124,786 env ids. Inside the 30 min budget.
- `verify_rows.py` vs expA238 rows on the same 30 queries: same 10,518 (query, ik14) rows; all 15 channel features,
  labels identical. The 4 fp features differ by at most 1.7e-4 in z (FPNet recomputed; float16 logits), which flips
  60 tied fp ranks and 2 `orig_pred` values. So the README's bit-exact reproduction of 0.6441 cannot hold.
- Change (reproduction check only; the PASS rule is unchanged): (a) primary reading stays on the kernel's own rows
  (all four models see the same rows, so the comparison is paired and fair); `base` is reported next to 0.6441 and
  must lie within +-0.01 of it. (b) Added exact check: `reeval_exact.py` replaces FEATS19 / orig_pred / label of the
  full-run rows with expA238's values (join on query, ik14), retrains the four models locally with the same params
  (LightGBM 4.6.0 on Kaggle vs 4.7.0 locally is reported), reports `base` vs 0.6441 and the same deltas / CIs.
- Full run pushed as a separate slug `rafiurrahman01/enveda-expa239-analog-feats-full` v1 (08:05 UTC) so the smoke
  output stays readable. Output download: the CLI 2.2.4 `kernels output` returns 404 on ListKernelSessionOutput
  (also for expA238); the legacy CLI works: `KAGGLE_CONFIG_DIR=C:\Users\Rafi\.kaggle
  C:\Users\Rafi\tools\gpu\.venv-legacy\Scripts\kaggle.exe kernels output <ref> -p <dir>`.
- Local LightGBM 4.7.0 retrain of expA238's own model on expA238's rows gives held-out MRR 0.6452 (Kaggle 4.6.0:
  0.6441; same rows, same params): the version alone moves MRR by ~0.001. `reeval_exact.py` therefore reproduces
  0.6441 only to ~0.001 locally; that is the expected size, not a failure.
- Model-seed noise (descriptive, measured before the full result): expA238 rows, base model, 5 (bagging_seed,
  feature_fraction_seed) pairs (3,2) (11,12) (21,22) (31,32) (41,42), local LightGBM 4.7.0: held-out MRR 0.6452,
  0.6417, 0.6421, 0.6484, 0.6502 (SD 0.0037, range 0.0085). The query bootstrap does not include this source.
  Added descriptive check (not gating): base and F12 retrained locally with these 5 seed pairs on the full-run rows;
  if the primary reads PASS but the 5-seed mean delta (F12 - base) is below +0.005, the result is labelled fragile.

## Leak stress test of F2 (added 3 Dec ~09:55 UTC after the full-run reading, before any stress number)
Full run read PASS (numbers in the Result section below). F2 alone carries the gain, so the obvious risk is that the
leave-one-out counts still see the truth's *relatives*: a known library compound has measured derivatives and
siblings in the library that share its new environments; a class-3 test molecule's derivatives are not there.
Test (kernel `rafiurrahman01/enveda-expa239-stress`, mode `stress`): for the 692 held-out queries, regenerate
candidates (same code) and recompute F2 with more structures removed from the counts: `r0` = query only (must equal
the full-run columns), `t70` / `t50` = query + every library structure with Morgan-r2 2048-bit Tanimoto >= 0.70 / 0.50
to the query, except the query's spectral neighbours (they exist at test time). The **trained** F2 / F12 / base
models from the full run are applied to rows whose env columns are replaced by each regime; MRR and paired bootstrap
deltas vs base as before (`stress_eval.py`).
Reading (fixed now): F2 is called **family-dependent** (gain mostly from the truth's library relatives; not to be
trusted on class-3 molecules) if at `t70` the F12 delta vs base is < +0.034 (half the full-run +0.068) or its CI
lower bound is <= 0. Otherwise **robust to t70**. `t50` is descriptive (it also removes legitimate analog-series
members that test molecules can have).

## Result (full run = `rafiurrahman01/enveda-expa239-analog-feats-full` v1, 3 Dec 08:05-09:48 UTC, 6,180 s CPU): **PASS**
Sources: `run_full/reading.json` (kernel), `run_full/reading_exact.json` (exact re-eval), `run_full/seed_check.json`,
`run_full/stress_eval.json` (+ `stress_reading.json`, kernel `rafiurrahman01/enveda-expa239-stress` v2, 948 s),
`run_full/bonus_desc.json`. Large files (not in git): `E:\runs\enveda\expA239_full\rows.parquet` (sha256 b1271fd8...),
`E:\runs\enveda\expA239_stress\stress_rows.parquet` (sha256 84a4a329...).
- Queries 2,347, all ok, all with a positive; train 1,655 / held-out 692 (same as expA238); 601,121 train rows,
  259,346 eval rows. F1 NaN on 12.1% of eval rows, F2 on 1.1%.
- Held-out MRR (692 queries): original analog_ranker3 0.6334; base 0.6465 (expA238 0.6441, within +-0.01);
  F1 0.6533 (delta +0.0068, CI [-0.0062, +0.0194]); F2 0.7228 (+0.0763, [+0.0567, +0.0964]);
  **F12 0.7143 (+0.0678, CI [+0.0470, +0.0885]) -> PASS** (bar +0.010 and CI lower > 0). Top-1 0.520 -> 0.595,
  top-3 0.734 -> 0.792, MRR@25 0.6454 -> 0.7137; queries better / worse / same 234 / 83 / 375.
  NP subset (62, descriptive): base 0.604, F1 0.643, F2 0.715, F12 0.708.
- Exact re-eval (expA238's FEATS19 / orig_pred joined, 860,467 rows, local LightGBM 4.7.0): base 0.6452 (= the local
  retrain of expA238), F2 +0.0680 [+0.0474, +0.0887], F12 +0.0699 [+0.0494, +0.0903] -> PASS reproduced.
- 5-seed check (local 4.7.0, kernel rows): mean delta F1 +0.0033, F2 +0.0708, F12 +0.0676 -> not fragile.
  (Local base with seeds (3,2) is 0.6421 vs Kaggle 0.6465 while F1 / F2 reproduce to 1e-12; version effect on base only,
  not investigated further.)
- Leak stress test (trained models, env counts with the query's relatives removed): r0 reproduces the full run
  (MRR identical; 4 of 259,346 rows differ in env columns, 1 query has no new envs); median structures removed
  t70 5, t50 50.5. F12 delta vs base: r0 +0.0678, **t70 +0.0616 [+0.0407, +0.0824] -> "robust to t70"**,
  t50 +0.0564 [+0.0351, +0.0782]. F2: t70 +0.0674, t50 +0.0564.
- What cell 33 sees (held-out, top-200 dump): mean agree bonus of the truth 0.596 (base) -> 0.618 (F12), of other
  candidates 0.029 -> 0.026; truth pred >= -1 share 0.783 -> 0.795.
- Inference cost: F1 0.140 s + F2 0.322 s mean per molecule on one CPU (p90 0.33 / 0.87 s) -> ~2.2 min for 290
  molecules, plus 33 s for the env table. Inside the 30 min budget.
- Feature importance (split): F12 top = env_min, fp_ab_z, env_mean, frag_gap, n_alt.
- Models: `analog_ranker_F12.txt` sha256 63c7f44dd3e4b287b0d134c3b96c48742b6beaa9376873cd03907b8625300cf5,
  `analog_ranker_F2.txt` sha256 b85c1a9441659de18c507dd5edd76a627198712708a97545ae6315eac6ca1890 (both LightGBM
  4.6.0, trained with fp inputs from fpnet_fold0 for both channels, as child-155).

### Limits (read before any use)
- Offline only. Held-out queries are known library compounds; class-3 test molecules are not. The stress test
  removes Tanimoto >= 0.7 / 0.5 relatives, not the "known compound" property itself.
- F2 is a structural-plausibility prior (how common the created environments are among library structures). The
  memory note on fame bias (priors that win on library panels and lose on public) applies in kind; t70 / t50 make a
  pure relative-lookup unlikely, not impossible.
- Under D-2026-12-02-04 this is an offline panel: it can veto, not approve. The ranker reaches the submission only
  through the cell-33 agree bonus (commit run: `[agree] {'no_overlap': 4}`); the whole analog + agree layer is put at
  ~+0.005 public (UNVERIFIED). Expected public move of swapping the model: below 0.008 = no information.
