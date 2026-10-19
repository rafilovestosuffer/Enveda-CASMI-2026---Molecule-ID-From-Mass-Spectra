# Second-population class-3 confirmation

Fixed on 16 October 2026, before this panel has run inference or produced ranking results.

Population: all 244 metric-distinct identities from the existing fold0 HOLD nospec labels, verified absent from organizer NPX and withheld by the fold0 FPNet. This is a second population for class-3 benefit; its earlier nospec outcomes were already examined for harm, so it is not a wholly untouched population. Existing exposed pretrained channels remain explicitly diagnostic.

Pre-inference instrument audit: only five eligible stored-key source spectra carry the timsTOF instrument string before query selection. Most references are Orbitrap/QTOF and other instruments. This panel tests transfer across identities and instruments; do not interpret its mean as hidden-test MRR. A later enveda-180/timsTOF HOLD cohort is the stronger instrument-matched check.

Queries: choose enveda-180 timsTOF where available, otherwise another timsTOF source, otherwise the largest eligible source. Ties resolve lexicographically. Keep the first six spectra in source file order; no selection by model outcome. Smoke selects the first ten query IDs but purges all 244 identities. The same manifest and purge apply to smoke/full.

Intervention: remove every truth-equivalent identity from train spectra, engine-1 pool windows (including generation known-key sets), engine-2 pool and DreaMS candidates. Remove PubChem equivalents before fingerprint scoring, shortlist truncation, score normalization and promotion-feature calculation. Preserve original PubChem row offsets for popularity arrays. Generated candidates remain allowed. This is simulated database novelty, not a claim that these known compounds are absent from PubChem naturally.

Reference: actual current c028 ranking policy, rebuilt in CPU replay after saved c020 parity. Primary: c029 generated top-1 insertion at final rank 2. Fixed success criterion: paired MRR@25 delta has 95% bootstrap CI lower > 0 on the complete 244 identities. Rank-1 lock is secondary diagnostic and cannot replace a failed primary. No fitted weights, sweeps or class-mixture assumptions.

Prerequisites: full panel, 244 unique official identities, all channel health checks pass, zero truth-equivalent candidates in database routes, and list-by-list replay parity. Fragment scores must use this panel's saved query spectra; do not call the organizer-NPX-only query reconstruction helper. Existing class-1 and nospece2 do-no-harm checks remain mandatory separately. The evaluator never submits or queues a child.

Execution: build isolated `codex_class3_hold_smoke` and `codex_class3_hold_full` packages. Only run smoke when an authorized free Kaggle GPU slot/quota is available without displacing already armed jobs. Validate purge and channel health before the full run; respect the nine-hour kernel limit and the 30-minute local iteration kill switch. No results or model improvement are claimed by successful packaging.

## Generator-config confirmation extension, 17 October 00:25 Dhaka (16 October 18:25 UTC)

Written before either HOLD-244 baseline or candidate has run inference. Baseline preparation and packaging succeeded; no ranking outcome exists for this experiment. Claude's NPX B/C/D findings are already known; F/G and D cost-side kernels are still running.

After the existing NPX selection/gates choose one configuration X, build the identical class-3 panel with `--gencfg X`. Do not sweep X on HOLD-244 or change the choice after seeing this panel. Compare X versus baseline A on the same child-029 ranking policy. The primary confirmation requires paired MRR@25 95% bootstrap CI lower > 0 on all 244 identities. Child-028 and child-030 comparisons are secondary diagnostics and cannot rescue a failed primary. This is separate from the original c029-versus-c028 confirmation above.

Require both full inference dumps, healthy channels, saved/local c020 list parity, identical query file hashes, identical ordered official identities, and matching parent/ranking/validation code, cohort contract, split, dataset names and inference budgets. Both runs use newly computed forward scores for their actual candidate sets; no substitution of CPU-generated lists into an older dump. Dataset names alone cannot certify immutable checkpoint bytes: preserve the same attached dataset versions for both Kaggle runs and inspect their version metadata before interpreting the pair. The helper rejects old packages without query provenance.

Builder commands (preparation only):
```
.venv/Scripts/python.exe EXP/EXP002/patches/build_class3_kernel.py --reuse-contract
.venv/Scripts/python.exe EXP/EXP002/patches/build_class3_kernel.py --reuse-contract --full
.venv/Scripts/python.exe EXP/EXP002/patches/build_class3_kernel.py --reuse-contract --full --gencfg X
```
Replace X only with the single independently selected B/C/D/F/G config. Its package has a distinct `codex_class3_hold_full_gen<x>` folder, so the A baseline is retained. After both authorized runs are downloaded:
```
.venv/Scripts/python.exe EXP/EXP002/harness/class3_confirm.py --panel CANDIDATE_FOLDER --reference BASELINE_FOLDER --out reports/val/codex_class3_generator_confirm.json
```
The original no-reference command remains the c029-versus-c028 test on baseline A. Neither command queues or submits. NPX/class-1/nospece2 safeguards still apply; a second-population class-3 pass cannot replace the cost-side gates.
