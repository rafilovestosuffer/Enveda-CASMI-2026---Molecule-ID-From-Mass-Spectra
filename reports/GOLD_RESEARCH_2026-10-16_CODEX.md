# Gold research and validation repair — 16 October 2026

Gold remains OPEN. This is a concurrent Codex research pass; Claude owns the active GPU/submission work. Codex used the official CLI for read-only status/downloads, added an isolated CPU audit, and did not change the submission queue, production notebooks, checkpoints, or frozen CV.

## Current decision

Retain **c026 (public 0.450)** as the public reference. Complete validation with the **same CC BY database** before selecting further engine-2 ranking changes. Do not scale E1-v3: its completed pilot failed its own preregistered rule. Preserve the current c027 calibration queue; today's two authorized submissions have already been used.

Official CLI snapshot saved under `reports/codex_research_2026-10-16/`:

| Item | Verified result |
| --- | --- |
| c012, ref 57229194 | COMPLETE, 0.443 |
| c025, ref 57248032 | COMPLETE, 0.448; +0.005 versus c012 |
| c026, ref 57248046 | COMPLETE, 0.450; +0.002 versus c025 |
| Team | CUET_AL_Masaar, rank 51 of 3,400 |
| Gold boundary using the project's rank-16 convention | 0.455; public gap 0.005 |
| Team accounts | Official leaderboard lists rafiurrahman01 and rhrhrhrhrh together |

These are rounded public scores, not private evidence or a guarantee of gold. Do not infer a hidden class mixture or individual hidden labels from them. Previous pending-status entries in HANDOFF are superseded for these two submissions.

## E1-v3 result: stop this recipe

Official CLI reports `rhrhrhrhrh/enveda-exp002-e1v3-contr-pilot` COMPLETE. Downloaded `eval.json`, `train_log.json`, and the kernel log are in `reports/codex_research_2026-10-16/pilot/`.

- 23,250 training rows, 2,182 optimization steps, 428 evaluated query/adduct cases.
- Overall MRR 0.9281 -> 0.9287: delta **+0.0006**, paired CI **[-0.0067, +0.0084]**.
- [M+H]+ delta **-0.0056**, below the allowed -0.005 guard.
- `pilot_rule_pass=false`; final log reports complete evaluation with zero predictor failures.

Do not change `PILOT=False` or launch a full run under the existing rule. Formate's positive subgroup result is exploratory and does not rescue the failed primary criterion. Evaluation selects a structure within each adduct; do not assume all 428 cases are globally distinct molecules. Future pilots should cluster uncertainty by official metric identity and test actual inference candidates. Positive-mode baseline MRR was already 0.988 on this constructed decoy task, which is a poor proxy for the much harder final ranking problem. This is a limitation of transfer, not proof the reported pilot score is wrong.

## CPU improvement delivered

`EXP/EXP002/harness/engine2_support_audit.py` adds:

1. CC BY database coverage under the **pinned RDKit 2026.03.3 official identity**, with a composition prefilter, finite-mass filtering, stored-key comparison, source/adduct aggregates, and contract hashes. Membership is potential support, not measured candidate recall.
2. Exact child-026 pure overlay functions extracted from its checked-in source, including placeholder handling and metric-alias behavior. Counts rescues, displacement losses, rank-25 losses, unchanged top-1, and truth-present/absent strata.
3. Optional **actual c025 ranking-cell replay**, followed by the actual c026 overlay. This first requires exact reproduction of the saved c020 production lists. It can consume the future CC BY NPX dump without substituting the earlier frontier-study hedge implementation.
4. Identity-clustered paired intervals within each panel. Repeated masks are not counted as independent molecules; there is no pooled hidden-mixture estimate. Missing prediction groups fail rather than silently improving the denominator.

Outputs contain aggregates and hashes only. No training, submission, candidate injection, or model selection is authorized by this diagnostic. Old-database dumps remain old-database diagnostics even when current ranking cells are replayed.

Measured actual c025/c026 ranking replay, conditional on **old-database** cached scores:

| Panel | Queries | c025 ranking | + actual c026 overlay | Delta | Wins / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| NPX lib full | 250 | 0.962368 | 0.962368 | 0 | 0 / 0 |
| NPX dbdrop full | 250 | 0.423558 | 0.406663 | -0.016895 | 0 / 37 |
| NPX nospec smoke | 10 | 0.683333 | 0.683333 | 0 | 0 / 0 |

Dbdrop paired 95% CI is [-0.022924, -0.011533]. **All three saved c020 replay parity checks pass.** These are 510 query instances but only **250 unique official identities**, not 510 independent molecules. The smoke is implementation evidence only. The full lib/dbdrop outputs still have 3/4 short lists respectively; no full-panel integrity PASS is claimed.

**Correction to the old blind-spot description:** full lib has 249 truths anywhere in the engine-2 list, 217 correct engine-2 heads, and **three** correct engine-2 heads where the final head is wrong. All three truths already occupy final rank 2. Thus the precise missing support is **zero rank-2 rescue opportunities**, not zero correct-engine-2/wrong-final-head cases. Full dbdrop and the nospec smoke have no truths anywhere in their engine-2 lists. A positive engine-2 public calibration and a negative old-database conditional replay are therefore not interchangeable estimates.

The CC BY database contains **240/250 NPX official metric identities (96%)**, versus **239/250** under stored keys. All 98,433 database rows have finite mass and were checked; 654 required canonicalization in the shrinking unresolved-identity search. Runtime: **158.36 seconds**. First verified witnesses came from ChEBI for 239 identities and LIPID MAPS for one. Adduct coverage includes 202/210 [M+H]+ identities, 115/122 [M-H]-, and 39/40 formate; these adduct groups overlap and must not be summed.

This is a concrete reason to prioritize the prepared **CC BY nospec** run: the database supplies potential engine-2 truths for most of NPX. It does **not** yet establish retained membership after the COCONUT merge, mass-window recall, engine-2 top-1 quality, independent generalization, or final MRR. Keep those downstream audits.

The first exhaustive alias scan was stopped and replaced with an exact membership scan: verify likely witnesses first, then canonicalize only candidates matching still-unresolved heavy-atom compositions. One witness suffices to establish membership; per-source witness counts do not claim every source overlap. Full membership output: `reports/codex_research_2026-10-16/engine2_support.json`; current-ranking replay output: `current_ranking_full.json` in the same directory.

Final focused verification: **37 passed, 1 skipped**. The skip is the existing optional eng2bio built-kernel test because that package is absent. New tests cover tautomer aliases, false stored-key matches, multiple unresolved isomers sharing a composition, missing groups, zero-positive groups, rank-25 loss, already-rank-2 neutrality, and repeated identity clusters.

Frozen hashes verified unchanged:

- FROZEN: `afaf8f63a836931567de2a72c1b7839d168438a38374535de1e97255c5e356f0`
- cv_v1.json: `100a54eecdf834fba19210b947032b148b997a4768c8d66ef13592ed6d642950`

## Research decision

| Primary source checked live | Finding and action |
| --- | --- |
| [GLACIER v2, 5 October](https://arxiv.org/html/2606.29161v2) and its [official code](https://github.com/coleygroup/ms-pred) | Contrastive retrieval training is mechanistically relevant, but gains vary by dataset; published gains do not override our failed pilot. Keep the existing permitted checkpoint; no NIST-trained weights. |
| [MassSpecGym evaluation audit](https://github.com/coleygroup/Audit_ML_MS_analysis) | Overlap, candidate conditioning, and denominator choice can reverse conclusions. Evaluate the submitted final list and preserve zero-positive candidate groups. Different masks of one identity are correlated. |
| [MSAlign v2, 25 September](https://arxiv.org/html/2605.19752v2) and [official repository](https://github.com/KrzakalaPaul/MSAlign-NeurIPS2026) | A distinct future signal: small alignment networks over frozen DreaMS and MolDeBERTa representations, with candidate-based contrastive training. Code is MIT; inference requires CUDA, Python 3.11, and gated MolDeBERTa access. Checkpoint/encoder licenses and training overlap remain unaudited here. Research candidate only; no model download, terms acceptance, or claimed CASMI gain. |
| [SpecBridge current arXiv record](https://arxiv.org/abs/2601.17204) | Withdrawn, with an author note about preprocessing/evaluation problems. Do not use the earlier headline gain to justify integration. |

Priority is evaluation repair on the current database, not another fusion-weight sweep. Once that is reliable, the solid path is source-aware final ranking using complete inference candidate groups and untouched identity groups. The next distinct research path may use frozen-encoder alignment; it is not a replacement for verifying upstream provenance and candidate support first.

## Next execution, coordinated with Claude

1. On the next available free-GPU window, first check that Claude has not already launched it. Use the prepared **full NPX nospec CC BY** package. Preserve the ordinary three-mask contract; a CC BY or eng2bio diagnostic is explicitly named as such.
2. Require healthy channels, full query coverage, correct purge counts, runtime evidence, and saved-production replay parity. Report short lists honestly. Do not repeat the old full-panel PASS claim while its short-list guard is unmet.
3. Run the new CPU current-ranking replay on that dump. Report engine-2 membership, retrieved truth, head-rescue opportunities, and c026-minus-c025 MRR separately. BIO membership alone cannot demonstrate engine-2 ranker quality. If the intervention still has zero favorable support, the panel cannot adjudicate that intervention.
4. Keep c026 as the reference for future ablations. c027 remains a known-public-variant calibration, already managed by Claude's queue. Do not silently stack a post-hoc E1-gap change on it. No third submission today.
5. For a new model, keep the earlier independent final-MRR acceptance rule: gain >=0.010, paired identity-bootstrap lower CI >0, no full-NPX mask mean loss worse than 0.003, exact replay and deployment checks. NPX is exposed diagnostic data, not ranker training data. Do not revive fusion-off or the killed c016 gate.

Reproduce the database/support audit:

```powershell
.venv/Scripts/python.exe EXP/EXP002/harness/engine2_support_audit.py --database tmp/codex_engine2_coverage/bio_structures.parquet --panel reports/val/enveda-exp002-npx-lib-full --panel reports/val/enveda-exp002-npx-dbdrop-full --panel reports/val/enveda-exp002-npx-nospec --out reports/codex_research_2026-10-16/engine2_support.json
```

For a downloaded CC BY dump, replace the panel path with its actual directory:

```powershell
.venv/Scripts/python.exe EXP/EXP002/harness/engine2_support_audit.py --replay-current --panel PATH_TO_CC_BY_NPX_OUTPUT --out reports/codex_research_2026-10-16/current_ccby_ranking.json
```

Verification command:

```powershell
.venv/Scripts/python.exe -m pytest -o addopts='' -q tests/test_engine2_support_audit.py tests/test_npx_eng2bio.py tests/test_production_replay.py tests/test_metric.py
```
