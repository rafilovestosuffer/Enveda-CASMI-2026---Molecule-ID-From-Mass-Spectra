# Candidate-recall levers in MS/MS structure identification for natural-product-heavy test sets (2020-2026)

Compiled 2026-10-30. All sources were fetched that day. Numbers are copied from the cited primary source (paper full text, official repo README or licence file). Items marked [unverified] come from a search snippet or from a page that could not be opened. "Formula given" means the ground-truth molecular formula is supplied. That matches the Enveda setting, where formula and adduct errors are ruled out. "Top-k" accuracy is exact match on the 14-character InChIKey first block (stereo ignored) unless stated otherwise.

## 1. Prefiltering large formula-matched structure sets: which cheap scores preserve recall, and are there recall@k curves?

### Takeaway
Only spectrum-derived scores have published evidence of keeping the true structure near the top of large isomer sets. These are predicted-fingerprint (CSI:FingerID-style) scores and forward-model spectral similarity. Popularity order puts many truths at rank 1 but keeps few at depth. Bio-database and taxonomic priors give large top-1 gains only when the truth is a documented compound in the right database or taxon. No paper found reports recall@k for k = 1,000-15,000. The deepest published curves are:
- CSI:FingerID over all of PubChem: numbers in the text for top-1 and top-5 only; the full curve is figure-only.
- MassSpecGym hit@20 over small formula-matched candidate sets.

### Cited Findings
**Predicted-fingerprint scoring over all of PubChem**
- CSI:FingerID (Dührkop et al., PNAS 2015) was evaluated on 5,923 compounds (Agilent 2,055 + GNPS 3,868) searched against PubChem (52,926,405 compounds; 40,805,940 structures). Results: top-1 34.4%, top-5 63.5%. 50% identification was reached at fractional rank 2.23 and 66.7% at rank 6.38. A "maximum achievable identification rate" of 80.58% is drawn as a dashed line in Fig. S1; the fetched text does not say what limits it. The full-rank curve exists only as Fig. 2 (k = 1-20) and Fig. S1 (all ranks), with no values in the text. — [Dührkop et al. 2015, PNAS (PMC4611636)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4611636/)
- Same paper, restricted "biodatabase" of 268,633 structures:
  - all compounds: top-1 55.2%;
  - 4,773 "biocompounds": top-1 68.5%, top-5 92.3%.
  — [PMC4611636](https://pmc.ncbi.nlm.nih.gov/articles/PMC4611636/)
- The MSNovelist paper reports that a CSI:FingerID database search over PubChem "was able to rank the correct structure on top for 39% of the spectra" (GNPS, n = 3,863). — [Stravs et al., Nat Methods 2022](https://doi.org/10.1038/s41592-022-01486-3) (full text read via Europe PMC, PMC9262714)
- [unverified] A SIRIUS 4 book-chapter preprint reportedly states that in PubChem CSI:FingerID "still achieves an identification rate of 39.4 % (74.8 % in the top 10)". This comes from a search snippet; the PDF was not opened. — [SIRIUS4 book chapter preprint](https://bio.informatik.uni-jena.de/wp-content/uploads/2020/12/SIRIUS4_book_chapter_preprint-2.pdf)
- SIRIUS 4 on CASMI 2016 category 2, with all CASMI structures removed from training ("novel structures") and the contest's ChemSpider candidates:
  - correct: positive mode 37.8%, negative mode 28.4% (unambiguous);
  - restricting the search to a ~0.5-million-structure biomolecule DB raised positive mode to 71.7%.
  The post also notes that an earlier evaluation wrongly searched "biomolecules plus MINEs". Fixing this caused "pretty dramatic changes"; no numbers are given. — [Böcker, "How good is the new SIRIUS? (update)", 20 Feb 2018, page updated 2025](https://bio.informatik.uni-jena.de/?p=7095)

**Score families compared on the same formula-matched candidate sets (MassSpecGym retrieval, audited 2026)**
- Source: "MassSpecGym in the Wild" (Liu, R. Bushuiev, …, Pluskal, Coley; arXiv 2606.19624, v1 17 Jun 2026, v2 29 Oct 2026), Table 3, formula-known ("bonus") retrieval. Hit@1 / Hit@5 / Hit@20 (%):
  - Random 3.06 / 11.35 / 27.74
  - MIST, no augmentation, 9.57 / 22.11 / 41.12
  - JESTR 11.82 / 33.48 / 61.46
  - MVP 13.96 / 36.88 / 68.12
  - FLARE 22.66 / 50.00 / 75.15
  - MIST 4M-aug (4M molecules with synthetic spectra, MCES > 2 from test) 40.31 / 58.87 / 73.02
  - ICEBERG (forward model) 36.18 / 60.70 / 78.83
  - GLACIER (forward model) 39.47 / 63.50 / 80.46
  - spectrum-blind "PubChem default ranking" 49.98 / 54.13 / 61.04
  - ranking by number of chiral atoms 4.88 / 16.85 / 37.86

  — [arXiv 2606.19624v2](https://arxiv.org/html/2606.19624v2)
- The PubChem stress test ranks candidates "in the default order returned by the PubChem PUG-REST API". The paper does not say whether this is CID order or relevance. The authors attribute its >49% hit@1 to ground truths that are "predominantly well-characterized natural products and common metabolites". They call it a shortcut that any benchmark with non-uniformly sampled ground truths would be susceptible to. — [arXiv 2606.19624v2, App. A.4](https://arxiv.org/html/2606.19624v2)
- Leakage effects found in the same audit:
  - GLACIER augmentation trained on test-set structures inflated MIST retrieval hit@1 to 47.01%, against 40.31% leakage-free.
  - In the mass-based track, filtering by the ground-truth formula alone lifted random hit@1 from 0.43% to 12.98%.
  — [arXiv 2606.19624v2](https://arxiv.org/html/2606.19624v2)
- [candidate-set size not re-verified] The per-spectrum candidate-set size for MassSpecGym retrieval is defined in the original MassSpecGym paper. It was not re-checked in this session. — [MassSpecGym, arXiv 2410.23326](https://arxiv.org/abs/2410.23326)

**Taxonomic / biological-source priors**
- Rutz et al. 2019 tested 2,107 GNPS NP spectra. Each had one documented biological source; most were plant specialized metabolites. Correct at rank 1, before → after taxonomically informed re-weighting:
  - ISDB-DNP: 214 (10.2%) → 1,510
  - Sirius: 975 (46.3%) → 1,508
  - MS-Finder: 180 (8.5%) → 546
  - union of the three tools: 1,110 (52.7%) → 1,786 (84.8%)
  F1 rose 7-fold, 1.5-fold and 3-fold respectively. The prior needs the biological source of both the query sample and each candidate. Benchmark entries were selected to have a resolved biological source. — [Rutz et al., Front Plant Sci 2019](https://doi.org/10.3389/fpls.2019.01329) (full text via Europe PMC, PMC6824209)

**Database restriction and boosting**
- The PubChemLite paper summarizes earlier evaluations:
  - "better ranking performance is achieved with small, select databases, at the risk of missing the correct answer";
  - MetFrag ranking improved from 22 to 89% (ChemSpider) and from 6 to 71% (PubChem) when metadata was added;
  - about 8% of a 977-compound benchmark were missing from early PubChemLite versions.
  — [Schymanski et al., J Cheminform 2021](https://doi.org/10.1186/s13321-021-00489-0) (via Europe PMC, PMC7938590)

**NP-likeness**
- Kretschmer et al. (Nat Commun, 9 Jan 2025) use NP-likeness score distributions to show that some ML datasets (BACE, Lipo, SMRT) differ substantially from 718,097 "biomolecular structures" (the union of 14 structure DBs). This is a dataset-coverage diagnostic, not a prefilter evaluation. — [Kretschmer et al. 2025](https://doi.org/10.1038/s41467-024-55462-w) (via Europe PMC, PMC11718084)

### Inferences
- **Popularity order is a poor recall-preserving prefilter, even on a fame-biased benchmark.** PubChem default order gains only ~11 points from hit@1 to hit@20 (49.98 → 61.04). Spectrum-based scores reach 73-80% at hit@20 on the same sets. So popularity concentrates famous truths at the top and leaves the rest deep. This fits the background observation that fame priors gained offline but lost on public.
- **Score quality, not depth, is likely the bottleneck behind the 23.6% shortlist loss.**
  - In 2015, a fingerprint scorer over all of PubChem had 63.5% of truths in the top 5 (out of an 80.58% "maximum achievable"). That suggests a good predicted-fingerprint score would keep nearly all achievable truths within a 5,000-15,000 shortlist (extrapolation).
  - Test it on the leak-free panel: measure recall@k of the main model's fingerprint or embedding score over the full PubChem formula set.
  - Caveat: NP-heavy, library-absent truths (hidden classes 2-3) will get worse fingerprint predictions than the GNPS/Agilent compounds behind these numbers.
- **Cost and fit in a 9 h internet-off notebook (rough).**
  - Fingerprint Tanimoto or likelihood over tens of thousands of isomers per formula is vector arithmetic. Candidate fingerprints can be precomputed and attached as a dataset, so it fits easily.
  - Forward-model scoring of every isomer probably does not fit. FOAM's budget of ~800 ICEBERG calls took about 4 min per instance on H100/H200-class GPUs plus a 72-core CPU, i.e. ~0.3 s per call including GA overhead (see question 2). Scoring 15,000 isomers × ~400 molecules ≈ 6M calls. Forward models fit only as re-rankers of a short list.
- **Synthetic-spectrum augmentation is the largest documented single gain for fingerprint retrieval.** MIST went from 9.57 to 40.31 hit@1 and from 41.12 to 73.02 hit@20. Better fingerprint prediction helps both prefilter recall and isomer re-ranking. So GPU time spent on the fingerprint/encoder model serves both goals.
- **Bio-DB membership and taxonomic priors are ranking priors, not recall levers.** They help only when the truth is a documented compound. With COCONUT 96.6% inside the pool (assignment background), they cannot add candidates. They also carry the popularity risk documented in question 4. Taxonomic priors need organism metadata for each test spectrum; whether this competition provides it is unknown (kaggle.com not accessed).

### Gaps
- I found no published recall@k at k ≥ 1,000 for formula-isomer prefilters, and no figure values beyond top-5 for CSI:FingerID (Fig. S1 of the PNAS paper is image-only).
- I found no published evaluation of these as recall-preserving prefilters over PubChem isomer sets:
  - NP-likeness filters;
  - substructure filters derived from predicted fragments or fragmentation trees.
- The SIRIUS 4 "74.8% in the top 10" figure was not verified against the PDF.
- I found no published NP-specific retrieval numbers against full PubChem formula sets with a modern encoder (MIST/DreaMS) in the sources read.

## 2. De novo / generative structure elucidation (2024-2026): exact-match accuracy, best-of-k similarity, realistic top-25 contribution, code/weights/licence/data

### Takeaway
A 2026 audit corrected the published numbers for leakage and implementation bugs. After correction, formula-given exact match on MassSpecGym is ~9% top-1 and ~12% top-10 (FRIGID). On the NP-heavy NPLIB1 it is ~14% top-1 and ~25% top-10. Higher claims are not audited: MS-GPT reports 23.9/28.7 on MassSpecGym and 29.8/41.1 on NPLIB1, and compares itself against FRIGID numbers that FRIGID has since superseded. Evidence that generation recovers truths absent from the database is thin:
- FOAM: 10.28% top-10 on MassSpecGym with the truth removed from its PubChem seeds.
- Enveda's MS2Mol: 21% "close match" on 226 database-absent NPs (abstract only).

### Cited Findings
**Audited MassSpecGym de novo leaderboard, formula given**
- Source: "MassSpecGym in the Wild", Table 5 (v2, 29 Oct 2026). Top-1 / Top-10 exact match (%):
  - 0.00 / 0.00 for SMILES Transformer, SELFIES Transformer, Random generation, MIST+MSNovelist, Spec2Mol and MIST+Neuraldecipher
  - MADGEN 1.31 / 1.54
  - MS-BART 1.26 / 1.28
  - DiffMS 2.30 / 4.25
  - FOAM (DiffMS + PubChem) 1.50 / 10.28
  - MSAnchor 2.68 / 4.67
  - MIST + MolForge (corrected) 3.29 / 5.65
  - FRIGID-base (MIST 4M-aug) 8.21 / 9.82
  - FRIGID (MIST 4M-aug) 9.05 / 12.23
- Flagged as problematic in the same table:
  - MIST+MolForge at batch size 24: 31.75 / 40.55, caused by a batched-inference bug. The same checkpoint at batch size 1 gives 10.73 / 14.48.
  - FRIGID arXiv v2: 18.29 / 22.00, caused by "test-informed synthetic augmentation".
- Top-10 Tanimoto: DiffMS 0.39, FOAM 0.53, FRIGID (4M-aug) 0.43.

  — [arXiv 2606.19624v2](https://arxiv.org/html/2606.19624v2)
- Further audit findings:
  - Evaluation issues appeared in "at least 17 of 26 papers reporting MassSpecGym benchmark results" in the first year. — [arXiv 2606.19624 abstract](https://arxiv.org/abs/2606.19624)
  - Full 27-character InChIKey matching lowers FRIGID from 9.05 / 12.23 to 4.97 / 6.80.
  - Decoder pretraining with analog exclusion (Table 7), Acc@1 / Acc@10: at 10M structures, exact exclusion gives 9.15 / 10.78 and Tanimoto ≥ 0.7 exclusion gives 8.60 / 10.05; at 50M, 9.50 / 11.39 vs 8.99 / 10.84.
  - MassSpecGym v1.5 adopts Tanimoto ≥ 0.7 analog exclusion and 14-character InChIKey matching.
  — [arXiv 2606.19624v2](https://arxiv.org/html/2606.19624v2)

**NPLIB1 (NP-heavy), formula given**
- DiffMS paper (ICML 2025; arXiv v1 13 Feb 2025, v2 27 May 2025), Top-1 / Top-10:
  - Spec2Mol 0.00 / 0.00
  - MADGEN 2.10 / 2.39
  - MIST+Neuraldecipher 2.32 / 6.11
  - MIST+MSNovelist 5.40 / 11.04
  - DiffMS 8.34 / 15.44 (top-10 Tanimoto 0.47)
  — [arXiv 2502.09571v2](https://arxiv.org/html/2502.09571v2)
- FRIGID corrected results (README; MIST 2M-aug encoder on NPLIB1 and MIST 4M-aug on MassSpecGym). The README says these "supersede those previously reported". NPLIB1 Top-1 / Top-10:
  - MIST+MolForge 5.62 / 11.36
  - DiffMS 8.34 / 15.44
  - FRIGID-base 13.31 / 20.15
  - FRIGID with 10 refinement rounds 14.16 / 25.27 (top-10 Tanimoto 0.58)
  — [FRIGID README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md) (repo last pushed 21 Oct 2026)
- Superseded FRIGID paper numbers (arXiv 2604.16648v2, ICML 2026, PMLR v306 pp. 8948-8969): NPLIB1 25.03 / 33.37; MassSpecGym 18.29 / 22.00. The PMLR abstract still says FRIGID surpasses "18% Top-1 accuracy". — [arXiv 2604.16648v2](https://arxiv.org/html/2604.16648v2); [PMLR v306](https://proceedings.mlr.press/v306/bohde26a.html)
- MS-GPT (arXiv 2607.23607, 26 Jul 2026), known-formula protocol, 14-character InChIKey:
  - Results: NPLIB1 29.76 / 41.07; MassSpecGym 23.91 / 28.65.
  - It compares against FRIGID's superseded 25.03 / 33.37 and 18.29 / 22.00.
  - It uses "a separate MIST spectrum encoder" without naming the checkpoint, and does not mention v1.5 analog filtering.
  - The same table lists MBGen (NPLIB1 12.20 / 22.29; MassSpecGym 7.58 / 12.54) and MSAnchor (NPLIB1 8.51 / 16.90).
  — [arXiv 2607.23607v1](https://arxiv.org/html/2607.23607v1)
- MS-BART reports NPLIB1 7.45 / 10.99. Its MassSpecGym score is 1.07 / 1.11 in FRIGID's table but 1.26 / 1.28 in the audit table; the two sources disagree. — [arXiv 2604.16648v2](https://arxiv.org/html/2604.16648v2); [arXiv 2606.19624v2](https://arxiv.org/html/2606.19624v2)

**Older and scaffold-based approaches**
- MSNovelist (Nat Methods 2022):
  - GNPS, 3,863 spectra: 25% correct at first rank; 45% retrieved within the top-128 generated candidates.
  - CASMI 2016: 26% first rank; 57% retrieved.
  - It uses the SIRIUS 4.4.29 formula and CSI:FingerID fingerprints.
  - The RNN was trained on 1,232,184 molecules from HMDB 4.0, COCONUT and DSSTox, in structure-disjoint folds.
  — [Stravs et al. 2022](https://doi.org/10.1038/s41592-022-01486-3) (via Europe PMC, PMC9262714)
- In MIST-fingerprint re-implementations, MSNovelist scores 0.00 / 0.00 on MassSpecGym and 5.40 / 11.04 on NPLIB1. — [arXiv 2502.09571v2](https://arxiv.org/html/2502.09571v2)
- MADGEN (arXiv 2501.01950v1), predicted scaffold vs oracle (true) scaffold, Top-1 / Top-10:
  - NIST23: 10.3 / 14.5 vs 49.0 / 65.5
  - CANOPUS (NP-heavy): 1.0 / 1.0 vs 8.9 / 14.7
  - MassSpecGym: 0.8 / 1.6 vs 18.8 / 38.6
  The predicted scaffold is correct in 57.8%, 37.9% and 34.8% of cases respectively. Candidates come from PubChem by formula. — [arXiv 2501.01950v1](https://arxiv.org/html/2501.01950v1)
- [unverified] MS2Mol (Enveda; ChemRxiv 2023) is evaluated on the "EnvedaDark" set of 226 NPs "not currently found in major databases":
  - 21% of structures fall within a "close-match" threshold and 62% within "meaningful similarity";
  - for the 10% most confident predictions these become 63% and 98% respectively.
  This comes from the abstract via a search snippet; the ChemRxiv page returned 403, so the threshold definitions and any exact-match rate were not seen. — [MS2Mol, ChemRxiv](https://chemrxiv.org/engage/chemrxiv/article-details/6492507524989702c2b082fc)

**Truth absent from the starting pool**
- FOAM (Manjrekar, Wang, Goldman, Fromer, Coley; arXiv 2602.07709, 7 Feb 2026) couples a formula-constrained graph genetic algorithm with ICEBERG spectral simulation.
  - NIST'20, 4,925 test instances. Seeds are all PubChem formula matches (Jan 2024 cache) with the true structure excluded.
    - After 3 generations: truth in the top 10 in 31% of cases, ranked first in 11%.
    - Over the full 7,500-call search: truth encountered in 68.1% of cases.
  - MassSpecGym. Seeds are 100 DiffMS samples plus PubChem formula matches, with the truth excluded from the PubChem seeds.
    - Results: 1.50% top-1, 10.28% top-10.
    - The truth was encountered in 33% of searches after one generation, vs 5.8% already present in the DiffMS samples.
  — [arXiv 2602.07709v1](https://arxiv.org/html/2602.07709v1)

**Compute**
- DiffMS samples 100 molecules per spectrum, "4 minutes on average to generate 100 samples". — [arXiv 2502.09571v2](https://arxiv.org/html/2502.09571v2)
- FRIGID README timings on a single NVIDIA 6000 Ada: FRIGID-base 6.58 s per spectrum, FRIGID with 10 rounds 41.3 s per spectrum, DiffMS 131.2 s per spectrum (NPLIB1). Refinement uses ICEBERG (10-90 eV, 20 ppm). — [FRIGID README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md)
- FOAM run times:
  - NIST'20: ~4 min per instance for 3 generations (~800 ICEBERG calls), ~20 min for the full search.
  - MassSpecGym: ~3 min per full search.
  - Hardware: 72-core CPU nodes plus a GPU (H200, H100 or 2080Ti).
  - The paper states the MassSpecGym budget inconsistently: 1,500 vs 5,000 ICEBERG calls.
  — [arXiv 2602.07709v1](https://arxiv.org/html/2602.07709v1)
- MS-GPT: 150.1M-parameter conditional molecule-language model on a SAFE-GPT backbone. Pretrained on ~100M structures for two epochs. Generates 100 candidates per spectrum (20 query groups × 5 samples). Runtime was not in the text read. — [arXiv 2607.23607v1](https://arxiv.org/html/2607.23607v1); [MS-GPT README](https://github.com/VIKI623/MS-GPT)

**Code, weights, licence and training data**
- **DiffMS**
  - Licence: MIT. — [LICENSE](https://raw.githubusercontent.com/coleygroup/DiffMS/master/LICENSE)
  - Weights: end-to-end models and decoders on Zenodo 23542112; MIST encoders on Zenodo 23303289. — [README](https://github.com/coleygroup/DiffMS)
  - Decoder pretraining: 2.8M fingerprint-molecule pairs from DSSTox, HMDB, COCONUT and MOSES, with NPLIB1 and MassSpecGym test/validation molecules removed. — [arXiv 2502.09571v2](https://arxiv.org/html/2502.09571v2)
- **FRIGID**
  - Licence: the README states "FRIGID is released under the Apache 2.0 license". The GitHub API reports no detected licence file ("license": null) on 2026-10-30. — [README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md); [GitHub API](https://api.github.com/repos/coleygroup/FRIGID)
  - Checkpoints: FRIGID decoders plus ICEBERG weights for CANOPUS and MassSpecGym on Zenodo 23543494.
  - Pretraining corpus: the README says "up to 230 million unlabeled structures", while the paper text says "up to 1 billion structures from Noutahi et al. (2023)". The sources conflict.
  — [README](https://raw.githubusercontent.com/coleygroup/FRIGID/main/README.md); [arXiv 2604.16648v2](https://arxiv.org/html/2604.16648v2)
- **MS-GPT**: code under Apache-2.0; checkpoints released. — [LICENSE](https://raw.githubusercontent.com/VIKI623/MS-GPT/main/LICENSE); [arXiv 2607.23607](https://arxiv.org/abs/2607.23607)
- **FOAM**: MIT; weights and seed caches on Zenodo. — [LICENSE](https://raw.githubusercontent.com/coleygroup/foam/main/LICENSE); [arXiv 2602.07709v1](https://arxiv.org/html/2602.07709v1)
- **MADGEN**: MIT. — [LICENSE](https://raw.githubusercontent.com/HassounLab/MADGEN/main/LICENSE)
- **MIST**: MIT. — [LICENSE](https://raw.githubusercontent.com/samgoldman97/mist/master/LICENSE.md)
- **MassSpecGym**: MIT. — [GitHub API](https://api.github.com/repos/pluskal-lab/MassSpecGym)
- **MSNovelist**: AGPL-3.0. — [LICENSE](https://raw.githubusercontent.com/meowcat/MSNovelist/master/LICENSE.txt)
- **SIRIUS web service**: "Since SIRIUS 5, a license is required to use the webservice-based features of SIRIUS". CSI:FingerID structure database search, CANOPUS and MSNovelist are listed as webservice-based features, hosted by FSU Jena and free for academic use. — [SIRIUS docs](https://v6.docs.sirius-ms.io/account-and-license/)

### Inferences
- **Realistic exact-hit yield is small.**
  - After the audit, FRIGID's top-10 exact match is ~12% on MassSpecGym and ~25% on NPLIB1. Most of these truths are database molecules, so in a pipeline that already retrieves from PubChem, de novo output mostly duplicates retrievable answers.
  - The extra value is limited to truths missing from the final pool, i.e. lost at the shortlist or absent from PubChem (class 3). The most direct evidence is FOAM on MassSpecGym: 10.28% top-10 but only 1.50% top-1 with the truth removed from the PubChem seeds.
  - Rough, assumption-laden estimate: about 25% of molecules lack the truth in the pool; generation would recover maybe ~10% of those within the top 10, at a mean reciprocal rank around 0.2. That gives ~0.005 MRR before any loss from displaced correct candidates, against the measured +0.0215 from widening the shortlist. This is consistent with the background result that generated inserts were flat on public.
- **Higher claims should not be used for planning yet.** MS-GPT and the superseded FRIGID numbers are not audited. MS-GPT benchmarks against FRIGID numbers that FRIGID has withdrawn and does not name its encoder checkpoint. That is the same failure mode the audit found: test-informed GLACIER augmentation of MIST.
- **Fit in 9 h internet-off.** The T4/Ada speed ratio is not measured, so this is a rough guide.
  - FRIGID-base (6.58 s per spectrum on a 6000 Ada; ~45 min for 400 molecules on that GPU) is the only audited model with a plausible fit.
  - FRIGID with 10 refinement rounds (41.3 s per spectrum, plus ICEBERG) is ~4.6 h on Ada, so probably too slow on T4 alongside the rest of the pipeline.
  - DiffMS (131.2 s per spectrum) and FOAM (minutes per instance) do not fit at full scale.
  - Anything that needs CSI:FingerID fingerprints or MSNovelist through SIRIUS is excluded, because these run as a licensed web service.
- **Licence fit.** DiffMS, FOAM, MADGEN and MIST are MIT and MS-GPT is Apache-2.0, all fine. FRIGID states Apache 2.0 in the README but has no licence file. MSNovelist is AGPL.
- **Encoder retraining.** All of these encoders were trained on MassSpecGym or NPLIB1 spectra. Using them here means retraining or fine-tuning the encoder on allowed spectra that cover the competition instruments (including Bruker timsTOF). The background's instrument-conditioning trap also applies.

### Gaps
- MS-GPT's leakage controls and runtime are not verified; its appendix was not read (text truncated).
- MassGenie and Spec2Mol original claims were not checked. Spec2Mol is 0.00% top-1 and top-10 in every MassSpecGym and NPLIB1 table found; MassGenie does not appear in any table found.
- I found no exact-match rate for genuinely database-absent NPs except FOAM's PubChem-seed-excluded runs. MS2Mol's EnvedaDark exact-match numbers were not visible (403).
- NPLIB1's split rule (InChIKey vs MCES-disjoint) was not verified. If it is less strict than MassSpecGym's, NPLIB1 numbers overstate performance on novel NPs.
- I found no T4 timings for any de novo model. The formula-unknown MassSpecGym table was not extracted; it is not needed here because the formula is known.

## 3. Structure enumeration around library hits or analogs (reaction rules, biotransformations, glycosylation/acylation, scaffold decoration): evidence of recovering true structures

### Takeaway
Rule-based expansion databases (MINE, BioTransformer) and sugar-mass library tricks are documented to raise annotation coverage, not exact identification. I found no blind-test evidence that reaction-rule or glycosylation enumeration recovers true structures at a measurable top-k rate. The closest quantitative evidence comes from conditioned generation:
- Knowing the true scaffold lifts MADGEN to 38.6% top-10 on MassSpecGym, but only 14.7% on the NP-heavy CANOPUS set.
- A PubChem-seeded genetic algorithm (FOAM) recovers the truth in the top 10 for 31% of NIST'20 spectra after the truth is removed from the seeds.

### Cited Findings
- **MINE (Jeffryes et al., J Cheminform 2015)**
  - Over 571,000 compounds generated from KEGG with 198 generalized BNICE reaction rules; 93% of them are not in PubChem.
  - It proposed annotations for 98.6% of 667 MassBank spectra, 14% more than KEGG alone and equivalent to PubChem.
  - It returned a median of 46 candidates per spectrum vs 1,715 from PubChem.
  — [Jeffryes et al. 2015](https://doi.org/10.1186/s13321-015-0087-1) (via Europe PMC, PMC4550642)
- **MINE 2.0 (Bioinformatics 2022)**: the rules cover 93% of MetaCyc reactions (vs 25% in MINE 1.0). The result is a 17-fold larger database and a 40% increase in MINE compounds matching unannotated peaks in an untargeted dataset. — [MINE 2.0](https://doi.org/10.1093/bioinformatics/btac331) (abstract via Europe PMC). Construction code is MIT. — [LICENSE](https://raw.githubusercontent.com/tyo-nu/MINE-Database/master/LICENSE)
- **BioTransformer 3.0 (NAR 2022)**: a "free, open-source" metabolism predictor and web server. Its reported 40-50% accuracy gain over earlier versions concerns metabolism prediction, not identification. It supports identification by filtering predicted products by SMILES, formula or mass. — [Wishart et al. 2022](https://doi.org/10.1093/nar/gkac313) (via Europe PMC, PMC9252798)
- **HMDB 5.0** removed "9548 BioTransformer-predicted compounds", along with 323 disproven or erroneous compounds. — [HMDB 5.0, NAR 2022](https://doi.org/10.1093/nar/gkab1062) (via Europe PMC, PMC8728138)
- **Glycosides (Rodríguez et al., Anal Chem, 18 Jul 2023)**
  - In 71 glycoside/aglycone pairs, the classic [M-sugar] product ions appeared for only 68% of glycosides; most aglycone product ions were conserved.
  - Adding pentose and hexose units to the precursor masses of a 3,057-aglycone MS/MS library let standard library search annotate 108 novel glycosides in chocolate and tea data. The library is on GitHub.
  — [PubMed 37390485](https://pubmed.ncbi.nlm.nih.gov/37390485/)
- **Scaffold-conditioned generation (MADGEN, oracle scaffold)**: top-10 65.5% on NIST23, 38.6% on MassSpecGym, 14.7% on CANOPUS. The predicted scaffold is correct in only 34.8-57.8% of cases. — [arXiv 2501.01950v1](https://arxiv.org/html/2501.01950v1)
- **Seeded structure editing (FOAM)**: with the true structure removed from PubChem formula seeds, truth in the top 10 for 31% of NIST'20 spectra after 3 generations. On MassSpecGym, 10.28% top-10. — [arXiv 2602.07709v1](https://arxiv.org/html/2602.07709v1)
- **SIRIUS / MINE note**: a SIRIUS evaluation that accidentally searched "biomolecules plus MINEs" gave "pretty dramatic changes" vs the biomolecule DB alone; no numbers given. — [Böcker blog](https://bio.informatik.uni-jena.de/?p=7095)
- **CASMI 2016 organizers' view**: for "unknown unknowns" not present in any database, fragmenters need structure generation, and metadata "will not help in the case of true unknowns". — [Schymanski et al. 2017 (PMC5368104)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)

### Inferences
- **Glycoside enumeration is cheaper than it looks under this metric.** InChIKey first-block scoring ignores stereo, so sugar epimers (e.g. glucoside vs galactoside) collapse into one answer. Only three things matter: aglycone connectivity, sugar size and deoxy pattern, and attachment site. Enumerating library aglycones × sugar type × attachment position therefore gives small candidate sets per formula. This is a design inference, not a published result. Its value depends on a re-ranker that can tell attachment sites apart, which the Rodríguez data suggest is hard (conserved aglycone ions, no [M-sugar] loss in 32%).
- **MINE-type expansions target class 3 but are unproven for this purpose.** They are the only listed source of mostly non-PubChem structures (93% not in PubChem in 2015). However, they are seeded from KEGG (primary and xenobiotic metabolism), have no published exact-identification rate, and grow candidate lists a lot (MINE 2.0 is 17× larger). That makes them a dilution risk for a top-25 list.
- **Decorating NP scaffolds is the hard part.** MADGEN reaches only 14.7% top-10 on CANOPUS even with the true scaffold. This is consistent with the background result that networking and analog propagation were flat.
- **Cost.** Rule expansions can be precomputed offline and attached as data, so the cost is candidate count and re-ranking time, not GPU. FOAM-style editing is GPU- and CPU-heavy (see question 2).

### Gaps
- I found no CASMI-style blind evaluation of reaction-rule, biotransformation or glycosylation enumeration reporting top-k recovery of true structures.
- BioTransformer's code licence and MINE's database-content licence were not verified.
- Modification-site localization tools (e.g. ModiFinder) and acylation-specific enumerators were not researched.

## 4. Lessons from blind challenges (CASMI 2016 / 2017 / 2022) and published analyses of popularity bias

### Takeaway
CASMI winners relied on metadata (reference counts, database presence) when the challenge compounds were well known: in CASMI 2016, reference counts alone put 143 of 208 truths first. On the NP-focused CASMI 2017, popularity metadata reduced top-5 accuracy from 59% to 53%. Spectrum-only machine learning (CSI:FingerID) won the NP category. A 2026 audit shows that spectrum-blind PubChem ordering gets 49.98% hit@1 on public-library truths. This is the same popularity bias that made fame priors gain offline and lose on the hidden test.

### Cited Findings
- **CASMI 2016 (Schymanski et al., J Cheminform, March 2017)**
  - 208 challenges (188 substances). Candidates came from ChemSpider via MetFrag at ±5 ppm, retrieved 14 Feb 2016; average ~1,114 candidates per challenge (range 1 to >8,000).
  - Category 2 (spectra only), Top-1 / Top-3 / Top-10 out of 208:
    - CSI:FID 70 / 90 / 100
    - CSI:IOKR_A (category winner) 62 / 93 / 118
    - CSI:IOKR_AR (post-contest) 78 / 102 / 131
    - MS-FINDER 46 / 79 / 101
    - CFM_orig 39 / 77 / 123
    - MetFrag 24 / 60 / 108
    - MetFrag+CFM 41 / 84 / 127
    - MAGMa+ 24 / 59 / 105
  - Category 3 (metadata allowed): MS-FINDER + metadata (Team Kind) put 146 truths first (70%).
  - Post-contest metadata tests, Top-1 / Top-3 / Top-10 where all three were reported:
    - reference counts alone: 143 / 177 / 196
    - lowest ChemSpider ID alone: 113 top-1
    - retention time alone: 1 top-1
    - MS/MS + retention time + references: 164 / 183 / 194
  - The organizers say the dataset was "predominantly well-known anthropogenic substances". These strategies "would not work so well" for emerging substances, and metadata "will not help in the case of true unknowns".
  — [PMC5368104](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)
- **Blaženović et al. (J Cheminform 2017)**
  - Single tools without metadata, top-1: MetFragCL 17%, MAGMa+ 16%, CFM-ID 15%, MS-FINDER 10% (312 training spectra); MetFragCL 25%, CFM-ID 14%, MS-FINDER 11% (208 challenge spectra).
  - Boosting combined three signals:
    - presence in a 220,213-entry local database of 13 metabolomics DBs (HMDB, DrugBank, KNApSAcK, UNPD, STOFF-IDENT and others);
    - a 2× weight for STOFF-IDENT;
    - a 4× weight for an MS/MS library hit.
  - Boosting raised top-1 to 93% (290/312, training) and 87% (181/208, challenge); "boosting alone yielded 286 correct hits" on training.
  - The authors say in silico algorithms "are still far away from practical use for identification of true unknowns". The abstract and the body name different winning tool combinations.
  — [PMC5445034](https://pmc.ncbi.nlm.nih.gov/articles/PMC5445034/)
- **CASMI 2017** focused on natural products (243 LC-MS challenges). — [McEachran et al. 2020](https://doi.org/10.3390/metabo10060260)
  - SIRIUS/CSI:FingerID won categories 1 (Best Structure Identification on Natural Products), 2 and 4. In category 4 it identified 66 of 198 compounds (33.3%), "more than 6-fold" the best non-CSI:FingerID entry.
  - The CASMI 2017 data had no isotope patterns, so SIRIUS often missed the correct formula. — [Böcker blog, 1 Nov 2017](https://bio.informatik.uni-jena.de/?p=6907)
- **McEachran et al. (Metabolites 2020)** re-ran all CASMI years with EPA CompTox candidates and "Data Source" counts as a popularity score. Top-5 rates, given as CFM-ID only / CFM-ID + data-source counts / contest winners:
  - 2012: 36 / 64 / 36%
  - 2013: 81 / 88 / 88%
  - 2014: 57 / 76 / 71%
  - 2016 challenge: 66 / 94 / 81%
  - 2016 training: 63 / 96% (no winner figure)
  - 2017 (NP-focused): 59 / 53 / 74%. The winner of the 2017 in-silico-only category had 52% in the top 5.
  - Other findings:
    - 71% of the 2017 set was absent from DSSTox before the authors registered it. With only the 54 compounds present at that time, 38 reached the top 5.
    - 65 of the 75 compounds ranked outside the top 20 across all years came from 2017.
    - The authors explain that when a compound has only one data source, "other candidates returned from a monoisotopic mass search had a greater number of data sources".
  — [McEachran et al. 2020](https://doi.org/10.3390/metabo10060260) (full text via Europe PMC, PMC7345619)
- **MassSpecGym in the Wild (2026), two shortcuts in public-library benchmarks**
  - Spectrum-blind PubChem default order: 49.98% hit@1 on formula-candidate retrieval, because truths are "predominantly well-characterized natural products and common metabolites".
  - SMILES canonicalization mismatch: the ground truth is non-canonical and the decoys are RDKit-canonical. This inflated string-based rankers to 82.41-99.66% hit@1; corrected, they score 6.70-8.20%.
  — [arXiv 2606.19624v2](https://arxiv.org/html/2606.19624v2)
- **Coverage bias (Kretschmer et al. 2025)**: many widely used small-molecule datasets do not cover biomolecular structure space uniformly, because compound availability and cost drive what gets measured. The scaffold split does not address this. — [Kretschmer et al. 2025](https://doi.org/10.1038/s41467-024-55462-w)
- **CASMI 2022** [page not reachable; search snippets only]
  - It was a UC Davis West Coast Metabolomics Center trial for the 2022 Metabolomics Society conference (Valencia): raw LC-MS/MS data in ±ESI and a list of 500 compounds.
  - The results page says it aimed "mostly to gauge which methods are used by the community".
  - The results page returned ECONNREFUSED twice, and no summary paper was found.
  — [CASMI 2022 results page](https://fiehnlab.ucdavis.edu/casmi/casmi-2022-results)

### Inferences
- **The same pattern repeats across contests.** Popularity metadata wins big when the challenge compounds are well known (2012-2016). It hurts on NP sets whose truths have few data sources (2017). Spectrum-based machine learning won the NP category without metadata. This matches, in a published blind setting, the background's NPX-panel vs public-leaderboard divergence for fame priors.
- **Validation panels inherit popularity.** Any panel built from public reference spectra (MassSpecGym, GNPS-derived, the library slice of the NPX panel) inherits a popularity skew. Hidden classes 2-3 have no public spectra by construction, so they are probably less "famous" than any library-derived panel. Recall levers should therefore be judged on panels stratified by a popularity proxy, such as PubChem CID or reference-count bins, so that offline gains coming from fame do not pass unnoticed.
- **Check string-format shortcuts.** Any offline ranker gain that uses candidate SMILES or ID features should be checked for the canonicalization shortcut: truth SMILES from library records vs candidate SMILES from PubChem.
- **Candidate source mattered more than generation.** In CASMI, the decisive recall choice was the candidate database: ChemSpider or PubChem for coverage vs a bio-DB for rank. Structure generation was not part of any winning approach in the sources read.

### Gaps
- No CASMI 2022 scores or methods could be read (page unreachable; no paper found). CASMI 2024/2025 were not searched, per instruction (series paused).
- The full CASMI 2017 per-category tables were not retrieved; only the CSI:FingerID team's blog and the EPA re-analysis were read.

## 5. Public structure databases for plant natural products usable offline: size, licence, overlap with PubChem

### Takeaway
These databases can be attached as offline Kaggle datasets:
- COCONUT 2.0: 695,133 structures. The site says CC0, but its Zenodo record says CC BY 4.0.
- LOTUS: 290,000+ structures, hosted on Wikidata.
- PubChemLite: ~316-360K compounds, CC BY 4.0.
- NPAtlas 3.0: 36,545 compounds, microbial only; the article is CC BY-NC.
- MINE: 571k predicted structures, 93% not in PubChem; code MIT.

HMDB, KNApSAcK and ChEBI terms were not verified; the Dictionary of Natural Products is commercial. COCONUT is already 96.6% inside the pool and itself imports most NP sources, so these databases are unlikely to add recall. Only predicted-structure collections (MINE) add mostly non-PubChem structures, and they have no exact-identification evidence.

### Cited Findings
- **COCONUT 2.0 (NAR 2025; September 2024 release)**
  - 695,133 unique NP structures: 82,220 without stereocentres, 539,350 with defined stereochemistry, 73,563 with stereocentres but undefined absolute stereo. They come from ~1.5 million imported entries.
  - Sources include KNApSAcK, NPAtlas, NPASS, PubChem NPs, FooDB, CMNPD and others. 13 sources that are now offline were re-imported from the 2021 release.
  — [Chandrasekhar et al. 2025](https://doi.org/10.1093/nar/gkae1063) (via Europe PMC, PMC11701633)
  - Licence conflict:
    - The site says "Complete curated dataset is available for download under CC0 License", and the code is MIT. — [COCONUT about page](https://coconut.naturalproducts.net/about)
    - The Zenodo record "COCONUT 2.0 - Complete database" (2024-10-04) is tagged CC BY 4.0. — [Zenodo 13897048](https://zenodo.org/records/13897048)
- **LOTUS (eLife 2022)**
  - 750,000+ referenced structure-organism pairs, 290,000+ unique chemical structures, 40,000+ organisms and 75,000+ references. It is hosted on Wikidata and mirrored at lotus.naturalproducts.net.
  - Plantae: 28,439 organisms, 342,891 2D structure-organism pairs, 95,191 2D structures.
  - Its source table lists the Dictionary of Natural Products as "commercial", FooDB as CC BY-NC and Dr. Duke as CC0.
  — [Rutz et al. 2022](https://doi.org/10.7554/eLife.70780) (via Europe PMC, PMC9135406)
- **KNApSAcK**: "currently contains 50,000+ structures and 100,000+ structure-organism pairs", as described in the LOTUS paper. — [Rutz et al. 2022](https://doi.org/10.7554/eLife.70780)
- **NPAtlas 3.0 (NAR 2025)**: 36,545 compounds from bacteria and fungi, curated to the end of 2022. The article is CC BY-NC 4.0; no data licence was stated in the text read. — [van Santen et al. 2025](https://doi.org/10.1093/nar/gkae1093) (via Europe PMC, PMC11701703)
- **PubChemLite**
  - Built by collapsing the 103M PubChem entries of the time to ~316K and ~360K compounds (exposomics annotation categories). — [Schymanski et al. 2021](https://doi.org/10.1186/s13321-021-00489-0)
  - Latest Zenodo release: "PubChemLite for Exposomics", 25 Sep 2026, licence CC BY 4.0. — [Zenodo API query](https://zenodo.org/api/records?q=PubChemLite%20exposomics&size=3&sort=mostrecent)
- **HMDB 5.0 (NAR 2022)**: 217,920 compounds (up from 114,100), plus 1,440,324 predicted LC-MS/MS spectra. 9,548 BioTransformer-predicted compounds were removed. No data-use terms in the text read. — [Wishart et al. 2022](https://doi.org/10.1093/nar/gkab1062) (via Europe PMC, PMC8728138)
- **MINE**: 571,000+ predicted compounds, 93% not in PubChem (2015). MINE 2.0 is 17× larger; code MIT. — [Jeffryes et al. 2015](https://doi.org/10.1186/s13321-015-0087-1); [MINE 2.0](https://doi.org/10.1093/bioinformatics/btac331)
- **Combined sizes as reference points**
  - Kretschmer et al.'s union of 14 structure databases: 718,097 "biomolecular structures". — [Kretschmer et al. 2025](https://doi.org/10.1038/s41467-024-55462-w)
  - MSNovelist's HMDB 4.0 + COCONUT + DSSTox training set: 1,232,184 molecules, 1,048,512 distinct 2D structures. — [Stravs et al. 2022](https://doi.org/10.1038/s41592-022-01486-3)

### Inferences
- **Usable offline.**
  - Clearly attachable as Kaggle datasets: COCONUT 2.0 (CC0 or CC BY 4.0, both fine with attribution), PubChemLite (CC BY 4.0), MINE (code MIT; data terms unverified) and LOTUS (Wikidata).
  - Limited value: NPAtlas is microbial-only and small (36,545), so it matters little for a plant-heavy test.
  - Excluded: the Dictionary of Natural Products is not free.
  - Need a licence check before use: HMDB, KNApSAcK and ChEBI.
- **Little new recall from NP databases.** COCONUT 2.0 already imports "PubChem NPs", KNApSAcK, NPAtlas and NPASS, and 96.6% of COCONUT is already in the candidate pool (assignment background). So adding LOTUS, KNApSAcK or NPAtlas structures will probably add few new candidates.
- **MINE is the only listed source of new structures, with weak relevance.** MINE-type predicted structures are mostly non-PubChem, but they are KEGG-seeded (primary and xenobiotic metabolism), so their relevance to plant specialized metabolites is unproven.
- **Use membership as a weak feature, not a filter.** Both the PubChemLite paper and the McEachran 2017 re-analysis show the risks of a hard filter: small databases rank better but miss truths, and popularity metadata hurts NP sets. Database membership is safer as a weak, panel-validated feature.

### Gaps
- ChEBI size and licence, and the HMDB and KNApSAcK bulk-download and licence terms, were not verified.
- The CC0 status of LOTUS/Wikidata content was not verified in this session.
- The COCONUT CC0 vs CC BY 4.0 conflict is unresolved.
- Super Natural 3.0 and NPASS were not checked.
- I found no published overlap percentages of LOTUS, NPAtlas, KNApSAcK or COCONUT 2.0 with PubChem in the sources read. The only overlap figures are MINE (93% not in PubChem, 2015) and the background's own 96.6% COCONUT-in-pool measurement.
