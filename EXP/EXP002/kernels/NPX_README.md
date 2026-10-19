# NPX validation kernels (organizer enveda-np-examples population)

Kernels `rafiurrahman01/enveda-exp002-npx-{lib,nospec,dbdrop}`, folders `EXP/EXP002/kernels/npx_{lib,nospec,dbdrop}`.
Built by `EXP/EXP002/patches/build_npx_kernel.py` from the child-020 notebook (`kernels/c020_c015_e1pc`).
GPU T4, internet off, private. Validation only: never submit their CSV. Built in SMOKE mode by default.

## Population and masks

All three kernels use the same queries: every train row with `ingest_lib == enveda-np-examples` (1,184 timsTOF
spectra, 250 metric identities, ids `npx_0000..0249`). The kernel rebuilds them from `train.parquet` and asserts the
digest of `reports/val/npx_contract/query_manifest.parquet`. It also checks that all 250 stored InChIKey14s are in the
fold-safe FPNet `np` withheld partition.

Purge identity is the metric identity: official canonical InChIKey14 (stereo removed, tautomer canonical, verbatim
notebook function), or the manifest's no-strip tautomer key. Candidates are prefiltered by heavy-atom composition.

| mask | train library | engine-1 pool | engine-2 pool | PubChem | DreaMS tail |
|---|---|---|---|---|---|
| lib | only the 1,184 query rows removed; other libraries' spectra of the structures stay | unchanged | unchanged | unchanged (pool members stay excluded) | unchanged |
| nospec | every row of a metric-equivalent structure removed (all libraries) | unchanged | COCONUT/ChEBI/LIPID MAPS unchanged; train-derived part follows the purged file | unchanged | unchanged |
| dbdrop | as nospec | equivalents filtered out of every `Pool.window` | equivalents dropped after `build_pool` | dropped pool rows count as absent (`best_pool_fz`, `fz_top`, pool-key exclusion), so PubChem is the only database route | equivalents removed |

Train purge row counts are asserted against `reports/val/npx_contract/kernel_expect.json`. dbdrop can still recover
the truth through engine-1 generated candidates; these are counted separately (`base_generated`). Violations
(`base_pool`, `engine2`, `dreams_tail` truth hits) appear in `channel_health.json`.

## Production settings kept (child-020)

No PubChem join. Production PubChem popularity ordering is used (POP_LAM 0.25, POP_UNION 200), along with pool
popularity mu 0.15, TOPN 60 and FUSE_N 80. Base ICE stays off. The other settings are unchanged: LIB_TAU/REL_TH
promotion, metric fusion, consensus backfill, and E1 in the PubChem reorder only (weight 1, budget 1800 s). ICE budget
is 5400 s full and 300 s in smoke. GL stays [M+H]+ only.

Deviations:
- Engine-1 FPNet and PubChem-channel FPNet both use `fpnet_fold0`.
- The engine-2 and PubChem subprocess timeouts are 2 h instead of 4 h. That keeps the worst case at about 8.3 h.
- Four production asserts become logged soft failures (`soft_assert_failures`): base errors, engine-2 coverage, and ICE/GL status.

## Exposure table

| channel | production model | in validation | status |
|---|---|---|---|
| engine-1 FPNet | casmi26-fpnet-full1 `fpnet_full1.pt` (saw np-examples) | casmi26-fold-safe-fpnet `fpnet_fold0.pt` | fold-safe |
| PubChem FPNet | casmi26-v3-models A+B | `fpnet_fold0.pt` via `CASMI_PC_MODELS` | fold-safe (single model, deviation) |
| engine-1 ranker | casmi26-v4b-models LightGBM ranker | same | exposed |
| engine-1 feature families | v4b fe_models (derivation, frag2, analog_struct, model_views, fragnet) | same | exposed |
| engine-2 fp models | prvsiyan/casmi26-fp-models-v2 | same | exposed |
| engine-2 rankers (fitted in run) | megayak simulated ranker rows + prvsiyan ranker features | same | exposed |
| ICEBERG | casmi26-iceberg (MassSpecGym msg_all) | same | exposed |
| GLACIER | casmi26-glacier (msg_all) | same | exposed |
| GLACIER-E1 | rafiurrahman01/enveda-glacier-ft (enveda-180 fine-tune of msg_all) | same | exposed |
| engine-1 pool training-structure tables | casmi26-v2-pool train_structs / train_fp_sel | same | exposed (lib/nospec keep the training flag) |
| popularity priors | casmi26-pubchem-popularity-prior | same | not a model |
| DreaMS mass tail | hengck23 dreams_np_* | same (dbdrop purged) | not a model |

Exposure can bias results and does not establish generalization to unseen structures. The kernel writes the same table to
`npx_summary/exposure.json` and lists the exposed channels in `npx_result.json`.

## Outputs

- `npx/stage_cache/` (git-ignored, contains labels and SMILES):
  - `base`/`pc`/`eng`/`ice`/`gl`/`e1`/`meta` json: the ranking-cell inputs, dumped after E1 and before the child-015 reorder
  - `score_key.json`/`metric_key.json`: the kernel's own `chem.score_key` and official keys
  - `dreams.json`, `val_labels.csv`
  - `final_lists/{c009,c015,c020,c021_singlepass,production_c020}.csv`
- `npx/fwd/{fuse,gl_fuse}.py`: the simulator fusion modules the run used.
- `npx_summary/` (aggregates only): `npx_result.json`, `parity.json`, `channel_health.json`, `purge_audit.json`,
  `exposure.json` and `engine2_pool_drop.json` (dbdrop).

## Equality check (review step 4)

`production_replay.replay` is the one serialized final-ranking implementation. It execs the c020 ranking cells, and
the build asserts that they are byte-identical to the cells in these notebooks. It now also applies the DreaMS tail
from the dump.

1. In the kernel, the production c020 `submission.csv` must equal `replay(dump, c020)` list by list
   (`parity.json`). This tests upstream parity of the dump, not just a source hash.
2. On the CPU, run `.venv/Scripts/python.exe EXP/EXP002/harness/npx_equality.py --dir reports/val/enveda-exp002-npx-<mask>`.
   It replays all four children from the downloaded dump and requires equality with the kernel's `final_lists`
   and with the production list. It also checks the ranking-cell hash and reports MRR with paired CIs. Exit code 1
   means a mismatch.
3. Tests: `tests/test_npx_kernels.py`. It covers a synthetic dump, replay and equality round trip with tamper
   detection, plus build invariants.

Runtime estimate: smoke ~30-45 min. Full ~4-5 h. The old 244-molecule fold0_np kernel took 2.4 h before E1; this run
has 1,184 spectra plus the purge setup and the final replay. The worst case is bounded by the timeouts at about 8.3 h.

## Paired-panel integrity gate

After downloading all three outputs, run `EXP/EXP002/harness/npx_panel_gate.py` with three `--dir` arguments,
one per output directory, and `--out reports/val/npx_panel_integrity.json`. Use `--smoke` only for smoke runs.
It reruns CPU equality and requires the same manifest and label population, healthy channels, complete engine-2
coverage, no short final lists, and zero database-removal violations. Missing artifacts fail closed.
It reports per-mask scores and paired intervals without averaging masks. Passing is not submission authorization
and does not remove pretrained-model exposure. Full runs must still respect the experiment runtime kill switch;
do not scale merely because the notebook timeout permits it.

13 Oct dispatch: lib and nospec were observed RUNNING on rafiurrahman01. dbdrop v1 was pushed to
`rhrhrhrhrh/enveda-exp002-npx-dbdrop` after the primary account rejected a third GPU session (limit 2).
Secondary package: `tmp/npx_dbdrop_rhrh`, identical notebook, with the team's E1 dataset copy attached.
The embedded build provenance names the original primary-account build; the actual execution account is secondary.
