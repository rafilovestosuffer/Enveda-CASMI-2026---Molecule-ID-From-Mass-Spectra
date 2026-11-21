# Override decisions for MS/MS structure annotation: calibrated confidence, evidence fusion, selective re-ranking, and small-leaderboard statistics

Notes compiled 21 Nov 2026. Every sourced fact has an inline link. Numbers I calculated myself (exact binomial or hypergeometric arithmetic, or MRR payoff algebra) appear only under "Inferences" and are labelled **[derived]**. Source text is paraphrased. Where a fact came through an automated page summarizer rather than my own grep of the full text, it is marked **(summarizer extraction)**.

## Q1. How do COSMIC, CSI:FingerID E-values, small-molecule target-decoy FDR (passatutto, decoy libraries), MS2Query and similar methods estimate whether a top hit is correct?

### Takeaway
The main published confidence methods do not re-rank. They only judge the existing top hit:
- **COSMIC** uses a linear SVM with sign constraints. Its inputs are a calibrated score, the score gap between hit and runner-up, and the number of candidates; the output is Platt-scaled.
- **MS2Query** uses a random forest that predicts the Tanimoto similarity between the hit and the true structure.
- **Spectral-library FDR** uses decoy libraries or two-component mixture models.

All of them report the same failure: wrong hits that are near-isomers of the truth break the "incorrect hits are random" assumption. As a result, probability and FDR estimates are least reliable at the very top of the list. The COSMIC authors explicitly say their confidence value must be used as a score, not as a probability.

### Cited Findings
**COSMIC (Hoffmann et al., Nature Biotechnology 2022, 40:411-421; open access at PMC8926923)**

What it does:
- COSMIC scores only the CSI:FingerID top hit. It neither re-ranks candidates nor discards annotations, and the authors contrast this with Percolator, which re-ranks. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)
- The confidence score has two parts: E-value calibration of the CSI:FingerID score, and a linear SVM with enforced directionality of features. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Calibration:
- Decoy structures are hard to generate for small molecules, so PubChem candidates serve as proxy decoys. The hit's P value and E value come from a kernel density estimate over the PubChem candidate log-scores (normal kernels, Silverman's rule bandwidth), with the score distribution modelled as a mixture of log-normals. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)
- The calibrated E value separated correct from incorrect hits only slightly better than the raw CSI:FingerID score. The authors' explanation is that incorrect hits in the target database are often not random (their Fig. 4 shows near-identical structures). — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Features:
- Inputs include the calibrated score, score differences to other candidates, total peak intensity explained by the fragmentation tree, and the cardinality of the predicted fingerprint (full list in their Supplementary Table 1).
- The most important features were the (calibrated) CSI:FingerID score, the score difference between hit and runner-up, and the number of candidates.
- A fingerprint-quality measure and the fragmentation-tree score got weights close to zero.
- Lists with only one candidate get separate SVMs that leave out the gap features.
- Source for all four points: [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Guarding against overfitting:
- Only linear SVMs were used.
- The sign of each feature's effect was fixed in advance (for example, a higher CSI:FingerID score may raise confidence but never lower it).
- The sign constraint works inside a standard SVM solver by adding, for each constrained feature, one positive-labelled training sample with that feature set to ±β and all other features at zero.
- Source: [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Training and calibration:
- Each feature was standardized across the training data.
- SVM parameter C was chosen from 10^-5 to 10^5 by nested cross-validation, with quadratic hinge loss and L2 regularization in LIBLINEAR.
- Evaluation used ten-fold structure-disjoint cross-validation, with separate SVMs per collision energy (10, 20, 40 eV and merged).
- SVM outputs were turned into posterior probabilities with Platt scaling. The confidence value is read as one minus the posterior error probability and used to estimate the FDR of the top-k hits.
- Source: [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Results on CASMI 2016 positive-mode queries (candidates retrieved by molecular formula):
- With COSMIC, 57 hits were correct at FDR below 10% when searching a biomolecule structure database (123 queries).
- 16 hits were correct at FDR 0% when searching ChemSpider (127 queries).
- On ChemSpider, MetFrag, MAGMa+ and CFM-ID reached zero annotations at FDR 70%, and the raw CSI:FingerID score reached zero at FDR 40%.
- Ordering hits by COSMIC instead of the CSI:FingerID score improved the average rank of correct annotations from 56.5 to 33.9 (biomolecule database).
- Source: [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Limits the authors state:
- FDR estimates on independent data were highly conservative (estimated q values much larger than true ones). Their wording: confidence values "must be treated as a score but not as the probability" that the annotation is correct. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)
- ROC AUC can mislead because it ignores how many correct annotations each method reaches in total. They introduced "hop plots" (number of correct hits at each exact FDR). — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)
- Classifiers trained for searching all of PubChem performed worse than those for the biomolecule database. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

Scale results:
- 315 structures absent from HMDB were annotated and manually validated in human samples.
- Data from 17,400 experiments gave 1,715 high-confidence annotations of structures absent from spectral libraries.
- Of 12 natural bile acids annotated, 9 were confirmed manually and 2 with synthetic standards.
- Source: [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

**Passatutto: FDR for spectral library matching (Scheubert et al., Nature Communications 2017, 8:1494)**

Methods compared:
- **Empirical Bayes:** a two-component mixture of true and false hit scores.
- **Naive decoys:** random fragment ions drawn from the library.
- **Spectrum-based decoys:** each ion added conditional on the ions already added.
- **Fragmentation-tree decoys:** the target's fragmentation tree is re-rooted, losses are kept, and fragment formulas are recomputed.
- The authors list target-decoy competition, separate target-decoy search and mix-max as ways to estimate FDR, and used separate search. Spectra were scored with the MassBank and GNPS modified-cosine scores.
- Source: [Scheubert et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5684233/)

Accuracy of the FDR estimates:
- Naive decoys never gave accurate q-values: at true q around 0.15, estimates were already near 0.
- On the unfiltered library, empirical Bayes estimated well and spectrum-based decoys did not.
- On the noise-filtered library, all decoy methods except naive gave accurate q-values and performed about equally. Decoy methods need noise-filtered target spectra.
- Variation across 10 random decoy libraries was negligible.
- Source: [Scheubert et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5684233/)

Key limitation:
- Every method overstated significance (estimated q smaller than true q), with estimates near zero for true q below 0.05.
- The cause: for queries absent from the library, a structurally similar isomer with a similar spectrum is often present. Wrong target hits therefore crowd the top of the list more than decoys do.
- Source: [Scheubert et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5684233/)

GNPS deployment (fragmentation-tree decoys, 70 public datasets):
- At 1% FDR, the number of annotations changed by +139% on average (range −92% to +5705%) versus the default cut-off (cosine 0.7 with at least 6 matched ions).
- The default settings over-annotated 13% of projects, under-annotated 82%, and left 5% unchanged.
- Source: [Scheubert et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5684233/)

**MS2Query (de Jonge et al., Nature Communications 2023, 14:1752)** — (summarizer extraction from the PMC full text)

- MS2Deepscore preselects the top 2,000 library spectra. A random forest then scores each hit from five features:
  - Spec2Vec similarity
  - query precursor m/z
  - precursor m/z difference
  - weighted average MS2Deepscore over 10 chemically similar library molecules
  - average Tanimoto of those 10 molecules
  - Source: [de Jonge et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10060387/)
- The forest is trained to predict the Tanimoto score between the hit's structure and the true structure (scikit-learn: 250 trees, max depth 5, MSE loss). — [de Jonge et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10060387/)
- Analogue test set (20-fold, split by unique 2D structure): at 35% recall, MS2Query hits had average Tanimoto 0.63 versus 0.45 for modified cosine. The recommended threshold 0.633 is simply the value giving 35% recall. — [de Jonge et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10060387/)
- The gain is smaller at high recall. The authors read this as MS2Query's main value being better removal of bad matches. No formal calibration analysis is reported. — [de Jonge et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10060387/)

**New in 2025-2026 (confidence for small-molecule annotation)**
- Chang et al. (Analytical Chemistry 2025, 97(26):13861-13871) offer a framework linking measurement or prediction precision to identification probability in "reference-free" annotation. They describe confidence under an expanded search space as unexplored. This is a probability framework, not an FDR estimator. — [Chang et al. 2025 (DOI)](https://doi.org/10.1021/acs.analchem.5c01067); [PNNL record](https://www.pnnl.gov/publications/assessing-impact-measurement-precision-metabolite-identification-probability)

### Inferences
- **COSMIC as a template for the head arbiter.** COSMIC is the closest published design. Its most important features are the hit-vs-runner-up gap and the candidate count. It uses a low-capacity model with sign constraints, a separate model for lists without a runner-up, structure-disjoint cross-validation, and Platt scaling. The analogous arbiter would be:
  - a sign-constrained logistic regression, or a GBM with monotone constraints, on gap features plus list size;
  - a separate rule for 2-candidate lists;
  - trained and evaluated on structure-disjoint folds.
- **Expect miscalibration where it matters most.** COSMIC and passatutto both trace their failures to near-isomer wrong hits. That is the team's main error type (same-formula isomers with the truth at ranks 2-5). So any arbiter probability will be least trustworthy exactly in the swap region. Following COSMIC's advice, use it as a score and set thresholds empirically on held-out data.
- **A learned gate beats one similarity threshold.** The team's lesson 2 (one library-similarity threshold protected only 64 of 250 lists) matches two published results:
  - passatutto: the default cosine-0.7 / 6-peak rule mis-sized annotations in 95% of 70 projects;
  - MS2Query: a learned multi-feature score adds value mainly by rejecting bad matches.
- **Use the whole candidate list, not just the top two.** COSMIC's E-value places the hit's score against the distribution of all candidates in its list. Unlike within-list z-scoring, this uses the full candidate population (up to 25 here), so it stays informative when the top two are close.

### Gaps
- COSMIC Supplementary Table 1 (the exact features and their weights) was not retrieved.
- SIRIUS documentation on COSMIC "exact" vs "approximate" mode was not checked; the 2022 paper text does not mention these modes.
- MS2Query exact-match precision/recall numbers are in figures; the extraction found no percentages in the text.
- Passatutto's q-value deviations are reported in figures only; no numeric error in the text.
- One search found no new FDR estimator for small-molecule structure annotation from 2025-2026. One may exist; this is not a confirmed absence.

## Q2. Which CASMI editions exist, how did top entries combine evidence (library match, in silico fragmentation, fingerprints, citation/popularity priors), and what did ablations show about which component decided rank 1?

### Takeaway
The CASMI site lists seven editions: 2012, 2013, 2014, 2016, 2017, 2022 and 2026; the 2026 edition is Enveda's Kaggle contest. In CASMI 2016 (mostly well-known anthropogenic compounds):
- Reference-count metadata alone gave more rank-1 hits than an equal-weight fusion of six fragmenters (143 vs 82 of 208).
- Combining fragmenters with retention time and references reached 164.
- MetFrag and Blaženović et al. found the same pattern: database or reference priors lifted top-1 from roughly 6-25% to 69-93%.

Every one of these authors warns that the gain reflects well-known compounds. On natural products (CASMI 2017), the best full-information entry reached 91 rank-1 hits out of 243 challenges.

### Cited Findings
**Editions**
- The navigation of casmi-contest.org lists exactly CASMI 2026, 2022, 2017, 2016, 2014, 2013 and 2012. There is no 2015, no 2018-2021 and no 2023-2025. — [CASMI 2017 results page](http://www.casmi-contest.org/2017/results.shtml); [CASMI 2026 page](http://www.casmi-contest.org/2026/index.shtml)
- CASMI 2017 called itself the fifth round. It was organised by Nikolic, Shahaf, Schymanski and Neumann, with 45 natural-product challenges in Category 1 and up to 243 in Categories 2 and 3. — [CASMI 2017](http://www.casmi-contest.org/2017/index.shtml)
- CASMI 2022 was organised by Oliver Fiehn's team at UC Davis. It provided raw LC-MS/MS data in positive and negative mode for 500 compounds with retention times and accurate m/z values. The compounds were not in public libraries and included both metabolites and exposome chemicals. — [CASMI 2022](http://www.casmi-contest.org/2022/index.shtml)
- From search snippets only (not opened): CASMI 2022 was judged in four categories, including adducts and formulas; structures were scored on the first InChIKey block; it was run for the 2022 Metabolomics Society conference. — [Fiehn lab CASMI 2022 results (snippet only)](https://fiehnlab.ucdavis.edu/casmi/casmi-2022-results)
- CASMI 2026 is organised by Enveda Biosciences on Kaggle with $50,000 in Kaggle awards. — [CASMI 2026](http://www.casmi-contest.org/2026/index.shtml)

**CASMI 2016 (Schymanski et al., J Cheminform 2017, 9:22) — verified against the full text**

Setup and Category 2 (in silico only):
- 208 challenge spectra from 188 substances (127 [M+H]+, 81 [M−H]−), plus 312 training spectra. Candidates came from ChemSpider. — [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)
- Category 2 winner was Team Brouard (CSI:IOKR_A) with 86 wins (41%). Team Dührkop (CSI:FID) had 82 wins (39%) and Team Vaniya (MS-FINDER) 70 (34%). The best methods exceeded 30% rank-1. — [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)
- Extra training data changed results sharply for some challenges. For example, challenge 178 moved from rank 3101 (CSI:IOKR_A) to rank 1 (CSI:IOKR_AR). — [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)

Category 3 (full information):
- Team Kind (MS-FINDER) won with 159 wins (76%); Team Allen (CFM-ID) had 156. Their rank-1 counts were far apart: 146 vs 120. — [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)
- How entries combined evidence:
  - CFM-ID+DB added 10 points for each hit in HMDB, ChEBI, FooDB, DrugBank or a local plant database.
  - The organisers built MetFrag+RT+Refs and MetFrag+CFM+RT+Refs entries using ChemSpider reference counts.
  - The "Combined MS/MS" entry weighted six Category 2 entries equally: CFM_orig, CSI:FID, CSI:IOKR_A, MAGMa+, MetFrag and MS-FINDER.
  - Source: [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)

Metadata ablation (paper's Table 5; rank-1 counts out of 208):

| Entry | Rank-1 | Top-10 | Mean rank |
|---|---|---|---|
| Retention time alone | 1 | n/a | n/a |
| MoNA library alone | 70 | n/a | n/a |
| Lowest ChemSpider ID | 113 | n/a | n/a |
| Reference count alone | 143 | 196 | 3.0 |
| Combined MS/MS (6 fragmenters, equal weight) | 82 | 166 | 13.4 |
| Combined MS/MS + RT + references | 164 | n/a | n/a |
| Combined MS/MS + RT + references + MoNA | 164 | n/a | n/a |

Source: [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)

- The equal-weight Combined MS/MS beat every individual Category 2 entry. — [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)
- The authors' own reading:
  - Most substances ranked first or second on reference count alone, because the set was mostly well-known anthropogenic chemicals with heavily referenced candidates.
  - Metadata is essential for identifying known substances but misleading for judging computational methods.
  - Reference and ChemSpider-ID strategies would work poorly for new substances.
  - Source: [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)

**CASMI 2017 (natural products) — official results table**

"Top" in the official table is the number of challenges where the correct structure was ranked first.

| Category | Entry | Top | Top-3 | Top-10 | Notes |
|---|---|---|---|---|---|
| 2: in silico only (243 challenges) | kai_iso | 77 | 110 | 147 | |
| 2 | kai112 | 38 | | | |
| 2 | yuanyuesimple | 16 | | | |
| 3: full information | tkind1 | 91 | 148 | 193 | evaluated on 238 |
| 3 | tkind2 | 29 | | | |
| 3 | TsugawaYamamoto | 28 | | | |
| 4: candidate ranking (198 challenges) | kai_iso | 66 | | | |
| 4 | kai112 | 55 | | | |
| 4 | IOKRtransferAvgScore | 36 | | | |
| 4 | metfrag | 7 | | | |
| 4 | metfrag_plus | 6 | | | |

Source: [CASMI 2017 results](http://www.casmi-contest.org/2017/results.shtml)

- The Jena group's post says Kai Dührkop (SIRIUS/CSI:FingerID) won Categories 1, 2 and 4 and did not enter Category 3. Category 4 was 66 of 198 (33.3%), described as more than six times the best non-CSI:FingerID result. The "IOKR" entries are variants of CSI:FingerID. Without isotope patterns in the 2017 data, SIRIUS often missed the correct formula. — [Jena blog](https://bio.informatik.uni-jena.de/2017/11/casmi-2017-results-are-out)

**Blaženović et al. 2017 (J Cheminform 9:32): post-contest fusion study on CASMI 2016** — verified against the PDF text

- Tools compared: MetFragCL, CFM-ID, MAGMa+ and MS-FINDER. On the validation set, MetFragCL was the best stand-alone tool with 25% top-1, CFM-ID had 14%, and MAGMa+ and MS-FINDER were below 14%. — [Blaženović et al. 2017](https://doi.org/10.1186/s13321-017-0219-x)
- How the voting/consensus model works:
  - Primary score: how many tools ranked the candidate (0-4).
  - Secondary score: ranks weighted by each tool's top-10 sensitivity on the training data.
  - MetFragCL + CFM-ID improved results by 5% (22% top-1, 49% top-5, 63% top-10). This passage and the 25% validation figure above may come from different data splits; the paper reports them separately.
  - Adding MS-FINDER did not improve MetFrag's top-1.
  - Source: [Blaženović et al. 2017](https://doi.org/10.1186/s13321-017-0219-x)
- "Database boosting" means:
  - extra credit for membership in MS-FINDER's local database (13 sources, 220,213 entries: BMDB, ChEBI, DrugBank, ECMDB, FoodDB, HMDB, KNApSack, PlantCyc, SMPDB, T3DB, UNPD, YMDB, STOFF-IDENT);
  - special weight for STOFF-IDENT, an environmental database;
  - MS/MS library match scores added on top;
  - ties broken by the in silico rank.
  - Source: [Blaženović et al. 2017](https://doi.org/10.1186/s13321-017-0219-x)
- Effect of boosting:
  - Pure in silico tools got 17-25% correct; adding database and MS/MS search gave 87-93%.
  - Headline figures: 93% on training data and 87% on challenge data (MAGMa+, CFM-ID, compound-importance information and MS/MS matching).
  - Library matching alone gave 60% correct hits (125 of 208 challenge spectra had a positive match against MassBank + NIST).
  - After boosting, CFM-ID alone ranked 86% first. The best result, 87%, came from CFM-ID combined with "ID-sorted" consensus (ranking by ChemSpider ID number).
  - 57 combinations were tested.
  - Source: [Blaženović et al. 2017](https://doi.org/10.1186/s13321-017-0219-x)

**MetFrag 2.2 (Ruttkies et al., J Cheminform 2016, 8:3)** — (summarizer extraction from the PMC full text)

- The final score is a weighted sum of terms. Each term is scaled to the maximum value within that candidate list. — [Ruttkies et al. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4732001/)
- Weights were found by randomly sampling weight vectors that sum to 1 and keeping those with the most rank-1 hits. Suggested defaults: fragmentation ≈0.5, retention time ≈0.2, references ≈0.3. — [Ruttkies et al. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4732001/)
- Results on 473 Eawag Orbitrap spectra:

| Database | Fragmentation only | RT only | References only | Frag + refs | All three | Optimised weights |
|---|---|---|---|---|---|---|
| PubChem | 30 | 10 | 311 | 322 | 325 (69%) | 336 (71%); 343 (73%) with CFM-ID added |
| ChemSpider | 105 | n/a | 376 | n/a | 411 (87%) | 420 (89%) |

Source: [Ruttkies et al. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4732001/)

- The authors warn that reference information can bias results toward known compounds. — [Ruttkies et al. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4732001/)

### Inferences
- **The popularity prior, not fragmentation, decided rank 1 on famous compounds.**
  - CASMI 2016: references alone 143 vs fused fragmenters 82.
  - MetFrag on PubChem: 311 vs 30.
  - Blaženović: 17-25% rising to 87-93%.
  - Every set of authors ties this to well-known compounds. The team's lesson 3 (gains on fame-biased panels lost on the public board) fits this pattern.
- **Natural products behave differently.** On CASMI 2017 the best full-information entry had 91 rank-1 hits (out of 243 challenges, 238 evaluated). The 2016 metadata combination had 164 of 208. These are different datasets and methods, not an ablation, but they are consistent with priors helping much less on natural products.
- **Consensus as the primary key matches "keep the leader".** Blaženović's voting sorts first by how many tools agree and uses the in silico rank only to break ties. This is a conservative fusion, structurally close to "keep the leader unless the challenger clearly wins". CSI:FingerID variants won the in-silico-only categories in both 2016 and 2017. The 2016 full-information category went to MS-FINDER with metadata.
- **Per-list max scaling plus top-1-tuned weights.** MetFrag scales each term to the list maximum and tunes weights for rank-1 count on one dataset, which is the same family as the team's fused stack. The cross-query consequence is covered in Q4 (COSMIC's remark on MetFrag).

### Gaps
- **CASMI 2022 results:** per-team numbers are on fiehnlab.ucdavis.edu, which blocks automated access (Cloudflare; not bypassed). The Wayback Machine was unreachable from this tool, and no results paper turned up.
- **CASMI 2017 Category 3:** the winner's (tkind1) method description sits on linked abstract pages that were not fetched. No CASMI 2017 overview paper was found.
- CASMI 2012/2013/2014 winners were not reviewed.
- **Conflict resolved:** an automated summary credited CSI:FID with "70 Top 1 (34%)". The full text gives 70 wins (34%) to Team Vaniya's MS-FINDER and 82 wins (39%) to CSI:FID. Use the full-text figures.

## Q3. What learning-to-rank, selective-prediction and abstention methods fit overriding a strong existing ranker only with high confidence (margin thresholds, asymmetric costs, conformal or risk-controlling ranking, Platt/isotonic calibration of pairwise win probability)?

### Takeaway
Three bodies of work map directly onto a head arbiter:
- **Abstention at a cost:** selective classification with a guaranteed risk level, and pairwise ranking with abstention.
- **Risk control by multiple testing:** Learn-then-Test, conformal risk control, conformal selection with FDR control, and a 2026 conformal-ordering method that certifies individual pairwise orderings with FDR or FWER control.
- **Risk-sensitive evaluation against a baseline:** URisk/TRisk from IR, which penalises per-query losses against the current system and gives a ±2 t-statistic rule.

For calibration with small data, Platt scaling is safer than isotonic regression. Under MRR, a 1↔2 swap has symmetric payoff, so the margin exists to absorb estimation error, not cost asymmetry.

### Cited Findings
**Abstention and selective prediction**
- **Selective classification (Geifman & El-Yaniv 2017).** Given a trained network and a target risk, the method rejects inputs so the risk holds with high probability. On ImageNet it guaranteed 2% top-5 error with probability 99.9% at almost 60% coverage. — [Geifman & El-Yaniv 2017](https://arxiv.org/abs/1705.08500)
- **Ranking with Abstention (Mao, Mohri & Zhong 2023).**
  - The learner may abstain on a pair at a fixed cost c, and does so when the two items are close; a threshold γ = 0 recovers ordinary pairwise misranking loss.
  - The paper proves H-consistency bounds for linear models and one-hidden-layer ReLU networks. It argues abstention matters for common equicontinuous hypothesis sets.
  - Experiments: CIFAR-10 with ResNet-34. It was presented at an ICML 2023 workshop.
  - Sources: [arXiv 2307.02035](https://arxiv.org/abs/2307.02035); [Google Research page](https://research.google/pubs/ranking-with-abstention/)

**Risk control by multiple testing**
- **Learn-then-Test (Angelopoulos et al. 2021).** Recasts risk control as multiple hypothesis testing. Finite-sample guarantees for any model, without refitting, including FDR control. — [arXiv 2110.01052](https://arxiv.org/abs/2110.01052)
- **Conformal risk control (Angelopoulos et al. 2022).** Controls the expected value of any monotone loss, tight up to O(1/n). — [arXiv 2208.02814](https://arxiv.org/abs/2208.02814)
- **FDR for recommendation from a pairwise ranker (Angelopoulos et al. 2022, COPA 2023).** Starting from a pre-trained pairwise ranking model, it returns item sets with finite-sample FDR control regardless of the data distribution. Evaluated on Yahoo! Learning to Rank and MSMarco. — [arXiv 2207.01609](https://arxiv.org/abs/2207.01609); [PMLR v204](https://proceedings.mlr.press/v204/angelopoulos23a.html)
- **Conformal selection (Jin & Candès, JMLR 2023, 24(244):1-41).**
  - Wraps any predictor and selects the candidates whose unobserved outcome exceeds a threshold, controlling the proportion of false selections.
  - Method: conformal p-values compared against a multiple-testing threshold, valid under exchangeability. In many cases this reduces to "select if the prediction exceeds a data-dependent threshold".
  - Sources: [JMLR](https://jmlr.org/papers/v24/22-1176.html); [arXiv 2210.01408](https://arxiv.org/abs/2210.01408)
- **New Oct 2026 — Conformal ordering (Lee & Ren, arXiv 2610.40340).**
  - Builds an "uncertainty graph" whose edges are confidently inferred pairwise orderings, controlling either the family-wise error rate or the FDR.
  - The graph also yields risk-controlling intervals for ranks.
  - Source: [arXiv 2610.40340](https://arxiv.org/abs/2610.40340)
- **Conformal methods for full rankings:**
  - Fermanian, Humbert & Blanchard (2025) give prediction sets for the ranks of new items and control the false coverage proportion; tested with RankNet and LambdaMART. — [arXiv 2501.11384](https://arxiv.org/abs/2501.11384)
  - New Jan 2026: Liao et al.'s DCR makes those sets up to 36% smaller with valid coverage. — [arXiv 2601.23128](https://arxiv.org/abs/2601.23128)
- **Two-stage risk control for retrieval plus ranking (Xu et al. 2024).** Uses LTT and conformal risk control; tested on MSLR-Web and Yahoo LTRC. The v1 title was "Conformal Ranked Retrieval". — [arXiv 2404.17769](https://arxiv.org/abs/2404.17769)

**Risk-sensitive evaluation against a baseline (Dinçer, Macdonald & Ounis, SIGIR 2014)**
- URisk = (1/c)[Σ_{q∈Q+} δ_q + (1+α) Σ_{q∈Q−} δ_q], where δ_q is the new system's score minus the baseline's on query q, and α ≥ 0 makes losses count more. — [Dinçer et al. 2014](https://www.dcs.gla.ac.uk/~craigm/publications/dincer2014hypothesis.pdf)
- TRisk is URisk divided by its standard error. It is a linear transform of the paired t statistic and equals it when α = 0. TRisk below −2 means significant risk; above +2 means significant reward. — [Dinçer et al. 2014](https://www.dcs.gla.ac.uk/~craigm/publications/dincer2014hypothesis.pdf)
- The standard error can come from the per-query scores (s_x/√c) or from a jackknife; the jackknife checks the parametric estimate. — [Dinçer et al. 2014](https://www.dcs.gla.ac.uk/~craigm/publications/dincer2014hypothesis.pdf)
- Identifying the individual queries that carry significant risk let LambdaMART learn effective but risk-averse rankers. — [Dinçer et al. 2014](https://www.dcs.gla.ac.uk/~craigm/publications/dincer2014hypothesis.pdf)
- The paper notes that 50 topics is generally treated as the minimum for a reliable TREC test collection. — [Dinçer et al. 2014](https://www.dcs.gla.ac.uk/~craigm/publications/dincer2014hypothesis.pdf)

**Costs and calibration**
- Elkan (IJCAI 2001) recommends training on the data as given, then making each decision explicitly from the predicted probabilities and the cost matrix (lowest expected cost). — [Elkan 2001](https://cseweb.ucsd.edu/~elkan/rescale.pdf)
- Niculescu-Mizil & Caruana (ICML 2005), verified against the full text:
  - Their learning-curve analysis shows isotonic regression overfits more than Platt scaling and does worse when data are scarce.
  - With a calibration set smaller than about 200-1000 cases, Platt scaling beat isotonic regression for all nine learning methods tested.
  - Setup: models trained on 4,000 cases and calibrated on independent samples of 1,000.
  - Source: [Niculescu-Mizil & Caruana 2005](https://www.cs.cornell.edu/~alexn/papers/calibration.icml05.crc.rev3.pdf)
- COSMIC (see Q1) is a cheminformatics example: low-capacity linear SVM, sign constraints, Platt scaling, and a gate on the existing top hit with no re-ranking. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)

### Inferences
- **[derived] Payoff of a swap under MRR (one true structure per list).** Let p1 and p2 be the probabilities that the leader and the challenger are the truth.
  - Swapping ranks 1 and 2 changes reciprocal rank (RR) by +0.5 if the challenger is the truth, −0.5 if the leader is, and 0 otherwise.
  - Expected gain = 0.5 × (p2 − p1). With calibrated probabilities the best rule is simply "swap when p2 > p1", with no cost asymmetry.
  - A margin is still needed because the probabilities are noisy and miscalibrated, and because the swaps chosen are the most extreme of many comparisons (winner's curse).
- **[derived] Promoting a candidate from rank k to rank 1** (everyone above it moves down one):
  - Gain: (1 − 1/k) × p_k.
  - Loss: 0.5 × p1 + Σ_{j=2..k−1} (1/j − 1/(j+1)) × p_j.
  - Example for k = 3: promote only if (2/3)p3 > (1/2)p1 + (1/6)p2. Deeper promotions therefore need stronger evidence than a 1↔2 swap.
- **[derived] Swap precision must exceed 50% to gain.** Any 1↔2 swap rule gains MRR only if more than half of its swaps are correct. The team's pairwise isomer model had 18 gains vs 86 losses, a precision of 18/104 = 17.3%.
- **[derived] Ranking by probability is optimal for MRR.** With a single correct answer, expected RR = Σ_k P(item at rank k is the truth)/k. Because 1/k decreases, sorting by P(truth) maximizes MRR (rearrangement inequality). So the arbiter's real task is estimating p2/p1 within each list, which makes within-list calibration more important than global AUC.
- **A recipe that combines the sources:**
  1. Treat each proposed swap as a hypothesis that the challenger beats the leader.
  2. Score it with a COSMIC-style low-capacity, sign-constrained model trained on structure-disjoint folds.
  3. Calibrate with Platt scaling, not isotonic, when the held-out set is small. Niculescu-Mizil & Caruana found Platt better for every learner below about 200-1000 calibration cases, and the team's swap-candidate subsets of its held-out panels are likely that small.
  4. Choose the swap threshold on a held-out panel with Learn-then-Test or conformal selection, so the share of wrong swaps is bounded. This yields "keep the leader unless the challenger clearly wins" by construction.
  5. Accept the arbiter only if TRisk (α > 0, per molecule, current pipeline as baseline) is not below −2 and the mean gain is positive on independent panels.
- **Conformal guarantees assume exchangeability.** The calibration panel and the test molecules must be exchangeable. The team's measured fame bias of internal panels breaks this, so any guarantee would be nominal unless calibration uses panels that resemble the test set (less famous molecules, timsTOF spectra).

### Gaps
- No paper was found that applies conformal selection, Learn-then-Test or ranking with abstention to rank-1 swap decisions in MS/MS structure ranking.
- Numerical results of Mao et al. (CIFAR-10) were not extracted.
- Chow's 1970 optimal reject rule and Wang/Bennett/Collins-Thompson's risk-sensitive optimisation paper (the origin of URisk) were not fetched.

## Q4. Which rank-aggregation methods stay robust when component scores are miscalibrated (reciprocal rank fusion, Borda, Kemeny, learned stacking), and what are the known failure modes and fixes, especially per-group normalization in small groups?

### Takeaway
Reciprocal rank fusion (RRF) ignores score scales and was hard to beat in 2009:
- It beat Condorcet in 7 of 7 comparisons and CombMNZ in 6 of 7.
- On LETOR 3 it beat every learned ranker tested.

Score fusion depends heavily on how scores are normalized; mean/variance (ZMUV) or sum normalization beat min-max. Per-list normalization throws away cross-query comparability: COSMIC notes that MetFrag's normalized scores order hits across queries at random. In a two-candidate group, z-scoring removes all magnitude information (derived below), which explains the team's lesson 1.

### Cited Findings
**Reciprocal rank fusion (Cormack, Clarke & Büttcher, SIGIR 2009)**
- Formula: RRFscore(d) = Σ_r 1/(k + r(d)), with k = 60 fixed in a pilot study and never changed. The constant reduces the influence of high ranks from outlier systems. Lower ranks keep some weight, unlike with an exponential decay. — [Cormack et al. 2009](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
- Sensitivity to k (TREC topics 351-400): MAP was .2072 at k=0, .2145 at k=60, .2147 at k=80 (the peak), and .2098 at k=500. The choice of k was not critical. — [Cormack et al. 2009](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
- Head-to-head (sign test): RRF beat Condorcet 7 of 7 times (p≈0.008) and CombMNZ 6 of 7 (p≈0.04). Averaged, it beat Condorcet, CombMNZ and the best single system by 4-5%. The exception was TREC 9, where the best run involved a human (.3519 vs RRF .2830). — [Cormack et al. 2009](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
- LETOR 3 (583,850 document-query pairs), MAP:

| Method | MAP | vs RRF |
|---|---|---|
| CombMNZ | 0.6107 | p≈0.2 (not significant) |
| RRF | 0.6051 | — |
| Condorcet | 0.5917 | p≈0.004 |
| ListNet | 0.5846 | |
| AdaRank-MAP | 0.5778 | |
| RankSVM | 0.5737 | |
| RankBoost | 0.5622 | |

Source: [Cormack et al. 2009](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)

**Score normalization for metasearch (Montague & Aslam, CIKM 2001)**
- Three linear normalizations:
  - Standard: min to 0, max to 1 (sensitive to outliers).
  - Sum: min to 0, sum to 1.
  - ZMUV: mean to 0, variance to 1 (shift- and scale-invariant, insensitive to outliers).
  - Source: [Montague & Aslam 2001](https://www.khoury.northeastern.edu/home/jaa/papers/MontagueAs01b.pdf)
- Under ZMUV, documents a system did not retrieve are given −2 (two standard deviations below the mean) instead of 0. — [Montague & Aslam 2001](https://www.khoury.northeastern.edu/home/jaa/papers/MontagueAs01b.pdf)
- Conclusions: normalization is an important step, and using sturdier statistics than min and max significantly improves CombMNZ and CombSUM. CombSUM-with-ZMUV vs CombMNZ-with-sum had no clear winner. — [Montague & Aslam 2001](https://www.khoury.northeastern.edu/home/jaa/papers/MontagueAs01b.pdf)

**Cheminformatics observations**
- COSMIC's figure notes say that MetFrag normalizes scores within each list, so ordering hits across queries by MetFrag score is exactly random. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)
- COSMIC standardizes each feature individually and uses the number of candidates as a feature. Each training example is one query's top hit, so this standardization runs across queries, not within a candidate list. — [Hoffmann et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8926923/)
- In CASMI 2016, the equal-weight fusion of six fragmenters beat every single fragmenter (82 rank-1 of 208 for the fusion). — [Schymanski et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)
- In Blaženović et al., adding a third tool (MS-FINDER) to the vote did not improve MetFrag's top-1. — [Blaženović et al. 2017](https://doi.org/10.1186/s13321-017-0219-x)

### Inferences
- **[derived] What z-scoring does to small groups.**
  - Two candidates with scores a ≠ b always get z = ±1 with population SD, or ±1/√2 with sample SD, however small the gap.
  - Three candidates' z-scores must sum to 0 with squares summing to 3 (population SD).
  - So a feature z-scored within a candidate group cannot tell a negligible preference from a decisive one when the group is small. This is exactly lesson 1, where a weighted fusion flipped ranks 1-2 too often in small isomer groups.
- **Fixes suggested by the sources:**
  - Standardize globally, across the training set, as COSMIC does.
  - Use raw score gaps together with group size as an explicit feature (candidate count was one of COSMIC's most important features).
  - Place the leader's score against the whole list's distribution (a COSMIC-style E-value).
  - Use sturdier normalizers (ZMUV or sum rather than min-max) only when groups are large.
  - A further option of mine, not from the sources: shrink per-group mean and SD toward global values, empirical-Bayes style.
- **RRF is robust but blind to margins.** Using ranks only makes RRF immune to miscalibrated scales, but it discards the size of the gap. It therefore cannot express "the challenger clearly wins". It suits a robust baseline or one input feature, not the arbiter's strength-of-evidence signal.
- **Pairwise majority voting did worst among the fusion methods tested.** Condorcet lost to RRF in every comparison. With a 30-layer stack whose components are likely correlated, majority votes may count the same evidence several times. This is my inference; it was not tested in the sources.

### Gaps
- No primary study was found that measures per-group normalization failure for groups of size 2-5. The z-score result above is plain algebra.
- Borda and Kemeny failure modes, and the NP-hardness of Kemeny aggregation (Dwork et al. 2001), were not fetched or verified.
- No cheminformatics study of learned stacking versus RRF for candidate fusion was found.

## Q5. How should decisions be judged on a ~127-item public leaderboard where only rank-1 changes matter: the chance that a +1/+2 public gain is noise, public-private agreement at ~127 vs ~250 items, and published guidance on choosing final submissions as a portfolio?

### Takeaway
On roughly 127 public molecules, a net gain of 1-2 molecules is statistically indistinguishable from noise:
- Even a clean 5-0 record of rank-1 flips has a two-sided p of 0.0625.
- A change with zero true effect that touches 10 molecules shows a public net of +2 or better 38% of the time.

The public set is a fixed one-third of the test set. So for any given change, the private result equals the full-test effect minus the public result, and lucky public gains imply private losses.

On the literature side:
- Roelofs et al. found Kaggle public and private scores agree well except in competitions with non-i.i.d. splits or effectively small test sets. They suggest at least 10,000 test examples, nearly 80 times the 127 here.
- Guidance on final picks is practitioner-level: if the board is untrustworthy, pick the two best by validation and make them different.

### Cited Findings
**Public vs private on Kaggle (Roelofs et al., NeurIPS 2019)**
- The study covers 120 Kaggle competitions. For each submission, the p-value of the observed public-private gap comes from randomly re-splitting the full test set into public and private parts of the original sizes. — [Roelofs et al. 2019](https://proceedings.neurips.cc/paper_files/paper/2019/file/ee39e503b6bedf0c98c388b7e8589aca-Paper.pdf)
- Main findings:
  - Classification competitions showed little or no overfitting.
  - The outliers usually had non-i.i.d. splits or effectively small test sets; two had private test sets of only 209 and 100 examples.
  - For accuracy competitions, at least 10,000 examples looks like a reasonable minimum to protect against adaptive overfitting.
  - Source: [Roelofs et al. 2019](https://proceedings.neurips.cc/paper_files/paper/2019/file/ee39e503b6bedf0c98c388b7e8589aca-Paper.pdf)
- They did not analyse rank shake-up, because crowded rankings make rank changes look like overfitting when they are not. They point to Trotman's Meta Kaggle shake-up analysis. — [Roelofs et al. 2019](https://proceedings.neurips.cc/paper_files/paper/2019/file/ee39e503b6bedf0c98c388b7e8589aca-Paper.pdf)
- From a search snippet only: Møllersen & Holsbø argue that several of Roelofs et al.'s own analyses do point to overfitting. — [arXiv 2303.07272](https://arxiv.org/pdf/2303.07272v3)

**Repeated leaderboard queries (Blum & Hardt 2015)**
- Repeated evaluation against a leaderboard leads to overfitting the holdout. Their "Ladder" mechanism keeps the leaderboard reliable under fully adaptive use, and a parameter-free version exists. — [Blum & Hardt 2015](https://arxiv.org/abs/1502.04585)

**Which significance tests to use (Smucker, Allan & Carterette, CIKM 2007)**
- On TREC runs, the randomization (permutation), bootstrap and paired t tests agreed with each other. — [Smucker et al. 2007](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=744)
- The Wilcoxon and sign tests detected significance poorly and could give false positives, so the authors advise against them for differences between means. — [Smucker et al. 2007](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=744)
- They recommend the randomization test wherever it applies. — [Smucker et al. 2007](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=744)

**Per-query risk against a baseline (Dinçer et al. 2014)**
- TRisk, the paired-t form of URisk with losses weighted by (1+α), is significant beyond ±2. — [Dinçer et al. 2014](https://www.dcs.gla.ac.uk/~craigm/publications/dincer2014hypothesis.pdf)

**Practitioner guidance on final picks (secondary sources, not peer reviewed)**
- A summary of *The Kaggle Book* gives this advice:
  - Depending on how far you trust the leaderboard, submit your best model by leaderboard plus your best by local validation.
  - If you do not trust the leaderboard (small training sample, or non-i.i.d. examples), submit the two best validation models and make them very different.
  - Check that local scores move in the same direction as the public board.
  - Most shake-ups come from random fluctuation and tightly packed rankings.
  - Source: [Kaggle Book summary](https://alibakh62.github.io/pages/content/book_summary/the_kaggle_book/designing_good_validation.html)
- In an NVIDIA blog post, a Kaggle Grandmaster (named Bhatia in the page text) simulates the public/private split with multiple CV folds as a check against overfitting public scores. Chris Deotte's first tip is a robust local validation. A search summary credited the split-simulation tip to Deotte; the page itself names Bhatia. — [NVIDIA blog](https://developer.nvidia.com/blog/kaggle-grandmasters-unveil-winning-strategies-for-data-science-superpowers/)

### Inferences
**[derived] What one molecule is worth** (127 public, 254 private):

| Change in the true structure's rank | ΔRR | Public ΔMRR | Private ΔMRR |
|---|---|---|---|
| 2 → 1 | +0.5 | +0.00394 | +0.00197 |
| 3 → 1 | +0.667 | +0.00525 | n/a |
| 5 → 1 | +0.8 | +0.00630 | n/a |
| 1 → 2 | −0.5 | −0.00394 | n/a |

**[derived] Exact two-sided sign (McNemar) test on molecules whose rank-1 changed** (gains / losses → p):

| Net change | Records and p-values |
|---|---|
| +2 | 2/0 → 0.50; 3/1 → 0.625; 4/2 → 0.6875; 6/4 → 0.754; 10/8 → 0.815 |
| +3 | 3/0 → 0.25; 4/1 → 0.375; 6/3 → 0.508 |
| +5 | 5/0 → 0.0625; 6/1 → 0.125; 9/4 → 0.267; 12/7 → 0.359 |
| +6 | 6/0 → 0.031 (the smallest clean record significant at 0.05) |

**[derived] How often a change with zero true effect looks good on public.** Each touched molecule goes up or down with probability 1/2; with an even number touched, the net is even.

| Molecules touched | P(net ≥ +2) | P(net ≥ +4) |
|---|---|---|
| 4 | 0.312 | 0.062 |
| 6 | 0.344 | 0.109 |
| 8 | 0.363 | 0.145 |
| 10 | 0.377 | 0.172 |
| 12 | 0.387 | 0.194 |
| 16 | 0.402 | 0.227 |
| 20 | 0.412 | 0.252 |

**[derived] Random 127/254 public/private split of 381 molecules** (multivariate hypergeometric). Columns are the change's gains/losses on the full test set.

| Gains / losses (true net) | P(public ≥ +1) | P(public ≥ +2) | P(public ≤ −1) | P(public ≥ +1 and private ≤ 0) |
|---|---|---|---|---|
| 6/6 (0) | 0.380 | 0.179 | n/a | equals P(public ≥ +1): private is then always ≤ −1 |
| 3/3 (0) | 0.332 | 0.094 | n/a | n/a |
| 10/10 (0) | 0.406 | 0.238 | n/a | n/a |
| 4/2 (+2) | 0.550 | n/a | 0.154 | 0.232 |
| 8/4 (+4) | 0.692 | 0.455 | 0.129 | 0.092 |
| 9/3 (+6) | 0.821 | 0.615 | 0.057 | n/a |
| 12/6 (+6) | 0.773 | 0.596 | 0.103 | n/a |
| 15/9 (+6) | 0.741 | 0.584 | 0.139 | n/a |

What these numbers mean:
- **Public and private are coupled.** Because public and private split one fixed test set, a change's private net equals its full-test net minus its public net. A lucky +2 on public for a zero-effect change means exactly −2 on private.
- **Low power on 127 molecules.** A genuinely good change (+4 net over 381) still shows a public gain only 69% of the time and a public loss 13% of the time.
- **How to judge changes:**
  - Rely on larger leak-free internal panels, comparing per-molecule ΔRR with paired randomization tests (as Smucker et al. recommend) and TRisk against the current pipeline.
  - Use the public board only for gross sanity checks and calibration points, not for 1-2 molecule decisions.
- **Final picks.** The sources support a two-pick portfolio: the best by trusted validation plus a deliberately different strong alternative. This is consistent with the team's private-first rule. At 127 public molecules, this board is far below Roelofs et al.'s suggested 10,000-example minimum, so the "don't trust the board" branch of the advice applies.

### Gaps
- No peer-reviewed study of final-submission portfolio strategies on Kaggle was found. The guidance above is practitioner advice (books, blogs).
- No published empirical public-private agreement figures for test sets of about 127 vs 250 items were found. The probabilities above are calculations that assume a random, i.i.d. split and ±1-molecule rank-1 flips.
- Trotman's Meta Kaggle shake-up notebook and Kaggle's official documentation on final-submission selection were not opened.
- Sakai-style topic-set-size (power) design for MRR was not covered.
