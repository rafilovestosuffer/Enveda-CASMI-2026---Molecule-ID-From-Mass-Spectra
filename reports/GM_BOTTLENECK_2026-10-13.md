# Final-ranking diagnosis, 13 October 2026

The corrected three-mask **smoke integrity gate passes** (`reports/val/npx_panel_integrity.json`).
All masks use the same 10 molecules. Local replay matches notebook final lists for c009/c015/c020/c021;
channels are healthy and database-removal pool violations are zero. This establishes implementation correctness,
not generalization or an improvement. All four variants tie within each mask.

| Mask | Strongest relevant input | Input top-1 | Final top-1 | Final MRR@25 |
| --- | --- | ---: | ---: | ---: |
| Library visible | Base / engine 2 | 10/10 | 10/10 | 1.0000 |
| Spectra hidden | Base | 10/10 | 4/10 | 0.6833 |
| Database removed | PubChem | 10/10 | 2/10 | 0.5129 |

Every truth is already available and survives somewhere in final top 25 in these smokes. The loss is its rank.
PubChem-only improvements cannot improve spectra-hidden/library-visible truths because that tier excludes
structures already in the base pool. In dbdrop the PubChem truth is already first for all ten, so neither E1
weight nor a deeper PubChem list can improve that list's first rank on this sample.

The older caches show related diagnostic losses: spectra-hidden base MRR 0.8131 vs final 0.5727;
dbdrop PubChem MRR 0.3306 vs final 0.1064, with 27 of 127 PubChem-retrieved truths dropped from final top 25.
These caches are unpaired HOLD populations with upstream differences, not organizer NPX. Their values cannot
be pooled with the smoke results or treated as independent novel-structure evidence.

**Do not switch off engine 2 or restore the killed PubChem-lead gate.** Fusion-off already scored 0.374 publicly,
and child-016 scored 0.415. These opposite outcomes illustrate why exposed NPX models and artificial masks
cannot identify a production decision rule on their own. The oracle ranking headroom in the JSON reports uses
labels; it is a ceiling, not a deployable gain. The 10-molecule cohort is a deterministic smoke, not an efficacy sample.

## Decision

Prioritize source-calibrated final ranking with identity-disjoint training/evaluation evidence. Build examples
where pool membership varies naturally, retaining existing spectra and candidates as they would exist for an
unseen query; do not learn a classifier to recognize artificial dbdrop flags. Evaluate candidate recall and
final-list MRR separately. Preserve strong library hits and test on a held-out population before queueing.
Do not fit or select a threshold on these ten molecules. Retain child-020 as the sole queued submission.

**Runtime hold:** dbdrop took 5,527 seconds (92.1 minutes), versus lib 1,578 and nospec 1,408 seconds.
Do not launch full NPX GPU runs under the current ~30-minute iteration contract. Profile and cache the
expensive identity-purge preparation with input/content hashes, or reuse verified stage dumps for CPU ranking
experiments. The difference in runtime suggests extra dbdrop setup is costly, but does not identify its exact
share without stage timing. Do not weaken metric-alias purging to save time.

Implementation: `EXP/EXP002/harness/ranking_bottleneck.py`, with synthetic attribution tests in
`tests/test_ranking_bottleneck.py`. Reports: `reports/val/ranking_bottleneck_gm.json` and
`reports/val/ranking_bottleneck_npx_dbdrop.json`. Eleven focused tests passed (bottleneck + panel gate).
All raw identities, labels, and spectra remain local. No new model, public gain, or medal is claimed.
