# expA238 — own retrain of the V66AG analog ranker (plan written 3 Dec 2026, before any number)

Pre-registration: DECISION_LOG.md **D-2026-12-03-03** (binding; not changed here).
PASS = on a held-out query set (>= 200 queries, disjoint by InChIKey14 from training), own-ranker MRR of the true
analog >= 0.9 x the original `analog_ranker3.txt` MRR on the same candidates, AND median per-query
Spearman(own preds, original preds) >= 0.70. FAIL -> report, no retry with other seeds/features.

## Why
koz520 / V66AG embed `analog_ranker3.txt` (LightGBM lambdarank, 19 features). Its training code is not public, so a
final pick using the analog channel is ineligible (D-2026-10-18-01(a)). This experiment retrains the ranker with our
own public code, using the channel's own feature code unchanged.

## Inference-time inputs of the channel (read from koz520 code cell 31 + decoded cell-30 files)
- **Library:** `analog_core.library_from_parquet(COMP/'train.parquet')`, default `skip_libs=('enveda-180',)`:
  every non-enveda-180 train spectrum with >= 3 kept peaks (`top_peaks`: peaks below precursor-0.5, top 30, sqrt,
  L2-normalised), one structure per InChIKey14 (`structs.ik14` = the parquet `inchikey14`).
- **Queries:** `test.parquet` sorted by `base_peak_intensity` descending; per `molecule_id` a list of
  `(adduct, precursor_mz, mz, it)` from `top_peaks` (>= 3 peaks). `neighbours` / `frag_spectra` use the first 6.
- **Candidates + 15 features:** `ac.neighbours(lib, q)` -> `ac.generate_candidates(lib, nb)` ->
  `ac.features(cands, q, frag_cache)` (frag = `frag_rescore.score_molecule`).
- **FPNet features (4):** `analog_fpnet.py` run as a subprocess on the query parquet with code dir
  `casmi26-v3-models/code` and checkpoints `casmi26-v3-models/fpnet_0.pt`, `fpnet_1.pt` (A+B bank) and
  `fpnet_fold0.pt` (fold-safe model 0, dataset `dmitriigluzdov/casmi26-fold-safe-fpnet`); fingerprint bits
  `casmi26-v2-pool/fp_bits.npy` (dataset `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets`).
  `ac.add_fp_features(f, z_ab, z_f0, bits)`; a molecule without logits gets NaN fp features.
- **Model call:** `model.predict(f[model.feature_name()])`; ANALOG_MODE 'dump' keeps the top 200 candidates' preds
  per molecule for the VT x analog agreement cell.

## Training rows (our code: `expa238_kernel.py`; analog_core / analog_gen / analog_fpnet / frag_rescore imported
unchanged, sha256-checked against the koz520 cell-30 hashes)
- **Query pool:** library molecules (in the channel's library, i.e. >= 1 non-enveda-180 spectrum with >= 3 peaks)
  whose InChIKey14 is in the fold-safe FPNet `split.parquet` (fold-0 identity fold 'hold', plus the 'np' NP-example
  groups). Reason: `fpnet_fold0.pt` never saw these molecules, so the f0 features are honest for them as they are
  on test. Known limitation (same for both rankers, so the comparison stays fair): the A+B FPNet bank was trained on
  all train structures, so `fp_ab_*` are optimistic on these queries.
- **Query spectra:** the molecule's non-enveda-180 train spectra, sorted by `base_peak_intensity` descending
  (stable sort, file order breaks ties; library intensities tie often, test ones do not), `top_peaks`, >= 3 peaks.
  FPNet input = the same spectra in file order with `molecule_id = inchikey14` (the notebook's own panel check uses
  this convention).
- **Hold-out of the query itself:** `exclude_struct = index of the query's InChIKey14` in `ac.neighbours`; the
  library has one structure per InChIKey14, so this removes the query's own spectra and every same-InChIKey14
  entry from the neighbour search.
- **Label:** candidate `ik14` (RDKit InChIKey first block, stereo-free) == the query's `inchikey14`. `features()`
  groups by ik14, so a query has at most one positive row.
- **Split (by InChIKey14):** sampled queries in a fixed random order (numpy default_rng(238)); held-out flag =
  `rng.random() < 0.30`. Each query is one InChIKey14, so train / held-out are disjoint by InChIKey14.
- **Sample size:** a 30-query smoke run measures seconds per query and the share of queries with a positive; the full
  run's query count is set from those two numbers only (no model metric), aiming at >= 200 held-out queries with a
  positive inside the 12 h CPU limit. If fewer than 200 are reached, the rule cannot be applied and that is reported.

## Model (parameters copied from the `analog_ranker3.txt` header; all others LightGBM defaults, as in the header)
`objective=lambdarank, metric=map, num_iterations=300, learning_rate=0.05, num_leaves=31, min_data_in_leaf=20,
bagging_fraction=0.8, bagging_freq=1, bagging_seed=3, feature_fraction=0.8, feature_fraction_seed=2,
lambdarank_truncation_level=25, verbosity=-1`; `path_code` categorical (pandas categories = `PATH_CODES`, as in the
header's `pandas_categorical`); feature order = `analog_ranker3.txt` feature_names. The header's other seeds
(data_random_seed 1, drop_seed 4, extra_seed 6, objective_seed 5) are LightGBM defaults, i.e. `seed` was not set;
we do not set it either. Training groups = train queries with >= 1 positive (groups without one give no lambdarank
gradient). The kernel diffs our saved header's `parameters:` block against the original and reports differences.

## Metrics (fixed before any number)
- **Evaluation set:** held-out queries with >= 1 positive candidate.
- **MRR:** mean over the evaluation set of 1 / rank of the positive, rank = 1 + number of candidates with a strictly
  higher prediction (no truncation). Original MRR = same with `analog_ranker3.txt` preds on the same rows.
- **Spearman:** per evaluation-set query with >= 3 candidates, scipy `spearmanr(own, original)`; NaN (constant preds)
  dropped and counted; gate on the median.
- **PASS** iff n_eval >= 200 and MRR_own >= 0.9 x MRR_orig and median Spearman >= 0.70.
- Reported, not gating: MRR@25 (truncated), top-1 rates, the 'np' subset, Spearman over all held-out queries with
  >= 3 candidates, counts of queries without neighbours / candidates / positive, feature importances.

## Compute
Kaggle CPU kernel `rafiurrahman01/enveda-expa238-analog-own` (account 1, official CLI, private, no GPU, internet off;
rdkit from `metric/rdkit-2026-3-3-wheel` if the image lacks it). Built by `build_kernel.py` (embeds the five
channel files lzma+b85 with sha256 checks; push < 1 MiB). Outputs: `rows.parquet`, `queries.csv`,
`analog_ranker_own.txt`, `reading.json`.

## Change after smoke v1 (3 Dec 2026 ~00:25 UTC, before the full run; the rule is unchanged)
Smoke v1 (30 queries, code-path test) confirmed the leak named above as a "known limitation": with the A+B bank's
logits the own model's top features were `fp_ab_z` / `fp_ab_rank` (the original's are frag / n_cands, fp features
last). With leaky fp_ab in the held-out rows as well, the MRR gate could be passed through leakage, so the A+B bank
is no longer used for these rows. **Both fp channels now come from `fpnet_fold0.pt`** (never trained on fold-0 / NP
molecules), computed with `analog_fpnet.spectra_of` / `molecule_logits` unchanged (wrapper `fpnet_f0_only.py`
written by the kernel); `z_ab = z_f0`. Both rankers are scored on the same rows. Consequence: in training
`fp_ab_* == fp_f0_*`; at inference fp_ab comes from the A+B bank (a different but correlated model; the
features are within-query z-scores and ranks, so scale does not carry over).
Sizing from smoke v1 (seconds and positive share only): 2.4 s/query per worker on 4 CPUs, 12/30 queries with a
positive -> full run N = 8,000 queries (all 265 'np' + random fold-0), expected ~950 held-out queries with a
positive. (The smoke log also printed train/eval numbers on 8 train / 4 held-out queries; they are a code-path test
only and played no role.)

## Result (full run = kernel v3, 3 Dec 2026 00:31-04:15 UTC, 13,065 s): **PASS**
Source: `reading.json` (kernel output; re-verified locally from `rows.parquet` with the downloaded models: same
numbers, train/held-out query overlap 0, original preds reproduce exactly, max 1 positive per query).
- Queries 8,000 (265 'np'): ok 6,144, no_cands 978, no_nb 878; with a positive 2,347 (train 1,655 / held-out 692);
  held-out ok without a positive 1,109. FPNet fold-0 logits for all 8,000.
- Held-out (692 queries with a positive, 259,346 rows): MRR own **0.6441** vs original **0.6334** (ratio 1.017 >= 0.9);
  median per-query Spearman(own, original) **0.778** (n 678; 14 with < 3 candidates excluded) >= 0.70. MRR@25
  0.6430 / 0.6321; top-1 0.516 / 0.501. NP subset (62 queries, not gating): 0.590 own vs 0.629 original.
  Spearman over all 1,694 held-out queries with >= 3 candidates: median 0.776.
- Header parameters equal to the original's (only diff: `gpu_device_id_list` line absent in LightGBM 4.6.0 output).
- Caveat for use at inference: the own model splits most on `fp_ab_z` (trained with z_ab = z_f0), the original
  least on fp features. At inference fp_ab comes from the A+B bank, which these rows never contained, so the
  agreement measured here holds for fold-0-model fp inputs only.
- Large outputs (not in git): `E:\runs\enveda\expA238_v3\rows.parquet` (sha256 72f8d0e9...),
  `query_logits.npz`. Model `analog_ranker_own.txt` sha256 dbfd3054fe9e9845c3829b5636ec929366cafae9f4e82bea9264c4625d421213.
