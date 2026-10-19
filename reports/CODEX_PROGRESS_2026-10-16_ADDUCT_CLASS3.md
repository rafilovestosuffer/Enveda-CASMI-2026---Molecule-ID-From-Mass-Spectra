# Independent improvement cycle, 16 October 2026

The verified public best remains c026 at **0.450**. Claude's 07:13 UTC official-CLI snapshot puts the public gold boundary at **0.455**. This is calibration, not a private-medal prediction. Claude's subsequent class-3 work and scheduled c028/c029/c030 and E1-big runs are incorporated below. Goal remains open.

## Completed: expA78_codex_adduct

Tested one untried CPU-only proposal: give each observed adduct one vote in E1 aggregation instead of weighting by spectrum count. One fixed primary and one explicitly secondary normalization diagnostic; no weight search. The motivation is that adduct types fragment differently ([IIMN, 2021](https://www.nature.com/articles/s41467-021-23953-9)), not that equal weighting is known to work.

Protocol was written before the new ranking results in [adduct_preregister.md](codex_research_2026-10-16/adduct_preregister.md). Results, code/input hashes and subgroup diagnostics are in [adduct_study.json](codex_research_2026-10-16/adduct_study.json).

| Cached validation half | Saved E1 MRR@25 | Equal-adduct MRR@25 | Paired delta, 95% CI | Wins / losses |
|---|---:|---:|---|---:|
| HOLD half 1 | 0.542917 | 0.541952 | -0.000964 [-0.002739, +0.000666] | 8 / 10 |
| HOLD half 2 | 0.530463 | 0.529873 | -0.000590 [-0.001898, +0.000737] | 4 / 12 |

**Reject equal-adduct weighting.** Neither half passes the advance criterion. The secondary per-formula standardized variant also loses on both halves (-0.001420 / -0.000351), and cannot rescue the failed primary. No production or queued kernel was changed.

Integrity checks passed: 1,200 unique official truth identities in each half, zero overlap between halves; 74,898 finite candidate-score comparisons reconstruct the saved all-spectrum E1 scores with maximum error 2.22e-16 and zero coverage mismatches. Evaluation retains all queries, including absent truth. Six synthetic tests cover weighting, missing data, formula isolation, degenerate evidence, parity failure and identity-level resampling. These are cached candidate-list results, not final-pipeline measurements or fresh confirmation of the E1 model.

## Reviewed: generated-candidate protection

Claude's expA76 offers a more consequential route than this rejected aggregation change. The current c029 rank-2 insertion gains +0.023873 on the simulated class-3 panel with a smaller measured library cost than c030's rank-1 lock. c030 gains +0.093873 there but loses -0.013140 on fold0 library cases. These results remain conditional on the synthetic masking design.

A deliberately simple sensitivity check uses only class-3 simulation and the worse library population, with every non-class-3 molecule assigned to that library population. The expected delta is `p * class3_delta + (1-p) * library_delta`. This is an assumed two-population mixture, not an estimate of the hidden composition:

| Rule | Class-3 share needed to offset library loss, point estimates | Stress using both lower marginal CI endpoints |
|---|---:|---:|
| c029 rank-2 insertion | 2.82% | 12.41% |
| c030 rank-1 lock | 12.28% | 26.67% |

The endpoint stress column is **not a joint confidence bound**. Known-structure/no-spectrum cases and population shift are omitted, so these percentages cannot authorize a submit or infer hidden class shares. They show why rank-2 protection is the stronger default candidate, while the rank-1 lock is a riskier alternative. Source aggregates: `reports/val/gen_study.json`; computed sensitivity: `codex_research_2026-10-16/generated_route_sensitivity.json`.

The most important remaining uncertainty is an independent class-3 evaluation. Current `class3_study.py` deletes truth-equivalent PubChem entries after caching; when the original head disappears, it cannot reconstruct the new head's S-based promotion feature and disables that clause. It also reuses the same 250 NPX identities. These limitations are explicitly documented in Claude's study. A second population with the mask applied before inference is needed before calling the class-3 gain replicated. The forthcoming nospece2 panel tests the cost side, not independent class-3 benefit.

## Concrete next decisions

1. Preserve the saved spectrum-weighted E1 aggregation. Do not spend GPU or a submission on expA78.
2. Let the already armed c028/nospece2 and E1-big chains complete. Require their existing gates; inspect completion and channel coverage, not just scheduler launch.
3. After nospece2 exists, run exact final-ranking replay and the existing engine-2 support audit. Separate the naturally covered BIO identities from deliberately added pool identities in the scientific interpretation.
4. Prioritize independent class-3 replication for c029. Keep c030's observed library harm visible; public improvement alone does not validate its private-medal value.

## Independent class-3 implementation

Added isolated `harness/class3_validation.py`, `patches/build_class3_kernel.py` and `harness/class3_confirm.py`. The mask removes PubChem truth equivalents before fingerprinting, shortlist selection and normalization; original row offsets stay intact for aligned popularity features. All database candidate routes are checked against every held-out identity, including a later leaked alias after an allowed generated alias. A failed or smoke panel cannot become confirming evidence. Ranking cells remain identical to the parent, with saved/local replay parity required for downstream analysis. See [class3_preregister.md](codex_research_2026-10-16/class3_preregister.md).

Local real-data preparation completed: **244 identities, 1,015 selected query spectra, 8,244 purged training rows, zero equivalent rows remaining**, zero official-identity overlap with organizer NPX. The successful preparation ran from 12:55:22 to the log's final write at 13:19:56 UTC on 16 October (24m34s, within the local iteration bound). Source: `codex_research_2026-10-16/class3_build.log` and `reports/val/codex_class3_contract/audit.json`.

At 17 October 00:25 Dhaka, both baseline packages (`codex_class3_hold_smoke`, `codex_class3_hold_full`) were rebuilt with current code and validated contract reuse. **Built, not pushed or inferred.** Twenty-two focused tests pass, including actual notebook transformation for A/B/F/G, the plain and popularity PubChem branches, query selection, complete-cohort smoke purging, malformed/aliased candidates, persisted health decisions, and rejection of mismatched query/identity/model/code/budget provenance in a paired comparison. Ranking cells remain unchanged. `--gencfg X` supports one independently NPX-selected config in a distinct package; a new pre-registered paired evaluator compares its full inference dump to baseline A on c029. It does not approximate missing forward scores by splicing new candidates into an old cache.

The official CLI refresh still confirms c026 **0.450**, c025 **0.448**. Claude's two D cost-side jobs and three F/G jobs are RUNNING. B remains the provisional NPX selection (110 generated truths and 67 generated base heads, versus A's 89 and 55); this is candidate-stage evidence, not a final-score gain. No HOLD-244 candidate configuration has been selected or run. Next execution must wait for free authorized GPU capacity after the already armed jobs, and preserve identical dataset versions between the paired runs.

The fixed HOLD-244 cohort is mostly from other instruments: only five stored-key source spectra are marked timsTOF before selection, and four remain in the 1,015 selected spectra. It is an independent population for the class-3 route, with instrument shift. As a stronger subsequent check, the existing HOLD180 second-half metadata contains **1,200/1,200 timsTOF molecules**, all 1,200 stored identities in the withheld HOLD fold, 1,200 distinct official identities, and zero official-identity overlap with both organizer NPX and HOLD-244. This is a metadata audit, not an inference result or newly selected validation sample. Evidence: `codex_research_2026-10-16/timstof_next_cohort_audit.json`.

No GPU jobs, submits, queue entries, credentials, frozen splits, or Claude-owned implementation files were altered in this cycle. The frozen split hashes remain unchanged.
