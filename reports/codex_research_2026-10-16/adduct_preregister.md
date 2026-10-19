# E1 adduct aggregation: frozen CPU study

Recorded before computing the new ranking results, 16 October 2026.

Hypothesis: averaging E1 evidence equally across observed adduct types reduces the influence of repeated spectra from one adduct. The current runner averages over spectra. This is a hypothesis, not an established benefit of the cited literature.

Primary: arithmetic mean of the cached finite per-adduct E1 scores, one vote per adduct; unchanged f.z top-25 candidate list, within-formula rerank, E1 weight 1. Reference: the saved all-spectrum E1 score, same candidate list and rerank. No fitted weights or threshold search.

Secondary diagnostic only: standardize each adduct's evidence within each formula group before equal averaging. This cannot replace a failed primary in this study.

Data: existing `enveda-exp002-fwd-hold` and `enveda-exp002-fwd-hold-h180` cached candidate sets, all 1,200 queries per half including missing truth. Verify disjoint official truth identities and verify the spectrum-count-weighted reconstruction of the saved E1 scores (absolute tolerance 1e-6). Record hashes of all inputs and code. No raw data in stdout/report.

Advance only if reconstruction parity holds, halves have no identity overlap, both primary MRR@25 paired 95% bootstrap confidence intervals have lower bound > 0, and no polarity subgroup with at least 30 queries loses more than 0.005 MRR in either half. Bootstrap unit is official truth identity (aggregate repeated-query deltas within an identity); 5,000 replicates, fixed seed 75. Report query and unique-identity counts separately. No promotion on a pooled positive alone. Neither half is fresh confirmation of the existing E1 model.

A pass is candidate-list evidence only: require actual current final-ranking replay on NPX masks and new engine-2-present panel before building/queueing a child. A failure stops this aggregation proposal; no GPU run, submit, queue edit, frozen split edit, or modification of Claude's scheduled jobs.

Research basis: [Ion identity molecular networking, Nature Communications (2021)](https://www.nature.com/articles/s41467-021-23953-9) documents different fragmentation behavior among adducts; [spectral entropy, Nature Methods (2021)](https://www.nature.com/articles/s41592-021-01331-z) supports the existing entropy score. Neither establishes equal-adduct weighting as superior. No NIST data or weights are used in this experiment.
