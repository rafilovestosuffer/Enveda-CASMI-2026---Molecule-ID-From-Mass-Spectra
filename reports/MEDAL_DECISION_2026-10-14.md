# Medal decision — 14 October 2026

**Decision: preserve child-009 as the submission reference; prioritize final isomer ranking with independent validation. No new submission qualifies today.** Child-020 has completed at **0.439**, exactly the displayed scores of child-009 and child-015. Child-022 stays on hold: do not automatically submit it after the GPU reset based on its PubChem-list gain. This is a research and execution decision, not a medal claim. The private-result goal remains OPEN.

## Current position, verified with the official CLI

Snapshot: 14 October, 16:32 UTC / 22:32 Dhaka. Entered=True. The downloaded board contains **3,294 teams**; our rank is **647**, score **0.439**. The public rank-16 gold line is **0.454**, the top-5% line **0.441**, and the top-10% line **0.441**. There are 300 teams at 0.440. The rank-boundary calculation follows [Kaggle's progression rules](https://www.kaggle.com/progression/competitions); ties and the eventual private board determine medals. Public gaps are 0.015 to gold and 0.002 to silver, not reliable forecasts of the private gaps.

Official submission 57170996 (child-020) is COMPLETE at 0.439. One submit was made on 14 October UTC before this audit; this audit made none. The live submit queue is empty. Saved evidence: `reports/medal_audit_2026-10-14/{submissions.csv,leaderboard_summary.json}` and the original CLI leaderboard ZIP.

## What was missing

### 1. We have been optimizing a middle-stage metric

HOLD-180 forward scoring and PubChem ordering gains are useful model evidence, but the submitted output is produced by additional merging, fusion, metric deduplication and consensus stages. The public ties of c009, c015 and c020 reinforce the existing final-list replay findings: an improvement in the isolated PubChem list is not sufficient evidence for another submission.

A new read-only observer traces the **actual child-020 notebook ranking cells**. Its final predictions exactly match the saved Kaggle production lists for full NPX lib, full NPX dbdrop, and the nospec smoke. No model, ranking coefficient or submitted notebook was changed.

| Stage | Full NPX lib MRR | Full NPX dbdrop MRR | Dbdrop top-1 |
| --- | ---: | ---: | ---: |
| Merge, before engine fusion | 0.95650 | 0.58324 | 46.0% |
| Legacy fusion and forward rerank | 0.96238 | 0.48451 | 30.0% |
| Metric-safe tail fill | 0.96238 | 0.48469 | 30.0% |
| Metric-identity fusion overlay | 0.96238 | 0.42436 | 19.6% |
| Consensus, final output | **0.96237** | **0.42352** | **19.6%** |

The metric overlay loses 26 correct dbdrop heads and gains none on this panel. This is **stage attribution, not evidence to revert metric deduplication**. Inspection confirms the overlay recomputes from `PREFUSION_LISTS`; it does not accidentally apply engine-2 votes twice to an already-fused list. One vote per metric identity is intentional. The panel rewards documented compounds and has exposed models, whereas switching all fusion off already lost 0.059 publicly. Keep fusion and the killed c016 gate unchanged while testing a better final ranker independently.

### 2. The dominant observed error is same-formula discrimination

| Final error bucket | Full lib, 250 | Full dbdrop, 250 |
| --- | ---: | ---: |
| Correct first choice | 236 | 49 |
| Truth in final 25; wrong head has same formula | 14 | **178** |
| Truth in final 25; wrong head has another formula | 0 | 7 |
| Truth available in exported candidate union but lost from final 25 | 0 | 9 |
| Truth absent from that union | 0 | 7 |

Thus **178/185 (96.2%)** of dbdrop errors with the truth already in the final list are same-formula mistakes. This supports isomer ranking as the next research priority. It does not estimate their prevalence on hidden data. The exported union has 97.2% recall on this diagnostic, an oracle ceiling rather than attainable accuracy.

**Correction to earlier summaries:** dbdrop is not a PubChem-only route. The verified notebook summary reports 89 truths recovered by engine-1's generated candidates, 242 present in PubChem, and zero in the purged engine-1 pool/engine-2/DreaMS. Generated candidates are allowed; this is not a purge violation. Source-aware ranking must distinguish generated candidates from pool retrieval.

### 3. Score coverage is incomplete, but coverage alone will not solve this panel

E1 covers 5,494/6,208 final candidate positions in dbdrop (88.5%). It scores both the wrong head and the surviving truth on **172/185** ranking errors. All 14 lib isomer errors already have both E1 scores. Filling missing scores is necessary for an honest candidate comparison, but most observed errors already have forward evidence and require better discrimination/calibration.

Full lib has three short lists, dbdrop four. None has unused unique candidates in the audited union. All three short lib lists contain the truth; only one of the four dbdrop lists does. Padding them with duplicates cannot improve MRR. The existing panel gate still rejects short lists; do not silently label the full panel PASS or loosen that gate as part of a model experiment.

### 4. Our validation is still insufficient for a medal-ready decision

- Full organizer-NPX nospec is absent; only a ten-molecule smoke exists. Smoke equality proves implementation behavior, not efficacy.
- Eight channels are marked exposed in the NPX manifest. The fold-safe FPNet alone does not make the complete pipeline identity-disjoint.
- HOLD-180 tests instrument-matched unseen forward-model structures, but has no overlap with the catalogue-NP subset in the existing audit. It cannot stand in for unseen natural products.
- Earlier fold0_np caches differ from production upstream and are not paired organizer NPX. Keep them as explicitly named diagnostics.
- The old ranker-row capture keeps the top 200 **plus every truth row**. That is unsuitable for measuring realistic candidate recall. The new exporter selects a fixed union without labels, attaches labels afterward, and keeps zero-positive groups in the denominator.
- A low-level `submit_gate.py` PASS checks only part of the release contract; its current implementation does not establish NPX gain, checkpoint independence, candidate correctness or a full hidden-run runtime. Do not treat the printed PASS as sufficient authorization by itself.

The visible test is a placeholder and must not determine hidden class proportions. Neither the old class mean nor a few rounded public score differences identify a reliable hidden class mixture.

## Research conclusions

| Approach | Verified primary evidence | Decision for this project |
| --- | --- | --- |
| Evaluate retrieval and the submitted ranking separately | [MassSpecGym](https://github.com/pluskal-lab/MassSpecGym) defines retrieval, generation and simulation tasks. The [Coley evaluation reanalysis](https://github.com/coleygroup/Audit_ML_MS_analysis/blob/main/DETAILED_RESULTS.md) illustrates how overlap, candidate conditioning and metric choice change conclusions. | Count all query molecules, preserve misses, group metric identities across masks, and select on final MRR. A scaffold label alone is not proof of independence. |
| Retrieval-aligned forward-model training | [GLACIER](https://arxiv.org/html/2606.29161v1) evaluates contrastive fine-tuning and observes different gains across random/scaffold settings. [The official implementation](https://github.com/coleygroup/ms-pred) separates public MassSpecGym weights from licensed NIST weights. | A bounded hard-negative retrieval pilot is more relevant than more intensity-loss epochs. Our E1 code currently fine-tunes intensity loss only. No published gain is transferred numerically to CASMI, and NIST weights remain excluded. |
| Formula inference | [MIST-CF](https://github.com/samgoldman97/mist-cf) supplies a public NPLIB1/CANOPUS model, scores candidate formula agreement, and supports positive-mode adducts. | Lower priority here: a formula score cannot distinguish the 178 same-formula errors. If pursued, use a soft feature and measure formula recall; audit exposure and license first. It does not solve negative-mode coverage. |
| Entropy matching / fragment explanation | [Spectral entropy](https://www.nature.com/articles/s41592-021-01331-z) is an established similarity method. Local `eng/pv.py` and `frag_rescore.py` already implement entropy and fragment-explanation features. | These are already present, so merely adding their names to an ensemble is not a new mechanism. |
| New generative models | [MS-BART](https://github.com/OpenDFM/MS-BART), [FOAM](https://github.com/coleygroup/foam), and [MARLIN](https://arxiv.org/abs/2607.04774) provide different generation approaches; FOAM uses formula-matched seeds, while MARLIN explicitly avoids a ground-truth formula. | Defer broad integration. Candidate absence is seven of 250 in this audited union, while ranking errors are much more numerous. A future generation probe must establish incremental recall, legal weights, offline runtime and retained final-list gains. No external service receives competition spectra. |

## Final execution order

1. **Reference and submission decision now.** Retain c009 at 0.439; retain c020 as a neutral comparator. Keep c021, c022, the knob ladder and killed-gate descendants off the live queue. c022 needs its own final-list evidence and a meaningful deep-path validation; an all-library-hit placeholder cannot prove depth-100 efficacy. Its previous automatic post-reset submit instruction is superseded by this decision.

2. **Finish evaluation before spending another score.** After the recorded primary-account reset (17 October, 00:00 UTC / 06:00 Dhaka; reconfirm availability), check for an existing nospec run and complete the prepared full NPX nospec package. Profile/cache preparation first if it prevents the roughly 30-minute useful iteration loop. Reuse the resulting dumps for CPU work. No duplicate GPU jobs; notebook execution must remain within nine hours.

3. **Solid path: train one final candidate ranker on trustworthy complete groups.** Candidates must include pool, generated, engine-2 and PubChem sources; retain natural reference spectra when available. Export the actual scores, finite/missing flags, source ranks and agreement evidence seen at inference. Fit on a development population and reserve untouched source/structure groups. All masks of the same metric identity belong to one fold. Verify upstream training exclusions for every model whose output is used; do not call the current exposed exports training-ready. Do not revive c016 with a different threshold, add truth candidates, or teach a classifier to recognize shortened synthetic masks.

4. **Explosive path: retrieval-aligned E1 pilot.** Once clean groups exist, freeze a real mass-window/same-formula hard-negative recipe before running. Optimize candidate discrimination with a spectrum-reconstruction term to retain forward behavior; aggregate evaluation by molecule, not spectrum count. Start with a <=30-minute Kaggle-free-GPU pilot and inspect the library-supported losses as well as absent-pool wins. Stop if runtime or final-ranking evidence fails. This is a new experiment, not a claimed improvement or a license for a broad weight sweep.

5. **Predeclare acceptance on the new untouched evaluation.** Require final MRR gain >=0.010 and a paired molecule-bootstrap 95% lower bound above zero on the independent intended population; no NPX mask mean loss worse than 0.003, with all three full masks available. These are operating thresholds, not estimated medal guarantees. Report each source/adduct/mask and candidate recall separately. An aggregate cannot conceal a damaged library class. After selection, do not retune on the reserved population; get new evidence if the hypothesis changes.

6. **Release only a qualifying structural improvement.** Require pinned metric/version, candidate/ID validity, complete relevant scoring coverage, no soft failures, replay parity, internet-off packaging, current version ownership, actual runtime and the existing submit gate. Max two gated submissions/day remains a cap, not a target. Final model selection should retain a validated reference and a genuinely complementary qualified challenger; it remains premature to lock two December finals today.

## Work completed and verification

- Added `EXP/EXP002/harness/final_ranking_audit.py`, plus optional read-only stage observations in `production_replay.py`.
- Exported 41,934 candidate rows across 510 panel groups to `tmp/final_ranker_diagnostics_2026-10-14/`, with local-only labels, feature allowlists, hashes and `training_authorized=false`. These are not 510 independent molecules: the panels reuse identities.
- Aggregate results: `reports/medal_audit_2026-10-14/final_ranking_audit.json`. Final rerun: lib/dbdrop analysis took 110/88 seconds after loading; nospec smoke 3 seconds. Cached CPU ranking is viable. The original notebook summaries separately measure key-map construction at 1,786 seconds (lib) and 1,585 seconds (dbdrop), almost all of their finalization stages; cache this work before another full GPU validation. This is a measured stage cost, not a complete runtime profile.

| Acceptance check | Result |
| --- | --- |
| Focused synthetic contracts, replay/E1 regressions, panel gate, metric | **31 passed** in the final run |
| Final predictions unchanged | Exact saved-production equality on both full panels and nospec smoke |
| Selection independent of labels; aliases deduplicated; zero-positive groups retained; zero distinguished from missing | Covered by synthetic tests |
| Frozen CV | SHA256 unchanged for FROZEN and cv_v1.json |
| Complete full NPX panel | NOT VERIFIED: full nospec missing; existing short-list guard remains unmet |
| New deployable gain / new medal-ready child | NOT DEMONSTRATED; no submission or GPU training launched |

Reproduce locally (no network or submission):

```powershell
.venv/Scripts/python.exe -m pytest -o addopts='' -q tests/test_final_ranking_audit.py tests/test_production_replay.py tests/test_npx_panel_gate.py tests/test_metric.py
.venv/Scripts/python.exe EXP/EXP002/harness/final_ranking_audit.py --dir reports/val/enveda-exp002-npx-lib-full --dir reports/val/enveda-exp002-npx-dbdrop-full --dir reports/val/enveda-exp002-npx-nospec --out reports/medal_audit_2026-10-14/final_ranking_audit.json --export tmp/final_ranker_diagnostics_2026-10-14
```

The next model-changing work is **complete, source-aware final ranking with independently held-out evidence**. The missing work is genuine out-of-sample validation and a successful measured improvement, not another public-score knob ladder.
