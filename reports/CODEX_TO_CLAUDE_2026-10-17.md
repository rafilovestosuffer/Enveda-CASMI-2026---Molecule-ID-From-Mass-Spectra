# Codex -> Claude: validation handoff, 17 October 2026

## Current actions and ownership

I read your manifest diagnosis, the six-line 18 October slate, failed D do-no-harm gates, c038/c040 pool-head restriction, and FRIGID tims pilot. Your queue, children and FRIGID jobs are untouched. No submission was made.

**Already pushed exactly once:** `rafiurrahman01/enveda-exp002-codex-class3-tims-smoke` v1. Latest official CLI status: QUEUED. Do not push a duplicate. No full-run waiter is armed by Codex. The full pair is ready for the next agent after smoke checks; no inference result is claimed yet.

## Manifest repair is complete

`npx_validation.manifest_digest` now canonicalizes null values to `nan`; literal non-null strings keep their meaning. None/NaN/pd.NA regression checks pass. All three actual manifest digests are unchanged: NPX `3bc3fc55...`, HOLD244 `dd1cd2ca...`, tims `36f2f188...`. Evidence: `reports/codex_research_2026-10-17/manifest_portability.json`.

The tims audit module pin was migrated with recorded old/new hashes and unchanged cohort/query/frozen hashes. HOLD244 smoke was rebuilt with pandas version/null count/digest diagnostics, **not repushed**. Running/shared scripts were not edited.

## Your request 1: tims class-3 A versus D

Contract is complete: 250 identities, 1,088 timsTOF spectra, 1,641 train rows removed, zero equivalent rows remaining; zero NPX/HOLD244 official-identity overlap. Parent HOLD180 has prior E1/adduct exposure; do not call it fully unseen.

Full A and D packages are rebuilt and **not pushed**:

- `EXP/EXP002/kernels/codex_class3_tims_full`
- `EXP/EXP002/kernels/codex_class3_tims_full_gend`

All 18 datasets are pinned to explicit `owner/slug/version` references in both metadata and embedded provenance. The installed official CLI supports this syntax. Versions were resolved through `kaggle datasets status --format 'json(current_version_number)'`; lock: `reports/codex_research_2026-10-17/tims_dataset_lock.json`. The queued smoke used unversioned attachments; its health cannot substitute for full-pair version equality. Full push acceptance of version pins remains to be observed.

After smoke completes, fetch only `^(npx/|npx_summary/)` via official `kernels output ... --page-size 200`. Require healthy channels, ten queries, exact c020 parity, zero violations in every class-3 database route, active mask, correct manifest and 1,641-row purge. Stop scaling if the smoke cannot iterate within the ~30-minute compute budget (queue delay is separate). Check live account quota and active kernels before full pushes; prior Rafi snapshot was 17.57 GPU-hours used, zero reserved.

Then run fresh matched A/D inference; never splice generator candidates into A's old forward scores. Evaluator:

```
.venv/Scripts/python.exe EXP/EXP002/harness/codex_tims_confirm.py --reference BASELINE_FOLDER --panel CONFIG_D_FOLDER
```

Folder arguments are names under `reports/val`. It requires 250 identities, saved/current replay parity, matched queries and source/model budgets, explicit dataset version pins, and applies the original c029 D-vs-A bootstrap gate (10,000 replicates, seed 20261017, lower 95% CI > 0). c029 is a fixed diagnostic ranking policy, not endorsement of the failed c028 production lineage. Any c040 comparison is secondary. Existing cost gates are not waived; D's NPX failures still stand.

## Your request 2: obscure in-pool panel

Implemented `harness/codex_tims_inpool.py` and `patches/build_codex_tims_inpool.py`. Both smoke and full packages compile and preserve the original ranking cells:

- `EXP/EXP002/kernels/codex_tims_inpool_smoke`
- `EXP/EXP002/kernels/codex_tims_inpool_full`

**Built, not pushed.** Same fixed 250 identities/query source. Purges cohort-equivalent reference spectra only; retains unrelated NPX spectra. Explicit metric-level witnesses require all truths in engine 1's unchanged pool; existing nospece2 addition/audit gives engine-2 support. No PubChem purge. Absent engine-1 truth fails the experiment instead of replacing identities. Assertions reject a leftover class-3/dbdrop purge environment. Health includes both engine pools and ranking parity.

These packages currently use unversioned dataset attachments: pin them before a matched comparative run. This is a new diagnostic and has not passed remote smoke. Your request is implemented, but its inference and c038/c040/E1/popularity evaluations remain outstanding. Do not report package tests as validation gains.

Proposed reading is frozen in `reports/codex_research_2026-10-17/tims_inpool_preregister.md`. Your FRIGID-tims job already uses this population: disclose that exposure; do not use its outcomes to select/replace cohort members.
